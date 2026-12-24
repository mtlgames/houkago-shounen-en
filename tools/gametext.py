"""Text of the game <-> script/*.json (docs/re/text.md, docs/script-format.md).

  gametext.py dump     write the script files that are missing; never touches one that exists

`extract(files, code)` lists every entry of an unpacked game; `insert(files, code, english)` puts English back.
Both take unpacked contents: files = {name in data/: bytes}, code = {"arm9" or overlay number: bytes}.
"""
import bisect
import collections
import json
import re
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import ndspy.codeCompression
import ndspy.rom
from capstone import CS_ARCH_ARM, CS_MODE_ARM, Cs

import engine
import latin
import layers
import wsdis

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"
ROM = ROOT / "rom" / "Houkago Shounen (Japan).nds"

MES_LINE = re.compile(rb'(\d{6}):"([^"]*)"')
JP = re.compile(r"[^\x00-\x7f]")
BASE = {"arm9": 0x02000000, **{n: 0x020755C0 for n in range(1, 7)}}
OVL1_BSS = 0x4DE0
HEAP_LITERAL = 0x02037184  # arm9: OS_GetInitArenaLo's main-heap start, the end of overlay 1 with its BSS
WS_GAP = 0x40  # zero words the scripts use after their data; tests/test_text.py checks none reaches further

# System calls that show a string of the script's own data segment: (op, register) -> box
WS_TEXT = {(0x502, "ax"): "speaker", (0x502, "bx"): "ask", (0x504, "ax"): "narration", (0x506, "ax"): "speaker",
           (0x506, "bx"): "say", (0x003, "ax"): "place", (0xB06, "ax"): "place",
           **{(0x628, reg): "help" for reg in ("ax", "bx", "cx", "dx")}}  # four lines, one string each

# Fixed-size arrays the code copies or indexes: (module, address, entry size, entries)
TABLES = [("arm9", 0x0204BD48, 16, 23), (2, 0x0208271C, 16, 2), (2, 0x0208273C, 16, 2)]
# The names of the !name! code (docs/re/text.md): keys the message codes are compared with, never shown
KEYS = (1, 0x020B1E58, 16, 29)
# Scripts no chain of script names leads to from S_op, the only one the code starts (tests/test_text.py)
DEAD = {"S_001a", "S_001a_e01", "S_001c", "S_002a", "S_002b", "S_0140b", "S_HEvent", "S_item", "S_nsd",
        "dbg_mes", "dbg_sel", "dbg_snd"}
# Lines the original prints under the wrong child's name: (script, speaker line) -> who really speaks
PLATES = {("S_0100", 439): "!おさむ!", ("S_HEvent14", 405): "!おさむ!", ("S_HEvent02", 693): "!おさむ!", ("S_HEvent08", 419): "!ともひろ!"}


# --- codec ---------------------------------------------------------------------------------------------------------
def decode(raw):
    """Shift-JIS and letter cells (latin.py) to text; a byte that does not come back the same way becomes [XX]."""
    out, i = "", 0
    while i < len(raw):
        if raw[i:i + 2] in latin.DECODE:
            out += latin.DECODE[raw[i:i + 2]]
            i += 2
            continue
        for n in (2, 1):
            try:
                c = raw[i:i + n].decode("cp932")
                if (len(c) == 1 and c not in "[]" and (c.isprintable() or c == "\u3000")
                        and c.encode("cp932") == raw[i:i + n]):
                    break
            except UnicodeDecodeError:
                pass
        else:
            c, n = f"[{raw[i]:02X}]", 1
        out += c
        i += n
    return out


def encode(text):
    return b"".join(bytes.fromhex(t[1:-1]) if re.fullmatch(r"\[[0-9A-F]{2}\]", t) else t.encode("cp932")
                    for t in re.split(r"(\[[0-9A-F]{2}\])", text))


# what stays raw in English text: control codes (docs/re/text.md) and [XX]; everything else in ASCII becomes letter cells
RAW = re.compile(r"(!(?:co|sp|se|na|nc|ng)\d\d|!wa\d{3}|![^\x00-\x7f][^!]*!|\\n|\[[0-9A-F]{2}\])")
# code strings: {..} is written for the highlight the game marks c..c, so that "c" stays a letter
RAW_CODE = re.compile(r"(c\*\d\dc|c\d\d|[@*{}]|%s|\[[0-9A-F]{2}\])")


