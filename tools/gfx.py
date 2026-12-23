"""2D and texture images of the decrypted archives (docs/re/graphics-format.md).

`gfx.py dump ARC_DIR OUT_DIR` renders every BG map, sprite-cell set and 3D texture to PNG, one file per distinct image,
and writes OUT_DIR/index.tsv (png, kind, size, first source, number of copies, all sources).
A source is archive:kind+member (or :t<offset>=<name> for a texture).
"""
import hashlib
import re
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

OBJ = {  # (shape, size) -> width, height in tiles
    (0, 0): (1, 1), (0, 1): (2, 2), (0, 2): (4, 4), (0, 3): (8, 8),
    (1, 0): (2, 1), (1, 1): (4, 1), (1, 2): (4, 2), (1, 3): (8, 4),
    (2, 0): (1, 2), (2, 1): (1, 4), (2, 2): (2, 4), (2, 3): (4, 8),
}
BACK = (255, 0, 255)  # index 0 / transparent


def members(b):
    n = struct.unpack_from("<I", b)[0]
    return [b[4 + o: 4 + o + s] for o, s in (struct.unpack_from("<2I", b, 4 + i * 8) for i in range(n))]


def pack(ms):
    """Inverse of members(): each member is zero-padded to 4 bytes, the size in the table is the unpadded one."""
    table, body = struct.pack("<I", len(ms)), b""
    for m in ms:
        table += struct.pack("<2I", 8 * len(ms) + len(body), len(m))
        body += m + b"\0" * (-len(m) % 4)
    return table + body


def kind(d):
    z = len(d)
    if d[:4] == b"HBDF":
        return "hbdf"
    if d[:4] == b"TEXS":
        return "texs"
    size, hi = struct.unpack_from("<2H", d)
    if size == z - 4 and d[2] * d[3] * 2 == size:
        return "map"
    if size == z - 4 and hi * 2 == size:
        return "pal"
    if d[0] == 0 and struct.unpack_from("<I", d)[0] >> 8 == (z - 4) / 32:
        return "tiles"
    if z >= 8 and struct.unpack_from("<I", d, 4)[0] == struct.unpack_from("<I", d)[0] * 4:
        return "cells" if cells(d) is not None else "anim"
    return "?"


def cells(d):
    """List of OBJ lists, or None when the table is not a cell table. OBJ = attr0, attr1, attr2, x, y."""
    n = struct.unpack_from("<I", d)[0]
    d = d[4:]  # offsets count from after the entry count
    offs = struct.unpack_from(f"<{n}I", d)
    out = []
    for o, nxt in zip(offs, offs[1:] + (len(d),)):
        if o + 2 > len(d):
            return None
        cnt = struct.unpack_from("<H", d, o)[0]
        if not o + 2 + cnt * 10 <= nxt <= o + 4 + cnt * 10:
            return None
        out.append([struct.unpack_from("<3H2h", d, o + 2 + k * 10) for k in range(cnt)])
    return out


def tiles_np(d):
    a = np.frombuffer(d, np.uint8, offset=4)
    p = np.empty(a.size * 2, np.uint8)
    p[0::2], p[1::2] = a & 15, a >> 4
    return p.reshape(-1, 8, 8)


def rgb15(raw):
    v = np.frombuffer(raw, "<u2").astype(np.uint16)
    return np.stack([(v & 31), v >> 5 & 31, v >> 10 & 31], 1).astype(np.uint8) * 8


def pal_rgb(d):
    c = rgb15(d[4:])
    full = np.zeros((256, 3), np.uint8)
    full[: len(c)] = c
    full[::16] = BACK
    return full


def render_map(d, tiles, pal):
    w, h = d[2], d[3]
    m = np.frombuffer(d, "<u2", offset=4).reshape(h, w)
    img = np.zeros((h * 8, w * 8), np.uint8)
    for y in range(h):
        for x in range(w):
            e = int(m[y, x])
            if e & 1023 >= len(tiles):
                continue
            t = tiles[e & 1023]
            t = t[:, ::-1] if e & 0x400 else t
            t = t[::-1] if e & 0x800 else t
            img[y * 8:y * 8 + 8, x * 8:x * 8 + 8] = t + (e >> 12) * 16 * (t > 0)
    return pal[img]


def render_cell(objs, tiles, pal):
    boxes = [(x, y, *OBJ.get((a0 >> 14, a1 >> 14), (1, 1))) for a0, a1, _, x, y in objs]
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    x1 = max(b[0] + b[2] * 8 for b in boxes)
    y1 = max(b[1] + b[3] * 8 for b in boxes)
    if x1 - x0 > 600 or y1 - y0 > 600:
        return None
    img = np.zeros((y1 - y0, x1 - x0), np.uint8)
    for (a0, a1, a2, _, _), (x, y, w, h) in reversed(list(zip(objs, boxes))):
        base = a2 & 1023
        if base + w * h > len(tiles):
            continue
        t = tiles[base:base + w * h].reshape(h, w, 8, 8).transpose(0, 2, 1, 3).reshape(h * 8, w * 8)
        if not a0 & 0x100:
            t = t[:, ::-1] if a1 & 0x1000 else t
            t = t[::-1] if a1 & 0x2000 else t
        part = img[y - y0:y - y0 + h * 8, x - x0:x - x0 + w * 8]
        np.copyto(part, t + (a2 >> 12) * 16, where=t > 0)
    return pal[img]


