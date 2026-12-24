"""The teacher's red rubber stamps that grade a finished minigame. mg002 holds the same three; the build copies them."""
import numpy as np

ROWS = ["grade_stamps"]
UNCHANGED = ()

FONT = "PatrickHand-Regular.ttf"
WORDS = {"good": ("Very", "well", "done!"), "bad": ("Try", "harder!"), "normal": ("Almost", "there!")}
CLEAR = {"good": 45, "bad": 52, "normal": 37}  # radius around (64, 62) that holds the letters and none of the frame


def draw(arc):
    for name, lines in WORDS.items():
        p = arc("mg001").tex(f"mg00_{name}")
        y, x = np.ogrid[:p.h, :p.w]
        p.ix[(x - 64) ** 2 + (y - 62) ** 2 < CLEAR[name] ** 2] = p.ix[64, 20]
        red = int(np.argmin((np.abs(p.pal[p.usable()].astype(int) - (248, 48, 0))).sum(1)))
        size = 24 if len(lines) == 3 else 28
        top = 64 - len(lines) * (size - 2) // 2 - 6
        for n, s in enumerate(lines):
            p.text((64, top + n * (size - 2)), s, FONT, p.usable()[red], size=size, anchor="m", aa=True)
