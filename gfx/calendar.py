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

    for tex, word in (("check16", "Sea"), ("check21", "Moving")):
        p = arc("event_106b").tex(tex)
        for y in range(21, p.h):
            p.ix[y] = p.ix[y, 0]
        red = p.near((216, 24, 32))
        p.text((16, 17 if word == "Moving" else 18), word, "helvb8", red, anchor="m")

    photo(arc("event_009").tex("asb_ev009"))


def photo(p):
    """Two 8 px lines in the 17 px white strip under the photo, sheared (not rotated: stays crisp) to its slope."""
    def mid(x):
        return round(229 - (x - 70) * 0.115)

    for x in range(68, 210):
        p.inpaint((x, mid(x) - 6, 1, 13), axis="y")
    ink = p.near((96, 80, 80))
    for k, s in enumerate(("Come home now and then to see", "the sunset over Showa-cho.")):
        m = gfxdraw.mask(s, "helv8", None, 0, False)
        if "-" in s:  # the font's hyphen is 2 px and touches the "a": a gap before it, and a third pixel
            w = gfxdraw.mask(s[:s.index("-")], "helv8", None, 0, False).shape[1]
            m = np.hstack([m[:, :w], 0 * m[:, :1], m[:, w:w + 1], m[:, w:]])
        x =140 - m.shape[1] // 2
        for c in range(m.shape[1]):
            p.ink(x + c, mid(x + c) - 8 + 8 * k, m[:, c:c + 1], ink)
