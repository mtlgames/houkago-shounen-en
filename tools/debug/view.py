"""String viewer: show any text of a .ws script in the game's own box, from a cold boot (docs/re/debug.md).

  view.py SCRIPT                every text the script can show: each say, choice and ending line
  view.py SCRIPT 1465-1510 ..   only these .mes lines (with the speaker line each one is shown with)
  options: --rom ROM (default build/houkago_en.nds)  --out DIR (default work/qa/view/SCRIPT)  --block N items per boot
  --list prints the items and runs nothing

Writes DIR/strings.tsv (item, page, shot, .mes ids or op with its text) and DIR/b<block>/v<item>_<page>.png.
Exit 1 if an item was not shown. Item text in strings.tsv is from work/dec (tools/unpack.py), the shots from the ROM.
"""
import argparse
import concurrent.futures
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import layers
import ndspy.rom
import wsdis
from skill import SCRIPTS

sys.path.append(str(SCRIPTS))
import pool  # noqa: E402


def mes(name):
    raw = (wsdis.DEC / f"{name}.mes").read_bytes().decode("cp932")
    return {int(i): t for i, t in re.findall(r'^(\d{6}):"(.*?)"\r?$', raw, re.M | re.S)}


def rom_calls(name, rom):
    """The system calls of the script as this ROM holds it: a string that grew has another address there."""
    r = ndspy.rom.NintendoDSRom.fromFile(rom)
    ins = wsdis.disasm(wsdis.split(layers.plain(r.getFileByName(f"data/{name}.ws")))[0])
    return wsdis.calls(ins, wsdis.wrappers(ins))


def items(name, rom=None):
    """[(lua, label, text, script ids it shows)]: first the says in script order, then lines no constant say uses, then the
    string calls: questions with their choices, narrations, place names, help."""
    ins, (_, data), lines = wsdis.listing(name), wsdis.load(name), mes(name)
    calls = list(wsdis.calls(ins, wsdis.wrappers(ins)))
    says, extra, asks, rows, seen = {}, [], [], {0: []}, set()

    def row(v):
        """The strings of the menu row at v."""
        out = []
        while v and v + 1 < len(data) and (o := data[v] | data[v + 1] << 8):
            out.append(o)
            v += 2
        return out

    def add(op, regs, shown, wait=0):
        it = "{op=%d,%s%s}" % (op, ",".join(str(v or 0) for v in regs), f",wait={wait}" if wait else "")
        if it not in seen:
            seen.add(it)
            extra.append((it, f"op{op:04x}:{shown[0] if shown else 0:x}", " / ".join(wsdis.cstr(data, o) for o in shown),
                          [f"{name}.ws:{o:x}" for o in shown]))

    for (_, op, r), (_, _, now) in zip(calls, rom_calls(name, rom) if rom else calls, strict=True):
        a, b, c, d = (r.get(k, 0) for k in ("ax", "bx", "cx", "dx"))
        new = [now.get(k, 0) for k in ("ax", "bx", "cx", "dx")]
        if op == 0x501 and a in lines and b in lines:
            says.setdefault((a, b), f"{c or 0},{d or 0}")  # the box side and style of its first use
        elif op == 0x502 and None not in (a, b, d):
            if c is None:
                asks.append((a, b, new))  # a helper function picks the row
            else:
                rows[c] = row(c)
                add(op, new, [a, b, *rows[c]])
        elif op in (0x504, 0x506) and None not in (a, b, c, d):
            add(op, new, [a] if op == 0x504 else [a, b])
        elif op in (3, 0xB06) and a:
            add(op, new, [a], 40)
        elif op == 0x628:
            add(0x625, [0], [], 60)  # the menu it is drawn over
            add(op, new, [a, b, c, d], 60)
    shown = {o for r in rows.values() for o in r}
    ptr = {int(e["ptr"], 16) - (0x200 + (len(wsdis.load(name)[0]) & ~15)): int(e["id"].split(":")[1], 16)
           for e in script(name) if e["box"] == "choice" and ".ws:" in e["id"]}
    left = sorted(p for p, o in ptr.items() if o not in shown and p - 2 not in ptr)
    if left and not asks:
        asks = [next((r["ax"], r["bx"], [n.get(k, 0) for k in ("ax", "bx", "cx", "dx")]) for (_, op, r), (_, _, n)
                     in zip(calls, rom_calls(name, rom) if rom else calls) if op == 0x502 and None not in r.values())]
    for k in range(max(len(asks), len(left)) if asks else 0):
        a, b, new = asks[k % len(asks)]
        v = left[k] if k < len(left) else max(rows)
        add(0x502, [*new[:2], v, new[3]], [a, b, *row(v)])
    out = {k for p in says for k in p}
    left = [i for i in sorted(lines) if lines[i] and i not in out]
    while left:  # leftovers come in speaker, text pairs as well
        i = left.pop(0)
        pair = (i, i + 1) if left[:1] == [i + 1] else (i - 1 if i > 1 else i, i)
        if pair[1] == i + 1:
            left.pop(0)
        says[pair] = "0,1"
    return [(f"{{{a},{b},{s}}}", f"{a},{b}", f"{lines.get(a, '')} / {lines[b]}", [f"{name}:{b}"]) for (a, b), s in says.items()] + extra