# names the player can edit: one full-width code a letter, as the name entry types them (a longer one is packed)
TYPED = [("arm9", 0x0204BD48, 0x0204BEA8), ("ovl2", 0x0208271C, 0x0208274C), ("ovl2", 0x020837F8, 0x02083808),
         ("ovl6", 0x02079AE8, 0x0207A304)]
WIDE = {ord("-"): "\uff0d", **{c: c + 0xFEE0 for c in range(0x30, 0x7B) if chr(c).isalnum()}}


def english(text, raw=RAW):
    """English text to bytes. `raw` = RAW_CODE for code strings. A Japanese character left in it keeps its own code."""
    out = []
    for k, part in enumerate(raw.split(text.translate(latin.PLAIN))):
        if k % 2:
            out.append(b"c" if part in "{}" else encode(part))
        else:
            out += [latin.encode(s) if s[:1].isascii() else encode(s) for s in re.split(r"([\x20-\x7e]+)", part)]
    return b"".join(out)


def decode_c(raw):
    r"""A C string of a .ws: its line break 0x0A is written \n, as the .mes files write it."""
    lines = [decode(s) for s in raw.split(b"\n")]
    assert not any("\\" in s for s in lines)
    return r"\n".join(lines)


def encode_c(text, enc=encode):
    return b"\n".join(map(enc, text.split(r"\n")))


# --- .mes: NNNNNN:"text" lines, speaker on the odd ids, its line on the next even one --------------------------------
def mes_entries(name, b):
    rows = {int(i): decode(s) for i, s in MES_LINE.findall(b)}
    for i, jp in rows.items():
        if jp and i % 2 == 0:
            yield {"id": f"{name}:{i}", "box": "say", "speaker": rows.get(i - 1, ""), "jp": jp}


def mes_insert(b, lines):
    """lines = {id: bytes}. The loader cuts a line at a quote or line feed and takes a colon as an id (ovl1 0x0207ED10)."""
    def swap(m):
        i = int(m[1])
        if i not in lines:
            return m[0]
        if set(lines[i]) & set(b'":\r\n\0'):
            raise ValueError(f'line {i}: a quote, colon or control byte breaks the loader: {lines[i]!r}')
        return b'%s:"%s"' % (m[1], lines[i])
    return MES_LINE.sub(swap, b)


# --- .ws: C strings in the data segment, each reached by one 16-bit pointer ----------------------------------------
def ws_end(b):
    """Data bytes the game copies, counted from the segment start (arm9 0x0202438C)."""
    code, _, dsize, _ = struct.unpack_from("<4I", b, 0x24)
    return dsize + (code & 15)


