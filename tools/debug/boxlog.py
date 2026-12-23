"""Read the logs of tools/lua/boxlog.lua: which text landed where.

  boxlog.py LOG..        one line per text: renderer, x, y, right edge, text, log's folder
  boxlog.py --sum LOG..  one line per renderer and left edge: rows, widest right edge, how many texts, an example
"""
import collections
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gametext  # noqa: E402

LINE = re.compile(r"^.*?B f(\d+) (\w{8}) (-?\d+) (-?\d+) (-?\d+) (\w+)$", re.M)


def rows(paths):
    for p in map(Path, paths):
        for f, lr, x, y, right, raw in LINE.findall(p.read_text(encoding="utf-8", errors="replace")):
            yield lr, int(x), int(y), int(right), gametext.decode(bytes.fromhex(raw)), p.parent.name, int(f)


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    if args[0] == "--sum":
        groups = collections.defaultdict(list)
        for r in rows(args[1:]):
            groups[r[0], r[1]].append(r)
        for (lr, x), rs in sorted(groups.items()):
            ys = sorted({r[2] for r in rs})
            print(lr, x, "y", *ys[:8], "| right", max(r[3] for r in rs), "|", len(rs), "|", rs[0][4][:30], "|", rs[0][5], rs[0][6])
    else:
        for r in rows(args):
            print(*r, sep="\t")
