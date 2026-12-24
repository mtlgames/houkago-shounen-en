"""Does every text fit its box? Also the phase-5 gate: every box is measured, with a shot.

  fit.py            check the English in script/ against docs/boxes.tsv, then run the skill's boxes.py on all groups
  fit.py --groups   how many texts each group holds, with its longest Japanese line

docs/boxes.tsv has one row per group: group, wrap (px: this file checks the width), line_max in pixels, shot, lines,
characters (most letter cells, where the game copies the text into a buffer; - = no limit), note. `group` names the box a
text lands in: the `box` of story text, or the place of a code string by the table that points at it.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gametext  # noqa: E402
import latin  # noqa: E402
import skill  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BOXES, TEXT = ROOT / "docs/boxes.tsv", ROOT / "work/qa/boxes/text.tsv"

# ovl1 strings reached from a table: (first pointer, one past the last, group)
TABLES = [
    (0x020BEDC0, 0x020BEEC4, "memo"), (0x020BEF50, 0x020BEFA0, "menko"), (0x020BEFA0, 0x020BEFF0, "sweet"),
    (0x020BEFF0, 0x020BF040, "sweet_text"), (0x020BF040, 0x020BF090, "menko_text"), (0x020BF090, 0x020BF0E0, "car"),
    (0x020BF0E0, 0x020BF130, "cap"), (0x020BF130, 0x020BF180, "car_text"), (0x020BF180, 0x020BF1DC, "album"),
    (0x020BF1DC, 0x020BF238, "album_text"), (0x020BF29C, 0x020BF314, "item"), (0x020BF314, 0x020BF390, "item_text"),
    (0x020C3BE8, 0x020C3C98, "shop_row"), (0x020C3C98, 0x020C3CF0, "shop_name"), (0x020C42BC, 0x020C42D4, "song"),
]
# the other code strings: (module, first address, last address, group). None = never drawn, or a glyph the code indexes
RANGES = [
    ("arm9", 0x0204BD48, 0x0204BEA8, "friend"), ("arm9", 0x02050D60, 0x02050D60, "room"),
    ("arm9", 0x02050D54, 0x02055358, "place"),
    ("ovl1", 0x020B1DA7, 0x020B1DA7, "shopkeeper"), ("ovl1", 0x020BE398, 0x020BE3AC, "suffix"),
    ("ovl1", 0x020BE690, 0x020BE6A8, "clock_label"), ("ovl1", 0x020BECF0, 0x020BECF0, "clock_done"),
    ("ovl1", 0x020BED04, 0x020BED04, "no_items"), ("ovl1", 0x020BED18, 0x020BED48, "clock_help"),
    ("ovl1", 0x020BED50, 0x020BEDB8, None), ("ovl1", 0x020C2E88, 0x020C2E88, None),
    ("ovl1", 0x020C2F54, 0x020C3008, "prompt"), ("ovl1", 0x020C3024, 0x020C3024, "slot_class"),
    ("ovl1", 0x020C3030, 0x020C303C, "slot_date"), ("ovl1", 0x020C304C, 0x020C30B8, "prompt"),
    ("ovl1", 0x020C3CF0, 0x020C3DF0, "shop_name"), ("ovl1", 0x020C413C, 0x020C415C, "shop_ask"),
    ("ovl1", 0x020C4180, 0x020C421C, "shop_say"), ("ovl1", 0x020C43D0, 0x020C4488, "prompt"),
    ("ovl2", 0x020826DC, 0x020826E7, "slot_class"), ("ovl2", 0x0208271C, 0x0208274C, "hero"), ("ovl2", 0x02082780, 0x020827A4, None),
    ("ovl2", 0x02082920, 0x02082938, "clock_label"),
    ("ovl2", 0x02082948, 0x020829D4, "card"), ("ovl2", 0x02082A04, 0x02082A20, "file_help"), ("ovl2", 0x02082A40, 0x02082A40, "card_text"),
    ("ovl2", 0x02082A60, 0x02082A60, "file_help"), ("ovl2", 0x02082A84, 0x02082A84, "card_text"),
    ("ovl2", 0x02082AB4, 0x02082AB4, "file_help"), ("ovl2", 0x02082AE8, 0x02082C24, "card_text"),
    ("ovl2", 0x02082C70, 0x02082C70, "slot_class"), ("ovl2", 0x02082C7C, 0x02082C7C, "slot_date"), ("ovl2", 0x02082C8C, 0x02082C8C, "slot_new"),
    ("ovl2", 0x02082CA4, 0x02082CB4, "card_none"), ("ovl2", 0x02082CC8, 0x02082CDC, "prompt"), ("ovl2", 0x02082CF0, 0x02082CF0, "clock_done"), ("ovl2", 0x02082D04, 0x02082D04, None),
    ("ovl2", 0x02082D08, 0x02082E4C, "save_say"), ("ovl2", 0x02083784, 0x020837B8, "name_ask"), ("ovl2", 0x020837F4, 0x020837F4, None),
    ("ovl2", 0x020837F8, 0x02083808, "hero"), ("ovl2", 0x0208380C, 0x02083818, "prompt"), ("ovl2", 0x0208382C, 0x02083830, None),
    ("ovl6", 0x02079A9C, 0x02079A9C, None), ("ovl6", 0x02079AB0, 0x02079AD4, "prompt"), ("ovl6", 0x02079AE8, 0x0207A304, "friend"),
    ("ovl6", 0x0207A5DC, 0x0207A5E8, "prompt"), ("ovl6", 0x0207A5F4, 0x0207A5FC, None),
]

ROOM_KEYS = ("自分の部屋", "たつやの部屋")  # place names of the scripts that the ARM9 (0x0201AF84) swaps for a name + `room`


def group(stem, e, first_talk):
    """The box e is drawn in; None: not text that is drawn. first_talk = the minigame's address of the first remark."""
    if "box" in e:
        return e["box"]
    if set(e["jp"]) <= set("？　@"):
        return "unknown" if "？" in e["jp"] else None
    at = int(e["id"].split(":")[1], 16)
    if stem in ("ovl3", "ovl4", "ovl5"):
        return minigame(e, at, first_talk)
    ptr = [int(p, 16) for p in e.get("ptr", "").split()]
    for a, z, name in TABLES:
        if stem == "ovl1" and any(a <= p < z for p in ptr):
            return name
    for mod, a, z, name in RANGES:
        if mod == stem and a <= at <= z:
            return name
    raise ValueError(f"{e['id']}: no group for {e['jp']!r}")


