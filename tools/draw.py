"""English lettering for text drawn as graphics. The build redraws the images of the dump, so no original art is in the repo.

One module per group, gfx/<group>.py:  ROWS = ["rows of docs/re/graphics.tsv", ..] and draw(arc), where arc("popup") is an
archive (data/popup_data_LZ.bin). Its pictures (names as in graphics.tsv):

    p = arc("popup").cell(9, 0)     sprite cell 0 of member 9; .map(3) a BG map; .tex("title") a texture (as seen, not upside down)
    p.ix     palette index of every pixel, [y, x], uint8 (maps and cells: palette row * 16 + color, color 0 = transparent)
    p.pal    256 x 3 rgb;  p.alpha  textures with alpha (else None);  p.w, p.h
    p.fill((x, y, w, h), index)                         flat fill
    p.inpaint((x, y, w, h), axis="y")                   blend between the pixels on both sides of the rect ("x": left and right)
    p.text((x, y), "Text", "helv", ink, ..)             letters; see text() for fonts, outline, anchor, width
    p.grow(left, top, right, bottom)                    a cell gets more room (transparent)
    p.near(rgb, row=None)                               index of the closest color

  draw.py list ARC                     the pictures of an archive with size and palette rows
  draw.py show ARC:cell9.0 [ZOOM]      one picture as PNG in work/gfx_out/, with the palette indices it uses
  draw.py sheet GROUP [ZOOM]           original and English side by side: work/gfx_out/GROUP.png
  draw.py copies                       write gfx/copies.txt (archives that store a drawn texture again; the build redraws them); after a new texture
  draw.py check [GROUP]                every row of docs/re/graphics.tsv is drawn by a group or listed in gfx/keep.tsv; GROUP: only its rows
"""
import importlib.util
import re
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gfx  # noqa: E402
import latin  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
GROUPS, FONTS, OUT = ROOT / "gfx", ROOT / "fonts", ROOT / "work/gfx_out"
COPIES = GROUPS / "copies.txt"
SHAPES = sorted(((w, h, shape, size) for (shape, size), (w, h) in gfx.OBJ.items()), key=lambda s: -s[0] * s[1])


