"""The staff roll: 25 blocks of 96 rows that scroll by as one strip, so it is drawn as one and cut again.

Names: given name first, Hepburn without macrons (D1, D2). No official list exists; the kanji allow other readings for many of them.
"""
import numpy as np

import draw as d

ROWS = ["credits", "credits_special"]
UNCHANGED = ("staffroll23:cell2", "staffroll24:cell2")  # the logos of noisycroak, Will and Konami

FONT, ROLE, NAME = "FiraSansCondensed-Medium.ttf", 14, 14
KONAMI = "Konami Digital Entertainment Co., Ltd."

# middle row of a block's first line in the strip, then its lines, 15 rows apart; the first one is the role
ROLL = [
    (7, "Planning, Characters and Setting", "Kenji Kokami"),
    (51, "Scenario Supervisor", "Kenji Terada"),
    (96, "Planning Assistance", "Kenichi Kataoka"),
    (141, "Production Support", "Kosuke Iwakura", "Takuya Hashimoto", "Minoru Tanokura"),
    (216, "Design Support", "Shiro Shinkuni", "Naoko Minegishi"),
    (276, "Sound Producer", "Ayumu Kashiwazaki"),
    (321, "Sound Director", "Nobuyuki Akena"),
    (366, "Theme Music Engineer", "Atsushi Sato"),
    (411, "Music Data", "Yuji Tanabe"),
    (456, "Sound Effect Data", "Tetsushi Takahashi"),
    (516, "Development Partner", "Will Co., Ltd."),
    (561, "Planning", "Satoshi Imamura", "Kazuhiro Takada", "Yoshikazu Takahashi", "Haruyuki Nishida"),
    (651, "Script", "Nobiko Fujinaga"),
    (696, "Programming", "Akira Ohashi", "Masayuki Kino", "Tsubasa Yamaguchi"),
    (771, "Design", "Takahito Tatezawa", "Shoichi Kawamura", "Hirotaka Nakayama", "Takayuki Takamura", "Keisuke Yonaha", "Gil-young Lee",
     "Yuka Kinoshita"),
    (906, "Sound Production Partner", "noisycroak Co., Ltd."),
    (936, None, "Hideki Sakamoto", "Tsuyoshi Yukawa"),
    (1011, "Package and Manual Design", "Noriko Yonedo", "Toru Murakami"),
    (1086, "Promotion", "Tomomi Yamamiya", "Yuka Yamashita", "Kanako Nakahara", "Makiko Ito", "Hirotsugu Ueno", "Yusuke Akaeda"),
    (1221, "Promotion Video Editing", "Kazuya Maruyama"),
    (1281, "Sales", "Taisuke Sugai", "Ken Takahashi"),
    (1356, "Debugging", "Kazuyuki Yamamoto", "Hiroyuki Warita"),
    (1431, "With the Cooperation of", "Mitsubishi Pencil Co., Ltd.", "Morinaga & Co., Ltd."),
    (1506, "Special Thanks", "Hayato Obana", "Katsuhiro Nakayama"),
    (1551, None, ("Junko Kono", "Masataka Kondo"), ("Tetsuhiro Imamura", "Akitsu Terashima"), ("Koji Kobayashi", "Miwa Matsuoka"),
     ("Takashi Numazawa", "Kensaku Jogo"), ("Yutaka Nishino", "Junichi Murakami"), ("Hidehiro Hirata", "Kenichiro Honda")),
    (1656, None, "Kanako Tsubaki"),
    (1686, None, "(Will Co., Ltd.)", "Mitsuo Hasunuma", "Kazuyuki Makishima", "Noriyuki Saeki", "Hiroshi Kurimoto"),
    (1806, "Director", "Kenji Kokami"),
    (1866, "Producer", "Masayuki Saruta"),
    (1926, "Product Managers", "Shinya Nakazato", "Yasushi Kawasaki", "Daisaburo Nakamura"),
    (2031, "Executive Producer", "Katsunori Okita"),
    (2331, "Production", KONAMI),
]


def line(p, x, middle, s):
    """White letters with a one-pixel blue edge; the palette runs from the blue (1) to white (15)."""
    y = middle - 10
    p.text((x, y), s, FONT, 1, size=NAME, outline=1, anchor="m", among=range(1, 16))
    p.text((x, y), s, FONT, 15, size=NAME, anchor="m", aa=True, among=range(1, 16))


def draw(arc):
    blocks = [arc(f"staffroll{n:02d}").cell(2, 0) for n in range(1, 26)]
    roll = d.Tiled("staff roll", np.zeros((96 * 25, 256), np.uint8), blocks[0].pal)
    for top, role, *names in ROLL:
        if role:
            line(roll, 128, top, f"< {role} >")
        for k, s in enumerate(names, 1):
            for x, one in zip((128,) if isinstance(s, str) else (74, 182), (s,) if isinstance(s, str) else s):
                line(roll, x, top + 15 * k, one)
    for n, p in enumerate(blocks):
        if n in (22, 23):
            continue
        part = roll.ix[n * 96:n * 96 + 96].copy()
        if n == 24:  # the copyright line below stays
            x, y = p.origin[0] + 128, p.origin[1] + 48
            part[y + 56:y + p.h, x:x + p.w] = p.old[56:]
        rows, cols = np.nonzero(part.any(1))[0], np.nonzero(part.any(0))[0]
        y0, y1, x0, x1 = rows[0] & ~7, rows[-1] + 1, cols[0] & ~7, cols[-1] + 1
        p.ix, p.origin, p.whole = part[y0:y1, x0:x1].copy(), (int(x0) - 128, int(y0) - 48), True

    strip = arc("staffroll_sp")  # title and "(C) HOUKAGO" in turn; the last cell ends with the company
    for c in range(6):
        p = strip.cell(2, c)
        if 0 < c < 5:
            p.grow(8, 0, 8, 0)
        middle = p.w // 2
        for y in range(0, p.h, 64):
            if c == 5 and y > 128:
                break
            if not p.ix[y:y + 16].any():
                continue
            p.fill((0, y, p.w, 16), 0)
            for x in (middle - 36, middle + 36) if y == 0 and c else (middle,):
                small(p, x, y, "Houkago Shounen", "helv8")
        if c == 5:
            p.fill((0, 272, p.w, 16), 0)
            small(p, middle, 272, KONAMI, "helv")


def small(p, x, y, s, font):
    p.text((x, y + 1), s, font, 15, anchor="m", shadow=1)
