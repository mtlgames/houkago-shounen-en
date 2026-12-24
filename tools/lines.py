"""Look lines up: lines.py ID[+N] .. | =REGEX .. (searched in the Japanese and the English). ID+3 also prints 3 lines around it."""
import re
import sys

import batches as b

sys.stdout.reconfigure(encoding="utf-8")
idx = b.index()
order = list(idx)


def show(i, mark=""):
    e = idx[i]
    print(f"{mark}{i} {b.short(e.get('speaker', ''))} | {b.flat(e['jp'])} | {b.flat(b.shown(e, idx))}" + (f"   (same as {e['same']})" if e.get("same") and not e.get("en") else ""))


for a in sys.argv[1:]:
    if a.startswith("="):
        for i, e in idx.items():
            if re.search(a[1:], f"{e['jp']}\n{e.get('en', '')}"):
                show(i)
        continue
    i, _, n = a.partition("+")
    at, n = order.index(i), int(n or 0)
    for j in range(max(0, at - n), min(len(order), at + n + 1)):
        show(order[j], ">> " if n and j == at else "")
