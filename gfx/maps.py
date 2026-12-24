"""Top-screen maps: marker bubbles, date marks and weekdays, and the hand-lettered labels of the seven area maps."""
import numpy as np
from PIL import Image, ImageDraw

import draw as D

ROWS = ["map_bubbles", "map_date", "map_a1", "map_a2", "map_a3", "map_a4", "map_a5", "map_a6", "map_a7"]
UNCHANGED = ()

FONT, SIZE = "PatrickHand-Regular.ttf", 14
BLUE, RED, HALO = (48, 88, 168), (200, 48, 40), (248, 248, 232)

# area map: [(color, box of the Japanese (x0, y0, x1, y1), English, centre of the English)]
MAPS = {
    1: [(BLUE, (125, 25, 171, 45), "To the\nBack Hill", (146, 37)),
        (RED, (92, 53, 130, 72), "Shrine", (111, 62)),
        (RED, (68, 98, 116, 122), "Arareya", (92, 109)),
        (BLUE, (199, 89, 247, 110), "To School", (222, 99)),
        (RED, (147, 117, 191, 136), "My House", (169, 126)),
        (BLUE, (13, 140, 42, 166), "To the\nRiver", (24, 153))],
    2: [(BLUE, (8, 10, 57, 42), "New\nTown", (31, 25)),
        (RED, (114, 22, 169, 55), "Old Man\nThunder", (154, 37)),  # clear of the bubble at the lot
        (BLUE, (91, 140, 132, 162), "To the\nStation", (106, 148))],
    3: [(BLUE, (150, 20, 198, 49), "To the\nBack Hill", (182, 35)),
        (BLUE, (8, 132, 71, 157), "To My House", (35, 145)),
        (BLUE, (174, 134, 250, 172), "Motomachi\nStreet", (220, 145))],  # "To" would stand on the bushes; the arrow says it
    4: [(BLUE, (39, 137, 89, 162), "To the\nBack Hill", (64, 151)),
        (BLUE, (195, 118, 254, 153), "To the\nVacant Lot", (224, 135))],
    5: [(BLUE, (13, 29, 61, 58), "To School", (39, 43)),
        (RED, (153, 37, 208, 58), "Showa\nStation", (184, 45)),
        (BLUE, (175, 139, 242, 160), "To the Shops", (209, 149))],
    6: [(BLUE, (34, 27, 93, 46), "Arareya", (60, 36)),
        (RED, (121, 126, 171, 157), "Secret\nBase", (146, 143))],
    7: [(BLUE, (59, 134, 111, 155), "To the Shrine", (86, 145)),
        (BLUE, (202, 134, 249, 164), "To School", (224, 146))],
}

# arrows that reach into a box: {area map: [(x0, y0, x1, y1)]}
ARROWS = {1: [(167, 18, 190, 33)], 3: [(182, 155, 208, 176)], 4: [(214, 148, 232, 175)], 5: [(0, 42, 23, 62)],
          7: [(228, 160, 250, 176)]}

# scenery the fill must not cut: the tree and the path at the lot, the station's tower
SCENERY = {2: [(114, 37, 115, 55), (114, 44, 128, 55)], 5: [(153, 37, 157, 58), (153, 50, 166, 58)]}
# pipes at the lot the Japanese half hid, redrawn from the two clear ones: (x0, y0, x1, y1, dx, dy)
PIPES = [(139, 62, 153, 74, -18, -22), (139, 62, 153, 74, -7, -13), (154, 62, 168, 74, -8, -13)]


def dilate(a, n):
    for _ in range(n):
        b = a.copy()
        b[1:] |= a[:-1]
        b[:-1] |= a[1:]
        b[:, 1:] |= a[:, :-1]
        b[:, :-1] |= a[:, 1:]
        a = b
    return a


