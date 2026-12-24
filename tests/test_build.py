"""The built ROM against the dump, both unpacked: every string slot holds the script's English, no write lands outside the text, the
hooks and the drawn pictures, and no Japanese is left that the game can reach. Builds its own ROM. Skipped without the dump."""
import re
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import ndspy.codeCompression
import ndspy.rom
import pytest
from ndspy import _common

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import draw  # noqa: E402
import engine  # noqa: E402
import gametext as gt  # noqa: E402
import gfx  # noqa: E402
import latin  # noqa: E402
import layers  # noqa: E402
import romdiff  # noqa: E402
import wsdis  # noqa: E402

pytestmark = pytest.mark.skipif(not gt.ROM.is_file(), reason="needs the original dump in rom/")
WORDS = gt.KANA
MARKS = re.compile("[、。「」『』（）！？…～・\u3000]")  # Japanese punctuation, in story text
NARROW = {ord(wide) if isinstance(wide, str) else wide: chr(c) for c, wide in gt.WIDE.items()}  # names the player can edit
NO_TABLE = range(0x020BEF00, 0x020BEF50, 4)  # ovl1: 20 pointers to "１".."０", "あ".."こ"; no code holds the table's address


def side(image):
    rom = ndspy.rom.NintendoDSRom(image)
    code = {n: bytes(o.data) for n, o in rom.loadArm9Overlays().items()}
    return SimpleNamespace(rom=rom, code={"arm9": bytes(ndspy.codeCompression.decompress(rom.arm9)), **code}, files={})


@pytest.fixture(scope="module")
def game():
    """(dump, build): .files holds the unpacked contents of every script and every file that differs, .pics what gfx/ drew."""
    orig = gt.ROM.read_bytes()
    pics, run = {}, draw.run

    def spy(names, read):
        arcs = run(names, read)
        pics.update({n: {k: p for k, p in a.pics.items() if p.changed()} for n, a in arcs.items()})
        return arcs
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(draw, "run", spy)
        image = build.build(orig, gt.load())
    old, new = side(orig), side(image)
    new.pics = pics
    folder = old.rom.filenames["data"]
    old.changed = {n for i, n in enumerate(folder.files, folder.firstID) if old.rom.files[i] != new.rom.files[i]}
    names = [n for n in folder.files if n in old.changed or n.endswith((".mes", ".ws"))]
    with ProcessPoolExecutor(6) as ex:
        for s in (old, new):
            s.files = dict(zip(names, ex.map(layers.plain, [s.rom.getFileByName("data/" + n) for n in names], chunksize=8)))
    new.size = len(image)
    return old, new


@pytest.fixture(scope="module")
def script():
    """{id: (entry, the English it shows)}"""
    entries = [e for es in gt.load().values() for e in es]
    en = {e["id"]: e["en"] for e in entries}
    return {e["id"]: (e, e["en"] or en[e.get("same", e["id"])]) for e in entries}


def drawn():
    """Names ("archive:cell9", "archive:texture") of the pictures the groups of gfx/ redraw."""
    rows = draw.survey()
    return {s for g in draw.groups() for r in draw.module(g).ROWS for s in rows[r][3].split(" ")}


def c_string(b, at):
    end = b.find(b"\0", at)
    return b[at:end if end >= 0 else len(b)]


def ws_data(b):
    return b[0x200 + (struct.unpack_from("<I", b, 0x24)[0] & ~15):]


def slots(e, side):
    """The bytes the game reads for an entry, once for each pointer to it."""
    where, at = e["id"].split(":")
    if where.endswith(".ws"):
        b = side.files[where]
        return [c_string(ws_data(b), struct.unpack_from("<H", b, int(e["ptr"], 16))[0])]
    if where == "arm9" or where.startswith("ovl"):
        mod = where if where == "arm9" else int(where[3:])
        b, base = side.code[mod], gt.BASE[mod]
        if "ptr" not in e:
            return [c_string(b, int(at, 16) - base)]
        return [c_string(b, struct.unpack_from("<I", b, int(p, 16) - base)[0] - base) for p in e["ptr"].split()]
    return [side.mes[where][int(at)]]


