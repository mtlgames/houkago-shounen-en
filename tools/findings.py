"""Reviewers' findings as fix rows: findings.py OUT REPORT.md .. [--only Critical,Important,Minor]

Bullets `- ID - .. - EN: `text`` that name one line and pass every check go to work/tl/OUT.tsv (for batches.py fix), as `old => new` to
work/tl/OUT.new.txt for reading; every other bullet, with the reason, to work/tl/OUT.rest.txt.
"""
import re
import sys
from pathlib import Path

import batches as b

ID = re.compile(r"(?:S_\w+(?:\.ws)?|ovl\d|arm9|speakers):[0-9a-f]+")


def main(args):
    only = {"Critical", "Important", "Minor"}
    if "--only" in args:
        i = args.index("--only")
        only = set(args[i + 1].split(","))
        del args[i:i + 2]
    out, idx, terms = b.TL / args[0], b.index(), b.glossary()
    rows, rest, count = {}, [], {}
    for p in map(Path, args[1:]):
        parts = re.split(r"(?m)^#### (Critical|Important|Minor)[^\n]*\n", p.read_text(encoding="utf-8").split("### Assessment")[0])
        for grade, body in zip(parts[1::2], parts[2::2]):
            for item in re.split(r"(?m)^\s*[-*] ", body)[1:]:
                item = item.strip().replace("\n", " ")
                if grade not in only or re.match(r"`?none", item, re.I):
                    continue
                count[grade] = count.get(grade, 0) + 1
                ids = [i for i in ID.findall(item.split(" - ")[0]) if i in idx]
                en = re.search(r"EN: *(`[^`]+`|[^`]+$)", item)
                why = "no single id" if len(ids) != 1 else "no English" if not en else "second finding on this line" if ids[0] in rows else ""
                if not why:
                    text = en[1].strip().strip("`")
                    why = "; ".join(b.problems(idx[ids[0]], b.cook(idx[ids[0]], text), terms))[:200]
                if why:
                    rest.append(f"[{p.stem[:12]} {grade}] {why}: {item}")
                else:
                    rows[ids[0]] = text
    out.with_suffix(".tsv").write_text("".join(f"{i}\t{en}\n" for i, en in rows.items()), encoding="utf-8", newline="\n")
    out.with_suffix(".new.txt").write_text("".join(
        f"{i} | {b.short(idx[i]['jp'])} | {b.flat(b.shown(idx[i], idx))} => {en}\n" for i, en in rows.items()), encoding="utf-8")
    out.with_suffix(".rest.txt").write_text("\n".join(rest) + "\n", encoding="utf-8")
    print(count, len(rows), "rows,", len(rest), "to read by hand")


if __name__ == "__main__":
    main(sys.argv[1:])
