"""The June and July calendars, July's two pasted marks, and the line written on the sunset photo."""
import numpy as np

import draw as gfxdraw

ROWS = ["calendar_06", "calendar_07", "sunset_photo"]
UNCHANGED = ()

SANS = "FiraSansCondensed-Medium.ttf"
DAYS = [("Sun", (168, 48, 48)), *[(d, (0, 0, 0)) for d in ("Mon", "Tue", "Wed", "Thu", "Fri")], ("Sat", (40, 128, 200))]


def draw(arc):
    for name, tex, month in (("event_106a", "calendar_06", "June"), ("event_106b", "calendar_07", "July")):
        p = arc(name).tex(tex)
        p.inpaint((28, 64, 12, 0), axis="x")
        p.inpaint((116, 64, 36, 22), axis="x")
        p.text((128, 59), month, SANS, p.near((0, 0, 0)), size=22, anchor="m", aa=True)
        for n, (day, rgb) in enumerate(DAYS):
            x = 29 + n * 197 // 7
            p.inpaint((x + 3, 92, 23, 20), axis="x")
            p.text((x + 15, 92), day, SANS, p.near(rgb), size=13, anchor="m", aa=True)

    for tex, word in (("check16", "Sea"), ("check21", "Move")):  # the screen shows the middle 24 px
        p = arc("event_106b").tex(tex)
        for y in range(21, p.h):
            p.ix[y] = p.ix[y, 0]
        red = p.near((216, 24, 32))
        p.text((16, 18), word, "helvb8", red, anchor="m")

    photo(arc("event_009").tex("asb_ev009"))


def photo(p):
    """One line in the 17 px white strip under the photo; whole letters step down its slope (not rotated: stays crisp)."""
    def mid(x):
        return round(229 - (x - 70) * 0.115)

    def paper(x):
        return p.pal[p.ix[mid(x) - 3:mid(x) + 4, x]].astype(float).mean(0)

    left, right = (np.mean([paper(x) for x in xs], 0) for xs in (range(62, 68), range(210, 216)))
    for x in range(68, 210):
        t = (x - 65) / 148
        p.put(x, mid(x) - 6, np.broadcast_to(left * (1 - t) + right * t, (13, 1, 3)), np.ones((13, 1), bool))
    ink = p.near((96, 80, 80))
    m = np.hstack([np.pad(gfxdraw.mask(w + " ", "helv8", None, 0, False), ((0, 0), (0, 1)))  # word gaps 1 px wider: the slope eats them
                   for w in "Come home to our sunset now and then".split()])
    x = 144 - m.shape[1] // 2
    edges = np.flatnonzero(np.diff(np.pad(m.any(0), 1).astype(int)))
    for a, b in edges.reshape(-1, 2):  # a letter's first and end column
        p.ink(x + a, mid(x + (a + b) // 2) - 5, m[:, a:b], ink)