def test_container(game):
    """Same files under the same ids, same header and ARM7; only the banner's titles, scripts, the font, drawn archives and overlays
    1-6 changed."""
    old, new = game
    a, b = old.rom, new.rom
    assert new.size <= 64 << 20
    icon, was = bytes(b.iconBanner), bytes(a.iconBanner)
    assert int.from_bytes(was[2:4], "little") == _common.crc16(was[0x20:0x840])  # the dump's checksum is counted the same way
    assert int.from_bytes(icon[2:4], "little") == _common.crc16(icon[0x20:0x840])
    assert (len(icon), icon[:2], icon[4:0x240], icon[0x840:]) == (len(was), was[:2], was[4:0x240], was[0x840:])
    assert {icon[i:i + 0x100].decode("utf-16-le").rstrip("\0") for i in range(0x240, 0x840, 0x100)} == {build.TITLE}
    for field in ("name", "idCode", "developerCode", "arm9RamAddress", "arm9EntryAddress", "arm7", "arm7RamAddress", "arm7EntryAddress",
                  "deviceCapacity"):
        assert getattr(a, field) == getattr(b, field), field
    assert len(a.files) == len(b.files) and str(a.filenames) == str(b.filenames)
    before, after = a.loadArm9Overlays(), b.loadArm9Overlays()
    for n, o in before.items():
        p = after[n]
        assert (o.fileID, o.ramAddress, o.staticInitStart, o.staticInitEnd) == (p.fileID, p.ramAddress, p.staticInitStart, p.staticInitEnd), n
        assert p.ramSize == len(p.data) and p.ramSize + p.bssSize >= o.ramSize + o.bssSize, n
    archives = {s.split(":")[0] for s in drawn()} | set(draw.COPIES.read_text().split())
    scripts = {n for n in old.files if n.endswith((".mes", ".ws")) and n.rsplit(".", 1)[0] not in gt.DEAD}
    assert old.changed - scripts - {"font12.char"} - {f"{n}_data_LZ.bin" for n in archives} == set()
    assert new.files["font12.char"].startswith(old.files["font12.char"])  # glyphs are only added
    others = {i for i, (x, y) in enumerate(zip(a.files, b.files)) if x != y} - {a.filenames.idOf("data/" + n) for n in old.changed}
    assert others == {before[n].fileID for n in range(1, 7)}


def test_every_slot(game, script):
    """Read back from the ROM through the game's own pointers, every entry is the English in script/."""
    for s in game:
        s.mes = {n[:-4]: {int(i): t for i, t in gt.MES_LINE.findall(b)} for n, b in s.files.items() if n.endswith(".mes")}
    old, new = game
    bad = []
    for key, (e, en) in script.items():
        if key.startswith("speaker:"):
            continue
        for was, now in zip(slots(e, old), slots(e, new), strict=True):
            read = gt.decode if key.split(":")[0] in old.mes else gt.decode_c
            assert read(was) == e["jp"], key
            want = (en or e["jp"]).translate(latin.PLAIN)
            if "box" not in e:
                want = want.replace("{", "c").replace("}", "c")
            got = read(now)
            if got != want and got.translate(NARROW) != want:
                bad.append((key, got, want))
    assert not bad, (len(bad), bad[:10])
    names = {gt.encode(e["jp"]): en for key, (e, en) in script.items() if key.startswith("speaker:")}
    for name, rows in old.mes.items():
        assert rows.keys() == new.mes[name].keys(), name
        frame, now = (gt.MES_LINE.sub(rb'\1:""', s.files[name + ".mes"]) for s in game)
        assert frame == now, name  # the bytes around the texts
        for i, s in rows.items():
            if i % 2 and name not in gt.DEAD and (name, i) not in gt.PLATES:
                want = names[s].translate(latin.PLAIN) or gt.decode(s) if s else ""
                assert gt.decode(new.mes[name][i]) == want, (name, i)


def test_code_writes(game, script):
    """Changed bytes of the ARM9 and the overlays lie in a string's own slot, its pointers, an engine site or the freed table."""
    old, new = game
    assert old.code[0] == new.code[0]
    for mod, base in gt.BASE.items():
        a, b, label = old.code[mod], new.code[mod], mod if mod == "arm9" else f"ovl{mod}"
        allowed = [range(at - base, at - base + 4) for at in engine.SITES.get(mod, ())]
        for key, (e, _) in script.items():
            if key.startswith(label + ":"):
                at = int(key.split(":")[1], 16) - base
                allowed.append(range(at, at + (e["max"] + 1 if "max" in e else len(gt.slot(a, at, 4)))))
                allowed += [range(int(p, 16) - base, int(p, 16) - base + 4) for p in e.get("ptr", "").split()]
        if mod == "arm9":
            allowed.append(range(engine.TABLE - base, engine.TABLE_END - base))
            allowed.append(range(gt.HEAP_LITERAL - base, gt.HEAP_LITERAL - base + 4))
            allowed.append(range(0xB7C, 0xB80))  # compressed end address, set by layers.pack_arm9
        elif len(b) > len(a):
            assert not any(b[len(a):len(a) + gt.BSS[mod]]), mod  # the variables start as zeros
            allowed.append(range(len(a), len(b)))
        errors, _ = romdiff.check(a, b, allowed, [])
        assert not errors, (mod, errors)