def minigame(e, at, first_talk):
    jp = e["jp"]
    if at < first_talk:
        return "prompt"
    if jp == "っちゃん":
        return None
    if "@" in jp:
        return "car_text"
    if jp in CARS:
        return "car"
    return "game_help" if len(re.sub(r"c\d\d", "", jp)) > 9 else "game_say"


CARS = set()


def texts(script):
    """[(id, group, entry)] of every text that is drawn."""
    ptr = {int(p, 16): e["jp"] for e in script["ovl1"] for p in e.get("ptr", "").split()}
    CARS.update(jp for p, jp in ptr.items() if 0x020BEF50 <= p < 0x020BEFA0 or 0x020BF090 <= p < 0x020BF0E0)
    out = []
    for stem, entries in script.items():
        talk = int(entries[3]["id"].split(":")[1], 16) if stem in ("ovl3", "ovl4", "ovl5") else 0
        out += [(e["id"], g, e) for e in entries if (g := group(stem, e, talk))]
    return out


def drawn(text, names, code):
    """What a player sees of a stored text: [line]. names = {key of a !name! code: its value}."""
    if code:
        text = re.sub(r"c\*(\d\d)c", lambda m: names.get(int(m[1]), "ＮＮＮＮ"), text)
        text = re.sub(r"c\d\d|(?<![A-Za-z])c(?=[^\x00-\x7f])|(?<=[^\x00-\x7f])c|[{}]", "", text)
        text = text.replace("%s%s", "１２").replace("%s", "１２")  # a day is drawn as two strings of one digit
        return re.split(r"[@*]|\\n", text)
    text = re.sub(r"!(?:co|sp|se|na|nc|ng)\d\d|!wa\d{3}", "", text)
    return re.sub(r"!([^\x00-\x7f][^!]*)!", lambda m: names.get(m[1], "ＮＮＮＮ"), text).split(r"\n")


def names_of(script):
    """{key and number of each character: the name as drawn, with the longest suffix}"""
    out = {}
    for k, e in enumerate(script["arm9"][:23]):
        out[k] = e["en"] or e["jp"]
        out[e["jp"]] = out[k] + ("-chan" if e["en"] else "ちゃん")
    return out


# ovl1 0x020B2028: what speaker (row) puts behind the name (column) of each of the 23 characters. 0 and - nothing, 1 -kun,
# 2 -chan, 3 -san, 4 and 5 the short nickname. The game puts nothing behind a name on the name plate.
SUFFIX = """-0040000010522224200000 0-004000005500000000000 00-04000000000000200000 000-1511112222024200000 0000-000002200000000000
11141-51112222524200000 000000-0000000000000000 1111111-112233333300000 11111111-12222222200000 111411111-2222222200000
0114111111-552554200000 11141111115-52254200000 000400000155-5554200000 1111111111505-554200000 11141501112222-24200000
111111111122222-2200000 0004000000220000-000000 11141111112252554-00000 011111111102222222-0000 0114111111552222220-000
11111111112222222200-00 111111111122222222000-0 00000000000000000000000""".split()


