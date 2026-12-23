"""Pack images from a gfx.py dump into labelled sheets.

gfxsheet.py DUMP_DIR OUT_PREFIX SOURCE_REGEX [--kind map|cell|tex] [--zoom N] [--width 1100] [--height 1100] [--list a,b]
Each image is labelled with its index number (row in index.tsv). Prints the sheet names.
"""
import argparse
import re
from pathlib import Path

from PIL import Image, ImageDraw

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("dump", type=Path)
ap.add_argument("out")
ap.add_argument("regex")
ap.add_argument("--kind")
ap.add_argument("--zoom", type=int, default=1)
ap.add_argument("--width", type=int, default=1100)
ap.add_argument("--height", type=int, default=1100)
ap.add_argument("--list", help="only these index numbers, comma separated")
a = ap.parse_args()

only = {int(x) for x in a.list.split(",")} if a.list else None
rows = [ln.split("\t") for ln in (a.dump / "index.tsv").read_text(encoding="utf-8").splitlines()[1:]]
rows = [r for r in rows if re.search(a.regex, r[5].split(" ")[0]) and (not a.kind or r[1] == a.kind)
        and (only is None or int(r[0][:5]) in only)]
page, n = None, 0
x = y = shelf = 0


def flush():
    global page, n
    if page:
        name = f"{a.out}{n}.png"
        page.crop((0, 0, a.width, min(a.height, y + shelf))).save(name)
        print(name)
        n += 1
    page = None


for r in rows:
    im = Image.open(a.dump / r[0]).convert("RGB")
    if r[1] == "tex":
        im = im.transpose(Image.FLIP_TOP_BOTTOM)  # textures are stored bottom-up; the dump keeps file order
    im = im.resize((im.width * a.zoom, im.height * a.zoom), Image.NEAREST)
    im.thumbnail((a.width, a.height - 12))
    w, h = max(im.width, 30) + 3, im.height + 12
    if x + w > a.width:
        x, y, shelf = 0, y + shelf, 0
    if page is None or y + h > a.height:
        flush()
        page, x, y, shelf = Image.new("RGB", (a.width, a.height), (40, 40, 40)), 0, 0, 0
    page.paste(im, (x, y + 11))
    ImageDraw.Draw(page).text((x, y - 1), str(int(r[0][:5])), fill=(255, 255, 0))
    x, shelf = x + w, max(shelf, h)
flush()
