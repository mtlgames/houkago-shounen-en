"""The 20 milk caps: each is painted over once, at 4x the texture's size, and scaled into the texture and the flat close-up.

Coordinates are pixels of the 128 x 128 texture; angles as in PIL (0 = right, clockwise, 270 = top). The close-up is the same design at 3/4 size.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from draw import FONTS

ROWS = ["milk_caps", "milk_caps_3d"]
S = 4
FIRA, KNEW = "FiraSansCondensed-Medium.ttf", "Knewave-Regular.ttf"
FAT, SOLIDS = "PASTEURIZED 130°C 2 SEC • FAT 3.9%", "NONFAT SOLIDS 8.2%"
MAKER = "TANIGAWA DAIRY CO. • MIDORIGAOKA"
PAPER = (242, 236, 228)


class Cap:
    def __init__(self, rgb):
        # the paper has two printed tones: one tone, or every patch over old lettering shows
        y, x = np.mgrid[0:128, 0:128] + 0.5
        paper = (rgb.min(2) > 185) & (np.ptp(rgb.astype(int), axis=2) < 45) & (np.hypot(x - 64, y - 64) < 57)
        flat = rgb.copy()
        flat[paper] = PAPER
        self.raw = np.array(Image.fromarray(rgb).resize((128 * S, 128 * S), Image.NEAREST))
        self.old = Image.fromarray(flat).resize((128 * S, 128 * S), Image.NEAREST)
        self.im = self.old.copy()
        self.d = ImageDraw.Draw(self.im)

    def box(self, r, c=(64, 64)):
        return [(c[0] - r) * S, (c[1] - r) * S, (c[0] + r) * S, (c[1] + r) * S]

    def sector(self, r0, r1, color, a0=0, a1=360, c=(64, 64)):
        m = Image.new("L", self.im.size)
        d = ImageDraw.Draw(m)
        d.pieslice(self.box(r1, c), a0, a1, fill=255) if a1 - a0 < 360 else d.ellipse(self.box(r1, c), fill=255)
        if r0:
            d.ellipse(self.box(r0, c), fill=0)
        self.im.paste(color, (0, 0), m)

    def disc(self, r, color, c=(64, 64)):
        self.sector(0, r, color, c=c)

    def circle(self, r, color, width=2, c=(64, 64)):
        self.d.ellipse(self.box(r, c), outline=color, width=width * S)

    def rect(self, x0, y0, x1, y1, color):
        self.d.rectangle((x0 * S, y0 * S, x1 * S - 1, y1 * S - 1), fill=color)

    def keep(self, x0, y0, x1, y1, r=None):
        """Put a piece of the original back (an icon, a number); r: only a disc of that radius in its middle."""
        b = (x0 * S, y0 * S, x1 * S, y1 * S)
        m = Image.new("L", (b[2] - b[0], b[3] - b[1]), 0 if r else 255)
        if r:
            ImageDraw.Draw(m).ellipse(((m.width / 2 - r * S), (m.height / 2 - r * S), m.width / 2 + r * S, m.height / 2 + r * S), fill=255)
        self.im.paste(self.old.crop(b), b[:2], m)

    def glyphs(self, s, size, font):
        """Coverage of a line, cut to its ink."""
        face = ImageFont.truetype(str(FONTS / font), size * S)
        m = Image.new("L", (int(face.getlength(s)) + 4 * size * S, 3 * size * S))
        ImageDraw.Draw(m).text((2 * size * S, size * S // 2), s, 255, face)
        return m.crop(m.getbbox())

    def text(self, cx, cy, s, size, color, width=None, font=KNEW):
        m = self.glyphs(s, size, font)
        if width and m.width > width * S:
            m = m.resize((width * S, m.height), Image.LANCZOS)
        self.im.paste(color, (cx * S - m.width // 2, cy * S - m.height // 2), m)

    def arc(self, s, r, color, mid=270, size=10, font=FIRA, span=200, c=(64, 64)):
        """Letters round a circle, centered on the angle mid; upright over the top (mid > 180) and under the bottom."""
        face = ImageFont.truetype(str(FONTS / font), size * S)
        wide = [face.getlength(ch) for ch in s]
        k = min(1.0, math.radians(span) * r * S / sum(wide))  # condense to the arc
        turn = 1 if mid > 180 else -1
        a = math.radians(mid) - turn * sum(wide) * k / (r * S) / 2
        up, down = face.getmetrics()
        for ch, w in zip(s, wide):
            half = w * k / (r * S) / 2
            a += turn * half
            g = Image.new("L", (int(w) + 2 * size * S, up + down))
            ImageDraw.Draw(g).text((g.width / 2, up + down), ch, 255, face, anchor="md")
            g = g.resize((max(1, int(g.width * k)), g.height), Image.LANCZOS)
            # baseline offset so that the capitals sit centered on radius r
            full = Image.new("L", (2 * g.height + g.width,) * 2)
            full.paste(g, ((full.width - g.width) // 2, full.height // 2 - g.height + down + int(size * S * 0.36)))
            full = full.rotate(-math.degrees(a) - 90 * turn, Image.BICUBIC)
            x, y = c[0] * S + r * S * math.cos(a), c[1] * S + r * S * math.sin(a)
            self.im.paste(color, (int(x) - full.width // 2, int(y) - full.height // 2), full)
            a += turn * half

    def ring(self, color, r=51, span=170):
        self.arc(FAT, r, color, 270, span=span)
        self.arc(MAKER, r, color, 90, span=span - 10)


def carefree(c):
    red, pale = (232, 80, 88), (224, 136, 128)
    c.sector(45, 58, PAPER)
    c.sector(24, 43.5, red, 180, 360, (64, 63))
    for b in ((20, 64, 47, 90), (84, 64, 112, 85), (40, 82, 92, 108)):
        c.rect(*b, PAPER)
    c.arc("CAREFREE", 33, PAPER, size=15, font=KNEW, span=160, c=(64, 63))
    c.text(33, 70, "FAT", 10, red, font=FIRA)
    c.text(33, 80, "3.0", 11, red, font=FIRA)
    c.text(97, 70, "TEL", 10, red, font=FIRA)
    c.text(97, 80, "2561", 10, red, font=FIRA)
    c.text(65, 94, "MILK", 21, red)
    c.ring(pale)


def after_school(c):
    blue, pale = (64, 56, 160), (136, 136, 192)
    c.sector(36, 59, PAPER, 197, 343)
    c.sector(40, 58, PAPER, 18, 65)
    c.rect(40, 30, 89, 47, PAPER)
    c.rect(9, 50, 45, 79, blue)
    c.rect(83, 50, 119, 79, blue)
    c.rect(42, 83, 90, 116, PAPER)
    c.arc("130°C 2 SEC • FAT 3.9%", 51, pale, size=10, span=130)
    c.arc(SOLIDS, 41, pale, size=9, span=115)
    c.text(64, 40, "LOCAL ONLY", 10, blue, 40)
    c.text(28, 58, "AFTER", 11, PAPER, 32)
    c.text(28, 71, "SCHOOL", 11, PAPER, 32)
    c.text(100, 65, "MILK", 16, PAPER, 32)
    c.text(68, 89, "BEST BY", 10, blue, font=FIRA)
    c.text(66, 106, "MILK", 17, blue)
    c.arc("100% RAW", 51, pale, 38, size=9, span=40)


def cozy(c):
    brown = (144, 72, 48)
    c.sector(47, 59, PAPER)
    c.sector(22, 58, PAPER, 1, 179)
    c.sector(20, 46, brown, 180, 360, (64, 63))
    c.arc("COZY MILK", 33, PAPER, size=14, font=KNEW, span=165, c=(64, 63))
    c.arc("BEST BY", 30, brown, 90, size=10, span=110)
    c.arc("MILK DRINK", 47, brown, 90, size=15, font=KNEW, span=100)
    c.arc(FAT + " • " + SOLIDS, 52, brown, 270, size=9, span=235)


def hello(c):
    green = (40, 160, 48)
    c.sector(49, 59, PAPER)
    c.rect(16, 54, 49, 85, green)
    c.rect(79, 54, 113, 85, green)
    for b in ((44, 84, 84, 97), (22, 89, 48, 107), (46, 96, 83, 113), (82, 86, 106, 105), (40, 112, 90, 124)):
        c.rect(*b, PAPER)
    c.text(31, 71, "HELLO", 12, PAPER, 29)
    c.text(96, 71, "DAIRY", 12, PAPER, 29)
    c.text(64, 90, "BEST BY", 9, green, font=FIRA)
    c.text(64, 104, "MILK", 16, green)
    c.text(34, 93, "FAT", 9, green, font=FIRA)
    c.text(34, 101, "3.0", 10, green, font=FIRA)
    c.text(95, 91, "TEL", 9, green, font=FIRA)
    c.text(95, 100, "1124", 10, green, font=FIRA)
    c.arc("RAW MILK 100%", 54, green, 90, size=9, span=70)
    c.arc(FAT, 53.5, green, size=9, span=200)


def apple(c):
    red, dark = (216, 72, 72), (200, 64, 64)
    c.sector(47.5, 59, PAPER, -54, 234)
    c.rect(37, 34, 88, 51, red)
    c.rect(14, 55, 47, 85, PAPER)
    c.rect(81, 55, 115, 85, PAPER)
    c.rect(42, 89, 92, 108, dark)
    c.text(67, 43, "JUICE 3%", 10, PAPER, 38, FIRA)
    c.text(31, 72, "APPLE", 14, red, 31)
    c.text(98, 72, "JUICE", 14, red, 31)
    c.text(65, 98, "MILK DRINK", 11, PAPER, 48)
    c.arc("FAT 3.9%", 53, red, 180, size=9, span=44)
    c.arc("SOLIDS 8.2%", 53, red, 0, size=9, span=48)
    c.arc(MAKER, 53, red, 90, size=9, span=120)


def orange(c):
    o, blue = (232, 96, 32), (72, 64, 152)
    c.sector(48.5, 59, PAPER, 162, 394)
    c.sector(34, 59, PAPER, 35, 145)
    c.rect(43, 83, 89, 99, PAPER)
    c.sector(22, 46.5, o, 180, 360, (64, 66))
    c.rect(19, 64, 41, 70, o)
    c.rect(88, 64, 109, 70, o)
    c.arc("ORANGE MILK", 34, PAPER, size=13, font=KNEW, span=170, c=(64, 66))
    c.arc("BEST BY", 27, blue, 90, size=10, span=110, c=(64, 66))
    c.arc("MILK DRINK • NO JUICE", 49, blue, 90, size=12, font=KNEW, span=100)
    c.arc(FAT + " • " + SOLIDS, 53, blue, size=9, span=205)


def nature(c):
    green = (8, 128, 8)
    c.sector(35, 58.5, PAPER, 197, 343)
    c.sector(45, 58.5, PAPER, 18, 162)
    c.rect(12, 47, 48, 82, green)
    c.rect(82, 47, 119, 82, green)
    c.rect(40, 83, 93, 110, PAPER)
    c.text(30, 58, "BIG", 15, PAPER, 34)
    c.text(30, 72, "NATURE", 12, PAPER, 34)
    c.text(100, 65, "MILK", 17, PAPER, 34)
    c.text(65, 88, "BEST BY", 9, green, font=FIRA)
    c.text(65, 101, "MILK DRINK", 12, green, 50)
    c.arc("SUGAR • COFFEE • COCONUT • CARAMEL", 52, green, size=9, span=135)
    c.arc("GLUCOSE SYRUP • FLAVORINGS", 42, green, size=9, span=125)
    c.arc(MAKER, 52, green, 90, size=9, span=125)


def passion(c):
    pink, dark, pale = (184, 0, 112), (112, 0, 56), (168, 80, 128)
    c.sector(44, 59, PAPER, 199, 341)
    c.sector(36, 59, PAPER, 22, 158)
    c.rect(29, 22, 99, 49, PAPER)
    c.rect(8, 49, 124, 81, pink)
    c.rect(35, 82, 96, 99, PAPER)
    c.text(64, 36, "MILK DRINK", 14, dark, 62)
    c.text(64, 65, "PASSION MILK", 18, PAPER, 104)
    c.text(65, 89, "BEST BY", 10, dark, font=FIRA)
    c.text(64, 101, "RAW MILK 100%", 9, dark, font=FIRA)
    c.arc(FAT, 51, pale, size=9, span=130)
    c.arc(SOLIDS, 52, pale, 90, size=10, span=120)


def strawberry(c):
    red, dark = (232, 80, 88), (216, 72, 72)
    c.sector(47, 59, PAPER)
    c.rect(42, 25, 88, 44, red)
    c.rect(6, 54, 47, 76, PAPER)
    c.rect(84, 54, 122, 76, PAPER)
    c.rect(34, 83, 57, 97, dark)
    c.rect(75, 83, 98, 97, dark)
    c.text(64, 33, "MILK DRINK", 11, PAPER, 46)
    c.text(25, 59, "STRAW-", 11, red, 36)
    c.text(25, 71, "BERRY", 11, red, 36)
    c.text(103, 65, "MILK", 16, red, 34)
    c.text(45, 89, "JUICE", 10, PAPER, font=FIRA)
    c.text(86, 89, "3%", 11, PAPER, font=FIRA)
    c.ring((224, 136, 128), r=52)


def melon(c):
    green, leaf, deep = (112, 200, 96), (80, 144, 72), (112, 184, 88)
    c.sector(45.5, 59, PAPER, 287, 613)
    c.sector(19, 42, green, 155, 385)
    c.sector(19, 36, green, 48, 132)
    c.arc("MELON MIX", 31, PAPER, size=14, font=KNEW, span=215)
    c.arc("BEST BY", 25, PAPER, 90, size=9, span=110)
    c.arc("MILK DRINK • NO JUICE", 51, leaf, 90, size=12, font=KNEW, span=120)
    c.arc("130°C 2 SEC • FAT 3.9%", 51.5, leaf, 320, size=9, span=60)
    c.arc(SOLIDS, 51.5, leaf, 215, size=9, span=65)


def moo(c):
    blue, red = (72, 112, 176), (224, 104, 96)
    c.sector(22, 55.5, PAPER, -22, 202)
    c.sector(23, 55.5, blue, 202, 338)
    c.arc("MOO-MOO", 42, PAPER, size=15, font=KNEW, span=125)
    c.arc("MILK", 27, PAPER, size=13, font=KNEW, span=100)
    c.arc("BEST BY", 27, blue, 90, size=10, span=110)
    c.arc("PROCESSED MILK", 39, blue, 90, size=13, font=KNEW, span=100)
    c.arc("FAT 3.9% • 130°C 2 SEC • " + SOLIDS, 50, red, 90, size=10, span=195)
    c.circle(20, blue, 2, (64, 65))


def fresh(c):
    green, pale = (136, 192, 64), (144, 176, 88)
    c.sector(49.5, 59, PAPER)
    c.sector(19, 47, green, 138, 402)
    c.sector(19, 34, green, 40, 140)
    c.sector(30, 49, PAPER, 46, 134)
    c.arc("FRESH-SQUEEZED", 33, PAPER, size=13, font=KNEW, span=250)
    c.arc("BEST BY", 25, PAPER, 90, size=9, span=110)
    c.arc("PROCESSED", 37, green, 90, size=11, font=KNEW, span=75)
    c.arc("MILK", 49, green, 90, size=12, font=KNEW, span=50)
    c.arc(FAT, 53.5, pale, size=8, span=170)
    c.arc("TANIGAWA", 53.5, pale, 180, size=9, span=75)
    c.arc("SOLIDS 8.2%", 53.5, pale, 0, size=9, span=75)


def meteor(c):
    blue, navy = (88, 56, 184), (32, 16, 80)
    c.rect(10, 48, 119, 80, blue)
    c.keep(47, 46, 81, 80, r=16.5)
    c.rect(42, 81, 90, 109, PAPER)
    c.text(29, 64, "METEOR", 13, PAPER, 34)
    c.text(99, 64, "MILK", 15, PAPER, 32)
    c.text(65, 89, "MILK", 16, navy)
    c.text(65, 103, "RAW MILK 100%", 10, navy, 50, FIRA)


def bumpy(c):
    navy, beige = (64, 56, 160), (232, 208, 176)
    c.sector(47.5, 59, PAPER, 160, 380)
    c.sector(22, 57, PAPER, 30, 150)
    for a in range(34, 150, 10):
        c.sector(22, 57, beige, a, a + 3)
    c.sector(20, 46, navy, 180, 360)
    c.arc("BUMPY MILK", 33, PAPER, size=14, font=KNEW, span=165)
    c.arc("BEST BY", 30, navy, 90, size=10, span=110)
    c.arc("PROCESSED MILK", 46, navy, 90, size=13, font=KNEW, span=105)
    c.arc(FAT + " • " + SOLIDS, 52, navy, size=9, span=215)


def powerful(c):
    pink, navy, red = (232, 120, 128), (56, 40, 72), (224, 96, 96)
    c.sector(20, 58, PAPER, -20, 200)
    c.sector(21, 51, pink, 210, 330)
    c.arc("POWERFUL", 36, navy, size=14, font=KNEW, span=98)
    c.arc("BEST BY", 27, navy, 90, size=10, span=110)
    c.arc("PROCESSED MILK", 39, navy, 90, size=13, font=KNEW, span=100)
    c.arc("FAT 3.9% • 130°C 2 SEC • " + SOLIDS, 51, red, 90, size=10, span=195)


def space(c):
    blue, deep, pale, rose = (80, 112, 168), (72, 96, 152), (224, 136, 128), (216, 120, 120)
    c.sector(45, 59, PAPER, 197, 343)
    c.sector(42, 59, PAPER, 17, 163)
    c.rect(5, 76, 40, 85, PAPER)
    c.rect(88, 76, 123, 85, PAPER)
    c.disc(42, blue)
    c.rect(5, 49, 123, 78, blue)
    c.keep(44, 44, 87, 85)
    c.keep(43, 84, 87, 100)
    c.text(25, 64, "SPACE", 14, PAPER, 36)
    c.text(104, 64, "MILK", 15, PAPER, 34)
    c.text(64, 34, "PROCESSED", 9, PAPER, 44)
    c.ring(pale, span=136)


def ultra(c):
    brown, cream, green = (80, 40, 8), (244, 238, 232), (72, 160, 80)
    c.sector(29, 58.5, cream, 180, 360)
    c.disc(29, brown)
    c.sector(0, 59.5, brown, 0, 180, (64, 65))
    c.text(68, 26, "MILK", 13, green)
    c.arc("FAT 3.9%", 50, brown, 222, size=10, span=72)
    c.arc("SOLIDS 8.2%", 50, brown, 320, size=10, span=68)
    c.text(65, 72, "ULTRA COFFEE", 15, cream, 98)
    c.text(65, 93, "MILK", 22, cream)
    c.arc("RAW MILK 100%", 52, cream, 90, size=10, span=80)


def genki(c):
    orange, pale = (232, 96, 32), (224, 144, 120)
    c.sector(45, 59, PAPER, 192, 348)
    c.sector(45, 59, PAPER, 12, 168)
    c.disc(36.5, orange, (64, 63))
    c.rect(36, 44, 94, 76, orange)
    c.rect(10, 59, 33, 71, orange)
    c.text(65, 39, "GENKI", 13, PAPER)
    c.text(65, 60, "MILK", 23, PAPER, 52)
    c.text(65, 78, "LACTIC DRINK", 9, PAPER, 46, FIRA)
    c.text(65, 88, "PROCESSED", 9, PAPER, 40, FIRA)
    c.text(22, 65, "FAT", 10, PAPER, font=FIRA)
    c.ring(pale, span=136)


def fruit(c):
    navy, purple, pale = (64, 56, 160), (144, 88, 184), (120, 112, 176)
    c.sector(32, 59, PAPER, 196, 344)
    c.sector(46, 59, PAPER, 150, 390)
    c.rect(39, 28, 90, 57, PAPER)
    c.sector(35.5, 52, purple, 20, 160, (64, 66))
    c.arc(FAT, 51, pale, size=9, span=140)
    c.arc(SOLIDS, 40, pale, size=9, span=115)
    c.arc("TANIGAWA", 52, pale, 180, size=9, span=56)
    c.arc("BEST BY", 52, pale, 0, size=8, span=50)
    c.text(64, 45, "MILK", 18, navy)
    c.arc("FRUIT MILK", 43.5, PAPER, 90, size=14, font=KNEW, span=115, c=(64, 66))


def mighty(c):
    navy, pale = (72, 88, 120), (224, 136, 128)
    c.sector(45.5, 59, PAPER)
    c.rect(19, 22, 111, 59, PAPER)
    c.rect(19, 59, 53, 66, PAPER)
    c.rect(82, 59, 111, 66, PAPER)
    c.text(65, 34, "ALL NATURAL", 11, navy, 52, FIRA)
    c.text(65, 50, "MIGHTY MILK", 16, navy, 82)
    c.ring(pale)


CAPS = [carefree, after_school, cozy, hello, apple, orange, nature, passion, strawberry, melon,
        moo, fresh, meteor, bumpy, powerful, space, ultra, genki, fruit, mighty]


def draw(arc):
    y, x = np.mgrid[0:128, 0:128] + 0.5
    for n, design in enumerate(CAPS, 1):
        tex = arc("milkcap").tex(f"asb_Item_gf{n:02d}")
        flat = arc(f"bustup_milkcap_{n:02d}").map(0)
        cap = Cap(tex.rgb())
        design(cap)
        changed = np.array(Image.fromarray((np.array(cap.im) != cap.raw).any(2).astype(np.uint8) * 255).resize((128, 128), Image.BOX))
        tex.put(0, 0, np.array(cap.im.resize((128, 128), Image.BOX)), (changed > 20) & (np.hypot(x - 64, y - 64) < 60))
        small = np.array(cap.im.resize((96, 96), Image.LANCZOS))
        yy, xx = np.mgrid[0:96, 0:96] + 0.5
        flat.put(16, 48, small, np.hypot(xx - 48, yy - 48) < 44)  # the whole face: the two pictures differ by a pixel here and there
