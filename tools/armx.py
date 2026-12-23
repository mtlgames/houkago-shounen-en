"""ARM code of this game (work/code/, unpacked by tools/unpack.py): xref over every module, and compact function dumps.

  armx.py xref ADDR..      callers (BL/B) and literal words in arm9 and all overlays
  armx.py fn MOD:ADDR      disassemble the function holding ADDR (MOD = arm9, ovl1 ..), literals resolved
"""
import struct
import sys
from pathlib import Path

from capstone import CS_ARCH_ARM, CS_MODE_ARM, Cs

CODE = Path(__file__).resolve().parents[1] / "work" / "code"
# game code is ARM; a function starts at a push {.., lr} or right after a return
RETS = ("bx lr",)


def modules():
    m = {"arm9": (0x02000000, (CODE / "arm9.bin").read_bytes())}
    for f in sorted(CODE.glob("ovl*.bin")):
        name, base = f.stem.split("_")
        m[name] = (int(base, 16), f.read_bytes())
    return m


def words(b):
    return struct.unpack(f"<{len(b) // 4}I", b[: len(b) // 4 * 4])


def is_push(w):
    return w & 0xFFFF4000 == 0xE92D4000 or w == 0xE52DE004


def func_start(ws, i):
    if ws[i] == 0xE92D000F:
        return i
    while i > 0 and not is_push(ws[i]):
        i -= 1
    if i and ws[i - 1] == 0xE92D000F:  # push {r0-r3} of a varargs or by-value function
        i -= 1
    return i


def xref(targets):
    for name, (base, b) in modules().items():
        ws = words(b)
        for i, w in enumerate(ws):
            a = base + i * 4
            if w in targets:
                print(f"{name}\t{a:08x}\tword\t-> {w:08x}")
            elif w >> 24 & 0xF in (0xA, 0xB) and w >> 28 != 0xF:
                off = (w & 0xFFFFFF) - (w >> 23 & 1) * 0x1000000
                t = a + 8 + off * 4
                if t in targets:
                    kind = "bl" if w >> 24 & 1 else "b"
                    print(f"{name}\t{a:08x}\t{kind}\t-> {t:08x}\tin {base + func_start(ws, i) * 4:08x}")


def text_at(mods, a, name):
    for n in (name, "arm9"):
        base, b = mods[n]
        if base <= a < base + len(b):
            raw = b[a - base: a - base + 48].split(b"\0")[0]
            try:
                s = raw.decode("cp932")
            except UnicodeDecodeError:
                return ""
            return repr(s) if len(s) > 2 and s.isprintable() else ""
    return ""


def fn(name, addr, limit=600):
    mods = modules()
    base, b = mods[name]
    ws = words(b)
    i = func_start(ws, (addr - base) // 4)
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    first, lits, j = i, set(), i
    while j < len(ws) and j - first < limit:
        a = base + j * 4
        if a in lits:
            j += 1
            continue
        if j > first + 1 and is_push(ws[j]):
            break
        ins = next(md.disasm(b[j * 4: j * 4 + 4], a), None)
        if ins is None:
            print(f"{a:08x}  .word {ws[j]:08x}")
        else:
            note = ""
            if ins.mnemonic.startswith("ldr") and "[pc, #" in ins.op_str:
                lit = a + 8 + int(ins.op_str.split("#")[1].rstrip("]"), 0)
                lits.add(lit)
                v = ws[(lit - base) // 4]
                note = f"  ; ={v:08x} {text_at(mods, v, name)}"
            print(f"{a:08x}  {ins.mnemonic:7}{ins.op_str}{note}")
        j += 1


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    if sys.argv[1] == "xref":
        xref({int(x, 16) for x in sys.argv[2:]})
    else:
        mod, _, ad = sys.argv[2].partition(":")
        fn(mod, int(ad, 16))
