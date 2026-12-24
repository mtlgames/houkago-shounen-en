"""Look at the original pictures of the graphics text: gfxlook.py ROW_OR_ARC[:PREFIX] .. [--zoom N] [--en] -> work/gfx_out/look.png

A row id of docs/re/graphics.tsv shows its sources; an archive name shows all its pictures; title:cell36 those of one member.
Under each picture: its name, size and origin. --en: with the lettering of gfx/ drawn in. --out NAME: another file name.
"""
import sys

from PIL import Image, ImageDraw

import draw


def take(args, flag, default):
    if flag not in args:
        return default
    i = args.index(flag)
    value = args[i + 1]
    del args[i:i + 2]
    return value


def main(args):
    zoom, out = int(take(args, "--zoom", 2)), take(args, "--out", "look")
    en = "--en" in args
    args = [a for a in args if a != "--en"]
    read, rows = draw.from_dump(), draw.survey()
    arcs = draw.run(draw.groups(), read) if en else {}
    shown = []
    for a in [s for x in args for s in (rows[x][3].split(" ") if x in rows else [x])]:
        name, _, want = a.partition(":")
        arc = arcs.setdefault(name, None) or draw.Archive(name, read(f"{name}_data_LZ.bin"))
        arcs[name] = arc
        shown += [getattr(arc, kind)(*k) for n, kind, k in arc.names() if not want or n == want or n.startswith(want + ".")]
    x = y = tall = 0
    placed = []
    for p in shown:
        im = draw.png(p.rgb(), zoom)
        label = f"{p.name.split(':', 1)[1]} {p.w}x{p.h}"
        w, h = max(im.width, 6 * len(label)) + 10, im.height + 18
        if x and x + w > 1400:
            x, y, tall = 0, y + tall, 0
        placed.append((x, y, im, label))
        x, tall = x + w, max(tall, h)
    sheet = Image.new("RGB", (max(a + max(im.width, 6 * len(t)) for a, _, im, t in placed), y + tall), (60, 90, 60))
    d = ImageDraw.Draw(sheet)
    for x, y, im, label in placed:
        sheet.paste(im, (x, y))
        d.text((x, y + im.height + 1), label, (255, 255, 0))
    draw.OUT.mkdir(parents=True, exist_ok=True)
    sheet.save(draw.OUT / f"{out}.png")
    print(draw.OUT / f"{out}.png", sheet.size, len(placed), "pictures")


if __name__ == "__main__":
    main(sys.argv[1:])
