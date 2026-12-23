"""Save editor: change fields of a game-written .dsv and fix its checksums (docs/re/debug.md).

  save.py base OUT.dsv [--rom ROM]        let the game write a save: cold boot, new game, default name (about a minute)
  save.py show FILE                       every used slot, field by field
  save.py edit IN OUT FIELD=VALUE ..      e.g. name=おさむ money=9999 script=S_0140 var[3]=1 owned[*]=255

Fields: tools/debug/save_layout.tsv; [N] picks an entry, [*] all of them. Every used slot is edited, and the backup copy.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SIZE, STEP, SLOTS = 0x3C30, 0x3C40, 4  # slot 3 is the game's backup of the slot written last
MAGIC = b"NYHGJ01\0"  # at the start of each slot's 16-byte trailer
WIDTH = {"u8": 1, "u16": 2, "u32": 4}


def fields():
    rows = [r.split("\t") for r in (ROOT / "tools/debug/save_layout.tsv").read_text(encoding="utf-8").splitlines()]
    return {r[0]: (int(r[1], 16), r[2], int(r[3])) for r in rows if not r[0].startswith("#")}


def checksum(data):
    """arm9 0x02027C48: xor of the bytes over their sum, seed 0x5678; a sum of 0x80 or more sign-extends over the xor."""
    hi, lo = 0x56, 0x78
    for b in data:
        hi ^= b
        lo = lo + b & 0xFF
    return 0xFF00 | lo if lo & 0x80 else hi << 8 | lo


def slots(d):
    """[(slot number, offset)] of the slots the game has written, each proven by its checksum."""
    if checksum(d[:14]) != int.from_bytes(d[14:16], "little") or d[4:8] != SIZE.to_bytes(4, "little"):
        sys.exit("not a save of this game: bad header")
    out = []
    for i in range(SLOTS):
        a = 0x10 + i * STEP
        if d[a + SIZE : a + SIZE + len(MAGIC)] == MAGIC:
            if checksum(d[a : a + SIZE]) != int.from_bytes(d[a + STEP - 2 : a + STEP], "little"):
                sys.exit(f"slot {i}: bad checksum")
            out.append((i, a))
    return out


def encode(name, typ, value):
    if typ in WIDTH:
        n = int(value, 0)
        if not 0 <= n < 1 << 8 * WIDTH[typ]:
            sys.exit(f"{name}={value}: does not fit {typ}")
        return n.to_bytes(WIDTH[typ], "little")
    if name == "script":
        value = f"data/{value}.ws"
    b, size = value.encode("cp932"), int(typ[1:])
    if len(b) >= size:
        sys.exit(f"{name}={value}: {len(b)} bytes, room for {size - 1}")
    return b.ljust(size, b"\0")


def edit(d, changes):
    d, layout = bytearray(d), fields()
    for c in changes:
        m = re.fullmatch(r"(\w+)(?:\[(\d+|\*)\])?=(.*)", c, re.S)
        if not m or m[1] not in layout:
            sys.exit(f"{c}: want FIELD=VALUE, FIELD one of {' '.join(layout)}")
        off, typ, count = layout[m[1]]
        picks = range(count) if m[2] == "*" else [int(m[2] or 0)]
        if picks[-1] >= count:
            sys.exit(f"{c}: {m[1]} has {count} entries")
        b = encode(m[1], typ, m[3])
        for _, a in slots(d):
            for i in picks:
                p = a + off + i * len(b)
                d[p : p + len(b)] = b
        fix(d)
    return bytes(d)


def fix(d):
    for i in range(SLOTS):
        a = 0x10 + i * STEP
        if d[a + SIZE : a + SIZE + len(MAGIC)] == MAGIC:
            d[a + STEP - 2 : a + STEP] = checksum(d[a : a + SIZE]).to_bytes(2, "little")


def show(d):
    for i, a in slots(d):
        print(f"slot {i}" + (" (backup)" if i == SLOTS - 1 else ""))
        for name, (off, typ, count) in fields().items():
            w = WIDTH.get(typ) or int(typ[1:])
            cells = [d[a + off + k * w : a + off + (k + 1) * w] for k in range(count)]
            if typ in WIDTH:
                vals = {k: int.from_bytes(c, "little") for k, c in enumerate(cells)}
            else:
                vals = {k: c.split(b"\0")[0].decode("cp932", "replace") for k, c in enumerate(cells)}
            print(f"  {name:10}", vals[0] if count == 1 else {k: v for k, v in vals.items() if v})


def base(out, rom):
    from tempfile import TemporaryDirectory

    sys.path.insert(0, str(ROOT / "tools"))
    from skill import SCRIPTS

    with TemporaryDirectory() as t:
        blank = Path(t) / "blank.dsv"
        blank.write_bytes(b"")
        run = Path(t) / "run"
        rc = subprocess.call([sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", str(rom), "--out", str(run), "--sav",
                              str(blank), "--route", str(ROOT / "tools/routes/newgame.txt")])
        made = next(run.glob("*.dsv"), None)
        if rc or not made or not slots(made.read_bytes()):
            sys.exit(f"the game wrote no save (emu.py exit {rc})")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(made.read_bytes())


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) >= 2 and a[0] == "base":
        base(Path(a[1]).resolve(), a[a.index("--rom") + 1] if "--rom" in a else ROOT / "build/houkago_en.nds")
    elif len(a) == 2 and a[0] == "show":
        show(Path(a[1]).read_bytes())
    elif len(a) >= 4 and a[0] == "edit":
        new = edit(Path(a[1]).read_bytes(), a[3:])
        Path(a[2]).parent.mkdir(parents=True, exist_ok=True)
        Path(a[2]).write_bytes(new)
    else:
        sys.exit(__doc__)
