"""Title screen, file and mode select, save note, achievement cards, the comic cover of the file screen."""
import numpy as np
from PIL import Image

from draw import mask

ROWS = ["title_touch", "title_bars", "mode_menu", "mode_menu_bg", "saving", "card_header", "cards", "notebook_bg"]
UNCHANGED = ()

HAND = "PatrickHand-Regular.ttf"
MODES = ["Story", "Erase Data", "Time Speed", "Cards", "Slow", "Normal", "Fast"]


def hand(p, x, y, word, ink):
    p.text((x, y), word, HAND, ink, size=16, aa=True)


def heal(p, gone):
    """Lettering back to the picture around it, from the edges in."""
    while gone.any():
        for y, x in zip(*np.nonzero(gone)):
            near = [p.ix[b, a] for b in (y - 1, y, y + 1) for a in (x - 1, x, x + 1)
                    if 0 <= b < p.h and 0 <= a < p.w and not gone[b, a]]
            if near:
                p.ix[y, x] = np.bincount(near).argmax()
                gone[y, x] = False


def touch(t):
    p = t.cell(53, 0)
    p.ix[:] = 0
    p.text((96, 3), "Touch the Screen", "helvb", 15, outline=4, thick=2, anchor="m")


def bars(t):
    for member, c, word in [(36, 0, "Select a save file"), (36, 1, "Select an option"), (40, 0, "Record today's memories"),
                            (87, 0, "Look at the cards you have"), (91, 0, "Cards")]:
        p = t.cell(member, c)
        white = (p.pal[p.ix].min(2) > 230) & (p.ix > 0)
        ys, xs = np.nonzero(white)
        ink = int(p.ix[white][0])
        p.fill((int(xs.min()), 2, int(xs.max() - xs.min()) + 1, 12), 1)
        if member == 91:
            p.text((int(xs.min() + xs.max() + 1) // 2, 2), word, "helv", ink, anchor="m")
        else:
            p.text((int(xs.min()), 2), word, "helv", ink)


def bare(p, areas):
    """The underline without its word: pictures sharing one underline, each pixel from whichever is lightest there."""
    stack = np.stack([p_.pal[p_.old[a]].astype(int).sum(2) for p_, a in areas])
    ixs = np.stack([p_.old[a] for p_, a in areas])
    return np.take_along_axis(ixs, stack.argmax(0)[None], 0)[0]


def modes(t):
    for group in ((0, 1, 2, 3), (4, 5, 6), (7, 8, 9, 10), (11, 12, 13)):
        pics = [t.cell(67, c) for c in group]
        clean = bare(pics[0], [(q, np.s_[:, :]) for q in pics])
        for c, p in zip(group, pics):
            own = p.ix.copy()
            p.ix[:, :] = clean
            p.ix[16:, 56:] = own[16:, 56:]  # the card entry's doodle
            p.ix[:14] = 15  # strokes that all the words share
            hand(p, 6, -6, MODES[c % 7], 1 if c < 7 else 6)
    slots = [np.s_[y:y + 24, 32:104] for y in (24, 56, 88, 120)]
    for i, grey in ((55, 65), (58, 33)):  # where the map's palette row of greys starts
        p = t.map(i)
        clean = bare(p, [(p, a) for a in slots])
        for a, word in zip(slots, MODES):
            y = a[0].start
            p.put(32, y, p.pal[clean], np.ones(clean.shape, bool), among=range(grey, grey + 15))
            p.ix[y:y + 14, 32:104] = grey + 14
            hand(p, 37, y - 6, word, (176, 168, 160))


def saving(t):
    p = t.cell(71, 7)
    p.ix[(p.ix > 0) & (p.pal[p.ix].astype(int).sum(2) < 720)] = 31
    for y, line in [(3, "Saving..."), (36, "Do not turn off"), (51, "the DS or remove"), (66, "the DS Card.")]:
        p.text((5, y), line, "helv", 18)


def cards(t):
    words = {9: ("Menko", "Collector"), 10: ("Car Eraser", "Collector"), 11: ("Milk Cap", "Collector"),
             12: ("Episodes", "Complete"), 13: ("Play", "Champion"), 14: ("After-School", "Master"),
             16: ("Arareya", "Collector")}
    for c, lines in words.items():
        p = t.cell(91, c)
        rgb = p.pal[p.ix].astype(int)
        old = rgb.sum(2) < 520
        gone = np.zeros(p.ix.shape, bool)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                gone |= np.roll(old, (dy, dx), (0, 1))
        gone[:8] = gone[29:] = gone[:, :6] = gone[:, 51:] = False
        if c == 14:  # its panel is smooth across: each row from the clean column left of the letters
            p.ix[9:28, 7:50] = p.ix[9:28, 6:7]
        else:
            heal(p, gone)
        for n, s in enumerate(lines):
            if c == 14:  # the cream card: white letters edged in red
                p.text((28, 9 + 10 * n), s, "helv8", (248, 248, 248), outline=(184, 40, 40), anchor="m")
            else:
                p.text((28, 10 + 9 * n), s, "helv8", 18, anchor="m")
    p = t.cell(91, 13)  # victory, one half on each side of the boy
    rgb = p.pal[p.ix].astype(int)
    red = (rgb[..., 0] - rgb[..., 2] > 55) & (rgb[..., 1] < 180) & (p.ix > 0)
    gone = np.zeros(p.ix.shape, bool)
    for x, y, w, h in ((8, 30, 17, 14), (31, 30, 18, 14)):
        gone[y:y + h, x:x + w] = red[y:y + h, x:x + w]
    heal(p, gone)
    for x, s in ((16, "WI"), (42, "N!")):
        p.text((x, 31), s, "helvb", (224, 24, 8), outline=(248, 248, 248), anchor="m")


def cover(t):
    """Two slanted lines in the comic's red block, cut off by the top of the screen."""
    p = t.map(82)
    rgb = p.pal[p.ix].astype(int)
    red = (rgb[..., 0] > 180) & (rgb[..., 1] < 80) & (rgb[..., 2] < 80)
    near = np.zeros_like(red)
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            near |= np.roll(red, (dy, dx), (0, 1))
    pale = near & (rgb[..., 0] > 200) & (rgb[..., 2] > 70)
    gone = np.zeros(p.ix.shape, bool)
    gone[0:30, 112:160] = pale[0:30, 112:160]
    rgb_red = (216, 24, 8)
    p.put(0, 0, np.broadcast_to(np.array(rgb_red), (p.h, p.w, 3)), gone)
    for word, cx, cy in (("SUPER", 141, 10), ("HERO", 128, 18)):
        m = Image.fromarray(mask(word, "Knewave-Regular.ttf", 13, 0, True)).rotate(-40, Image.BICUBIC, expand=True)
        m = np.array(m)
        x, y = cx - m.shape[1] // 2, cy - m.shape[0] // 2
        m = m[max(-y, 0):29 - y]  # the speech panel at row 30 lies over the comic
        p.ink(x, max(y, 0), np.where(m > 110, 255, 0).astype(np.uint8), (248, 248, 248))


def draw(arc):
    t = arc("title")
    for part in (touch, bars, modes, saving, cards, cover):
        part(t)