class Picture:
    alpha = _usable = None

    def __init__(self, name, ix, pal):
        self.name, self.ix, self.pal, self.old = name, ix, pal, ix.copy()
        self.old_alpha, self.whole = None, False

    w = property(lambda self: self.ix.shape[1])
    h = property(lambda self: self.ix.shape[0])

    def changed(self):
        return self.ix.shape != self.old.shape or (self.ix != self.old).any() or \
            self.alpha is not None and (self.alpha != self.old_alpha).any()

    def rgb(self, old=False):
        ix = self.old if old else self.ix
        out = self.pal[ix].copy()
        alpha = self.old_alpha if old else self.alpha
        if alpha is not None:
            out[alpha == 0] = gfx.BACK
        return out

    def near(self, rgb, row=None, among=None):
        """Closest color; row = palette row of maps and cells; among = the indices allowed."""
        if among is None:
            among = range(row * 16 + 1, row * 16 + 16) if row is not None else self.usable()
        among = list(among)
        d = ((self.pal[among].astype(int) - np.array(rgb)) ** 2).sum(1)
        return among[int(d.argmin())]

    def usable(self):
        if self._usable is None:  # `old` never changes
            self._usable = np.unique(self.old).tolist()
        return self._usable

    def fill(self, rect, index, alpha=None):
        x, y, w, h = rect
        self.ix[y:y + h, x:x + w] = index
        if self.alpha is not None:
            self.alpha[y:y + h, x:x + w] = self.alpha.max() if alpha is None else alpha

    def inpaint(self, rect, axis="y", among=None):
        x, y, w, h = rect
        rgb = self.pal[self.ix].astype(float)
        if axis == "y":
            a, b = rgb[max(y - 1, 0), x:x + w][None], rgb[min(y + h, self.h - 1), x:x + w][None]
            t = ((np.arange(h) + 1) / (h + 1))[:, None, None]
        else:
            a, b = rgb[y:y + h, max(x - 1, 0)][:, None], rgb[y:y + h, min(x + w, self.w - 1)][:, None]
            t = ((np.arange(w) + 1) / (w + 1))[None, :, None]
        self.put(x, y, np.broadcast_to(a * (1 - t) + b * t, (h, w, 3)), np.ones((h, w), bool), among)

    def put(self, x, y, rgb, mask, among=None):
        """Colors to the closest indices where mask is set. A tile of a map or cell keeps to its own palette row."""
        rows = isinstance(self, Tiled) and among is None
        cache = {}
        for j, i in zip(*np.nonzero(mask)):
            yy, xx = y + j, x + i
            if not (0 <= yy < self.h and 0 <= xx < self.w):
                raise ValueError(f"{self.name}: drawing outside the picture at {xx},{yy} (size {self.w} x {self.h})")
            c = tuple(int(v) >> 2 for v in rgb[j, i])
            row = self.row_at(xx, yy) if rows else None
            if (c, row) not in cache:
                cache[c, row] = self.near([v * 4 + 2 for v in c], row, among)
            self.ix[yy, xx] = cache[c, row]
            if self.alpha is not None:
                self.alpha[yy, xx] = max(self.alpha[yy, xx], self.old_alpha.max())

    def text(self, xy, s, font="helv", ink=None, *, size=None, outline=None, thick=1, anchor="l", width=None, aa=False, track=0,
             among=None, angle=0, shadow=None):
        """Draw one line; returns its width in px. xy = left/middle/right (anchor l m r) and top of the capitals' line box.
        font: "helv" (pixel, 10 px, not scalable), "helvb" (its bold), "helv8" / "helvb8" (8 px) or a file name in fonts/ with size (px). ink, outline, shadow: index,
        or rgb (closest color). thick = outline px. width = most px: a TrueType line is condensed to it, a pixel line raises.
        track = px between letters. aa = smooth edges, blended to the colors in the picture. angle in degrees, counterclockwise."""
        m = mask(s, font, size, track, aa)
        if width and m.shape[1] > width - (2 * thick if outline is not None else 0):
            room = width - (2 * thick if outline is not None else 0)
            if font in PIXEL or not aa:
                raise ValueError(f"{self.name}: {s!r} is {m.shape[1]} px wide, room for {room}")
            m = np.array(Image.fromarray(m).resize((room, m.shape[0]), Image.LANCZOS))
        if angle:
            m = np.array(Image.fromarray(m).rotate(angle, Image.BICUBIC, expand=True))
            if not aa:
                m = (m > 127).astype(np.uint8) * 255
        wide = m.shape[1]
        x = xy[0] - {"l": 0, "m": wide // 2, "r": wide}[anchor]
        y = xy[1]
        if shadow is not None:
            self.ink(x + 1, y + 1, m, shadow, aa, among)
        if outline is not None:
            big = np.pad(m, thick)
            fat = np.zeros_like(big)
            for dy in range(-thick, thick + 1):
                for dx in range(-thick, thick + 1):
                    if dx * dx + dy * dy <= thick * thick + 1:
                        fat = np.maximum(fat, np.roll(big, (dy, dx), (0, 1)))
            self.ink(x - thick, y - thick, fat, outline, aa, among)
        self.ink(x, y, m, ink, aa, among)
        return wide

    def ink(self, x, y, m, color, aa=False, among=None):
        """Letters given as a coverage mask 0-255."""
        ys, xs = np.nonzero(m)
        if not len(ys):
            return
        m, x, y = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1], x + int(xs.min()), y + int(ys.min())
        h, w = m.shape
        if x < 0 or y < 0 or x + w > self.w or y + h > self.h:
            raise ValueError(f"{self.name}: letters at {x},{y} {w} x {h} leave the picture ({self.w} x {self.h})")
        if not aa:
            if isinstance(color, (int, np.integer)):
                self.ix[y:y + h, x:x + w][m > 127] = color
                if self.alpha is not None:
                    self.alpha[y:y + h, x:x + w][m > 127] = self.old_alpha.max()
                return
            self.put(x, y, np.broadcast_to(np.array(color, float), (h, w, 3)), m > 127, among)
            return
        rgb = self.pal[color] if isinstance(color, (int, np.integer)) else np.array(color)
        t = (m / 255.0)[..., None]
        under = self.pal[self.ix[y:y + h, x:x + w]].astype(float)
        self.put(x, y, under * (1 - t) + rgb * t, m > 24, among)


