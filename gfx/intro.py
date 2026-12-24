"""The intro's poem: white handwriting on black, "After School" in the original's orange."""
import numpy as np

ROWS = ["intro_captions"]
UNCHANGED = ()

FONT, SIZE = "PatrickHand-Regular.ttf", 20
POEM = {21: "The memories that still remain --", 24: "Boyhood, when every day shone --",
        27: "With the friends I treasured --", 30: "I played until the sun went down."}


def inks(p, rgb):
    """The palette row whose ramp comes closest to a color, as (its indices, the color's index)."""
    row = min(range(len(p.pal) // 16), key=lambda r: ((p.pal[p.near(rgb, r)].astype(int) - rgb) ** 2).sum())
    return range(row * 16 + 1, row * 16 + 16), p.near(rgb, row)


def line(p, x, y, s, rgb, anchor="l", width=244):
    among, ink = inks(p, rgb)
    return p.text((x, y), s, FONT, ink, size=SIZE, aa=True, anchor=anchor, among=among, width=width)


def draw(arc):
    white, orange = np.array((248, 248, 248)), np.array((248, 80, 0))
    a = arc("title_direct")
    for i in (21, 24, 27, 30, 33):
        p = a.map(i)
        p.ix[:] = p.old[0, 0]
        line(p, 128, 67 if i in (30, 33) else 77, POEM[min(i, 30)], white, "m")
        if i == 33:
            # a map tile has one palette row: white ends before column 136, orange runs 136..239, dots from 240
            line(p, 131, 90, "Once more, our", white, "r", width=129)
            line(p, 239, 90, "\u201cAfter School\u201d", orange, "r")
            line(p, 240, 90, "...", white)
    for i in (21, 24, 27, 30, 33):
        one_row_tiles(a.map(i))


def one_row_tiles(p):
    """The black around the letters takes the letters' palette row, tile by tile."""
    back = p.old[0, 0]
    for y in range(0, p.h, 8):
        for x in range(0, p.w, 8):
            tile = p.ix[y:y + 8, x:x + 8]
            ink = tile[tile != back]
            if ink.size:
                tile[tile == back] = (ink[0] >> 4 << 4) + 1
