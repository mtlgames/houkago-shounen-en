"""The facts in docs/re/ hold for this dump. This is also the phase-1 check. Reads the ROM, not work/."""
import re
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import ndspy.codeCompression
import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import bioslz  # noqa: E402
import gfx  # noqa: E402
import wdff  # noqa: E402

ROM = ROOT / "rom" / "Houkago Shounen (Japan).nds"
LINE = re.compile(rb'(\d{6}):"([^"]*)"')
# files holding a line the script cannot reach: raw blanks where four numbered lines should be
MES_GAPS = {"S_001a.mes"}


def _plain(item):
    name, b = item
    if b[:1] == b"\x10":
        b, used = bioslz.decompress(b)
        assert len(item[1]) - used <= 3, name
    return name, b


@pytest.fixture(scope="session")
def rom():
    return ndspy.rom.NintendoDSRom(ROM.read_bytes())


@pytest.fixture(scope="session")
def files(rom):
    d = rom.filenames["data"]
    raw = [(n, rom.files[d.firstID + i]) for i, n in enumerate(d.files) if n.endswith((".mes", ".ws", ".bin"))]
    with ProcessPoolExecutor(6) as ex:
        return dict(ex.map(_plain, raw, chunksize=16))


def test_mes_lines(files):
    """Shift-JIS lines 000001.. in order; no ':' in the text, since the loader counts them (ovl1 0x0207ED10)."""
    mes = {n: b for n, b in files.items() if n.endswith(".mes")}
    assert len(mes) == 99
    total = 0
    for name, b in mes.items():
        rows = LINE.findall(b)
        total += len(rows)
        if name not in MES_GAPS:
            assert [int(n) for n, _ in rows] == list(range(1, len(rows) + 1)), name
        for _, s in rows:
            s.decode("cp932")
            assert b":" not in s, name
    assert total == 45404


def test_ws_strings_have_pointers(files):
    """DS base = code end & ~15 (arm9 0x0202438C). Every data string is the target of a mov immediate or a data word."""
    ws = {n: b for n, b in files.items() if n.endswith(".ws")}
    assert len(ws) == 99
    glued = 0
    for name, b in ws.items():
        cs, ds, dlen, total = struct.unpack_from("<4I", b, 0x24)
        assert b.startswith(b"(C)2005 WILL CO.LTD. SCRIPT DATA") and total == len(b), name
        code, seg = b[0x200:0x200 + cs], b[0x200 + (cs & ~15):0x200 + ds + dlen]
        refs = {code[i] | code[i + 1] << 8 for i in range(1, len(code) - 1) if 0xB8 <= code[i - 1] <= 0xBF or code[i - 1] == 0x68}
        refs |= {seg[i] | seg[i + 1] << 8 for i in range(len(seg) - 1)}
        for m in re.finditer(rb"[^\0]+", seg[32:]):
            try:
                s = m.group().decode("cp932")
            except UnicodeDecodeError:
                continue
            if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", s) and m.start() + 32 not in refs:
                glued += 1  # binary table bytes run into the start of the string
    assert glued <= 12


def test_archives(files):
    """Every *_data_LZ.bin decrypts, re-encrypts to the same bytes and holds only known member types."""
    known = {"map", "pal", "tiles", "cells", "anim", "hbdf", "texs"}
    n = 0
    for name, b in files.items():
        if not name.endswith(".bin"):
            continue
        if b[:4] == b"WDFF":
            p = wdff.unwrap(b)
            assert wdff.wrap(p) == b, name
            b = p
        assert {gfx.kind(m) for m in gfx.members(b)} <= known, name
        n += 1
    assert n == 974


def test_font_covers_script(rom, files):
    """Glyph index = position in the sorted Shift-JIS table at arm9 0x020513AC; 18 bytes a glyph."""
    arm9 = ndspy.codeCompression.decompress(rom.arm9)
    table = struct.unpack_from("<3563I", arm9, 0x513AC)
    font = rom.getFileByName("data/font12.char")
    assert list(table) == sorted(table) and len(font) == 3563 * 18
    codes = set()
    for name, b in files.items():
        if name.endswith(".mes"):
            for _, s in LINE.findall(b):
                codes |= {c.encode("cp932") for c in s.decode("cp932") if ord(c) > 0x7F}
    missing = {c for c in codes if len(c) != 2 or c[0] << 8 | c[1] not in table}
    assert missing == {b"\xa5"}  # one half-width run, S_0260_e01.mes line 134: the original has no glyph for it


def test_graphics_survey_sources(files):
    """Every source in docs/re/graphics.tsv exists: archive:<kind><member> or archive:<texture name>."""
    lines = (ROOT / "docs" / "re" / "graphics.tsv").read_text(encoding="utf-8").splitlines()
    assert lines[0].split("\t") == ["id", "tier", "where", "sources", "jp"]
    ids = []
    for ln in lines[1:]:
        cols = ln.split("\t")
        assert len(cols) == 5 and all(cols), ln
        ids.append(cols[0])
        assert cols[1] in ("ui", "scene", "dead"), ln
        for src in cols[3].split(" "):
            arc, _, item = src.partition(":")
            b = files[arc + "_data_LZ.bin"]
            b = wdff.unwrap(b) if b[:4] == b"WDFF" else b
            m = re.fullmatch(r"(map|cell)(\d+)", item)
            if m:
                assert gfx.kind(gfx.members(b)[int(m[2])]) == {"map": "map", "cell": "cells"}[m[1]], src
            else:
                assert item in {n.decode() for _, n, _ in gfx.textures(b)}, src
    assert len(ids) == len(set(ids)) > 60
