"""Main menu icons and calendar, page title bars, match/menko marks, car and menko stat labels and their help panel."""
import numpy as np

from draw import mask

ROWS = ["menu_icons", "menu_date", "menu_titles", "collection_icons", "match_marks", "menko_sizes", "help_button",
        "stat_labels", "stat_help", "rare_stamp"]
UNCHANGED = ()

ASOBI, S, M = "main_menu_asobi", "minigame_s_menu", "minigame_m_menu"


def plate(p, *lines):
    """An icon's label: dark letters on a white blob, in the label's own palette row, on tiles the art does not share."""
    row = int(p.ix.max()) >> 4
    base = row * 16
    lum = p.pal[base + 1:base + 16].astype(int)
    white = base + 1 + int(lum.sum(1).argmax())
    dark = base + 1 + int(lum.sum(1).argmin())
    ys, xs = np.nonzero(((p.ix >> 4) == row) & (p.pal[p.ix].min(2) > 230) & (p.ix > 0))
    top, high = int(ys.min()), max(int(ys.max() - ys.min()) + 1, 9 * len(lines) + 2)
    mid, wide = int(xs.min() + xs.max() + 1) // 2, int(xs.max() - xs.min()) + 1
    wide = max(wide, max(mask(s, "helvb8", None, 0, False).shape[1] for s in lines) + 6)
    pad = -top % 8  # the origin moves with it: same place on screen, and the plate starts on a tile
    left, right = max(0, wide // 2 - mid), max(0, mid - wide // 2 + wide - p.w)
    p.grow(left, pad, right, max(0, top + high - p.h))
    top, mid = top + pad, mid + left
    p.ix[top:] = 0
    x = mid - wide // 2
    p.ix[top:top + high, x + 1:x + wide - 1] = white
    p.ix[top + 1:top + high - 1, x:x + wide] = white
    first = top + (high - 9 * len(lines) + 2) // 2 - 1
    for n, s in enumerate(lines):
        p.text((mid, first + 9 * n), s, "helvb8", dark, anchor="m", track=int(len(s) < 6))  # "It" and "Ti" run together


def icons(arc):
    a = arc("main_menu_main")
    words = [["Items"], ["Collection"], ["Album"], ["Friend", "Notes"], ["Match", "Notes"], ["Time", "Speed"]]
    for c in range(12):
        p = a.cell(8, c)
        if c == 9:
            p.ix[:, :50] = 0  # junk tiles left of the icon; the rest is cell 8.8 at another origin
        plate(p, *words[c // 2])
    a = arc("main_menu_arare")
    words = [["Milk Caps"], ["Menko"], ["Car", "Erasers"], ["Arareya"]]
    for c in range(8):
        plate(a.cell(16, c), *words[c // 2])


def calendar(arc):
    a = arc("main_menu_main")
    for c, word, ink in zip(range(22, 31), ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun", "Jun", "Jul"],
                            [1, 1, 1, 1, 1, 10, 12, 1, 1]):
        p = a.cell(12, c)
        p.fill((1, 1, 13, 13), 9)
        font = "FiraSansCondensed-Medium.ttf"
        ys = mask(word, font, 10, 0, True).any(1).nonzero()[0]
        y = 1 + (13 - int(ys[-1] - ys[0] + 1)) // 2 - int(ys[0])
        p.text((7, y), word, font, ink, size=10, anchor="m", aa=True, width=13)


def titles(arc):
    for name, member, c, word in [
            ("main_menu_album", 5, 0, "Album"), ("main_menu_arare", 5, 0, "Arareya Collection"),
            (ASOBI, 15, 0, "Supercar Erasers"), (ASOBI, 19, 21, "Race"), (ASOBI, 19, 22, "Sumo"),
            (ASOBI, 23, 0, "Menko"), (ASOBI, 27, 26, "Menko"), ("main_menu_friend", 5, 0, "Friend Notes"),
            ("main_menu_item", 5, 0, "Items"), ("main_menu_milk", 5, 0, "Milk Cap Collection"),
            (S, 8, 0, "Supercar Erasers"), (M, 5, 0, "Menko")]:
        p = arc(name).cell(member, c)
        ink = (p.pal[p.ix].min(2) > 230) & (p.ix > 0)
        ys, xs = np.nonzero(ink[:16])
        brown = int(np.bincount(p.ix[:16][p.ix[:16] > 0]).argmax())
        white = int(p.ix[:16][ink[:16]][0])
        p.fill((int(xs.min()), 2, int(xs.max() - xs.min()) + 1, 12), brown)
        p.text((int(xs.min() + xs.max() + 1) // 2, 2), word, "helv", white, anchor="m")


def marks(arc):
    for member, c, top, word in [(19, 23, 0, "Win"), (19, 23, 20, "Loss"), (19, 24, 4, "Loss"), (19, 25, 0, "Draw"),
                                 (27, 21, 0, "Win"), (27, 21, 20, "Loss"), (27, 22, 4, "Loss"), (27, 23, 0, "Draw")]:
        p = arc(ASOBI).cell(member, c)
        p.ix[top + 2:top + 15, 4:27] = p.ix[top + 2:top + 15, 3:4]  # each row's own box color
        p.text((15, top + 4), word, "helvb8", (int(p.ix.max()) >> 4) * 16 + 1, anchor="m")
    for name, member in ((ASOBI, 23), (M, 5)):
        for c, word in zip(range(48, 52), ["S", "M", "L", "Sq."]):
            p = arc(name).cell(member, c)
            p.ix[2:16, 5:27] = p.ix[2:16, 4:5]
            p.text((15, 5), word, "helv8", 33, anchor="m")


def counters(arc):
    """The counter word after the numbers of the match notes, part of the page."""
    for i in (3, 4, 10):
        for y in (113, 133, 153):
            arc(ASOBI).map(i).inpaint((78, y, 12, 11), "x")


def help_button(arc):
    for name, member, c in ((ASOBI, 15, 48), (ASOBI, 23, 53), (S, 8, 48), (M, 5, 53)):
        p = arc(name).cell(member, c)
        ink = int(p.ix[3:14, 20:].max())
        p.fill((17, 0, p.w - 17, p.h), 0)
        p.text((20, 2), "Info", "helv", ink)


RARE = ["##. .#. ##. ###", "#.# #.# #.# #..", "#.# #.# #.# #..", "##. ### ##. ##.", "#.# #.# #.# #..", "#.# #.# #.# #..", "#.# #.# #.# ###"]


def rare(arc):
    """The seal on a rare find, lying flat, lifting and turned over: the letters go only where the original shows its own."""
    for name, member, cells in (("main_menu_milk", 9, (0, 12, 13)), ("main_menu_arare", 9, (0, 12, 13)), (ASOBI, 15, (51, 50, 49)),
                                (S, 8, (51, 50, 49)), (ASOBI, 23, (47, 55, 54)), (M, 5, (47, 55, 54))):
        for c, (cx, cy) in zip(cells, ((14, 11), (13, 11), (9, 7)) if member == 9 else ((18, 15), (18, 15), (18, 15))):
            p = arc(name).cell(member, c)
            rgb = p.pal[p.ix].astype(int)
            red = (rgb[..., 0] > 215) & (rgb[..., 1] < 130) & (p.ix > 0)
            ink = int(np.bincount(p.ix[red]).argmax())
            paper = int(p.ix.flat[(rgb.sum(2) * (p.ix > 0)).argmax()])
            for y in range(max(0, cy - 9), min(p.h, cy + 10)):
                xs = np.nonzero(red[y])[0]
                for x in range(max(0, cx - 9), (int(xs.max()) if len(xs) else -1) + 1):
                    if (x - cx) ** 2 + (y - cy) ** 2 < 74:
                        j, i = y - cy + 3, x - cx + 7
                        p.ix[y, x] = ink if 0 <= j < 7 and 0 <= i < 15 and RARE[j][i] == "#" else paper


def stat_tabs(arc):
    for name, i, x in ((ASOBI, 0, 109), (ASOBI, 7, 9), (S, 0, 109), (S, 3, 9), (M, 0, 9)):
        p = arc(name).map(i)
        for n, word in enumerate(["Weight", "Slide", "Hit"]):
            y = 24 + 20 * n
            old = p.ix[y + 2:y + 13, x + 1:x + 28]
            used = np.unique(old)
            light = p.pal[used].astype(int).sum(1)
            flat = int(p.ix[y, x])
            dark, halo = int(used[light.argmin()]), int(used[light.argmax()])
            p.fill((x, y, 30, 14), flat)
            p.text((x + 15, y + 3), word, "helv8", dark, outline=halo, anchor="m")


def stat_help(arc):
    for name, i in ((ASOBI, 29), (ASOBI, 32), (S, 10), (M, 7)):
        p = arc(name).map(i)
        white = 6
        gone = np.zeros(p.ix.shape, bool)
        gone[40:136, 30:230] = p.ix[40:136, 30:230] == white
        while gone.any():  # letters back to the panel's own picture, from the edges in
            for y, x in zip(*np.nonzero(gone)):
                near = [p.ix[b, a] for b in (y - 1, y, y + 1) for a in (x - 1, x, x + 1) if not gone[b, a]]
                if near:
                    p.ix[y, x] = np.bincount(near).argmax()
                    gone[y, x] = False
        for y, label, text in [(41, "Weight:", "Resists your rival's hits."), (55, "", "Heavier is harder to knock away."),
                               (73, "Slide:", "How smoothly it slides."), (87, "", "A high Slide goes farther."),
                               (105, "Hit:", "How hard it strikes."), (119, "", "A high Hit sends rivals flying.")]:
            if label:
                p.text((33, y), label, "helv", white)
            p.text((73, y), text, "helv", white)


def draw(arc):
    for part in (icons, calendar, titles, marks, counters, rare, help_button, stat_tabs, stat_help):
        part(arc)
