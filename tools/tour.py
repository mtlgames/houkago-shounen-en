"""Phase-8 tour: every story text in the game's own box, as sheets for the reviewers and a log for the text coverage.

  tour.py texts [SCRIPT ..]    run the string viewer (tools/debug/view.py) over all scripts (or these); blocks whose text, engine
                               and names did not change since the last run are skipped
  tour.py sheets               work/qa/tour/text/<script>_<n>.png: each different box once, labelled with its script lines
  tour.py strings              build/strings.tsv for textcover.py (tools/tour.py `number`)

Runs land in work/qa/cover/text/<script>/. Screens that are no story text: tools/screens.py.
"""
import functools
import hashlib
import os
import re
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import fit  # noqa: E402
import gametext  # noqa: E402
import view  # noqa: E402

ROM, COVER, TOUR = ROOT / "build/houkago_en.nds", ROOT / "work/qa/cover/text", ROOT / "work/qa/tour/text"
BLOCK = 60
ENGINE = [ROOT / p for p in ("tools/engine.py", "tools/latin.py", "tools/debug/warp.lua", "script/speakers.json", "script/arm9.json",
                             "fonts/helvR10.bdf")]
# what a tile of the sheet shows of the two screens: (x, y, width, height), by the call that drew it
CROPS = {"": (0, 332, 256, 52), "0506": (0, 332, 256, 52), "0502": (0, 222, 256, 162), "0504": (0, 252, 256, 64), "0003": (0, 0, 256, 28),
         "0b06": (0, 0, 256, 28), "0628": (0, 192, 256, 192)}
BUTTON = (242, 367, 256, 384)  # the blinking A button: painted over, so that a sheet changes only with its text


def number(key):
    """The number textcover.py knows a script id by: it does not move when text does."""
    return f"{zlib.crc32(key.encode()):08x}"


def convert(src, dst):
    """humanqa.py --text-convert: the "MES <id>" lines of tools/lua/playlog.lua as "TEXT <number>"."""
    for f in Path(src).rglob("log.txt"):
        out = Path(dst) / f.parent.relative_to(src) / "log.txt"
        out.parent.mkdir(parents=True, exist_ok=True)
        ids = re.findall(r"^MES (\S+)", f.read_text(encoding="utf-8", errors="replace"), re.M)
        out.write_text("".join(f"TEXT {number(i)}\n" for i in ids), encoding="utf-8")


def scripts():
    return [p.stem for p in sorted((ROOT / "script").glob("S_*.json"))]


@functools.cache
def every():
    return gametext.load()


def english(name):
    """What the build shows, repeats and central rules included: a block is skipped on this."""
    en = {e["id"]: e["en"] for es in every().values() for e in es}
    return {e["id"]: e["en"] or en.get(e.get("same"), "") for e in every()[name]}


def blocks(name):
    """[(first item, items, key)] of a script. Items that need the scene's own screens get blocks of their own."""
    en = english(name)
    items = [(*i[:3], [x for x in i[3] if x in en]) for i in view.items(name, ROM)]  # an empty speaker or question has no entry
    base = hashlib.sha1(b"".join(p.read_bytes() for p in ENGINE))
    out, first = [], 0
    for kind in (False, True):
        todo = [i for i in items if ("wait=" in i[0]) == kind]
        for k in range(0, len(todo), BLOCK):
            part, h = todo[k:k + BLOCK], base.copy()
            h.update(repr([(i[0], [en[x] for x in i[3]]) for i in part]).encode())
            out.append((first, part, h.hexdigest()))
            first += len(part)
    return name, out


def run(job):
    name, first, part = job
    _, rc, shown = view.run(name, ROM, COVER / name, part, first)
    got = {i for i, _ in shown}
    folder = COVER / name / f"b{first:05d}"
    rows = [(first + i, p, f"v{i:05d}_{p}.png", part[i - 1][1], *part[i - 1][3]) for i, p in shown]
    (folder / "shown.tsv").write_text("".join("\t".join(map(str, r)) + "\n" for r in rows), encoding="utf-8", newline="\n")
    ids = folder / "ids"
    ids.mkdir(exist_ok=True)
    (ids / "log.txt").write_text("".join(f"TEXT {number(x)}\n" for i in sorted(got) for x in part[i - 1][3]), encoding="utf-8")
    return rc or (0 if len(got) == len(part) else 5)


def texts(names):
    os.environ.setdefault("EMU_SLOTS", "12")
    with ProcessPoolExecutor(8) as ex:
        todo = dict(ex.map(blocks, names))
    jobs = {(n, first): (part, key) for n, bs in todo.items() for first, part, key in bs}
    for n, bs in todo.items():  # a script that got shorter leaves a block behind
        for d in (COVER / n).glob("b*"):
            if int(d.name[1:]) not in {b[0] for b in bs}:
                (d / "shown.tsv").unlink(missing_ok=True)
                (d / "ids/log.txt").unlink(missing_ok=True)
    res = view.pool.run_pool(list(jobs), lambda j: run((*j, jobs[j][0])), workers=8, key=lambda j: jobs[j][1],
                             marker=lambda j: COVER / j[0] / f"b{j[1]:05d}" / "done", cost=lambda j: len(jobs[j][0]))
    bad = [(j, r) for j, r in res.items() if r.startswith("FAIL")]
    print(f"{sum(len(j[0]) for j in jobs.values())} texts in {len(jobs)} blocks, {sum(r == 'skipped' for r in res.values())} skipped,"
          f" {len(bad)} failed", *bad, sep="\n")
    return bool(bad)


