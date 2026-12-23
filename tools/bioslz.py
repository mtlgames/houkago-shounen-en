"""Nintendo BIOS LZ10 (type 0x10), the only compression in this game.

decompress() returns (data, bytes consumed). Run `bioslz.py SRC_DIR OUT_DIR` to unpack a folder in parallel;
files that are not LZ10 are stored plain and copied as they are.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np


def decompress(b):
    if b[0] != 0x10:
        raise ValueError(f"not LZ10: {b[0]:02x}")
    size = int.from_bytes(b[1:4], "little")
    p = 4
    out = bytearray()
    while len(out) < size:
        flags = b[p]
        p += 1
        for bit in (128, 64, 32, 16, 8, 4, 2, 1):
            if len(out) >= size:
                break
            if flags & bit:
                n = min((b[p] >> 4) + 3, size - len(out))
                d = ((b[p] & 15) << 8 | b[p + 1]) + 1
                p += 2
                if d > len(out):
                    raise ValueError("LZ10 distance before start")
                chunk = out[len(out) - d:len(out) - d + n]
                out += (chunk * (n // d + 1))[:n] if d < n else chunk
            else:
                out.append(b[p])
                p += 1
    return bytes(out), p


def _repeats(d):
    """One byte per position: 1 if its three bytes also start in the 4096 before it. Saves most of the window searches."""
    if len(d) < 3:
        return bytes(len(d))
    a = np.frombuffer(d, np.uint8).astype(np.uint32)
    three = a[:-2] | a[1:-1] << 8 | a[2:] << 16
    order = np.argsort(three, kind="stable")
    hit = (three[order[1:]] == three[order[:-1]]) & (np.diff(order) <= 4096)
    near = np.zeros(len(d), np.uint8)
    near[order[1:][hit]] = 1
    return near.tobytes()


def compress(d):
    """The game's own packer, byte for byte: longest match, the farthest one on a tie, distance 2 or more (VRAM-safe)."""
    n = len(d)
    if n >= 1 << 24:
        raise ValueError("LZ10 holds less than 16 MiB")
    out = bytearray(b"\x10" + n.to_bytes(3, "little"))
    find = d.find
    near = _repeats(d)
    i = 0
    while i < n:
        at = len(out)
        out.append(0)
        for bit in (128, 64, 32, 16, 8, 4, 2, 1):
            if i >= n:
                break
            top = min(18, n - i)
            k = find(d[i:i + 3], max(0, i - 4096), i + 1) if near[i] else -1
            if k < 0:
                out.append(d[i])
                i += 1
                continue
            # the first place a longer match starts is never before the first place of a shorter one
            size = 3
            full = find(d[i:i + top], k, i - 2 + top)
            if full >= 0:
                k, size = full, top
            while size < top:
                if d[k + size] != d[i + size]:
                    longer = find(d[i:i + size + 1], k + 1, i - 1 + size)
                    if longer < 0:
                        break
                    k = longer
                size += 1
            out[at] |= bit
            out += ((size - 3) << 12 | (i - k - 1)).to_bytes(2, "big")
            i += size
    return bytes(out)


def _unpack(job):
    src, dst = job
    b = src.read_bytes()
    try:
        d, used = decompress(b)
        if len(b) - used > 3:
            raise ValueError(f"{len(b) - used} bytes left over")
    except (ValueError, IndexError) as e:
        dst.write_bytes(b)
        return f"{src.name}: {e}"
    dst.write_bytes(d)
    return None


if __name__ == "__main__":
    src, dst = map(Path, sys.argv[1:3])
    dst.mkdir(parents=True, exist_ok=True)
    jobs = [(f, dst / f.name) for f in sorted(src.iterdir()) if f.is_file()]
    with ProcessPoolExecutor(6) as ex:
        plain = [m for m in ex.map(_unpack, jobs, chunksize=16) if m]
    print(f"{len(jobs) - len(plain)} unpacked, {len(plain)} copied plain", *plain, sep="\n")
