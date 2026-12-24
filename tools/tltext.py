"""This game's text format for tools/batches.py: control codes, names in braces, line breaks, box limits (docs/script-format.md)."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fit as boxfit  # noqa: E402

# control codes and placeholders; must survive translation
TOKEN = re.compile(r"!(?:co|sp|se|na|nc|ng)\d\d|!wa\d{3}|![^\x00-\x7f][^!]*!|\\n|\[[0-9A-F]{2}\]|c\*\d\dc|c\d\d|[@*{}]|%s")
FREE = {"\\n", "@", "*", "{", "}"}  # layout codes the English may place freely
VARIABLE = r"!数２?!"  # a number the game draws: "1st" comes out as "1th"
PRINTF = re.compile(r"%s")
HONORIFICS = {"さん": "-san", "ちゃん": "-chan", "くん": "-kun", "君": "-kun", "先生": "-sensei"}
NEWLINE = "\\n"
PADS = set()
WIDTH_UNIT = "px"
LISTS = set()
COLUMNS = {"id": "id", "jp": "jp", "en": "en", "max": "max", "speaker": "speaker", "box": "box", "dup": "dup"}
ENTRIES = "entries"

# Batches, pairs and chapter files show an inserted name as {Osamu} instead of !co11!おさむ!!co15, and as {=Osamu} without colour.
KEYS = {"おさむ": "Osamu", "あつし": "Atsushi", "かずゆき": "Kazu", "よしお": "Yoshio", "ひでき": "Hideki", "だいすけ": "Daisuke",
        "だいすけ ": "Daisuke_", "たけし": "Takeshi", "ともひろ": "Tomohiro", "いく": "Iku", "たつや": "Tatsuya", "まゆみ": "Mayumi",
        "のりこ": "Noriko", "かおる": "Kaoru", "はるみ": "Harumi", "ちかこ": "Chikako", "まこと": "Makoto", "せつこ": "Setsuko",
        "みよ": "Miyo", "お父さん": "Dad", "お母さん": "Mom", "井上先生": "Sensei", "おばあちゃん": "Granny", "猫": "Cat", "夢": "Dream",
        "時": "Hour", "分": "Minute", "おまいり": "Visits", "数": "N", "数２": "N2"}
BACK = {v: k for k, v in KEYS.items()}
# typos in the Japanese that the English mends: id -> the Japanese as it was meant, for the code check only
MENDED = {"speaker:46": "!だいすけ!","S_HEvent02:806": "!co12あぜ道!co15", "S_0260:126": "!co12基地!co15", "S_0150:180": "", "S_0050.ws:1206": "!wa120",
          "S_0140_e00:228": "!wa010!co11!おさむ!!co15!wa010!co11!あつし!!co15!wa010!co11!かずゆき!!co15",
          "S_0020c.ws:1ce8": "自分の部屋"}  # place names expand no !name!; this one makes the game show the player's name


def short(text):
    """Stored text to the form people read and write."""
    text = re.sub(r"!co11!([^\x00-\x7f][^!]*)!!co15", lambda m: "{%s}" % KEYS[m[1]] if m[1] in KEYS else m[0], text)
    return re.sub(r"!([^\x00-\x7f][^!]*)!", lambda m: "{=%s}" % KEYS[m[1]] if m[1] in KEYS else m[0], text)


def expand(text):
    """short() undone. Braces that hold no known name stay: code strings use them for a highlight."""
    def back(m):
        key = BACK.get(m[2])
        return m[0] if key is None else f"!{key}!" if m[1] else f"!co11!{key}!!co15"
    return re.sub(r"\{(=?)(\w+)\}", back, text)


def flat(text):
    """Without line breaks, to compare wordings."""
    return " ".join(short(text).replace("\\n", " ").split())


_boxes = None


def boxes():
    """({id: group}, box table, names as drawn)"""
    global _boxes
    if _boxes is None:
        script = boxfit.gametext.load()
        _boxes = {i: g for i, g, _ in boxfit.texts(script)}, boxfit.boxes(), boxfit.names_for(script)
    return _boxes


WRAPPED = {"say", "ask", "narration"}  # story boxes of two lines
WRAPPED_CODE = {"item_text", "sweet_text", "album_text", "menko_text", "car_text", "memo", "card_text"}  # "@" between lines, first fit


def layout(entry, en):
    """Line breaks: story text as it stands if it fits, else (or with no break in it) the best two lines."""
    groups, table, names = boxes()
    g = groups.get(entry["id"])
    names = boxfit.voice(names, entry, g)
    if g in WRAPPED:
        def px(s):
            return boxfit.px(boxfit.drawn(s, names, False)[0])
        room = table[g]["px"]
        if "\\n" in en and all(px(s) <= room for s in en.split("\\n")) and en.count("\\n") < table[g]["lines"]:
            return en
        text = " ".join(en.replace("\\n", " ").split(" "))
        if px(text) <= room:
            return text
        cuts = []
        for m in re.finditer(" ", text):
            a, b = text[:m.start()], text[m.end():]
            if a.strip() and b.strip() and px(a) <= room and px(b) <= room:
                plain = TOKEN.sub("", a)
                stop = plain[-1:] in ".!?" or plain[-2:] in ('."', '!"', '?"')
                cuts.append((abs(px(a) - px(b)) - (90 if stop else 45 if plain[-1:] in ",;:-" else 0), a, b))
        return "\\n".join(min(cuts)[1:]) if cuts else en
    if g in WRAPPED_CODE and "@" not in en:
        room, most, out = table[g]["px"], table[g]["cells"] or 999, [""]
        for word in en.split(" "):
            line = f"{out[-1]} {word}".strip()
            if out[-1] and (boxfit.px(boxfit.drawn(line, names, True)[0]) > room or boxfit.cells(line) > most):
                out.append(word)
            else:
                out[-1] = line
        return "@".join(out)
    return en


def width_problems(entry, en):
    """Over the box: too wide, too many lines, or more than the game's buffer holds (tools/fit.py)."""
    groups, table, names = boxes()
    g = groups.get(entry["id"])
    return [] if g is None else [p.split(": ", 1)[1] for p in boxfit.problems([(entry["id"], g, {**entry, "en": en})], table, names)]