def tile(args):
    path, label = args
    im = Image.open(path).convert("RGB")
    op = re.match(r"op(\w{4})", label)
    x, y, w, h = CROPS.get(op[1] if op else "", (0, 0, 0, 0))
    if not w:
        return None
    if y + h == 384 and h < 192:
        ImageDraw.Draw(im).rectangle(BUTTON, fill=(83, 74, 60))
    return im.crop((x, y, x + w, y + h)).tobytes(), (w, h)


def sheets():
    TOUR.mkdir(parents=True, exist_ok=True)
    seen, made, shown = set(), set(), 0
    with ProcessPoolExecutor(8) as ex:
        for name in scripts():
            rows = []
            for f in sorted((COVER / name).glob("b*/shown.tsv")):
                rows += [(int(r[0]), r[1], f.parent / r[2], r[3]) for r in (x.split("\t") for x in f.read_text(encoding="utf-8").splitlines())]
            tiles = {}
            for (n, page, _, label), t in zip(rows, ex.map(tile, [(r[2], r[3]) for r in rows], chunksize=50)):
                shown += 1
                if t and t not in seen:
                    seen.add(t)
                    tiles.setdefault(t[1], []).append((f"{name}:{label}" + (f" p{page}" if page != "1" else ""), t[0]))
            for size, ts in sorted(tiles.items()):
                cols, step = 3, size[1] * 2 + 14
                per = cols * max(1, 1500 // step)
                for k in range(0, len(ts), per):
                    part = ts[k:k + per]
                    sheet = Image.new("RGB", (cols * 516, -(-len(part) // cols) * step), (40, 0, 40))
                    d = ImageDraw.Draw(sheet)
                    for i, (label, raw) in enumerate(part):
                        x, y = i % cols * 516, i // cols * step
                        sheet.paste(Image.frombytes("RGB", size, raw).resize((size[0] * 2, size[1] * 2), Image.NEAREST), (x, y + 12))
                        d.text((x + 2, y), label, (255, 255, 0))
                    out = TOUR / f"{name}_{size[1]:03d}_{k // per:02d}.png"
                    made.add(out)
                    sheet.save(out)
    for old in set(TOUR.glob("*.png")) - made:
        old.unlink()
    print(f"{shown} boxes, {len(seen)} different, {len(made)} sheets -> {TOUR}")


def code_strings(script):
    """build/strings_code.lua for tools/lua/codecover.lua: where this build holds each code string."""
    code = gametext.unpack(ROM.read_bytes())[1]
    words = {m: (gametext.BASE[m], b) for m, b in code.items()}
    lua = "MODULES = {\n"
    for mod, (base, b) in words.items():
        def word(a):
            return int.from_bytes(b[a - base:a - base + 4], "little")
        at = {}
        for e in script[mod if mod == "arm9" else f"ovl{mod}"]:
            spots = [word(int(p, 16)) for p in e["ptr"].split()] if "ptr" in e else [int(e["id"].split(":")[1], 16)]
            at.update({a: number(e["id"]) for a in spots})
        spans = []
        for a in sorted(at):
            if spans and a - spans[-1][1] < 256:
                spans[-1][1] = a
            else:
                spans.append([a, a])
        # words that tell this overlay from the others; the ARM9 is always there
        others = [x for m, (_, x) in words.items() if m not in (mod, "arm9")]
        sign = [] if mod == "arm9" else [base + i for i in range(0, 0x400, 4) if all(x[i:i + 4] != b[i:i + 4] for x in others)][:3]
        lua += (f'["{mod}"] = {{ sign = {{{",".join(f"{a},{word(a)}" for a in sign)}}}, spans = {{{",".join(f"{a},{z}" for a, z in spans)}}},\n'
                f' at = {{{",".join(f"""[{a}]="{i}" """ for a, i in sorted(at.items()))}}} }},\n')
    (ROOT / "build/strings_code.lua").write_text(lua + "}\n", encoding="utf-8", newline="\n")


def strings():
    script = gametext.load()
    code_strings(script)
    rows = [i for i, _, e in fit.texts(script) if i.split(":")[0] != "speaker"]  # what is drawn at all (fit.py: RANGES)
    out = ROOT / "build/strings.tsv"
    out.write_text("".join(f"{i}\t{number(i)}\n" for i in rows), encoding="utf-8", newline="\n")
    assert len({number(i) for i in rows}) == len(rows)
    print(len(rows), "strings ->", out)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["texts"]:
        sys.exit(texts(a[1:] or scripts()))
    elif a == ["sheets"]:
        sheets()
    elif a == ["strings"]:
        strings()
    else:
        sys.exit(__doc__)