def test_hook_branches(game):
    """No branch of the original, in the same module or from an overlay into the ARM9, lands behind the first instruction of a
    replaced run."""
    old, _ = game
    dead = {(2, 0x020788D8)}  # the end of the copy loop 0x0207881C-0x02078918, which the new code jumps over
    bases = {n: o.ramAddress for n, o in old.rom.loadArm9Overlays().items()}
    for mod, base in {"arm9": gt.BASE["arm9"], **bases}.items():
        sites = {*engine.SITES["arm9"], *engine.SITES.get(mod, ())}
        for i, w in enumerate(struct.unpack_from(f"<{len(old.code[mod]) // 4}I", old.code[mod])):
            at = base + 4 * i
            if w >> 25 & 7 == 5 and w >> 28 != 15 and at not in sites and (mod, at) not in dead:
                to = at + 8 + 4 * ((w & 0xFFFFFF) - (w >> 23 & 1) * 0x1000000)
                assert not (to in sites and to - 4 in sites), (mod, hex(at), hex(to))


def test_stale_pointers(game, script):
    """No word of the code points at or into a string that moved or changed, except the pointers the build knows."""
    old, _ = game
    bad = []
    for home in gt.BASE:
        label = home if home == "arm9" else f"ovl{home}"
        spans, known = {}, set()
        for key, (e, _) in script.items():
            if key.startswith(label + ":"):
                at = int(key.split(":")[1], 16)
                known |= {int(p, 16) for p in e.get("ptr", "").split()}
                if "max" not in e:  # arrays stay where they are
                    spans.update(dict.fromkeys(range(at, at + len(gt.encode_c(e["jp"]))), key))
        # the ARM9 is always there; overlays 1 to 6 replace each other, so one points at another only by accident
        for mod in ([home, "arm9"] if home != "arm9" else list(old.code)):
            b, base = old.code[mod], old.rom.loadArm9Overlays()[mod].ramAddress if mod != "arm9" else gt.BASE[mod]
            for i, w in enumerate(struct.unpack_from(f"<{len(b) // 4}I", b)):
                if w in spans and not (mod == home and base + 4 * i in known):
                    bad.append((mod, hex(base + 4 * i), hex(w), spans[w]))
    assert bad == []


def test_ws_writes(game, script):
    """A script's code changes only in its string pointers, its data only in the strings and behind the old end."""
    old, new = game
    rows = {}
    for key, (e, _) in script.items():
        if ".ws:" in key:
            rows.setdefault(key.split(":")[0], []).append((int(key.split(":")[1], 16), e))
    for name, entries in rows.items():
        a, b = old.files[name], new.files[name]
        seg, end = len(a) - len(ws_data(a)), gt.ws_end(a)
        allowed = [range(0x2C, 0x34), range(seg + end, len(b))]
        data = a[seg:seg + end] + b"\0"
        for o, e in entries:
            allowed += [range(seg + o, seg + o + len(gt.slot(data, o, 2))), range(int(e["ptr"], 16), int(e["ptr"], 16) + 2)]
        errors, _ = romdiff.check(a, b.ljust(len(a), b"\0"), allowed, [])
        assert not errors, (name, errors)


def ws_left(job):
    """Japanese in a built script that its code can still point at."""
    name, b, keys = job
    code, data = wsdis.split(b)
    data += b"\0"
    ins = wsdis.disasm(code)
    printf = {r.get("ax") for _, op, r in wsdis.calls(ins, wsdis.wrappers(ins)) if op == 2}  # the developers' console
    values = {int(m[1], 16) for x in ins if x.mnemonic == "mov" and (m := re.search(r", (0x\w+)$", x.op_str))}
    left = [(name, e["id"], e["jp"]) for _, e in gt.ws_entries((name, b))[1]
            if WORDS.search(s := re.sub(keys, "", e["jp"])) or MARKS.search(s)]
    for v in sorted(values - printf):
        s = re.sub(keys, "", gt.decode(c_string(data, v))) if 0x100 <= v < len(data) and not data[v - 1] else ""
        if len(WORDS.findall(s)) * 2 > max(len(s), 2) and "[" not in s:  # [XX]: a row of pointers with a moved string's old copy
            left.append((name, hex(v), s))
    return left


