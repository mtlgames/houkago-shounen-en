"""WDFF: the encrypted wrapper of every *_data_LZ.bin (inside the LZ10 layer).

  0x00 "WDFF"   0x04 u32 payload size   0x08 u32 1 = encrypted   0x0C u32 0   0x10 payload
  payload byte i ^= (KEY[i % 14] + i) & 0xFF      (arm9 0x02006744; the key's NUL is used too)

`wdff.py SRC_DIR OUT_DIR` decrypts every WDFF file of a folder.
"""
import struct
import sys
from pathlib import Path

KEY = b"WILL CO.,LTD.\0"
PERIOD = 14 * 128  # lcm(14, 256)
STREAM = bytes((KEY[i % 14] + i) & 0xFF for i in range(PERIOD))


def crypt(payload):
    n = len(payload)
    ks = (STREAM * (n // PERIOD + 1))[:n]
    return (int.from_bytes(payload, "little") ^ int.from_bytes(ks, "little")).to_bytes(n, "little")


def unwrap(b):
    magic, size, enc, zero = struct.unpack_from("<4s3I", b)
    if magic != b"WDFF" or enc != 1 or zero or size != len(b) - 16:
        raise ValueError(f"unexpected WDFF header {b[:16].hex()} for {len(b)} bytes")
    return crypt(b[16:])


def wrap(payload):
    return struct.pack("<4s3I", b"WDFF", len(payload), 1, 0) + crypt(payload)


if __name__ == "__main__":
    src, dst = map(Path, sys.argv[1:3])
    dst.mkdir(parents=True, exist_ok=True)
    n = 0
    for f in sorted(src.glob("*.bin")):
        b = f.read_bytes()
        if b[:4] != b"WDFF":
            print("not WDFF:", f.name)
            continue
        p = unwrap(b)
        assert wrap(p) == b, f.name
        (dst / f.name.replace("_data_LZ", "")).write_bytes(p)
        n += 1
    print(n, "decrypted")