def textures(b):
    """(offset, name, rgb) of every IMGO; palette = the PLTO of the same name after it, else the next one."""
    pals = []
    for m in re.finditer(b"PLTO", b):
        i = m.start()
        nl = struct.unpack_from("<I", b, i + 12)[0]
        name = b[i + 16:i + 16 + nl].split(b"\0")[0]
        n = struct.unpack_from("<I", b, i + 16 + nl)[0]
        pals.append((i, name, rgb15(b[i + 24 + nl:i + 24 + nl + n])))
    for m in re.finditer(b"IMGO", b):
        i = m.start()
        nl = struct.unpack_from("<I", b, i + 12)[0]
        name = b[i + 16:i + 16 + nl].split(b"\0")[0]
        q = i + 16 + nl
        fmt, w, h, par, size = struct.unpack_from("<I2H2I", b, q)
        data = np.frombuffer(b, np.uint8, size, q + 24)
        if fmt == 7:
            c = rgb15(data.tobytes())
            yield i, name, c.reshape(h, w, 3)
            continue
        after = [p for p in pals if p[0] > i]
        pick = next((p for p in after if p[1] == name), after[0] if after else pals[-1] if pals else None)
        if pick is None:
            continue
        pal = np.zeros((256, 3), np.uint8)
        pal[: len(pick[2])] = pick[2][:256]
        if fmt == 3:
            ix = np.empty(size * 2, np.uint8)
            ix[0::2], ix[1::2] = data & 15, data >> 4
        elif fmt == 4:
            ix = data
        elif fmt == 1:
            ix = data & 31
        elif fmt == 6:
            ix = data & 7
        else:
            raise ValueError(f"texture format {fmt}")
        c = pal[ix].reshape(h, w, 3).copy()
        alpha = {1: data >> 5, 6: data >> 3}.get(fmt)
        zero = (alpha == 0) if alpha is not None else (ix == 0 if par >> 29 & 1 else None)
        if zero is not None:
            c[zero.reshape(h, w)] = BACK
        yield i, name, c


def images(path):
    """(kind, source, rgb array) for every image of one archive."""
    b = path.read_bytes()
    ms = members(b)
    ks = [kind(m) for m in ms]
    ti = [i for i, k in enumerate(ks) if k == "tiles"]
    decoded = {i: tiles_np(ms[i]) for i in ti}

    def pal_for(i):
        p = [j for j in range(i) if ks[j] == "pal"] or [j for j, k in enumerate(ks) if k == "pal"]
        return pal_rgb(ms[p[-1]]) if p else np.repeat(np.arange(256, dtype=np.uint8)[:, None] * 16, 3, 1)

    for i, k in enumerate(ks):
        if k == "map" and ti:
            top = int((np.frombuffer(ms[i], "<u2", offset=4) & 1023).max())
            order = [t for t in ti if t > i][:1] + [t for t in reversed(ti) if t < i] + ti
            t = next((t for t in order if len(decoded[t]) > top), order[0])
            yield "map", f"{path.stem}:map{i}", render_map(ms[i], decoded[t], pal_for(t))
        elif k == "cells":
            prev = [t for t in ti if t < i]
            if not prev:
                continue
            for c, objs in enumerate(cells(ms[i])):
                if objs:
                    im = render_cell(objs, decoded[prev[-1]], pal_for(prev[-1]))
                    if im is not None:
                        yield "cell", f"{path.stem}:cell{i}.{c}", im
    for off, name, im in textures(b):
        yield "tex", f"{path.stem}:t{off:x}={name.decode('ascii', 'replace')}", im


def _work(path):
    return [(k, s, im.shape, hashlib.sha1(im.tobytes() + str(im.shape).encode()).hexdigest(), im) for k, s, im in images(path)]


def dump(src, dst):
    dst.mkdir(parents=True, exist_ok=True)
    seen = {}
    with ProcessPoolExecutor(6) as ex:
        for rows in ex.map(_work, sorted(src.glob("*.bin")), chunksize=8):
            for k, s, shape, sha, im in rows:
                if sha in seen:
                    seen[sha][4].append(s)
                    continue
                png = f"{len(seen):05d}.png"
                seen[sha] = (png, k, shape[1], shape[0], [s])
                Image.fromarray(im).save(dst / png)
    with open(dst / "index.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("png\tkind\tw\th\tcopies\tsources\n")
        for png, k, w, h, src_ in seen.values():
            f.write(f"{png}\t{k}\t{w}\t{h}\t{len(src_)}\t{' '.join(src_)}\n")
    print(len(seen), "distinct images")


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] != "dump":
        sys.exit(__doc__)
    dump(Path(sys.argv[2]), Path(sys.argv[3]))