def holes(rgb, color, box, red):
    """The pixels of one Japanese label: its ink and the pale rim around it."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    ink = (b > r + 5) & (b >= g - 10) if color == BLUE else (r > g + red) & (r > b + 25)
    x0, y0, x1, y1 = box
    inside = np.zeros_like(ink)
    inside[y0:y1, x0:x1] = True
    return dilate(ink & inside, 3) & inside


def diffuse(canvas, hole):
    """Fill a hole smoothly from its rim: the ground under the labels is a soft wash."""
    ys, xs = np.nonzero(hole)
    canvas[hole] = canvas[dilate(hole, 1) & ~hole].mean(0)
    for _ in range(300):
        canvas[ys, xs] = (canvas[ys - 1, xs] + canvas[ys + 1, xs] + canvas[ys, xs - 1] + canvas[ys, xs + 1]) / 4


# the font's M looks like an H at this size
M = np.array([[c == "#" for c in row] for row in (".#....#.", ".##..##.", ".##..##.", ".#.##.#.", ".#.##.#.", *[".#....#."] * 5)])


def letters(canvas, s, cx, cy, color):
    lines = s.split("\n")
    cap = np.nonzero((D.mask("H", FONT, SIZE, 0, True) > 100).any(1))[0]
    for n, line in enumerate(lines):
        m = D.mask(line, FONT, SIZE, 0, True).copy()
        if "M" in line:
            x = D.mask(line[:line.index("M") + 1], FONT, SIZE, 0, True).shape[1] - M.shape[1]
            m[cap[0]:cap[0] + len(M), x:x + M.shape[1]] = M * 255
        m = np.pad(m, 1) / 255.0
        x = cx - m.shape[1] // 2
        y = cy - (cap[0] + cap[-1]) // 2 + (2 * n - len(lines) + 1) * 6 - 1
        rim = np.max([np.roll(m, (dy, dx), (0, 1)) for dy in (-1, 0, 1) for dx in (-1, 0, 1)], axis=0)
        area = canvas[y:y + m.shape[0], x:x + m.shape[1]]
        for cover, ink in ((rim, HALO), (m, color)):
            area += cover[..., None] * (np.array(ink) - area)


def requantize(p, canvas, changed):
    """Each changed tile takes the palette row that shows it best (p.put would keep the old row, which may lack blue or red)."""
    rows = np.unique(p.old[p.old & 15 > 0] >> 4)
    for ty in range(0, p.h, 8):
        for tx in range(0, p.w, 8):
            if not changed[ty:ty + 8, tx:tx + 8].any():
                continue
            want = canvas[ty:ty + 8, tx:tx + 8].reshape(64, 3)
            best = None
            for row in rows:
                d = ((want[:, None] - p.pal[row * 16 + 1:row * 16 + 16].astype(float)[None]) ** 2).sum(2)
                score = d.min(1).sum()
                if best is None or score < best[0]:
                    best = score, row * 16 + 1 + d.argmin(1)
            p.ix[ty:ty + 8, tx:tx + 8] = best[1].reshape(8, 8)


def draw(arc):
    for n, labels in MAPS.items():
        p = arc(f"mini_mapA{n}").map(0)
        canvas = p.pal[p.ix].astype(float)
        keep = np.zeros(p.ix.shape, bool)
        for x0, y0, x1, y1 in ARROWS.get(n, []):
            keep[y0:y1, x0:x1] = True
        before = canvas.copy()
        for color, box, _, _ in labels:
            hole = holes(before.astype(int), color, box, 80 if n == 5 else 30)  # the roof beside the station's label is brown
            if color == RED and n in SCENERY:  # trees, path and roofs near the hole are filled with it, or they would smear in
                near = dilate(hole, 12) & (before[..., 1] < 215)
                diffuse(canvas, hole | near)
                near &= ~hole
                canvas[near] = before[near]
            else:
                diffuse(canvas, hole)
        for x0, y0, x1, y1 in SCENERY.get(n, []):
            keep[y0:y1, x0:x1] = True
        canvas[keep] = before[keep]  # arrows were filled too, so their ink did not bleed into the ground
        for x0, y0, x1, y1, dx, dy in PIPES if n == 2 else []:
            pipe = before[y0:y1, x0:x1]
            solid = pipe[..., 2] < 200
            solid = np.maximum.accumulate(solid, 1) & np.maximum.accumulate(solid[:, ::-1], 1)[:, ::-1]
            canvas[y0 + dy:y1 + dy, x0 + dx:x1 + dx][solid] = pipe[solid]
        for color, _, word, (cx, cy) in labels:
            letters(canvas, word, cx, cy, color)
        requantize(p, canvas, (np.abs(canvas - before) > 1).any(2))

    a = arc("mini_mapSP")
    for c, lines in [(7, [("Here", 16, 6)]), (8, [("Goal", 16, 6)])]:
        p = a.cell(2, c)
        face = p.ix[3:18, 4:28]
        face[(face == 65) | (face == 66) | (face == 76) | (face == 77)] = 79
        for word, x, y in lines:
            p.text((x, y - 2), word, "helvb8", 66, anchor="m")

    # The numbers are other sprites: "month" becomes a slash, "day" a dot (the cell can't be empty there).
    p = a.cell(2, 40)
    p.ix[:] = 0
    im = Image.new("L", (p.w, p.h))
    ImageDraw.Draw(im).line((5, 14, 10, 2), fill=255, width=2)
    slash = np.array(im) > 0
    p.ix[dilate(slash, 1)] = 89
    p.ix[slash] = 81
    p.ix[12:15, 49:52] = 89
    p.ix[13, 50] = 81

    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    for c, day in enumerate(days, 41):
        p = a.cell(2, c)
        ink = {"Sat": p.near((8, 48, 160)), "Sun": p.near((176, 16, 16))}.get(day, 81)
        p.ix[:] = 0
        p.text((16, 2), f"({day})", "helv8", ink, anchor="m", outline=89)
