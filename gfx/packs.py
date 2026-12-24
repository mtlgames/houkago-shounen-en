"""Item and snack close-ups, the cabbage box, the milk crate and the moving box. Flat map and texture of a snack share one function."""
import numpy as np
from PIL import Image, ImageDraw

from draw import mask

SNACKS = "01 08 10 12 14 19 20".split()
ROWS = ["item_closeups", "snack_closeups", "cabbage_box", "milk_crate", "moving_boxes"]
UNCHANGED = ("bustup_item_10:map0",)  # book title: letter-like gold strokes only


def erase(p, poly, only=None):
    """Smooth the lettering inside a polygon (pixel corners) into its surroundings; only(rgb) limits it to the letter colors."""
    im = Image.new("1", (p.w, p.h))
    ImageDraw.Draw(im).polygon(poly, fill=1, outline=1)
    m = np.array(im)
    rgb = p.pal[p.ix].astype(float)
    if only:
        m &= only(rgb[..., 0], rgb[..., 1], rgb[..., 2])
    ys, xs = np.nonzero(m)
    part = np.s_[max(ys.min() - 1, 0):ys.max() + 2, max(xs.min() - 1, 0):xs.max() + 2]  # the letters and the pixels around them
    near, letters = rgb[part], m[part]
    for _ in range(300):
        around = (np.roll(near, 1, 0) + np.roll(near, -1, 0) + np.roll(near, 1, 1) + np.roll(near, -1, 1)) / 4
        near[letters] = around[letters]
    p.put(0, 0, rgb, m)


def rect(x, y, w, h):
    return [(x, y), (x + w - 1, y), (x + w - 1, y + h - 1), (x, y + h - 1)]


def label(p, cx, cy, s, font, ink, size=None, outline=None, angle=0, aa=False, width=None, thick=1):
    """A line centered on (cx, cy) by its ink, turned by angle."""
    m = mask(s, font, size, 0, aa)
    m = m[np.nonzero(m.any(1))[0].min():np.nonzero(m.any(1))[0].max() + 1]
    if width and m.shape[1] > width:
        m = np.array(Image.fromarray(m).resize((width, m.shape[0]), Image.LANCZOS))
    if angle:
        m = np.array(Image.fromarray(m).rotate(angle, Image.BICUBIC, expand=True))
        if not aa:
            m = (m > 110).astype(np.uint8) * 255
    x, y = cx - m.shape[1] // 2, cy - m.shape[0] // 2
    if outline is not None:
        big = np.pad(m, thick)
        r = range(-thick, thick + 1)
        fat = np.max([np.roll(big, (dy, dx), (0, 1)) for dy in r for dx in r if dx * dx + dy * dy <= thick * thick + 1], 0)
        p.ink(x - thick, y - thick, fat, outline, aa)
    p.ink(x, y, m, ink, aa)


def squid(p, dx, dy):
    erase(p, [(44 - dx, 83 - dy), (78 - dx, 86 - dy), (76 - dx, 101 - dy), (42 - dx, 97 - dy)])
    erase(p, rect(37 - dx, 98 - dy, 18, 13), lambda r, g, b: (r < 120) & (g < 100))
    for s, x, y in (("Pickled", 61, 89), ("Squid", 60, 101)):
        label(p, x - dx, y - dy, s, "Knewave-Regular.ttf", (48, 36, 72), 12, (248, 248, 248), -7, True)


def gum(p, dx, dy):
    erase(p, rect(43 - dx, 67 - dy, 31, 21), lambda r, g, b: (b > 110) & (b > g - 20))
    erase(p, rect(63 - dx, 77 - dy, 18, 12))
    erase(p, rect(53 - dx, 101 - dy, 22, 11), lambda r, g, b: r < 100)
    for s, x, y in (("Fruit", 57, 73), ("Gum", 55, 83)):
        label(p, x - dx, y - dy, s, "Knewave-Regular.ttf", (104, 96, 232), 11, (248, 248, 232), aa=True)
    label(p, 70 - dx, 93 - dy, "4 pcs", "helvb8", (255, 255, 224), outline=(184, 104, 0))
    label(p, 63 - dx, 106 - dy, "MIX", "helvb8", (64, 24, 24), outline=(248, 200, 160))


def orange(p, dx, dy):
    plate = [(48 - dx, 73 - dy), (78 - dx, 78 - dy), (76 - dx, 96 - dy), (58 - dx, 93 - dy), (59 - dx, 88 - dy), (46 - dx, 86 - dy)]
    erase(p, plate)
    for s, x, y in (("Orange", 62, 81), ("Juice", 65, 91)):
        label(p, x - dx, y - dy, s, "Knewave-Regular.ttf", (248, 216, 184), 11, (144, 16, 0), -9, True, 28, thick=2)


