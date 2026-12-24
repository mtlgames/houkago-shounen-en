"""Shop key help and buttons, made as the pilot's (gfx/popup.py)."""
import numpy as np

ROWS = ["shop_ui"]
UNCHANGED = ()


def draw(arc):
    a = arc("shop_sp")
    for c, words in ((8, ["Select", "Buy", "Quit"]), (9, ["Select", "OK", "Back"])):
        a.cell(2, c).bar([(x, x + 9, s) for x, s in zip((3, 51, 99), words)], 13)
    for c, word in ((10, "Buy"), (11, "Buy"), (12, "Cancel"), (13, "Cancel"), (27, "Trade"), (28, "Trade")):
        b = a.cell(2, c)
        mid = 28
        inner = b.ix[2:14, 9:48]
        flat = int(np.bincount(inner.ravel()).argmax())
        used = np.unique(inner)
        ink = int(max(used, key=lambda i: np.abs(b.pal[i].astype(int) - b.pal[flat]).sum()))
        b.fill((9, 2, 41, 12), flat)
        b.text((mid, 2), word, "helvb", ink, anchor="m")
