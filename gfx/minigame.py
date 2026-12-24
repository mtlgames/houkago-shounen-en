"""Minigames: turn banners, result rows, title bars, key help and tabs, rules page headings, versus screen doodles."""
import numpy as np
from PIL import Image, ImageDraw

import draw as D

ROWS = ["mg_turn", "mg_result", "mg_titles", "mg_key_help", "mg_help_bg", "mg_versus_bg"]
UNCHANGED = ()


def mode(a):
    return int(np.bincount(np.asarray(a).ravel()).argmax())


def draw(arc):
    a = arc("minigame")

    for c, rect, x, word in [(0, (4, 2, 86, 12), 46, "Rival's turn"), (1, (16, 2, 92, 12), 62, "Your turn")]:
        p = a.cell(5, c)
        p.fill(rect, 2)
        p.text((x, 2), word, "helvb", 13, anchor="m", track=1)  # else "rn" reads as "m"

    for c, word in [(12, "Win"), (13, "Loss"), (14, "Draw")]:
        p = a.cell(5, c)
        bg = mode(p.ix[2:14, 2:30])
        p.fill((2, 1, 27, 11), bg)
        p.text((15, 0), word, "helvb", 3, anchor="m", shadow=6)
        p.fill((74, 1, 16, 11), mode(p.ix[2:11, 40:70]))  # the counter word "times"

    for c, word in enumerate(["Supercar Erasers (Sumo)", "Supercar Erasers (Race)", "Menko"]):
        p = a.cell(28, c)
        p.fill((4, 2, 160, 12), 1)
        p.text((86, 2), word, "helvb", 4, anchor="m")

    for c, back in enumerate(["Back to machine select", "Back to menko select"]):
        a.cell(32, c).bar([(3, 12, "Start game"), (91, 100, back)], 10)

    for c, word, rect in [(2, "Controls", (14, 4, 49, 14)), (4, "How to Play", (12, 4, 67, 14))]:
        for k in (0, 1):  # normal, pressed
            p = a.cell(32, c + k)
            x, y, w, h = rect
            area = p.ix[y:y + h, x:x + w]
            bg = mode(area)
            ink = mode(area[area != bg])
            p.fill(rect, bg)
            p.text((x + w // 2, 5), word, "helvb", ink, anchor="m")

    heading(a.map(22), (22, 15, 66, 13), 24, 14, "Rules", 49, 57)
    heading(a.map(22), (16, 93, 84, 15), 18, 93, "Tips", 49, 58)
    heading(a.map(23), (20, 15, 64, 13), 24, 14, "Controls", 113, 119)
    versus(a.map(0))


def flat(m, x, y, rgb, mask):
    """One row of one color where mask is set."""
    m.put(x, y, np.broadcast_to(rgb, (1, len(mask), 3)), mask[None])


def heading(m, rect, x, y, word, ink, marker):
    """A heading in ink with a stripe of marker pen behind its lower half. The game loads other colors into rows 3 and 7
    than the archive holds, so all goes by index: 63 and 126 are the page's white."""
    rx, ry, w, h = rect
    area = m.ix[ry:ry + h, rx:rx + w]
    area[area >> 4 == 3], area[area >> 4 == 7] = 63, 126
    m.fill((x, y + 6, D.mask(word, "helvb", None, 0, False).shape[1] + 9, 6), marker)
    m.text((x + 4, y), word, "helvb", ink)


def erase(m, region, ink, win=9):
    """Replace the ink pixels of a region by the median of the clean pixels around them."""
    rgb = m.pal[m.ix].astype(float)
    ys, xs = np.nonzero(ink & region)
    grown = np.zeros_like(region)
    for y, x in zip(ys, xs):
        grown[y - 1:y + 2, x - 1:x + 2] = True
    grown &= region
    out = rgb.copy()
    for y, x in zip(*np.nonzero(grown)):
        for r in (win, win * 3):
            sl = np.s_[max(y - r, 0):y + r + 1, max(x - r, 0):x + r + 1]
            ok = region[sl] & ~grown[sl]
            if ok.sum() > 6:
                out[y, x] = np.median(rgb[sl][ok], axis=0)
                break
    m.put(0, 0, out, grown)


def versus(m):
    yy, xx = np.mgrid[0:m.h, 0:m.w]
    rgb = m.pal[m.ix].astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    ring = ((xx - 127) / 43.0) ** 2 + ((yy - 94) / 25.0) ** 2 <= 1

    blue = (b > r + 20) & (b > 200)
    frame = ((xx < 110) & (yy < 95)) | ((xx >= 147) & (yy >= 99))  # the two portrait frames
    green = (g > r + 15) & (g > b + 15)
    pink = ~blue & ~green & ~frame & (r - g > 14) & (yy >= 64)
    erase(m, ring & ~frame & ~green & ~blue, pink)

    # The part of the stamp showing through the green panel: flat bars, so each row takes its commonest color.
    for y0, y1, x0, x1 in [(68, 72, 131, 175), (72, 86, 131, 175), (68, 88, 112, 131)]:
        for y in range(y0, y1):
            row = m.ix[y, x0:x1]
            isg = green[y, x0:x1]
            if isg.sum() < 4:
                continue
            bg = mode(row[isg])
            dark = isg & (rgb[y, x0:x1].sum(1) < m.pal[bg].astype(int).sum() - 6)
            flat(m, x0, y, m.pal[bg], dark)

    # Tally marks: the character strokes become plain counting strokes.
    paper = np.zeros_like(ring)
    for y0, y1, x0, x1 in [(127, 151, 14, 42), (144, 166, 42, 66)]:
        paper[y0:y1, x0:x1] = True
    light = np.median(rgb[125:168, 12:70].sum(2))
    erase(m, paper, rgb.sum(2) < light - 14)

    S = 4
    im = Image.new("L", (m.w * S, m.h * S))
    d = ImageDraw.Draw(im)
    lines = [(19, 131, 18, 146), (24, 130, 23, 147), (29, 131, 28, 146), (34, 130, 34, 146), (15, 143, 39, 133),
             (47, 147, 46, 160), (52, 147, 51, 161), (57, 148, 57, 160)]
    for x0, y0, x1, y1 in lines:
        d.line((x0 * S, y0 * S, x1 * S, y1 * S), fill=255, width=6)
    cover = np.array(im.resize((m.w, m.h), Image.LANCZOS)) / 255.0
    blend(m, cover, (168, 144, 160))

    # "VS" in the faded pink of the stamp.
    word = D.mask("VS", "Knewave-Regular.ttf", 32, 0, True)
    word = np.array(Image.fromarray(word).rotate(6, Image.BICUBIC, expand=True))
    h, w = word.shape
    x, y = 126 - w // 2, 101 - h // 2
    cover = np.zeros((m.h, m.w))
    cover[y:y + h, x:x + w] = word / 255.0
    cover[frame] = 0
    now = m.pal[m.ix].astype(int)
    on_green = (now[..., 1] > now[..., 0] + 15) & (now[..., 1] > now[..., 2] + 15)
    blend(m, np.where(on_green, 0, cover), (240, 152, 224))
    blend(m, np.where(on_green, cover, 0), (168, 208, 136))


def blend(m, cover, color):
    base = m.pal[m.ix].astype(float)
    a = cover[..., None]
    m.put(0, 0, base * (1 - a) + np.array(color) * a, cover > 0.2)
