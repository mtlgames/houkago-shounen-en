"""Marker build: every string replaced by its number and filler as wide as its box, so a screen shows which strings it draws
and what is still Japanese was never extracted (docs/re/debug.md).

  marker.py [--out build/marker.nds] [--only PREFIX,..] [--set ID=TEXT ..]

Story text shows the number of its id ("102" of S_0010:102). Code strings show MODULE.N, N = place in the module's script file
from 0, and keep their codes; each run of Japanese gives way to filler of the same width. --only marks these ids and leaves
the rest as in script/. --set gives one string a text of its own.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import engine  # noqa: E402
import gametext  # noqa: E402
import latin  # noqa: E402

FILLER = "The quick brown fox jumps over the lazy dog. Sphinx of black quartz, judge my vow! "


def fill(start, px):
    """start + filler, cut at the last letter that fits px."""
    text = start
    for c in FILLER * 9:
        if sum(latin.FONT[x][0] for x in text + c) > px:
            break
        text += c
    return text


def marker(e, k, stem):
    jp, box = e["jp"], e.get("box")
    if box is None:
        name = f"{stem.replace('ovl', '').replace('arm9', '9')}.{k}"
        if "max" in e:  # fixed arrays: names
            return name.ljust(6, "x")[:2 * (e["max"] // 2)] if e["max"] > 5 else ""
        parts = re.split(r"((?:[^\x00-\x7f])+)", jp)
        first = next(i for i in range(1, len(parts), 2))
        for i in range(1, len(parts), 2):
            parts[i] = fill(name + " " if i == first else "", 12 * len(parts[i]))
        for i in range(0, len(parts), 2):
            parts[i] = re.sub(r"c(?!\d\d|\*\d\dc)(?<!\dc)", "{", parts[i])
        return "".join(parts)
    num = e["id"].split(":")[1]
    if box in ("say", "ask", "narration"):
        return fill(num + " ", engine.LINE) + r"\n" + fill("", engine.LINE)
    return fill(num + " ", max(12 * len(re.sub(r"!co\d\d", "", jp)), 48))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=ROOT / "build/marker.nds", type=Path)
    ap.add_argument("--only", default="")
    ap.add_argument("--set", action="append", default=[])
    a = ap.parse_args()
    script, only, own = gametext.load(), tuple(filter(None, a.only.split(","))), dict(s.split("=", 1) for s in a.set)
    for stem, entries in script.items():
        for k, e in enumerate(entries):
            if e["id"] in own:
                e["en"] = own.pop(e["id"])
            elif e["id"].startswith(only or ("",)) and not (a.set and not only):
                e["en"] = marker(e, k, stem)
    if own:
        sys.exit("no such id: " + " ".join(own))
    a.out.parent.mkdir(exist_ok=True)
    a.out.write_bytes(build.build(build.ROM.read_bytes(), script))
    print(a.out)


if __name__ == "__main__":
    main()