def test_no_japanese_left(game):
    """The !name! codes are Japanese keys of the engine's own list; one that is not on it would show as text."""
    old, new = game
    mod, at, size, count = gt.KEYS
    table = new.code[mod][at - gt.BASE[mod]:]
    keys = "!(?:%s)!" % "|".join(re.escape(gt.decode(c_string(table, k * size))) for k in range(count))
    assert table[:size * count] == old.code[mod][at - gt.BASE[mod]:][:size * count]
    left = []
    for name, b in new.files.items():
        if name.endswith(".mes") and name[:-4] not in gt.DEAD:
            for i, s in gt.MES_LINE.findall(b):
                shown = re.sub(keys, "", gt.decode(s))
                if WORDS.search(shown) or int(i) % 2 == 0 and MARKS.search(shown):
                    left.append((name, i, shown))
    with ProcessPoolExecutor(6) as ex:
        jobs = [(n[:-3], b, keys) for n, b in new.files.items() if n.endswith(".ws") and n[:-3] not in gt.DEAD]
        left += [x for rows in ex.map(ws_left, jobs, chunksize=4) for x in rows]
    font = gt.font_codes(old.code["arm9"])
    for mod in gt.BASE:
        left += [(e["id"], e["jp"]) for e in gt.code_entries(mod, new.code[mod], font) if WORDS.search(e["jp"])
                 and e["jp"] not in "゛゜"  # keys of the name entry's kana tabs, which stay
                 and not (mod == 1 and all(int(p, 16) in NO_TABLE for p in e.get("ptr", "0").split()))]
    assert left == []
    for b in old.code.values():
        assert not set(struct.unpack_from(f"<{len(b) // 4}I", b)) & set(NO_TABLE)


def leaves(job):
    """What is wrong in one changed archive. mine = {picture key: Picture} a group drew there, twins = {pixels of a drawn texture:
    the new ones}. Those pictures must read back as drawn; every other picture, palette, animation and model byte as in the dump."""
    name, raw, built, mine, twins = job
    a, b = draw.Archive(name, raw), draw.Archive(name, built)
    if a.ks != b.ks or [*a.names()] != [*b.names()]:
        return [f"{name}: other members or pictures"]
    bad = []
    if [*gfx.textures(raw)]:  # 3D archives: byte for byte, but for the pixels of drawn textures
        allowed = []
        for m in re.finditer(b"IMGO", raw):
            q = m.start() + 16 + struct.unpack_from("<I", raw, m.start() + 12)[0]
            at, size = q + 24, struct.unpack_from("<I", raw, q + 12)[0]
            if raw[at:at + size] in twins:
                allowed.append(range(at, at + size))
                if built[at:at + size] != twins[raw[at:at + size]]:
                    bad.append(f"{name}: texture at {at:#x} is not the drawn one")
        if len(raw) != len(built):
            return [f"{name}: other size"]
        bad += [f"{name}: {e}" for e in romdiff.check(raw, built, allowed, [])[0]]
    redrawn = {a.tiles_of(k[1]) for k in mine if k[0] != "tex"}
    for i, k in enumerate(a.ks):
        if a.ms[i] != b.ms[i] and k in ("pal", "anim", "tiles") and i not in redrawn:
            bad.append(f"{name}: member {i} ({k}) changed")
    for pic, kind, args in a.names():
        key = (kind, *args)
        if key in mine:
            if not draw.same(mine[key], getattr(b, kind)(*args)):
                bad.append(f"{name}:{pic} is not what was drawn")
        elif kind != "tex":
            i, *c = args
            x, y = getattr(a, kind)(*args), getattr(b, kind)(*args)
            sprites = c and gfx.cells(a.ms[i])[c[0]] != gfx.cells(b.ms[i])[c[0]]
            if x.ix.shape != y.ix.shape or (x.ix != y.ix).any() or sprites or not c and a.ms[i] != b.ms[i]:
                bad.append(f"{name}:{pic} changed, no group draws it")
    return bad


def test_only_drawn_pictures_changed(game):
    old, new = game
    listed, twins, jobs = drawn(), {}, []
    for name, pics in new.pics.items():
        for (kind, *args) in pics:
            assert f"{name}:{args[0]}" in listed if kind == "tex" else f"{name}:{kind}{args[0]}" in listed, "no row in docs/re/graphics.tsv"
            if kind == "tex":
                was, now = (draw.Archive(name, s.files[f"{name}_data_LZ.bin"]).texture(*args)[-1].tobytes() for s in game)
                twins[was] = now
    for file in sorted(n for n in old.changed if n.endswith("_data_LZ.bin")):
        name = file[:-len("_data_LZ.bin")]
        jobs.append((name, old.files[file], new.files[file], new.pics.get(name, {}), twins))
    with ProcessPoolExecutor(6) as ex:
        assert [x for bad in ex.map(leaves, jobs, chunksize=2) for x in bad] == []