def script(name):
    return json.loads((ROOT / "script" / f"{name}.json").read_text(encoding="utf-8"))


def run(name, rom, out, block, first):
    d = out / f"b{first:05d}"
    if d.exists():
        for f in d.glob("v*.png"):
            f.unlink()
    lua = "{" + ",".join(i[0] for i in block) + "}"
    args = [sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", str(rom), "--out", str(d), "--script",
            str(ROOT / "tools/debug/warp.lua"), "--var", f"SCENE='{name}'", "--var", f"VIEW={lua}",
            *(["--var", "INSCENE=true"] if "wait=" in lua else []),  # place names and help show on the scene's screens
            "--frames", str(700 + 160 * len(block))]
    d.mkdir(parents=True, exist_ok=True)
    rc = pool.run_cmd(args, d / "emu.log", 240)
    text = (d / "log.txt").read_text(encoding="utf-8", errors="replace") if (d / "log.txt").exists() else ""
    return first, rc, [(int(i), int(p)) for i, p in re.findall(r"^VIEW f\d+ (\d+) page (\d+)", text, re.M)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script")
    ap.add_argument("lines", nargs="*")
    ap.add_argument("--rom", default=ROOT / "build/houkago_en.nds")
    ap.add_argument("--out")
    ap.add_argument("--block", type=int, default=60)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    todo = items(a.script, a.rom)
    if a.lines:
        want = set()
        for r in a.lines:
            lo, _, hi = r.partition("-")
            want.update(range(int(lo), int(hi or lo) + 1))
        todo = [t for t in todo if t[1][0].isdigit() and int(t[1].split(",")[1]) in want]
    if a.list:
        print("\n".join(f"{i}\t{t[1]}\t{t[2]}" for i, t in enumerate(todo, 1)))
        return
    out = Path(a.out or ROOT / "work/qa/view" / a.script)
    out.mkdir(parents=True, exist_ok=True)
    rows, missing = [], []
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as ex:
        jobs = [ex.submit(run, a.script, a.rom, out, todo[i:i + a.block], i) for i in range(0, len(todo), a.block)]
        for j in jobs:
            first, _, shown = j.result()
            n = len(todo[first:first + a.block])
            missing += [todo[first + i - 1][1] for i in range(1, n + 1) if i not in {s[0] for s in shown}]
            rows += [(first + i, p, f"b{first:05d}/v{i:05d}_{p}.png", *todo[first + i - 1][1:3]) for i, p in shown]
    (out / "strings.tsv").write_text("".join("\t".join(map(str, r)) + "\n" for r in sorted(rows)), encoding="utf-8", newline="\n")
    print(f"{a.script}: {len(todo) - len(missing)} of {len(todo)} texts shown, {len(rows)} boxes -> {out}")
    if missing:
        sys.exit("not shown: " + " ".join(missing[:40]))


if __name__ == "__main__":
    main()