def ws_entries(item):
    """[entry], entries in the order of the calls that show them. ptr = file offset of the pointer; after = the .mes line shown
    before it."""
    name, b = item
    code, data = wsdis.split(b)
    seg = 0x200 + (len(code) & ~15)
    data = data[:ws_end(b)] + b"\0"  # the last string's NUL is not in the file; the segment is zeroed first
    ins = wsdis.disasm(code)
    calls = list(wsdis.calls(ins, wsdis.wrappers(ins)))
    imm = {}  # value -> code offset of the immediate, for "mov reg, value"
    for x in ins:
        if x.mnemonic == "mov" and x.size == 3 and 0xB8 <= x.bytes[0] <= 0xBF:
            imm.setdefault((x.bytes[1] | x.bytes[2] << 8, x.op_str[:2]), []).append(x.address + 1)

    def text(o):
        return decode_c(data[o:data.index(b"\0", o)])

    out, lines, menus = [], [], {}
    for a, op, regs in calls:
        if op == 0x501 and regs.get("bx"):
            lines.append((a, regs["bx"]))
        if op == 0x502 and regs.get("cx"):
            menus.setdefault(regs["cx"], a)
        speaker = text(regs["ax"]) if op in (0x502, 0x506) and regs.get("ax") else ""
        for reg, o in regs.items():
            box = WS_TEXT.get((op, reg))
            if box and o and JP.search(text(o)):
                at = [p for p in imm[o, reg] if a - 64 < p < a]
                if len(at) != 1:
                    raise ValueError(f"{name} {a:x}: {len(at)} pointers for {text(o)!r}")
                out.append((a, o, box, speaker if box != "speaker" else "", 0x200 + at[0]))
    # a menu is a row of pointers ending in 0; the call gets the row, or the first of several rows it indexes, or a
    # helper function picks the row. The strings follow behind a group of rows.
    def word(i):
        return data[i] | data[i + 1] << 8

    for (v, _), at in imm.items():
        if v >= 0x100 and v % 2 == 0 and v + 2 < len(data) and v < word(v) < len(data) and word(v) % 2 == 0:
            row = list(iter(lambda it=iter(range(v, len(data) - 1, 2)): word(next(it)), 0))
            if len(row) > 1 and all(v < o < len(data) and re.match(rb"(?:[\x81-\x9f\xe0-\xea][\x40-\xfc])+\0", data[o:]) for o in row):
                menus.setdefault(v, at[0])
    starts, strings = sorted(menus), set()
    for start, stop in zip(starts, starts[1:] + [len(data) - 1]):
        for i in range(start, stop, 2):
            if i in strings:
                break
            o = word(i)
            if o:
                if not i < o < len(data):
                    break  # the strings of rows nothing refers to
                strings.add(o)
                if JP.search(text(o)):
                    out.append((menus[start], o, "choice", "", seg + i))
    entries = []
    for a, o, box, speaker, ptr in sorted(out):
        k = bisect.bisect(lines, (a, 0))
        e = {"id": f"{name}.ws:{o:x}", "box": box, **({"speaker": speaker} if speaker else {}), "jp": text(o), "ptr": f"{ptr:x}"}
        entries.append((lines[k - 1][1] if k else 0, e))
    return name, entries


def ws_insert(b, lines):
    """lines = [(string offset, pointer file offset, bytes)]. A string that outgrows its slot moves behind the data."""
    code, dstart, _, _ = struct.unpack_from("<4I", b, 0x24)
    seg, end = 0x200 + (code & ~15), ws_end(b)
    data, extra = bytearray(b[seg:seg + end] + b"\0"), bytearray()
    out = bytearray(b)
    for o, ptr, raw in lines:
        raw += b"\0"
        if struct.unpack_from("<H", b, ptr)[0] != o:
            raise ValueError(f"{ptr:x} does not point at {o:x}")
        room = len(slot(data, o, 2))
        if len(raw) <= room:
            data[o:o + room] = raw.ljust(room, b"\0")
            continue
        new = end + WS_GAP + (end & 1) + len(extra)
        extra += raw + b"\0" * (len(raw) & 1)
        if seg <= ptr:
            struct.pack_into("<H", data, ptr - seg, new)
        else:
            struct.pack_into("<H", out, ptr, new)
    del data[end:]
    if not extra:
        out[seg:seg + end] = data
        return bytes(out)
    data += bytes(WS_GAP + (end & 1)) + extra
    if len(data) > 0xE000:  # the segment is 64 KB; leave the rest alone
        raise ValueError(f"data segment {len(data):#x} bytes")
    out = out[:seg] + data
    out += bytes(-len(out) % 64)
    struct.pack_into("<2I", out, 0x2C, len(data) - (code & 15), len(out))
    return bytes(out)


def slot(b, o, align):
    """The string at o with its NUL and the padding up to the next aligned address."""
    n = b.index(b"\0", o) + 1
    return b[o:n + -n % align]


# --- arm9 and overlays: C strings in constant pools, reached by 32-bit pointers -------------------------------------
def font_codes(arm9):
    return {struct.pack(">H", c) for c in struct.unpack_from("<3563I", arm9, 0x513AC)} | latin.DECODE.keys()


def is_text(raw, font):
    """Only drawable characters, printf and layout ASCII included, and at least one glyph."""
    i = glyphs = 0
    while i < len(raw):
        if raw[i:i + 2] in font:
            i, glyphs = i + 2, glyphs + 1
        elif raw[i] == 10 or 0x20 <= raw[i] < 0x7F:
            i += 1
        else:
            return False
    return glyphs > 0