def limit_label(entry):
    groups, table, _ = boxes()
    t = table.get(groups.get(entry["id"]))
    if not t:
        return ""
    return f"{t['px']}px" + (f"x{t['lines']}" if t["lines"] > 1 else "") + (f",{t['cells']}cells" if t["cells"] else "")


def needs_english(entry):
    """Japanese text that is drawn and is no repeat of another entry (tools/gametext.py uses that one's English)."""
    return bool(re.search(r"[\u3041-\u30ff\u4e00-\u9fff]", TOKEN.sub("", entry["jp"]))) and not entry.get("en") \
        and not entry.get("same") and entry["id"] in boxes()[0]


def highlight_problems(entry, en):
    """Code strings mark a highlight c..c in Japanese, {..} in English."""
    if "box" in entry:
        return []
    marks = len(re.findall(r"(?<![A-Za-z*\d])c(?![\d*])|(?<=\d)c(?=[^\x00-\x7f])", re.sub(r"c\*\d\dc|c\d\d", "", entry["jp"])))
    return [f"{marks} highlight marks c in the JP, {en.count('{')} {{ and {en.count('}')} }} in the English"] \
        if en.count("{") + en.count("}") != marks or en.count("{") != en.count("}") else []


def cook(entry, en):
    """What a translator wrote, as script/ stores it."""
    out = layout(entry, expand(en.strip()))
    if entry["jp"].startswith("　　") and "box" in entry and "\\n" not in out:  # a heading, centered with spaces
        _, table, names = boxes()
        room = table[entry["box"]]["px"] - boxfit.px(boxfit.drawn(out, names[None], False)[0])
        out = " " * (room // 2 // boxfit.px(" ")) + out
    return out


def shown(entry, by_id):
    """The entry's English, or that of the entry it repeats."""
    return entry.get("en") or by_id.get(entry.get("same"), {}).get("en", "")
