"""The 16 farewells beside the portraits, and the end card."""
import numpy as np

ROWS = ["ending_messages", "fin"]
UNCHANGED = ()

FONT, SIZE, PITCH = "FiraSansCondensed-Medium.ttf", 15, 15

FAREWELLS = [  # by chapter number; speakers told apart by portrait and wording
    "I'm sure you'll make\nlots of friends.\nI can't wait to see you\nagain. Take care!",  # Kiyomi-sensei
    "Someone like you\nwill do fine anywhere.\nI wish you the best\nof luck.",  # Hideki
    "Don't forget\nabout me, okay?",  # Daisuke
    "Anybody picks on ya,\nyou tell me!\nI'll come and\nclobber 'em!",  # Takeshi
    "The probability that we\nwill meet again is 100%.\nStay well until then!",  # Tomohiro
    "Someday I'll fly\nall the way\nto your town.",  # Iku
    "Where there's a will,\nthere's a way.\nDo your best at\nyour new school.",  # Chikako
    "You, moving away...\nTruth is stranger\nthan fiction.",  # Makoto
    "Come back and\nplay someday.\nI'll always be waiting!",  # Kaoru
    "You're really\nleaving us...\nDon't forget about me",  # Miyo (the note is pasted from the original)
    "Forget about us\nand you'll be sorry!\nTake care, bye-bye.",  # Setsuko
    "I'm glad we were\nin the same class.\nWe'll meet again,\nwon't we?",  # Harumi
    "I'll come over to play\nreal soon, so\nbe ready for me!",  # Kazu
    "Let's go to Arareya\ntogether again.\nPromise me!",  # Yoshio
    "We're friends\nforever!",  # Atsushi
    "I'm going to\nget well.\nLet's play again.",  # Tatsuya
]


def draw(arc):
    for n, words in enumerate(FAREWELLS, 1):
        p = arc(f"end_ch{n:02d}").cell(2, 0)
        row = int(p.ix.max()) >> 4  # the lettering has the last palette row in use
        inks = range(row * 16 + 1, row * 16 + 16)
        white, blue = p.near((248, 248, 248), row), p.near((16, 64, 152), row)
        text = p.ix >> 4 == row
        face = np.nonzero(((p.ix > 0) & ~text).any(0))[0]
        note = p.ix[47:62, 149:161].copy()  # Miyo's music note: no font here has it
        p.ix[text] = 0
        on_left = face.mean() < p.w / 2
        p.grow(left=p.origin[0] + 128 & ~7, right=128 - p.origin[0] - p.w & ~7)  # the cell may span -128..127
        face = np.nonzero(p.ix.any(0))[0]
        x0, x1 = ((face.max() | 7) + 1, p.w) if on_left else (0, face.min() & ~7)
        lines = words.split("\n")
        top = (p.h - PITCH * len(lines)) // 2
        for k, s in enumerate(lines):
            wide = p.text(((x0 + x1) // 2, top + PITCH * k), s, FONT, white, size=SIZE, outline=blue, thick=2, anchor="m",
                          width=x1 - x0, among=inks)
        if n == 10:  # after the last line
            at = p.ix[top + PITCH * k:top + PITCH * k + 15, (x0 + x1) // 2 + (wide + 1) // 2 + 2:][:, :12]
            np.copyto(at, note, where=note > 0)

    p = arc("event_508_3d").tex("fin")  # white handwriting on black
    ys, xs = np.nonzero(p.pal[p.ix].sum(2) > 60)
    x, y, right = int(xs.min()) - 1, int(ys.min()) - 1, int(xs.max()) + 2
    p.fill((x, y, right - x, int(ys.max()) + 2 - y), int(p.ix[0, 0]))
    p.text((right - 2, y - 4), "The End.", "PatrickHand-Regular.ttf", p.near((248, 248, 248)), size=30, anchor="r", aa=True)