def by_address(b, base, at):
    """Does the code that loads the literal word at `at` read the string's bytes itself (a copy loop, an indexed table)
    instead of passing the pointer on? Such a string can't move or grow."""
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    for p in range(max(0, at - 0xFFC), at, 4):
        w = struct.unpack_from("<I", b, p)[0]
        if w & 0x0F7F0000 != 0x051F0000 or p + 8 + (w & 0xFFF) * (1 if w & 0x800000 else -1) != at:
            continue
        reg = None
        for x in md.disasm(b[p:p + 44], base + p):
            ops = x.op_str.split(", ", 1)
            if reg is None:
                reg = ops[0]
                continue
            if x.mnemonic in ("bl", "bx", "pop"):
                break
            if len(ops) > 1 and re.search(rf"\b{reg}\b", ops[1]) and x.mnemonic in ("add", "ldrb", "ldrsb", "ldrh"):
                return True
            if ops[0] == reg and not x.mnemonic.startswith("str"):
                break
    return False


def code_entries(mod, b, font):
    """ptr = addresses of the pointer words. No ptr: a fixed array, `max` bytes."""
    base, label = BASE[mod], mod if mod == "arm9" else f"ovl{mod}"
    refs = collections.defaultdict(list)
    for i, w in enumerate(struct.unpack_from(f"<{len(b) // 4}I", b)):
        if 0 < w - base < len(b):
            refs[w - base].append(4 * i)
    out = {}
    for m, start, size, count in TABLES:
        if m == mod:
            for a in range(start, start + size * count, size):
                out[a - base] = {"max": size - 2}  # the save block keeps them in 15 bytes, NUL included
    for o, at in refs.items():
        raw = b[o:b.find(b"\0", o)]
        if o in out or (mod, base + o) == KEYS[:2] or not raw or not is_text(raw, font):
            continue
        fixed = any(by_address(b, base, i) for i in at)
        if fixed and len(raw) == 2:
            continue  # the first glyph of a digit or kana table the code indexes
        out[o] = {"max": len(raw)} if fixed else {"ptr": " ".join(f"{base + i:08x}" for i in at)}
    for o in sorted(out):
        yield {"id": f"{label}:{base + o:08x}", "jp": decode_c(b[o:b.index(b"\0", o)]), **out[o]}


def code_insert(mod, b, lines):
    """lines = [(address, [pointer addresses] or None, max, bytes)]. Outgrown strings go behind the module's BSS; those of
    the ARM9, which can't grow, into the room engine.py frees."""
    base, out, extra = BASE[mod], bytearray(b), bytearray()
    behind = engine.STRINGS if mod == "arm9" else base + len(b) + BSS[mod]
    for a, ptrs, limit, raw in lines:
        o, raw = a - base, raw + b"\0"
        room = limit + 1 if ptrs is None else len(slot(b, o, 4))
        if len(raw) <= room:
            out[o:o + room] = raw.ljust(room, b"\0")
            continue
        if ptrs is None:
            raise ValueError(f"{mod} {a:08x}: {len(raw)} bytes do not fit {room}: {decode(raw[:-1])!r}")
        for p in ptrs:
            if struct.unpack_from("<I", b, p - base)[0] != a:
                raise ValueError(f"{mod} {p:08x} does not point at {a:08x}")
            struct.pack_into("<I", out, p - base, behind + len(extra))
        extra += raw + bytes(-len(raw) % 4)
    if extra and mod == "arm9":
        if behind + len(extra) > engine.TABLE_END:
            raise ValueError(f"arm9: {len(extra)} bytes of longer strings do not fit")
        out[behind - base:behind - base + len(extra)] = extra
        return bytes(out)
    return bytes(out + bytes(BSS[mod]) + extra) if extra else bytes(out)


BSS = {1: OVL1_BSS, 2: 0x3D00, 3: 0x820, 4: 0x560, 5: 0x5C0, 6: 0x20}


# --- the whole game ------------------------------------------------------------------------------------------------
def unpack(orig):
    """(files, code) of a ROM image: the script files and the code, unpacked."""
    rom = ndspy.rom.NintendoDSRom(orig)
    folder = rom.filenames["data"]
    files = {n: layers.plain(rom.files[folder.firstID + i]) for i, n in enumerate(folder.files) if n.endswith((".mes", ".ws"))}
    code = {n: bytes(o.data) for n, o in rom.loadArm9Overlays().items() if n}
    return files, {"arm9": bytes(ndspy.codeCompression.decompress(rom.arm9)), **code}