def ramen(p, dx, dy):
    erase(p, [(42 - dx, 82 - dy), (80 - dx, 73 - dy), (84 - dx, 85 - dy), (80 - dx, 92 - dy), (80 - dx, 98 - dy), (64 - dx, 99 - dy),
              (60 - dx, 92 - dy), (45 - dx, 95 - dy)])
    label(p, 62 - dx, 83 - dy, "Ramen", "Knewave-Regular.ttf", (248, 248, 240), 13, (176, 104, 56), 9, True)
    label(p, 68 - dx, 95 - dy, "Snack", "helvb8", (248, 248, 240), outline=(144, 40, 16), angle=6)


def arare(p, dx, dy):
    erase(p, rect(37 - dx, 84 - dy, 55, 13), lambda r, g, b: (g < 185) & (r > g + 8))
    label(p, 63 - dx, 90 - dy, "Sauce Arare", "Knewave-Regular.ttf", (128, 72, 72), 10, aa=True, width=52)
    ImageDraw.Draw(im := Image.new("1", (p.w, p.h))).ellipse((34 - dx, 96 - dy, 63 - dx, 108 - dy), fill=1)
    p.put(0, 0, np.broadcast_to(np.array((184, 184, 80.0)), (p.h, p.w, 3)), np.array(im))
    label(p, 49 - dx, 102 - dy, "20 yen", "helvb8", (216, 56, 24))


def coffee(p, dx, dy):
    erase(p, rect(55 - dx, 73 - dy, 17, 8), lambda r, g, b: g > 70)
    erase(p, rect(52 - dx, 87 - dy, 24, 16), lambda r, g, b: g > 80)
    label(p, 64 - dx, 77 - dy, "50%", "helv8", (240, 208, 200))
    label(p, 64 - dx, 93 - dy, "Coffee", "helvb8", (248, 248, 240))


def toy(p, dx, dy):
    erase(p, rect(46 - dx, 93 - dy, 34, 23), lambda r, g, b: (g > 80))
    for s, y in (("Toy", 99), ("Can", 111)):
        label(p, 63 - dx, y - dy, s, "Knewave-Regular.ttf", (248, 208, 136), 13, (168, 8, 40), aa=True)


def discount(p):
    erase(p, rect(39, 88, 55, 18), lambda r, g, b: (r - g > 12))
    label(p, 65, 97, "10% OFF", "Knewave-Regular.ttf", (232, 24, 24), 12, angle=-4, aa=True, width=50)


def angel(p, ink):
    yellow = int(np.bincount(p.ix[105:118, 45:55].ravel()).argmax())
    im = Image.new("1", (p.w, p.h))
    ImageDraw.Draw(im).polygon([(38, 85), (64, 93), (90, 103), (86, 110), (58, 105), (52, 112), (36, 104)], fill=1)
    g = p.pal[p.ix][..., 1]
    letters = np.array(im) & (g > 40) & (g < 205)
    p.put(0, 0, np.broadcast_to(p.pal[yellow].astype(float), (p.h, p.w, 3)), letters)
    for s, cx, y in (("Silver" if ink[2] > 60 else "Gold", 60, 91), ("Angel", 56, 101)):
        m = mask(s, "helvb8", None, 0, False)
        for c in range(m.shape[1]):  # sheared, not turned: the letters stay whole
            p.ink(cx - m.shape[1] // 2 + c, y + round((c - m.shape[1] / 2) * 0.3), m[:, c:c + 1], ink)


def cabbage(p):
    erase(p, rect(34, 43, 29, 8), lambda r, g, b: g > r + 10)
    label(p, 48, 47, "CABBAGE", "FiraSansCondensed-Medium.ttf", (16, 112, 40), 9, aa=True, width=30)


def crate(p):
    p.inpaint((7, 45, 21, 11), axis="x")
    label(p, 17, 50, "MILK", "helvb8", (232, 32, 32))


def box(p):
    erase(p, rect(63, 15, 17, 37), lambda r, g, b: (r < 130) & (g < 90))
    label(p, 70, 34, "ORANGES", "FiraSansCondensed-Medium.ttf", (48, 24, 8), 11, angle=-90, aa=True, width=40)


SNACK = dict(zip(SNACKS, (squid, gum, orange, ramen, arare, coffee, toy)))
SHIFT = {"01": (1, 32), "08": (0, 28), "20": (0, 28)}  # texture = map moved up by this


def draw(arc):
    discount(arc("bustup_item_03").map(0))
    angel(arc("bustup_item_21").map(0), (128, 120, 112))
    angel(arc("bustup_item_22").map(0), (112, 88, 0))
    for n in SNACKS:
        SNACK[n](arc(f"bustup_okasi_{n}").map(0), 0, 0)
        SNACK[n](arc(f"okasi_{n}").tex(f"asb_okasi{n}"), *SHIFT.get(n, (0, 32)))
    cabbage(arc("item03").tex("asb_mp0071_ob02"))
    squid(arc("bustup_item_15").map(0), 0, 0)
    crate(arc("scene_0010").tex("bin"))
    crate(arc("item06").tex("bin"))
    box(arc("scene_0021a").tex("asb_mp0021_ob01"))
