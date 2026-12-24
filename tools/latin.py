"""Latin letters for the game's two-byte text: one code holds up to three proportional letters in a 12-px cell (docs/re/font.md).

The code of every cell is fixed: names typed by the player sit in save files as codes. Never reorder CELLS, only append.
"""
import re
from pathlib import Path

BDF = Path(__file__).resolve().parents[1] / "fonts" / "helvR10.bdf"
FIRST_LEAD, CODES, GLYPHS = 0xEB, 18 * 188, 3563  # lead bytes EB-FC; glyphs of the original font come first
CELL = 12  # px, both ways
PAIR = " ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz.,'"
LOWER = "abcdefghijklmnopqrstuvwxyz"
CELLS = [a + b for a in PAIR for b in PAIR] + [chr(c) for c in range(0x20, 0x7F)]
CELLS += [a + b for b in "!?-" for a in LOWER] + ["-" + a for a in LOWER]
CELLS += ["...", "..", "--", "! ", "? ", "!?", "!!", '" ', ' "', '."', ',"', '!"', '?"', '".', '",', ": ", "; ", ") ", " ("]
CELLS = list(dict.fromkeys(CELLS))
PLAIN = str.maketrans({"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"', "\u2026": "...", "\u2014": "--", "\u2013": "-"})


def load(path=BDF):
    """{letter: (advance, [(x, y)] ink, y = 0 the top row of the cell)}, printable ASCII only."""
    text = path.read_text(encoding="latin-1")
    ascent = int(re.search(r"^FONT_ASCENT (\d+)", text, re.M)[1])
    font = {}
    for m in re.finditer(r"^ENCODING (\d+)$.*?^DWIDTH (\d+).*?^BBX (\d+) (\d+) (-?\d+) (-?\d+)$.*?^BITMAP\n(.*?)^ENDCHAR", text, re.M | re.S):
        code, adv, w, h, left, low = map(int, m.groups()[:6])
        if 0x20 <= code < 0x7F:
            rows = [int(r, 16) << 32 - 4 * len(r) for r in m[7].split()]
            ink = [(left + x, ascent - low - h + y) for y, r in enumerate(rows) for x in range(w) if r >> 31 - x & 1]
            font[chr(code)] = adv, ink
    return font


FONT = {**load(), "`": (1, [])}  # no text uses a backtick: it is a 1-px space that lines up the shop's prices
FONT['"'] = (5, FONT['"'][1])  # BDF: 4, which glues it to the next letter


def width(cell):
    return sum(FONT[c][0] for c in cell)


def ink(cell):
    x, out = 0, []
    for c in cell:
        out += [(x + a, y) for a, y in FONT[c][1]]
        x += FONT[c][0]
    return out


USABLE = {c for c in CELLS if len(c) == 1 or width(c) <= CELL}  # a wider pair is written as two cells


def code(cell):
    i = CELLS.index(cell)
    trail = 0x40 + i % 188
    return bytes((FIRST_LEAD + i // 188, trail + (trail > 0x7E)))


ENCODE = {c: code(c) for c in USABLE}
DECODE = {b: c for c, b in ENCODE.items()}


def encode(text):
    """Printable ASCII to codes, in as few cells as it takes."""
    best = [(0, b"")]
    for i in range(1, len(text) + 1):
        best.append(min((best[i - n][0] + 1, best[i - n][1] + ENCODE[text[i - n:i]])
                        for n in (1, 2, 3) if n <= i and text[i - n:i] in ENCODE))
    return best[-1][1]


def glyphs():
    """The bitmaps of all cells, 18 bytes each, in the format of font12.char: 12 x 12 bits, lowest bit first."""
    out = bytearray()
    for cell in CELLS:
        bits = 0
        for x, y in ink(cell) if cell in USABLE else ():
            if not (0 <= x < CELL and 0 <= y < CELL):
                raise ValueError(f"{cell!r}: ink at {x},{y} is outside the cell")
            bits |= 1 << y * CELL + x
        out += bits.to_bytes(CELL * CELL // 8, "little")
    return bytes(out)


def widths():
    return bytes(width(c) if c in USABLE else CELL for c in CELLS).ljust(CODES, bytes([CELL]))


assert len(CELLS) <= CODES