def extract(files, code):
    """{script file stem: [entry]}. The first entry with the same box, speaker and Japanese translates the later ones
    (`same` = its id) unless they get English of their own."""
    names = sorted(n[:-4] for n in files if n.endswith(".mes") and n[:-4] not in DEAD)
    out, speakers = {"speakers": []}, collections.Counter()
    with ProcessPoolExecutor(6) as ex:
        ws = dict(ex.map(ws_entries, [(n, files[n + ".ws"]) for n in names], chunksize=4))
    for name in names:
        speakers.update(decode(s) for i, s in MES_LINE.findall(files[name + ".mes"]) if s and int(i) % 2)
        rows = [((int(e["id"].split(":")[1]), 0), e) for e in mes_entries(name, files[name + ".mes"])]
        rows += [((after, k + 1), e) for k, (after, e) in enumerate(ws[name])]
        out[name] = [e for _, e in sorted(rows, key=lambda r: r[0])]
    out["speakers"] = [{"id": f"speaker:{k + 1}", "box": "speaker", "jp": jp} for k, jp in enumerate(speakers)]
    font = font_codes(code["arm9"])
    for mod, b in code.items():
        out[mod if mod == "arm9" else f"ovl{mod}"] = list(code_entries(mod, b, font))
    first = {}
    for entries in out.values():
        for e in entries:
            key = "say" if e.get("box") == "ask" else e.get("box"), e.get("speaker"), e["jp"]
            if first.setdefault(key, e["id"]) != e["id"]:
                e["same"] = first[key]
            e["en"] = ""
    return out


def insert(files, code, script):
    """(files, code) holding only what changes. script = {stem: [entry]} as `load` gives it."""
    entries = [e for es in script.values() for e in es]
    en = {e["id"]: e["en"] for e in entries}
    mes, ws, mods = (collections.defaultdict(list) for _ in range(3))
    def coded(e, text):
        code = "box" not in e
        if text == e["jp"]:  # Japanese put back
            return encode_c(text) if code or ".ws:" in e["id"] else encode(text)
        if code:
            at = (e["id"].split(":")[0], int(e["id"].split(":")[1], 16))
            if len(text) <= 7 and any(m == at[0] and a <= at[1] <= z for m, a, z in TYPED):
                text = text.translate(WIDE)
            return encode_c(text, lambda s: english(s, RAW_CODE))
        return encode_c(text, english) if ".ws:" in e["id"] else english(text)
    speakers = {encode(e["jp"]): coded(e, e["en"]) for e in script.get("speakers", []) if e["en"]}
    for name, b in files.items():
        if name.endswith(".mes") and name[:-4] not in DEAD and speakers:
            mes[name] += [(int(i), speakers[s]) for i, s in MES_LINE.findall(b) if int(i) % 2 and s in speakers]
    if any(new != old for old, new in speakers.items()):  # not when the Japanese goes back unchanged
        for (name, i), who in PLATES.items():
            mes[name + ".mes"].append((i, speakers[encode(who)]))
    for e in entries:
        text = e["en"] or en[e.get("same", e["id"])]
        where, at = e["id"].split(":")
        if not text or where == "speaker":
            continue
        text = coded(e, text)
        if where.endswith(".ws"):
            ws[where].append((int(at, 16), int(e["ptr"], 16), text))
        elif where == "arm9" or where.startswith("ovl"):
            mod = where if where == "arm9" else int(where[3:])
            ptrs = [int(p, 16) for p in e["ptr"].split()] if "ptr" in e else None
            mods[mod].append((int(at, 16), ptrs, e.get("max"), text))
        else:
            mes[where + ".mes"].append((int(at), text))
    new = {n: mes_insert(files[n], dict(rows)) for n, rows in mes.items()}
    new.update({n: ws_insert(files[n], rows) for n, rows in ws.items()})
    blocks = {mod: code_insert(mod, code[mod], rows) for mod, rows in mods.items()}
    end = BASE[1] + len(blocks.get(1, b""))
    old = BASE[1] + len(code[1]) + OVL1_BSS
    if end > old:  # overlay 1 now reaches into the main heap: start the heap after it
        arm9 = bytearray(blocks.get("arm9", code["arm9"]))
        at = HEAP_LITERAL - BASE["arm9"]
        if struct.unpack_from("<I", arm9, at)[0] != old:
            raise ValueError("heap start literal not found")
        struct.pack_into("<I", arm9, at, end + 31 & ~31)
        blocks["arm9"] = bytes(arm9)
    return ({n: b for n, b in new.items() if b != files[n]}, {m: b for m, b in blocks.items() if b != code[m]})


