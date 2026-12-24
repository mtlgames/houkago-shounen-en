"""Signs and posters painted into the backgrounds. Day and evening pictures share one layout; colors come from each picture's palette."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
from packs import erase, label, rect  # noqa: E402

ROWS = ["arareya_front", "machine_broken", "shop_street", "station_front", "farewell_board", "posters", "capsule_machine"]
KNEW, FIRA = "Knewave-Regular.ttf", "FiraSansCondensed-Medium.ttf"


def dark(limit):
    return lambda r, g, b: r + g + b < limit


def front(p, dy, sign_ink, ice):
    erase(p, rect(101, 137 + dy, 49, 13), dark(330))
    label(p, 125, 143 + dy, "Arareya", KNEW, sign_ink, 12, aa=True, width=46)
    if ice:
        erase(p, rect(183, 208 + dy, 58, 11), lambda r, g, b: (r - g > 35) & (r - b > 20))
        label(p, 212, 213 + dy, "* ICE CREAM *", "helvb8", ice)


def sign_broken(p):
    p.fill((0, 0, p.w, p.h), int(np.bincount(p.ix.ravel()).argmax()))
    for s, y in (("OUT", 7), ("OF", 16), ("ORDER", 25)):
        label(p, 16, y, s, "helvb8", (40, 40, 40))


def street(p):
    erase(p, rect(1, 137, 70, 21), dark(300))
    label(p, 36, 147, "BOOK RENTAL", FIRA, (48, 24, 8), 14, aa=True, width=66)
    erase(p, rect(142, 99, 9, 44), dark(330))
    label(p, 146, 121, "STORE", FIRA, (40, 32, 32), 10, angle=-90, aa=True, width=40)
    erase(p, [(101, 134), (142, 138), (142, 152), (101, 148)], dark(380))
    label(p, 121, 143, "SHOWA STORE", FIRA, (32, 32, 32), 11, angle=-5, aa=True, width=40)  # one line: two leave the board
    erase(p, rect(110, 165, 34, 11), lambda r, g, b: g > 85)
    label(p, 112, 170, "GENERAL GOODS", FIRA, (232, 200, 184), 9, aa=True, width=58)


def station(p):
    wood = p.near((112, 88, 64))
    edge = p.near((64, 48, 32))
    p.fill((105, 110, 44, 20), edge)
    p.fill((106, 111, 42, 18), wood)
    label(p, 127, 116, "SHOWA", "helvb8", (16, 8, 0))
    label(p, 127, 125, "STATION", "helvb8", (16, 8, 0))


def board(p):
    erase(p, rect(56, 151, 80, 21), lambda r, g, b: (abs(r - 76) + abs(g - 110) + abs(b - 82)) > 45)
    colors = [(216, 136, 152), (112, 208, 88), (104, 200, 192), (208, 200, 128), (224, 224, 224)]
    x = 58
    for i, c in enumerate("TAKE CARE!!"):
        if c != " ":
            label(p, x + 3, 162 + (i % 2), c, KNEW, colors[i % 5], 14, aa=True)
        x += {"T": 7, "A": 8, "K": 8, "E": 7, " ": 4, "C": 8, "R": 8, "!": 4}[c]


def extrude(p):
    """The rows above the visible part repeat row 65 in the original, letters and all."""
    p.ix[:65] = p.ix[65]


def sugarless(p):
    # from the top down: the streaks must go too, or they bleed back into the patch
    erase(p, rect(30, 0, 200, 87), lambda r, g, b: ((r > 150) & (g < 185) & (r - g > 30)) | ((r > 200) & (g > 150) & (b > 90)))
    label(p, 130, 76, "SUGARLESS", KNEW, (224, 80, 88), 22, (240, 216, 168), aa=True, width=188)
    extrude(p)


def concert(p):
    def letters(r, g, b):
        return (b <= r) & ((g > 46) | (r < 100))  # not the red backdrop, not the blue jacket

    erase(p, rect(27, 0, 19, 248), letters)
    erase(p, rect(199, 0, 29, 217), letters)
    erase(p, rect(199, 60, 29, 36))  # the faint edges of the first character
    label(p, 36, 155, "SPECIAL CONCERT", KNEW, (248, 232, 72), 16, (48, 8, 16), -90, True, 170)
    label(p, 214, 139, "KOJIRO", KNEW, (248, 248, 248), 26, (48, 8, 16), -90, True, 140)
    extrude(p)


def capsule(p):
    erase(p, rect(72, 18, 36, 14), dark(390))
    label(p, 90, 25, "20 yen", "FiraSansCondensed-Medium.ttf", (48, 48, 48), 15, aa=True)  # smooth: the scene squeezes it to 5/6


def cars(p):
    erase(p, rect(3, 3, 122, 33), lambda r, g, b: ((b > 140) & (r < 110)) | ((r > 170) & (g < 150) & (b < 100)) | ((g > 150) & (b < 110)))
    label(p, 64, 19, "SUPERCARS", KNEW, (232, 96, 56), 22, (48, 144, 208), 6, True, 112, thick=2)


def draw(arc):
    for n, ink in (("a", (40, 24, 16)), ("b", (48, 16, 8))):
        front(arc(f"scene_0050{n}").tex(f"asb_mp0050{n}_bk"), 0, ink, (184, 48, 40))
        street(arc(f"scene_0080{n}").tex(f"asb_mp0080{n}_bk"))
        station(arc(f"scene_0210{n}").tex(f"asb_mp0210{n}_bk"))
        station(arc(f"scene_0210{n}").tex(f"asb_mp0210{n}_ft"))  # the roof again, in front of the children
    front(arc("title_direct").map(3), -64, (64, 16, 0), None)
    still = arc("eremeka_02").map(0)
    erase(still, rect(74, 132, 101, 31), lambda r, g, b: r + g + b < 540)
    label(still, 124, 148, "Arareya", KNEW, (112, 112, 120), 26, aa=True, width=92)
    sign_broken(arc("scene_0050a").tex("kosyo"))
    board(arc("scene_0140d").tex("mp0140d"))
    sugarless(arc("scene_gm02a").tex("asb_mp0210_tg01"))
    concert(arc("scene_gm02b").tex("asb_mp0210_tg03"))
    capsule(arc("scene_gm03a").tex("asb_mp0050_tg04"))
    cars(arc("scene_gm03a").tex("asb_mp0050_tg08"))