def names_for(script):
    """{speaker, None for anyone: {key or number of a character: the name as that speaker says it}}"""
    longest = names_of(script)
    keys = [e["jp"] for e in script["arm9"][:23]]
    keys[2], keys[20], keys[22] = "かずゆき", "井上先生", "猫"
    end = ["", *(longest_en(script, a) for a in ("020be398", "020be39c", "020be3a4"))]
    nick = [n.decode("cp932") if e["en"] == "" else plain(n) for n, e in zip(gametext.nicknames(script), script["arm9"])]
    longest.update({k: longest[n] + end[2] for n, k in enumerate(keys)}, 夢="Astronauts", 時="12", 分="59", おまいり="100", 数="100", 数２="100")
    out = {None: longest}
    for s, key in enumerate(keys):
        out[f"!{key}!"] = said = dict(longest)
        for n, other in enumerate(keys):
            kind = 0 if SUFFIX[s][n] == "-" else int(SUFFIX[s][n])
            said[other] = nick[n] if kind > 3 else longest[n] + end[kind]
    out["plate"] = {**longest, **{k: longest[n] for n, k in enumerate(keys)}}
    out[None] = {**longest, **{n: out["!おさむ!"][k] for n, k in enumerate(keys)}}  # menus (c*NNc) say names as the hero does
    return out


def longest_en(script, address):
    e = next(e for e in script["ovl1"] if e["id"] == "ovl1:" + address)
    return e["en"] or e["jp"]


def plain(raw):
    """Codes of latin.py back to letters."""
    return "".join(latin.DECODE.get(raw[i:i + 2], "") for i in range(0, len(raw), 2))


def px(line):
    return sum(latin.FONT[c][0] if c in latin.FONT else 12 for c in line.translate(latin.PLAIN))


def cells(line, code=True):
    raw = gametext.english(line, gametext.RAW_CODE if code else gametext.RAW)
    return len(raw.rstrip(b"\0")) // 2


def boxes():
    rows = [r.split("\t") for r in BOXES.read_text(encoding="utf-8").splitlines() if r and not r.startswith("#")]
    return {r[0]: {"px": int(r[2]), "lines": int(r[4]), "cells": None if r[5] == "-" else int(r[5])} for r in rows}


def voice(names, e, g):
    """The names as they come out in this text. names = names_for()."""
    if g in ("speaker", "place"):
        return names["plate"]
    return names.get(e.get("speaker"), names[None])


def problems(rows, table, names, field="en"):
    for i, g, e in rows:
        text = e[field]
        if not text or g not in table:
            continue
        box, code = table[g], "box" not in e
        lines = drawn(text, voice(names, e, g), code)
        if len(lines) > box["lines"]:
            yield f"{i} {g}: {len(lines)} lines, room for {box['lines']}"
        for line in lines:
            if px(line) > box["px"]:
                yield f"{i} {g}: {px(line)} px, room for {box['px']}: {line}"
        if box["cells"] and max(cells(part) for part in re.split("[@*]", text)) > box["cells"]:
            yield f"{i} {g}: over {box['cells']} characters in the game's buffer: {text}"
        if g == "memo" and len(gametext.english(re.sub(r"c\*\d\dc", "N" * 7, text), gametext.RAW_CODE)) > 254:
            yield f"{i} {g}: over 254 bytes in all, the game's buffer: {text}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--groups", action="store_true")
    a = ap.parse_args()
    script = gametext.load()
    rows, names = texts(script), names_for(script)
    if a.groups:
        for g in sorted({g for _, g, _ in rows}):
            mine = [(max(map(px, drawn(e["jp"], names[None], "box" not in e))), len(drawn(e["jp"], names[None], "box" not in e)), i, e["jp"])
                    for i, k, e in rows if k == g]
            print(g, len(mine), "widest", *max(mine)[:1], max(mine)[2:], "lines", max(m[1] for m in mine), sep="\t")
        return
    same = {e["id"]: e["en"] for es in script.values() for e in es}
    for _, _, e in rows:
        e["en"] = e["en"] or same.get(e.get("same"), "")
    TEXT.parent.mkdir(parents=True, exist_ok=True)
    with TEXT.open("w", encoding="utf-8", newline="\n") as f:
        for i, g, e in rows:
            f.write("\t".join([i, g, *(r"\n".join(drawn(e[k], voice(names, e, g), "box" not in e)) for k in ("jp", "en"))]) + "\n")
    bad = list(problems(rows, boxes(), names))
    for key in ROOM_KEYS:
        if len({e["en"] for _, _, e in rows if e["jp"] == key}) > 1:
            bad.append(f"{key}: the game compares its copies, they need the same English")
    print(*bad[:50], f"{len(rows)} texts, {len(bad)} do not fit", sep="\n")
    gate = subprocess.run([sys.executable, "-X", "utf8", str(Path(skill.SCRIPTS) / "boxes.py"), str(TEXT), str(BOXES),
                           "--root", str(ROOT)])
    sys.exit(bool(bad) or gate.returncode)


if __name__ == "__main__":
    main()