def nicknames(script):
    """How friends call each of the 23 characters, bytes: the name's first syllable + っちゃん for Yoshio and Setsuko, the
    first two + ちゃん for the rest (the game, ovl1 0x020859A0, uses it for some of them only)."""
    text = {e["id"]: e["en"] or e["jp"] for stem in ("arm9", "ovl1") for e in script[stem]}
    out = []
    for k in range(23):
        name, n = text[f"arm9:{0x0204BD48 + 16 * k:08x}"], 1 if k in (3, 16) else 2
        first = re.match(r"([^aeiou]*[aeiou]){%d}" % n, name) if name.isascii() else None
        nick = (first[0] if first else name[:n]) + text["ovl1:020be3ac" if n == 1 else "ovl1:020be39c"]
        out.append(english(nick))
    return out


CODES = re.compile(r"![^\x00-\x7f][^!]*!")
KANA = re.compile(r"[\u3040-\u30fa\u30fd-\u30ff\u3400-\u9fff]")
MARKS = str.maketrans({"。": ".", "！": "!", "？": "?", "（": "(", "）": ")", "～": "", "、": ", ", "・": ".", "\u3000": "    ",
                       **{c + 0xFEE0: c for c in range(0x30, 0x7B) if chr(c).isalnum()}})


def marks(jp):
    """A line of names and punctuation only, as English writes it (glossary.md, Style rules). A full-width space is 12 px, four
    Latin ones. jp marks a line break with a backslash and an n."""
    return re.sub(r"((?:^|(?<=\\n))…{2,}[。・]?(?=\\n|$))|…+[。・]?", lambda m: "......" if m[1] else "...", jp).translate(MARKS)


def load():
    """script/ with English for the story lines that need no translator: names and punctuation."""
    script = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(SCRIPT.glob("*.json"))}
    for e in (e for es in script.values() for e in es):
        # not the speakers: some are keys the code compares (NSD_..)
        if e.get("box", "speaker") != "speaker" and not e["en"] and "same" not in e and not KANA.search(CODES.sub("", e["jp"])):
            e["en"] = marks(e["jp"])
        # glossary.md: a line of dots only is "......", any other run of dots "..."
        if "...." in e.get("en", ""):
            e["en"] = r"\n".join("......" if not CODES.sub("", line).strip(". ") else re.sub(r"\.{4,}", "...", line)
                                 for line in e["en"].split(r"\n"))
        if ", ..." in e.get("en", ""):  # うん、…そう: "Yeah... right", not "Yeah, ...right"
            e["en"] = re.sub(r", \.\.\.(?=\S)", "... ", e["en"])
        if "★" in e.get("en", ""):  # our letters are narrow: without a space the star touches the last one
            e["en"] = re.sub(r"(?<=\S)★", " ★", e["en"])
        e["en"] = re.sub(r'''(?<=[\w'])"([.,])(?!\.)''', r'\1"', e["en"])  # American: "Macho Max."
        if e.get("box", "speaker") != "speaker":
            en = re.sub(r"\.\.\. \.\.\.(?=[^ .])", "... ", e["en"])  # …⏎… joined on one line: one run
            en = re.sub(r"^\.\.\. +(?=\S)", "...", en)  # a line opens "...Yes"
            en = re.sub(r" ((?:!wa\d+)+) ", r" \1", en)  # a space on each side of a pause shows as two
            en = re.sub(r"(?<=[fTV])'", "`'", en)  # f' T' V' touch: 1 px between
            e["en"] = re.sub(r'(?<!!)\?!(?=$|[ "\\)])', "!?", en)  # not the "!" of a code: "Hm?!wa030"
    return script


def dump():
    SCRIPT.mkdir(exist_ok=True)
    for stem, entries in extract(*unpack(ROM.read_bytes())).items():
        path = SCRIPT / f"{stem}.json"
        if not path.exists():
            path.write_text(json.dumps(entries, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
            print(path.name, len(entries), "entries,", sum("same" in e for e in entries), "repeats")


if __name__ == "__main__":
    if sys.argv[1:] != ["dump"]:
        sys.exit(__doc__)
    dump()
