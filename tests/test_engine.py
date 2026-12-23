"""The ARM hooks of tools/engine.py, run in Unicorn on the patched ARM9."""
import faulthandler
import sys
from pathlib import Path

import pytest
from unicorn import UC_ARCH_ARM, UC_MODE_ARM, Uc
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_SP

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
