"""The calligraphy sheets on the wall of the hero's room. The other lettering of the group cannot be read at 4x: left as it is."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
from packs import label  # noqa: E402

ROWS = ["own_room", "arareya_street", "secret_base_sign", "road_barrier"]
UNCHANGED = ("scene_0040a:asb_mp004a_bk", "scene_0040b:asb_mp004b_bk", "scene_0260:kanban", "scene_0090:asb_mp0090_gm02",
             "scene_0270b:asb_mp027b_gm02", "scene_0280a:asb_mp028a_gm02", "scene_0280a:asb_mp028_ob02")
FIRA = "FiraSansCondensed-Medium.ttf"


def sheet(p, poly, paper):
    """A sheet wider than the original one, so the English can be read."""
    im = Image.new("RGB", (p.w, p.h))
    mask = Image.new("1", (p.w, p.h))
    ImageDraw.Draw(im).polygon(poly, fill=paper, outline=(72, 56, 48))
    ImageDraw.Draw(mask).polygon(poly, fill=1, outline=1)
    p.put(0, 0, np.array(im), np.array(mask))


def room(p, paper, ink):
    p.ix[:65, 62:84] = p.ix[:65, 61:62]  # above row 65 the texture only repeats it: the old sheet, smeared upward
    sheet(p, [(30, 75), (60, 68), (60, 90), (30, 97)], paper)
    sheet(p, [(62, 68), (93, 65), (93, 81), (62, 88)], paper)
    label(p, 45, 77, "BEWARE", FIRA, ink, 9, angle=12, aa=True, width=25)
    label(p, 45, 87, "OF FIRE", FIRA, ink, 9, angle=12, aa=True, width=26)
    label(p, 78, 76, "FRIENDS", FIRA, ink, 11, angle=9, aa=True, width=28)


def draw(arc):
    room(arc("scene_0030a").tex("asb_mp0030a_bk"), (168, 160, 144), (40, 32, 32))
    room(arc("scene_0030b").tex("asb_mp0030b_bk"), (160, 128, 112), (48, 24, 24))
