"""Nintendo BIOS LZ10 (type 0x10), the only compression in this game.

decompress() returns (data, bytes consumed). Run `bioslz.py SRC_DIR OUT_DIR` to unpack a folder in parallel;
files that are not LZ10 are stored plain and copied as they are.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path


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
