"""Disassemble the .ws scripts (docs/re/scripts.md): 16-bit x86 code the game runs in its own small emulator.

  wsdis.py asm NAME [FROM TO]   x86 listing; strings and system-call wrappers resolved
  wsdis.py ops [NAME..]         calls of each system call, over all scripts named
  wsdis.py find OP [NAME..]     every call site of one system call (hex), with its register arguments
"""
import collections
import re
import struct
import sys
from pathlib import Path

from capstone import CS_ARCH_X86, CS_MODE_16, Cs

DEC = Path(__file__).resolve().parents[1] / "work" / "dec"


def load(name):
    """(code, data segment): code starts at 0x200, DS base is the code end & ~15 (arm9 0x0202438C)."""
    return split((DEC / f"{name}.ws").read_bytes())


def split(b):
    code, data, dsize, _ = struct.unpack_from("<4I", b, 0x24)
    return b[0x200:0x200 + code], b[0x200 + (code & ~15):0x200 + data + dsize]


def names():
    return sorted(f.stem for f in DEC.glob("*.ws"))


def listing(name):
    return disasm(load(name)[0])


def disasm(code):
    md = Cs(CS_ARCH_X86, CS_MODE_16)
    md.skipdata = True
    return list(md.disasm(code, 0))


def cstr(data, off):
    if not 0 < off < len(data) or data[off - 1]:
        return ""
    raw = data[off: data.find(b"\0", off)]
    try:
        s = raw.decode("cp932")
    except UnicodeDecodeError:
        return ""
    return s.replace("\n", "\\n") if len(raw) > 2 and s.replace("\n", "").isprintable() else ""


def wrappers(ins):
    """{address: op}. A wrapper stores its op number in a slot (its address differs per script) and reads [slot + 0x104],
    or returns at once when the call has no result."""
    out, start = {}, 0
    for i, x in enumerate(ins):
        m = re.fullmatch(r"word ptr \[(\w+)\], (0x\w+|\d+)", x.op_str)
        if x.mnemonic == "mov" and m and i + 1 < len(ins):
            slot = int(m[1], 0)
            n = re.fullmatch(r"word ptr \[(\w+)\], 0", ins[i + 1].op_str)
            tail = "".join(y.op_str for y in ins[i + 2: i + 4])
            rest = [y.mnemonic for y in ins[i + 2: i + 7]]
            void = "ret" in rest and set(rest[:rest.index("ret")]) <= {"pop"}
            if n and int(n[1], 0) == slot + 2 and (void or re.search(rf"\[{hex(slot + 0x104)}\]", tail)):
                out[start] = int(m[2], 0)
        if x.mnemonic == "ret":
            start = x.address + 1
    return out


def calls(ins, wr):
    """(address, op, {reg: value or None}) for each call of a wrapper: constants set since the last call or branch.
    A computed register plus a constant (an indexed table) counts as the constant, the table's start."""
    regs = {}
    for x in ins:
        ops = x.op_str.split(", ")
        if x.mnemonic == "mov" and ops[0] in ("ax", "bx", "cx", "dx"):
            regs[ops[0]] = int(ops[1], 0) if ops[1][:1].isdigit() else None
        elif x.mnemonic == "add" and ops[0] in regs and regs[ops[0]] is None and ops[1][:1].isdigit():
            regs[ops[0]] = int(ops[1], 0)
        elif x.mnemonic == "xor" and len(set(ops)) == 1:
            regs[ops[0]] = 0
        elif x.mnemonic == "call":
            # 16-bit code: a backward call from past 0x8000 wraps, which capstone prints as 0x1xxxx
            if ops[0][:1].isdigit() and int(ops[0], 0) & 0xFFFF in wr:
                yield x.address, wr[int(ops[0], 0) & 0xFFFF], regs
            regs = {}
        elif x.mnemonic[0] == "j" or x.mnemonic == "ret":
            regs = {}


def fmt(data, regs):
    return " ".join(f"{r}={v:x}" + (f" {cstr(data, v)!r}" if v and cstr(data, v) else "") if v is not None else f"{r}=?"
                    for r, v in sorted(regs.items()))


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "asm":
        _, data = load(args[0])
        ins = listing(args[0])
        wr = wrappers(ins)
        lo, hi = (int(a, 16) for a in args[1:3]) if len(args) > 2 else (0, 1 << 20)
        for x in ins:
            if lo <= x.address < hi:
                imm = x.op_str.rsplit(", ", 1)[-1]
                v = int(imm, 0) if imm[:1].isdigit() else -1
                note = f"op{wr[v]:04x}" if x.mnemonic == "call" and v in wr else cstr(data, v) if x.mnemonic in ("mov", "push") else ""
                print(f"{x.address:04x}  {x.mnemonic:7}{x.op_str}{'  ; ' + note if note else ''}")
    elif cmd == "ops":
        total = collections.Counter()
        for n in args or names():
            ins = listing(n)
            total.update(op for _, op, _ in calls(ins, wrappers(ins)))
        print(" ".join(f"{op:04x}:{k}" for op, k in sorted(total.items())))
    elif cmd == "find":
        for n in args[1:] or names():
            ins, (_, data) = listing(n), load(n)
            for a, op, regs in calls(ins, wrappers(ins)):
                if op == int(args[0], 16):
                    print(n, f"{a:04x}", fmt(data, regs))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main()
