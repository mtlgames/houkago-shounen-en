"""Take a ROM file or code block out of its layers (LZ10, WDFF, backward LZ) and put it back the way the original was."""
import struct

import ndspy.codeCompression

import bioslz
import wdff


def is_wdff(raw):
    return raw[:1] == b"\x10" and raw[5:9] == b"WDFF"  # after the LZ10 header and flag byte; four literals


def plain(raw):
    """Contents of a data/ file. The files stored plain in the dump never start with 0x10."""
    data = bioslz.decompress(raw)[0] if raw[:1] == b"\x10" else raw
    return wdff.unwrap(data) if is_wdff(raw) else data


def like(raw, data):
    """`data` packed in the same layers as `raw`, the original file it replaces."""
    if is_wdff(raw):
        data = wdff.wrap(data)
    return bioslz.compress(data) if raw[:1] == b"\x10" else data


def compress_code(data, arm9=False):
    """ndspy's stream is Nintendo's; only the footer differs. Nintendo counts trailing literals as compressed, so the raw
    prefix it leaves is a multiple of 4."""
    out = ndspy.codeCompression.compress(data, arm9)
    word = struct.unpack_from("<I", out, len(out) - 8)[0]
    extra = (len(out) - (word & 0xFFFFFF)) % 4
    if extra:
        same = out[:-8] + struct.pack("<I", word + extra) + out[-4:]
        try:
            if ndspy.codeCompression.decompress(same) == data:
                return same
        except (RuntimeError, IndexError):
            pass  # the last flag byte has no bits left for them: ndspy's footer is the valid one
    return out


def pack_arm9(data, post, ram=0x02000000):
    """Compressed ARM9 with its end address in the module parameters (their offset is in the 2106C0DE footer)."""
    out = bytearray(compress_code(data, True))
    struct.pack_into("<I", out, struct.unpack_from("<I", post, 4)[0] + 0x14, ram + len(out))
    return bytes(out)
