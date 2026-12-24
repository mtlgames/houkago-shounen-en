"""The Lucky Scratch card and the Space Trip coin machine."""
import numpy as np

import draw as gfxdraw

ROWS = ["scratch_card", "space_game"]
UNCHANGED = ()

SANS, BRUSH = "FiraSansCondensed-Medium.ttf", "Knewave-Regular.ttf"
# tags by centre, read from top to bottom
TAGS = [("Uranus", 53, 104), ("Neptune", 195, 115), ("Miss", 70, 155), ("Win", 93, 145), ("Miss", 114, 155), ("Pluto", 159, 164)]
# bg5's tags lie flat, clear of the rails: word, centre, the original tag's rect. map3 shows bg5 64 px higher
FLAT = [("Venus", 83, 126, (69, 114, 11, 25)), ("Mercury", 134, 121, (115, 114, 11, 21)), ("Earth", 169, 146, (177, 135, 11, 21)),
        ("Mars", 200, 188, (191, 173, 11, 25)), ("Jupiter", 108, 218, (75, 191, 11, 26)), ("Sun", 89, 244, (84, 233, 11, 23)),
        ("Saturn", 164, 246, (176, 227, 11, 25))]


def draw(arc):
    scratch(arc("scene_gm01a"))
    model = arc("eremeka_02_mdl")
    flat = arc("eremeka_02").map(3)
    for word, x, y in TAGS:
        tag(model.tex("bg6"), word, x, y)
    for p, up in ((model.tex("bg5"), 0), (flat, 64)):
        for word, cx, cy, (x, y, w, h) in FLAT:
            if word in ("Venus", "Mercury"):  # on the star field: the stars beside the tag
                p.put(x, y - up, p.pal[p.ix[y - up:y - up + h, x + w:x + 2 * w]], np.ones((h, w), bool))
            else:
                p.inpaint((x, y - up, w, h), axis="x")
        for word, cx, cy, _ in FLAT:
            tag(p, word, cx, cy - up, flat=True)
    plate(flat, 0)
    plate(model.tex("bg7"), 64)

    p = model.tex("atari")
    p.inpaint((4, 4, 24, 56), axis="x")
    p.text((16, 20), "Win", SANS, p.near((24, 24, 16)), size=18, anchor="m", aa=True)


def scratch(a):
    p = a.tex("asb_mp0050_tg01bk")
    green = p.ix[4, 4]
    red, white = p.near((216, 56, 48)), p.near((248, 248, 248))
    for rect in ((10, 72, 242, 30), (56, 211, 143, 21), (56, 232, 156, 18)):
        p.fill(rect, green)
    for x, src in ((14, 4), (182, 250)):  # 幸 and 運: the bands come back from the column beside them
        p.ix[132:192, x:x + 64] = p.ix[132:192, src:src + 1].copy()
    p.text((128, 72), "Lucky Scratch!", BRUSH, red, size=25, outline=white, thick=2, anchor="m", aa=True, width=240)
    for x in (43, 213):
        p.text((x, 144), "Lucky", BRUSH, red, size=23, outline=white, thick=3, anchor="m", aa=True, width=78)
    p.text((128, 207), "Scratch Card", BRUSH, red, size=17, outline=white, thick=2, anchor="m", aa=True)
    p.text((128, 231), "Scratch the circles!", SANS, red, size=15, anchor="m", aa=True)
    p.fill((108, 151, 40, 18), p.ix[145, 128])
    p.text((128, 153), "Miss", "helvb8", red, anchor="m")

    q = a.tex("asb_mp0050_tg02a")
    ink = q.near((216, 56, 48))
    q.ix[:] = q.ix[0, 0]
    q.text((16, 11), "Winner", "helvb8", ink, anchor="m")


def tag(p, word, cx, cy, flat=False):
    """A paper tag, longer than the original's where the word needs it, read from top to bottom or, `flat`, left to right."""
    m = gfxdraw.mask(word, "helv8", None, 0, False)
    m = m[m.any(1)]
    if flat:
        h, w = 11, m.shape[1] + 4
    else:
        m = np.rot90(m, -1)
        h, w = max(23, m.shape[0] + 4), 11
    x, y = cx - w // 2, min(cy - h // 2, p.h - h)
    p.put(x, y, np.broadcast_to((216, 200, 184), (h, w, 3)), np.ones((h, w), bool))
    ink = np.zeros((h, w), bool)
    top, left = (h - m.shape[0]) // 2, (w - m.shape[1]) // 2
    ink[top:top + m.shape[0], left:left + m.shape[1]] = m > 127
    p.put(x, y, np.broadcast_to((16, 16, 16), (h, w, 3)), ink)


def plate(p, down):
    """The name plate and the 10 yen label, in map3 coordinates plus `down`."""
    p.inpaint((91, 20 + down, 46, 10), axis="y")
    p.inpaint((97, 30 + down, 40, 11), axis="y")
    for word, x, y in (("Space Trip", 93, 22), ("Game", 103, 31)):
        m = gfxdraw.mask(word, "helvb8", None, 0, False)
        m = m[m.any(1)]
        for r in range(m.shape[0]):  # slanted like the original
            p.ink(x + (m.shape[0] - 1 - r) // 4, y + down + r, m[r:r + 1], (16, 16, 16))
    p.put(147, 23 + down, np.broadcast_to((232, 232, 232), (13, 16, 3)), np.ones((13, 16), bool))
    for word, y in (("10", 22), ("yen", 29)):
        m = gfxdraw.mask(word, "helv8", None, 0, False)
        p.ink(155 - m.shape[1] // 2, y + down, m, (16, 16, 16))
