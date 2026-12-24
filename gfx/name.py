"""Name entry: field labels, keyboard tabs and side keys."""
import numpy as np

ROWS = ["name_labels", "name_keys"]
UNCHANGED = ()

BLACK, WHITE = (8, 8, 8), (248, 248, 248)


def mode(a):
    return int(np.bincount(a.ravel()).argmax())


def draw(arc):
    a = arc("name")

    for c, word in enumerate(["Name", "Nickname", "Class"]):
        p = a.cell(17, c)
        p.fill((4, 6, 48, 13), mode(p.ix[7:18, 8:48]))
        p.text((28, 5), word, "helv", p.near((0, 0, 0)), anchor="m")

    chips = ["Name", "Name", "Nickname", "Nickname", "Class", "Class", "Dream", "Kitten's Name", "Friend's Name"]
    for c, word in enumerate(chips):
        p = a.cell(21, c)
        x0, x1 = {6: (3, 61), 7: (-2, 66), 8: (2, 70)}.get(c, (6, 50))
        bg = mode(p.ix[8:20, 8:48])
        if x0 < 0:
            p.grow(left=-x0, right=x1 - p.w)
            x0, x1 = 0, x1 - x0
        if word == "Nickname":
            x0, x1 = 4, 52
        p.fill((x0, 7, x1 - x0, 14), bg)
        for y, up in ((7, -1), (20, 1)):  # rounded corners, as the original chips: take the paper above or below
            p.ix[y, [x0, x1 - 1]] = p.ix[y + up, [x0, x1 - 1]]
        p.text(((x0 + x1) // 2, 7), word, "helv", p.near((0, 0, 0)), anchor="m")

    # (cell, lit cell, word, font, fill rect, text top)
    keys = [(3, 4, "Hira", "helv", (3, 4, 26, 11), 2), (5, 6, "Kata", "helv", (3, 4, 26, 11), 2),
            (11, 12, "Small", "helv", (3, 3, 26, 12), 2), (20, 21, "Large", "helv", (3, 3, 26, 12), 2),
            (13, 14, "Default", "helv8", (2, 6, 28, 13), 6), (17, 18, "OK", "helvb", (3, 6, 26, 13), 5)]
    for plain, lit, word, font, (x, y, w, h), top in keys:
        for c in (plain, lit):
            p = a.cell(17, c)
            face = p.ix[y:y + h, x:x + w]
            # The lit faces carry white-rimmed letters: their face color is the commonest that is not black or white.
            letters = [p.near(BLACK), p.near(WHITE)] if c == lit else []
            p.fill((x, y, w, h), mode(face[~np.isin(face, letters)]))
            p.text((x + w // 2, top), word, font, p.near(BLACK), anchor="m", outline=p.near(WHITE) if c == lit else None)