class Tiled(Picture):
    """A map or a sprite cell: 4-bit tiles, every 8 x 8 px of one palette row."""

    def row_at(self, x, y):
        """Palette row in use around a pixel."""
        a = self.ix[y & ~7:(y & ~7) + 8, x & ~7:(x & ~7) + 8]
        used = a[a & 15 > 0]
        if not len(used):
            used = self.old[self.old & 15 > 0]
        return int(np.bincount(used >> 4).argmax())


PIXEL = {"helv": "helvR10.bdf", "helvb": "helvB10.bdf", "helv8": "helvR08.bdf", "helvb8": "helvB08.bdf"}
_faces = {}


def bdf(name):
    if name == "helv":
        return latin.FONT
    if name not in _faces:
        _faces[name] = latin.load(FONTS / PIXEL[name])
    return _faces[name]


def mask(s, font, size, track, aa):
    """Coverage 0-255 of a line, cut to the advance widths, rows from the top of the line box."""
    if font in PIXEL:
        face, x, ink = bdf(font), 0, []
        for c in s:
            ink += [(x + a, y) for a, y in face[c][1]]
            x += face[c][0] + track
        m = np.zeros((16, max(x - track, max(a for a, _ in ink) + 1)), np.uint8)
        for a, y in ink:
            m[y, max(a, 0)] = 255
        return m
    if (font, size) not in _faces:
        _faces[font, size] = ImageFont.truetype(str(FONTS / font), size)
    face = _faces[font, size]
    up, down = face.getmetrics()
    wide = int(sum(face.getlength(c) + track for c in s)) + 2 * size
    im = Image.new("L", (wide, up + down + 4))
    d = ImageDraw.Draw(im)
    d.fontmode = "L" if aa else "1"
    if track:
        x = size // 2
        for c in s:
            d.text((x, 2), c, 255, face)
            x += face.getlength(c) + track
    else:
        d.text((size // 2, 2), s, 255, face)
    m = np.array(im)
    xs = np.nonzero(m.any(0))[0]
    return m[:, xs.min():xs.max() + 1]


class Cell(Tiled):
    origin = (0, 0)

    def grow(self, left=0, top=0, right=0, bottom=0):
        self.ix = np.pad(self.ix, ((top, bottom), (left, right)))
        self.origin = self.origin[0] - left, self.origin[1] - top
        self.whole = True

    def bar(self, parts, ink, y=2):
        """A key-help bar set again: parts = [(first and last column of the key's icon, "Label"), ..], from the first icon on."""
        icons = [self.old[:, a:b + 1] for a, b, _ in parts]
        words = [mask(s, "helv", None, 0, False) for _, _, s in parts]
        room = parts[0][0] + sum(i.shape[1] + 4 + m.shape[1] + 12 for i, m in zip(icons, words)) - 12
        self.ix = np.zeros((self.h, -(-room // 8) * 8), np.uint8)
        self.whole = True
        x = parts[0][0]
        for icon, m in zip(icons, words):
            self.ix[:, x:x + icon.shape[1]] = icon
            x += icon.shape[1] + 4
            self.ink(x, y, m, ink)
            x += m.shape[1] + 12

    def crop(self, x, y, w, h):
        self.ix = self.ix[y:y + h, x:x + w].copy()
        self.origin = self.origin[0] + x, self.origin[1] + y
        self.whole = True


class Archive:
    def __init__(self, name, raw):
        """raw = the unpacked file (layers.plain)."""
        self.name, self.payload = name, bytes(raw)
        self.ms = [bytes(m) for m in gfx.members(self.payload)]
        self.ks = [gfx.kind(m) for m in self.ms]
        self.ti = [i for i, k in enumerate(self.ks) if k == "tiles"]
        self.tiles = {i: gfx.tiles_np(self.ms[i]) for i in self.ti}
        self.pics, self.grown = {}, {}

    def pal_for(self, i):
        p = [j for j in range(i) if self.ks[j] == "pal"] or [j for j, k in enumerate(self.ks) if k == "pal"]
        return gfx.pal_rgb(self.ms[p[-1]])

    def tiles_of(self, i):
        """The tile member a map or cell set draws from, chosen as gfx.images does."""
        if self.ks[i] == "cells":
            return [t for t in self.ti if t < i][-1]
        top = int((np.frombuffer(self.ms[i], "<u2", offset=4) & 1023).max())
        order = [t for t in self.ti if t > i][:1] + [t for t in reversed(self.ti) if t < i] + self.ti
        return next((t for t in order if len(self.tiles[t]) > top), order[0])

    def map(self, i):
        if ("map", i) not in self.pics:
            d, t = self.ms[i], self.tiles_of(i)
            plain = np.repeat(np.arange(256, dtype=np.uint8)[:, None], 3, 1)
            ix = gfx.render_map(d, self.tiles[t], plain)[..., 0]
            self.pics["map", i] = Tiled(f"{self.name}:map{i}", ix, self.pal_for(t))
        return self.pics["map", i]

    def cell(self, i, c=0):
        if ("cell", i, c) not in self.pics:
            objs, t = gfx.cells(self.ms[i])[c], self.tiles_of(i)
            plain = np.repeat(np.arange(256, dtype=np.uint8)[:, None], 3, 1)
            p = Cell(f"{self.name}:cell{i}.{c}", gfx.render_cell(objs, self.tiles[t], plain)[..., 0], self.pal_for(t))
            p.origin = min(o[3] for o in objs), min(o[4] for o in objs)
            self.pics["cell", i, c] = p
        return self.pics["cell", i, c]

    def count(self, i):
        return len(gfx.cells(self.ms[i]))

    def tex(self, name):
        if ("tex", name) not in self.pics:
            at, fmt, w, h, pal, data = self.texture(name)
            if fmt == 3:
                ix = np.stack([data & 15, data >> 4], 1).reshape(h, w)
            elif fmt == 4:
                ix = data.reshape(h, w)
            elif fmt in (1, 6):
                bits = 5 if fmt == 1 else 3
                ix, alpha = (data & (1 << bits) - 1).reshape(h, w), (data >> bits).reshape(h, w)
            elif fmt == 7 and len(codes := np.unique(data[:w * h * 2].view("<u2"))) <= 256:  # direct color: its colors become a palette
                ix = np.searchsorted(codes, data[:w * h * 2].view("<u2")).reshape(h, w).astype(np.uint8)
                pal = np.zeros((256, 3), np.uint8)
                pal[:len(codes)] = gfx.rgb15(codes.tobytes())
            else:
                raise ValueError(f"texture format {fmt}: use its own code")
            p = Picture(f"{self.name}:{name}", ix[::-1].copy(), pal)
            if fmt in (1, 6):
                p.alpha = alpha[::-1].copy()
                p.old_alpha = p.alpha.copy()
            if fmt == 7:
                p.codes = codes
            self.pics["tex", name] = p
        return self.pics["tex", name]

    def texture(self, name):
        """(offset of the pixels in the payload, format, w, h, palette 256 x 3, pixels)"""
        b, want = self.payload, name.encode()
        pals = []
        for m in re.finditer(b"PLTO", b):
            i, nl = m.start(), struct.unpack_from("<I", b, m.start() + 12)[0]
            n = struct.unpack_from("<I", b, i + 16 + nl)[0]
            pals.append((i, b[i + 16:i + 16 + nl].split(b"\0")[0], gfx.rgb15(b[i + 24 + nl:i + 24 + nl + n])))
        for m in re.finditer(b"IMGO", b):
            i, nl = m.start(), struct.unpack_from("<I", b, m.start() + 12)[0]
            if b[i + 16:i + 16 + nl].split(b"\0")[0] != want:
                continue
            q = i + 16 + nl
            fmt, w, h, _, size = struct.unpack_from("<I2H2I", b, q)
            after = [p for p in pals if p[0] > i]
            pick = next((p for p in after if p[1] == want), after[0] if after else pals[-1])
            pal = np.zeros((256, 3), np.uint8)
            pal[:len(pick[2])] = pick[2][:256]
            return q + 24, fmt, w, h, pal, np.frombuffer(b, np.uint8, size, q + 24)
        raise KeyError(f"{self.name}: no texture {name}")

    def names(self):
        """Every picture: (name, kind, args)"""
        for i, k in enumerate(self.ks):
            if k == "map" and self.ti:
                yield f"map{i}", "map", (i,)
            elif k == "cells" and [t for t in self.ti if t < i]:
                for c, objs in enumerate(gfx.cells(self.ms[i])):
                    if objs:
                        yield f"cell{i}.{c}", "cell", (i, c)
        for _, name, _ in gfx.textures(self.payload):
            yield name.decode("ascii"), "tex", (name.decode("ascii"),)

    # ---- back into the archive

    def save(self):
        ms = list(self.ms)
        for t in self.ti:
            maps = [k[1] for k, p in self.pics.items() if k[0] == "map" and p.changed() and self.tiles_of(k[1]) == t]
            sets = {}
            for k, p in self.pics.items():
                if k[0] == "cell" and p.changed() and self.tiles_of(k[1]) == t:
                    sets.setdefault(k[1], {})[k[2]] = p
            if maps or sets:
                self.save_tiles(ms, t, maps, sets)
        payload = bytearray(gfx.pack(ms))
        for k, p in self.pics.items():
            if k[0] == "tex" and p.changed():
                self.save_texture(payload, k[1], p)
        return bytes(payload)

    def save_tiles(self, ms, t, maps, sets):
        tiles = [x.tobytes() for x in self.tiles[t]]
        old = len(tiles)

        def refs(map_skip=(), cell_skip={}):
            used = set()
            for i, k in enumerate(self.ks):
                if k == "map" and i not in map_skip and self.tiles_of(i) == t:
                    used |= set((np.frombuffer(self.ms[i], "<u2", offset=4) & 1023).tolist())
                elif k == "cells" and [x for x in self.ti if x < i] and self.tiles_of(i) == t:
                    for c, objs in enumerate(gfx.cells(self.ms[i])):
                        if c not in cell_skip.get(i, {}):
                            for a0, a1, a2, _, _ in objs:
                                w, h = gfx.OBJ.get((a0 >> 14, a1 >> 14), (1, 1))
                                used |= set(range(a2 & 1023, (a2 & 1023) + w * h))
            return used
        kept = refs(maps, sets)
        free = sorted(refs() - kept)  # only tiles that these pictures alone used
        blank = bytes(64)
        where = {}
        for n in sorted(kept):
            if n < old:
                where.setdefault((tiles[n],), n)

        def place(run):
            """Tile number of a run of tiles: one that is there already, freed ones, or new ones at the end."""
            if run in where:
                return where[run]
            n = len(run)
            for k in range(len(free) - n + 1):
                if free[k + n - 1] - free[k] == n - 1:
                    at = free[k]
                    del free[k:k + n]
                    break
            else:
                at = len(tiles)
                tiles.extend([blank] * n)
            tiles[at:at + n] = run
            where[run] = at
            for k, one in enumerate(run):
                where.setdefault((one,), at + k)
            return at

        for i, cells in sets.items():  # sprites first: they need runs
            table = gfx.cells(self.ms[i])
            for c, p in cells.items():
                table[c] = self.sprites(p, table[c][0], place)
            body, offs = b"", []
            for objs in table:
                offs.append(4 * len(table) + len(body))
                body += struct.pack("<H", len(objs)) + b"".join(struct.pack("<3H2h", *o) for o in objs)
                body += b"\0" * (-len(body) % 4)
            ms[i] = struct.pack(f"<I{len(table)}I", len(table), *offs) + body
        for i in maps:
            p, d = self.pics["map", i], self.ms[i]
            w, h = d[2], d[3]
            was = np.frombuffer(d, "<u2", offset=4).reshape(h, w)
            now = was.copy()
            for y in range(h):
                for x in range(w):
                    a = p.ix[y * 8:y * 8 + 8, x * 8:x * 8 + 8]
                    e = int(was[y, x])
                    if (a == p.old[y * 8:y * 8 + 8, x * 8:x * 8 + 8]).all() and e & 1023 in kept:
                        continue
                    row = one_row(a, e >> 12, p.name, x, y)
                    t8 = a & 15
                    for flip, v in ((0, t8), (0x400, t8[:, ::-1]), (0x800, t8[::-1]), (0xC00, t8[::-1, ::-1])):
                        if (v.tobytes(),) in where:
                            now[y, x] = where[(v.tobytes(),)] | flip | row << 12
                            break
                    else:
                        now[y, x] = place((t8.tobytes(),)) | row << 12
            ms[i] = d[:4] + now.tobytes()
        if len(tiles) > 1024:
            raise ValueError(f"{self.name}: member {t} needs {len(tiles)} tiles, the most is 1024")
        if len(tiles) > old:
            self.grown[t] = old, len(tiles)
        a = np.frombuffer(b"".join(tiles), np.uint8)
        ms[t] = struct.pack("<I", len(tiles) << 8) + (a[0::2] | a[1::2] << 4).tobytes()

    @staticmethod
    def sprites(p, first, place):
        """Cover a picture with sprites; attributes other than shape, place and tile come from its first original one."""
        h, w = -(-p.h // 8), -(-p.w // 8)
        ix = np.pad(p.ix, ((0, h * 8 - p.h), (0, w * 8 - p.w)))
        full = np.zeros((h, w), bool)
        row = np.zeros((h, w), int)
        for y in range(h):
            for x in range(w):
                a = ix[y * 8:y * 8 + 8, x * 8:x * 8 + 8]
                full[y, x] = (a & 15 > 0).any()
                row[y, x] = one_row(a, -1, p.name, x, y)
        out, todo = [], full.copy()
        for y in range(h):
            for x in range(w):
                while todo[y, x]:
                    best = None
                    for sw, sh, shape, size in SHAPES:
                        if x + sw > w or y + sh > h:
                            continue
                        area = np.s_[y:y + sh, x:x + sw]
                        rows = set(row[area][full[area]].tolist())
                        gain = int(todo[area].sum())
                        if len(rows) == 1 and gain * 4 >= sw * sh * 3 and (best is None or gain > best[0]):
                            best = gain, sw, sh, shape, size
                    _, sw, sh, shape, size = best
                    a = (ix[y * 8:(y + sh) * 8, x * 8:(x + sw) * 8] & 15).copy()
                    a[np.repeat(np.repeat(~todo[y:y + sh, x:x + sw], 8, 0), 8, 1)] = 0
                    run = tuple(v.tobytes() for v in a.reshape(sh, 8, sw, 8).transpose(0, 2, 1, 3).reshape(-1, 8, 8))
                    todo[y:y + sh, x:x + sw] = False
                    a0, a1, a2 = first[:3]
                    out.append((a0 & 0x3CFF | shape << 14, a1 & 0x0FFF | size << 14, place(run) | a2 & 0xC00 | int(row[y, x]) << 12,
                                p.origin[0] + x * 8, p.origin[1] + y * 8))
        return out or [first]

    def save_texture(self, payload, name, p):
        at, fmt, w, h, _, _ = self.texture(name)
        at += self.shift(payload)
        ix = p.ix[::-1]
        if ix.shape != (h, w):
            raise ValueError(f"{p.name}: a texture keeps its size")
        if fmt == 3:
            flat = ix.reshape(-1)
            data = flat[0::2] & 15 | flat[1::2] << 4
        elif fmt == 4:
            data = ix
        elif fmt == 7:
            data = np.frombuffer(p.codes[ix].astype("<u2").tobytes(), np.uint8)
        else:
            data = ix | p.alpha[::-1] << (5 if fmt == 1 else 3)
        payload[at:at + data.size] = data.astype(np.uint8).tobytes()

    def shift(self, payload):
        """Textures sit in members behind tiles that may have grown."""
        if len(payload) == len(gfx.pack(self.ms)):
            return 0
        raise ValueError(f"{self.name}: tiles and textures changed in one archive, not handled")


def one_row(a, default, name, x, y):
    rows = set((a[a & 15 > 0] >> 4).tolist())
    if len(rows) > 1:
        raise ValueError(f"{name}: tile {x},{y} mixes palette rows {sorted(rows)}")
    return rows.pop() if rows else default


def groups():
    return sorted(p.stem for p in GROUPS.glob("*.py"))


def module(group):
    spec = importlib.util.spec_from_file_location(f"gfx_{group}", GROUPS / f"{group}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def worker(read):
    global READ
    READ = read


def run_one(group):
    return run([group], READ)


def pool(read):
    return ProcessPoolExecutor(6, initializer=worker, initargs=(read,))


def run(names, read):
    """Draw these groups: {archive name: Archive}. read(file name) gives the unpacked file."""
    arcs = {}
    if len(names) > 1:  # side by side; every group starts from the original archive
        with pool(read) as ex:
            for g, part in zip(names, ex.map(run_one, names)):
                for name, a in part.items():
                    pics = arcs.setdefault(name, a).pics
                    for k, p in a.pics.items():
                        if k not in pics or p is not pics[k] and p.changed():
                            if k in pics and pics[k].changed():
                                raise ValueError(f"{p.name}: drawn by {g} and by a group before it")
                            pics[k] = p
        return arcs

    def arc(name):
        if name not in arcs:
            arcs[name] = Archive(name, read(f"{name}_data_LZ.bin"))
        return arcs[name]
    for g in names:
        module(g).draw(arc)
    return arcs


def files(read):
    """{file name: unpacked contents} of every archive with English lettering, for the build."""
    out, twins = {}, {}
    for name, a in run(groups(), read).items():
        new = a.save()
        for t, (old, now) in a.grown.items():
            print(f"{name}: tiles {t} grew from {old} to {now}")
        if new != a.payload:
            out[f"{name}_data_LZ.bin"] = new
        for (kind, *key), p in a.pics.items():
            if kind == "tex" and p.changed():
                at, *_, data = a.texture(*key)
                twins[data.tobytes()] = new[at:at + data.size]
    for f in [*out, *(f"{n}_data_LZ.bin" for n in COPIES.read_text().split())]:
        new = old = out.get(f) or read(f)
        for jp, en in twins.items():  # the game stores many textures again, in other archives or twice in one
            new = new.replace(jp, en)
        if new != old:
            out[f] = new
    return out


def copies(read, names):
    """Write gfx/copies.txt: the archives that hold a copy of a texture some group draws."""
    arcs = run(groups(), read)
    old = [a.texture(*k[1:])[-1].tobytes() for a in arcs.values() for k, p in a.pics.items() if k[0] == "tex" and p.changed()]
    drawn = {a.name for a in arcs.values() if any(p.changed() for p in a.pics.values())}  # `files` goes through these anyway
    found = [n for n in names if n not in drawn and any(t in b for b in [read(f"{n}_data_LZ.bin")] for t in old)]
    COPIES.write_text("\n".join(found) + "\n", encoding="utf-8", newline="\n")
    print(len(names), "archives,", len(found), "with copies:", *found)


def from_dump():
    import gametext
    return reader(gametext.ROM.read_bytes())


class reader:
    """reader(ROM image)(file name) = the unpacked file. Goes to worker processes as the image."""

    def __init__(self, orig):
        import ndspy.rom
        self.orig, self.rom = orig, ndspy.rom.NintendoDSRom(orig)

    def __reduce__(self):
        return reader, (self.orig,)

    def __call__(self, name):
        import layers
        return layers.plain(self.rom.getFileByName("data/" + name))


def survey():
    lines = (ROOT / "docs/re/graphics.tsv").read_text(encoding="utf-8").splitlines()[1:]
    return {r[0]: r for r in (line.split("\t") for line in lines if line)}


def check_one(g):
    """(problems, names of what was drawn) of one group"""
    arcs, bad = run_one(g), []
    for a in arcs.values():
        back = Archive(a.name, a.save())  # what the game will read shows exactly what was drawn
        for k, p in a.pics.items():
            q = getattr(back, k[0])(*k[1:])
            if p.changed() and not same(p, q):
                bad.append(f"{p.name}: comes back different from the archive")
    return bad, {f"{a.name}:{k[0]}{k[1]}" if k[0] != "tex" else f"{a.name}:{k[1]}" for a in arcs.values()
                 for k, p in a.pics.items() if p.changed()}


def check(read, only=None):
    rows, bad, done = survey(), [], {}
    keep = GROUPS / "keep.tsv"
    kept = dict(line.split("\t") for line in keep.read_text(encoding="utf-8").splitlines() if line) if keep.exists() else {}
    names = [only] if only else groups()
    with pool(read) as ex:
        results = list(ex.map(check_one, names))
    for g, (wrong, drawn) in zip(names, results):
        m = module(g)
        bad += wrong
        for r in m.ROWS:
            if r not in rows:
                bad.append(f"{g}: no row {r} in the survey")
                continue
            done[r] = g
            sources = rows[r][3].split(" ")
            bad += [f"{r}: {s} not drawn" for s in sources if s not in drawn and s not in getattr(m, "UNCHANGED", ())]
            if not drawn & set(sources):
                bad.append(f"{r}: nothing drawn, so it belongs in gfx/keep.tsv with a reason, not in ROWS of {g}")
    if not only:
        bad += [f"{r}: not drawn by any group" for r, row in rows.items() if r not in done and r not in kept and row[1] != "dead"]
    print(*bad, f"{len(rows)} rows, {len(done)} drawn, {len(kept)} kept, {len(bad)} problems", sep="\n")
    return 1 if bad else 0


def same(p, q):
    a, b = p.rgb(), q.rgb()
    if a.shape != b.shape:  # a cell comes back without its empty border
        def cut(m):
            ink = (m != gfx.BACK).any(2)
            ys, xs = np.nonzero(ink)
            return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        a, b = cut(a), cut(b)
    return a.shape == b.shape and (a == b).all()


def png(a, zoom):
    return Image.fromarray(a).resize((a.shape[1] * zoom, a.shape[0] * zoom), Image.NEAREST)


def sheet(group, zoom, read):
    pics = [p for a in run([group], read).values() for p in a.pics.values() if p.changed()]
    x = y = tall = 0
    placed = []
    for p in pics:
        a, b = png(p.rgb(True), zoom), png(p.rgb(), zoom)
        w, h = max(a.width + b.width + 4, 7 * len(p.name)), max(a.height, b.height) + 14
        if x and x + w > 1500:
            x, y, tall = 0, y + tall + 6, 0
        placed.append((x, y, a, b, p.name))
        x, tall = x + w + 12, max(tall, h)
    im = Image.new("RGB", (max([1] + [q[0] + max(q[2].width + q[3].width + 4, 7 * len(q[4])) for q in placed]), y + tall + 1), (60, 90, 60))
    d = ImageDraw.Draw(im)
    for x, y, a, b, name in placed:
        d.text((x, y), name, (255, 255, 0))
        im.paste(a, (x, y + 13))
        im.paste(b, (x + a.width + 4, y + 13))
    OUT.mkdir(parents=True, exist_ok=True)
    im.save(OUT / f"{group}.png")
    print(OUT / f"{group}.png", im.size, len(pics), "pictures")


def main(argv):
    read = from_dump()
    zoom = int(argv[2]) if len(argv) > 2 else 2
    if argv[:1] == ["check"]:
        return check(read, *argv[1:2])
    if argv[:1] == ["copies"]:
        import gametext
        import ndspy.rom
        files = ndspy.rom.NintendoDSRom(gametext.ROM.read_bytes()).filenames["data"].files
        return copies(read, [f[:-len("_data_LZ.bin")] for f in files if f.endswith("_data_LZ.bin")])
    if argv[:1] == ["sheet"]:
        return sheet(argv[1], zoom, read)
    if argv[:1] == ["list"]:
        a = Archive(argv[1], read(f"{argv[1]}_data_LZ.bin"))
        for name, kind, args in a.names():
            p = getattr(a, kind)(*args)
            print(name, f"{p.w}x{p.h}", "alpha" if p.alpha is not None else "", sorted(set((np.unique(p.ix) >> 4).tolist())))
        return 0
    if argv[:1] == ["show"]:
        arc, name = argv[1].split(":")
        a = Archive(arc, read(f"{arc}_data_LZ.bin"))
        kind, args = next((k, x) for n, k, x in a.names() if n == name)
        p = getattr(a, kind)(*args)
        OUT.mkdir(parents=True, exist_ok=True)
        png(p.rgb(), zoom).save(OUT / "show.png")
        n = np.bincount(p.ix.reshape(-1), minlength=256)
        print(OUT / "show.png", f"{p.w}x{p.h}", *(f"{i}:{tuple(int(v) for v in p.pal[i])}x{n[i]}" for i in np.argsort(-n)[:24] if n[i]))
        return 0
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
