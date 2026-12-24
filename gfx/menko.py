"""Menko backs: baseball calls on the round cards, janken hands on the square ones."""
import numpy as np
from PIL import Image, ImageDraw

import draw as gfxdraw

ROWS = ["menko_backs", "menko_backs_square"]
UNCHANGED = ()

FONT = "FiraSansCondensed-Medium.ttf"
# (card number of the menu_mg002_NN archive, picture number)
ROUND = [(1, 1, "Foul"), (2, 2, "Ball"), (3, 3, "Strike"), (4, 4, "Double"), (5, 5, "Triple"), (7, 7, "Out"),
         (8, 8, "Hit"), (20, 6, "Home Run")]
SQUARE = [(6, 1, "Paper"), (11, 2, "Rock"), (16, 3, "Paper"), (17, 8, "Rock"), (19, 5, "Paper")]
BOX = np.s_[48:82, 14:114]  # where the round cards' lettering is


def clean_art(cards):
    """The bat, ball and star under the lettering: all eight cards share them, so the lightest card shows most."""
    stack = np.stack([c.pal[c.old].astype(int) for c in cards])
    art = np.take_along_axis(stack, stack.sum(3).argmax(0)[None, ..., None], 0)[0].astype(np.uint8)
    # what every card's letters cover: back to star grey, with the lines of the bat and ball drawn again
    hidden = np.zeros(art.shape[:2], bool)
    hidden[56:74, 35:91] = (stack.sum(3) < 485).all(0)[56:74, 35:91]
    hidden = hidden | np.roll(hidden, 1, 0) | np.roll(hidden, -1, 0) | np.roll(hidden, 1, 1) | np.roll(hidden, -1, 1)
    fixed = Image.fromarray(art)
    d = ImageDraw.Draw(fixed)
    d.line([(29, 51), (75, 81)], (132, 132, 148))  # lower edge of the bat
    d.line([(47, 47), (85, 80)], (132, 132, 148))  # upper edge
    d.arc([82, 54, 101, 75], 90, 270, (132, 132, 148))  # left side of the ball
    out = art.copy()
    out[hidden] = (178, 178, 180)
    inside = Image.new("L", fixed.size)  # the bat and the ball are paler than the star
    d = ImageDraw.Draw(inside)
    d.polygon([(29, 51), (75, 81), (85, 80), (47, 47)], 1)
    d.ellipse([82, 54, 101, 75], 2)
    inside = np.array(inside)
    out[hidden & (inside == 1)] = art[55, 42]
    out[hidden & (inside == 2)] = art[60, 96]
    lines = hidden & (np.array(fixed) != art).any(2)
    out[lines] = (132, 132, 148)
    return out


def draw(arc):
    cards = [arc(f"menu_mg002_{n:02d}").tex(f"mg02_ura_cercle{c:02d}") for n, c, _ in ROUND]
    art = clean_art(cards)
    for p, (_, _, word) in zip(cards, ROUND):
        call(p, word, art)
    call(arc("mg002_m").tex("mg02_ura_cercle01"), "Foul", art)

    for n, c, word in SQUARE:
        hand(arc(f"menu_mg002_{n:02d}").tex(f"mg02_ura_corner{c:02d}"), word)
    hand(arc("mg002_m").tex("mg02_ura_corner01"), "Paper")


def call(p, word, art):
    part = art[BOX]
    # only where the lettering was: the rest keeps its own pixels
    was = np.abs(p.pal[p.old[BOX]].astype(int) - part).sum(2) > 36
    was = was | np.roll(was, 1, 0) | np.roll(was, -1, 0) | np.roll(was, 1, 1) | np.roll(was, -1, 1)
    p.put(BOX[1].start, BOX[0].start, part, was)
    p.text((64, 52), word, FONT, p.near((56, 56, 80)), size=19, outline=p.near((136, 136, 152)), thick=2, anchor="m", aa=True)


def hand(p, word):
    """The hand's name, read downwards in the narrow tab on the left."""
    pill = p.pal[p.old[18:55, 24:36]].reshape(-1, 3)
    paper = pill[pill.sum(1).argsort()[len(pill) * 3 // 4]]
    p.put(25, 16, np.broadcast_to(paper, (39, 11, 3)), np.ones((39, 11), bool))
    m = gfxdraw.mask(word, FONT, 13, 0, True)
    m = np.rot90(m[m.any(1)], -1)
    p.ink(31 - m.shape[1] // 2, 37 - m.shape[0] // 2, m, p.near((56, 56, 80)), aa=True)
