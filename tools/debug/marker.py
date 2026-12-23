"""Marker build: every text replaced by its number and filler that fills its box to the limits of docs/boxes.tsv, so a screen
shows which texts it draws, and what is still Japanese was never extracted (docs/re/debug.md).

  marker.py [--out build/marker.nds] [--set ID=TEXT ..] [--fill GROUP=PX[xLINES] ..]

Story text shows the number of its id ("102" of S_0010:102). Code strings show MODULE.N, N = place in the module's script file
from 0. --set leaves everything else as in script/ and gives one string a text of its own. --fill tries other limits.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import fit  # noqa: E402
import gametext  # noqa: E402

FILLER = "The quick brown fox jumps over the lazy dog. Sphinx of black quartz, judge my vow! " * 4


def fill(start, px, cells):
    """start + filler, cut at the last letter that fits."""
    text = start
    for c in FILLER:
        if fit.px(text + c) > px or cells and fit.cells(text + c, False) > cells:
            break
        text += c
    return text


def marker(e, name, g, box):
    jp, px, cells = e["jp"], box["px"], box["cells"]
    if g == "suffix":
        return "-chan" if jp == "ちゃん" else "cchan" if "っ" in jp else "-kun"
    if "%s" in jp:
        return re.sub(r"[^\x00-\x7f]+", "/", jp).strip("/")
    if g == "friend":  # nicknames are cut after the second vowel
        return fill("Bobo" + name.split(".")[1] + " ", min(px, 6 * e.get("max", 14)), e.get("max", 14) // 2)
    if "max" in e:
        return fill(name + " ",min(px, 6 * e["max"]), e["max"] // 2)
    if m := re.search("　+[０-９]+[円枚]$", jp):
        return fill(name + " ", px - fit.px("   9999 yen"), cells) + "   9999 yen"
    lines = [fill(name + " " if i == 0 else "", px, cells) for i in range(box["lines"])]
    return (r"\n" if "box" in e else "*" if g == "file_help" else "@").join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=ROOT / "build/marker.nds", type=Path)
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--fill", action="append", default=[])
    a = ap.parse_args()
    script, own = gametext.load(), dict(s.split("=", 1) for s in a.set)
    boxes = fit.boxes()
    for g, px, lines in (re.fullmatch(r"(\w+)=(\d+)(?:x(\d+))?", s).groups() for s in a.fill):
        boxes[g]["px"], boxes[g]["lines"] = int(px), int(lines or boxes[g]["lines"])
    groups = {i: g for i, g, _ in fit.texts(script)}
    for stem, entries in script.items():
        for k, e in enumerate(entries):
            if e["id"] in own:
                e["en"] = own.pop(e["id"])
            elif not a.set and e["id"] in groups:
                name = e["id"].split(":")[1] if "box" in e else f"{stem.replace('ovl', '').replace('arm9', '9')}.{k}"
                e["en"] = marker(e, name, groups[e["id"]], boxes[groups[e["id"]]])
    if own:
        sys.exit("no such id: " + " ".join(own))
    a.out.parent.mkdir(exist_ok=True)
    a.out.write_bytes(build.build(build.ROM.read_bytes(), script))
    print(a.out)


if __name__ == "__main__":
    main()
