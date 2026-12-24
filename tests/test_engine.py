"""The ARM hooks of tools/engine.py, run in Unicorn on the patched ARM9."""
import faulthandler
import sys
from pathlib import Path

import pytest
from unicorn import UC_ARCH_ARM, UC_MODE_ARM, Uc
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_SP

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import engine  # noqa: E402
import gametext  # noqa: E402
import latin  # noqa: E402

NAMES, DEFAULTS, STOP, BUF = 0x0206CC65, 0x0204BD48, 0x023F0000, 0x02300000


@pytest.fixture(scope="module")
def arm9():
    if not gametext.ROM.exists():
        pytest.skip("no ROM")
    _, code = gametext.unpack(gametext.ROM.read_bytes())
    files = {"font12.char": b""}
    nicks = [gametext.english(f"Nick{k}") for k in range(23)]
    engine.patch(files, code, code["arm9"], nicks)
    return code["arm9"]


@pytest.fixture
def cpu(arm9):
    faulthandler.disable()  # Unicorn handles its own access faults on Windows; pytest would print a trace for each
    mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    mu.mem_map(0x02000000, 0x400000)
    mu.mem_write(0x02000000, arm9)
    labels = engine.assemble()[1]

    def call(label, r0, r1=0):
        for reg, v in ((UC_ARM_REG_R0, r0), (UC_ARM_REG_R1, r1), (UC_ARM_REG_LR, STOP), (UC_ARM_REG_SP, 0x023E0000)):
            mu.reg_write(reg, v)
        mu.emu_start(labels[label], STOP, count=100000)
        return mu.reg_read(UC_ARM_REG_R0)
    call.mu, call.labels = mu, labels
    return call


def look(cpu, label, raw):
    cpu.mu.mem_write(BUF, raw + b"\0\0")
    glyph = cpu(label, BUF)
    return glyph, int.from_bytes(cpu.mu.mem_read(cpu.labels["cur"] + 4, 4), "little")


def test_lookup(cpu):
    for c in "AZaz09-":
        wide = c.translate(gametext.WIDE).encode("cp932")
        want = latin.GLYPHS + latin.CELLS.index(c), latin.FONT[c][0]
        assert look(cpu, "lookup", latin.ENCODE[c]) == look(cpu, "lookup", wide) == want
        glyph, width = look(cpu, "raw", wide)  # the name entry: the font's own letter
        assert 0 <= glyph < latin.GLYPHS and width == 12
    for c in "あ組、":
        assert look(cpu, "lookup", c.encode("cp932")) == look(cpu, "raw", c.encode("cp932"))
        assert look(cpu, "lookup", c.encode("cp932"))[1] == 12


def test_room_name(cpu):
    """"<name>'s Room" with the longest name a player can type fits the buffers it is copied to (too long hung S_0190)."""
    for literal in (0x0201B05C, 0x0201DB80, 0x0202BB84):
        assert int.from_bytes(cpu.mu.mem_read(literal, 4), "little") == cpu.labels["placebuf"]
    room = next(e["en"] for e in gametext.load()["arm9"] if e["id"] == "arm9:02050d60")
    assert 7 * 2 + len(latin.encode(room)) + 1 <= cpu.labels["end"] - cpu.labels["placebuf"]


def test_plate_size(cpu):
    """A name sits in the middle of its plate (13 px a cell, the pen starts at 12), whatever its width."""
    for w in (0, 13, 20, 27, 41, 77, 200):
        for reg, v in ((UC_ARM_REG_R0, 5), (UC_ARM_REG_R10, w), (UC_ARM_REG_R9, 12), (UC_ARM_REG_LR, STOP)):
            cpu.mu.reg_write(reg, v)
        cpu.mu.emu_start(cpu.labels["plate_size"], STOP, count=100)
        cells, pen = cpu.mu.reg_read(UC_ARM_REG_R1), cpu.mu.reg_read(UC_ARM_REG_R9)
        assert cpu.mu.reg_read(UC_ARM_REG_R0) == 5
        assert cells == min(11, -(-w // 13))
        assert pen == 12 + max(0, cells * 13 - w) // 2


def test_blit(cpu):
    """Letters copied one by one to one address join up; a shadow follows its letter; a new text that starts within 1 px of
    the last letter's place in the game's 12-px grid is no shadow (the shop: Oh? "Fugashi"?)."""
    def x_of(cell, x, y=50):
        look(cpu, "lookup", latin.ENCODE[cell])
        cpu.mu.mem_write(0x023E0000, (1).to_bytes(4, "little"))  # the canvas
        for reg, v in ((UC_ARM_REG_R0, x), (UC_ARM_REG_R1, y), (UC_ARM_REG_LR, STOP), (UC_ARM_REG_SP, 0x023E0000)):
            cpu.mu.reg_write(reg, v)
        cpu.mu.emu_start(cpu.labels["blit"], 0x02024A98, count=1000)
        return cpu.mu.reg_read(UC_ARM_REG_R0)
    w = {c: latin.width(c) for c in ("ga", "sh", '"')}
    assert x_of("ga", 100) == 100
    assert x_of("sh", 112) == 100 + w["ga"]
    assert x_of("sh", 113, 51) == 101 + w["ga"]
    assert x_of('"', 111) == 111
    assert x_of("?", 123) == 111 + w['"']


def test_capitals(cpu):
    """The nickname page opens on capitals also after a name typed in small letters."""
    cpu.mu.mem_write(0x0208758C, BUF.to_bytes(4, "little"))
    cpu.mu.mem_write(BUF + 0xD6, b"\1")
    for reg, v in ((UC_ARM_REG_R0, 2), (UC_ARM_REG_LR, STOP)):
        cpu.mu.reg_write(reg, v)
    cpu.mu.emu_start(cpu.labels["capitals"], 0x020812F0, count=100)  # the game's own change of tab
    assert cpu.mu.mem_read(BUF + 0xD6, 1) == b"\0" and cpu.mu.reg_read(UC_ARM_REG_R0) == 2 and cpu.mu.reg_read(UC_ARM_REG_LR) == STOP


def test_shop_question():
    """The widths that centre the shop's questions are those of the English around the name."""
    en = {e["id"]: e["en"] for e in gametext.load()["ovl1"]}
    width = lambda *ids: sum(latin.FONT[c][0] for i in ids for c in en[f"ovl1:{i}"])  # noqa: E731
    assert engine.ASK == (width("020c413c"), width("020c414c", "020c4158"))


def test_nick(cpu):
    mu = cpu.mu
    for k in (1, 3, 16):
        default = bytes(mu.mem_read(DEFAULTS + 16 * k, 15))
        mu.mem_write(NAMES + 15 * k, default)
        cpu("nick", BUF, k)
        assert bytes(mu.mem_read(BUF, 16)).split(b"\0")[0] == gametext.english(f"Nick{k}")
        mu.mem_write(NAMES + 15 * k, "Ａｎｎ".encode("cp932") + b"\0")
        cpu("nick", BUF, k)
        assert bytes(mu.mem_read(BUF, 7)) == "Ａｎｎ".encode("cp932") + b"\0"
