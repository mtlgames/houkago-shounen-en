"""List NUL-terminated ASCII / Shift-JIS strings: sjisstr.py FILE.. [--jp] [--min N] [--base HEX]

--jp keeps only strings holding at least one double-byte character. --base adds a load address to the offsets.
"""
import argparse
import re

# printable ASCII, half-width kana, or a Shift-JIS pair
RUN = re.compile(rb"(?:[\t\n\r\x20-\x7e\xa1-\xdf]|[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc])+\x00")


def strings(b, jp=False, least=4):
    for m in RUN.finditer(b):
        raw = m.group()[:-1]
        if len(raw) < least:
            continue
        try:
            s = raw.decode("cp932")
        except UnicodeDecodeError:
            continue
        if jp and not re.search(r"[\u3000-\u30ff\u4e00-\u9fff\uff01-\uff5e]", s):
            continue
        yield m.start(), s


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--jp", action="store_true")
    ap.add_argument("--min", type=int, default=4)
    ap.add_argument("--base", type=lambda x: int(x, 16), default=0)
    a = ap.parse_args()
    for f in a.files:
        for off, s in strings(open(f, "rb").read(), a.jp, a.min):
            print(f"{f.replace(chr(92), '/').split('/')[-1]}\t{off + a.base:08x}\t{s!r}")
