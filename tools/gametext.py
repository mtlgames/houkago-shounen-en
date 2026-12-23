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


# --- codec ---------------------------------------------------------------------------------------------------------
def decode(raw):
    """Shift-JIS to text; a byte that does not come back the same way becomes [XX]."""
    out, i = "", 0
    while i < len(raw):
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


def decode_c(raw):
    r"""A C string of a .ws: its line break 0x0A is written \n, as the .mes files write it."""
    lines = [decode(s) for s in raw.split(b"\n")]
    assert not any("\\" in s for s in lines)
    return r"\n".join(lines)


def encode_c(text):
    return b"\n".join(map(encode, text.split(r"\n")))


# --- .mes: NNNNNN:"text" lines, speaker on the odd ids, its line on the next even one --------------------------------
def mes_entries(name, b):
    rows = {int(i): decode(s) for i, s in MES_LINE.findall(b)}
    for i, jp in rows.items():
        if jp and i % 2 == 0:
            yield {"id": f"{name}:{i}", "box": "say", "speaker": rows.get(i - 1, ""), "jp": jp}


def mes_insert(b, lines):
    """lines = {id: text}. The loader cuts a line at a quote or line feed and takes a colon as an id (ovl1 0x0207ED10)."""
    def swap(m):
        i = int(m[1])
        if i not in lines:
            return m[0]
        raw = encode(lines[i])
        if set(raw) & set(b'":\r\n\0'):
            raise ValueError(f'line {i}: a quote, colon or control byte breaks the loader: {lines[i]!r}')
        return b'%s:"%s"' % (m[1], raw)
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
    """lines = [(string offset, pointer file offset, text)]. A string that outgrows its slot moves behind the data."""
    code, dstart, _, _ = struct.unpack_from("<4I", b, 0x24)
    seg, end = 0x200 + (code & ~15), ws_end(b)
    data, extra = bytearray(b[seg:seg + end] + b"\0"), bytearray()
    out = bytearray(b)
    for o, ptr, text in lines:
        raw = encode_c(text) + b"\0"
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
    return {struct.pack(">H", c) for c in struct.unpack_from("<3563I", arm9, 0x513AC)}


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
    """lines = [(address, [pointer addresses] or None, max, text)]. Outgrown strings go behind the module's BSS."""
    base, out, extra = BASE[mod], bytearray(b), bytearray()
    bss = BSS[mod]
    for a, ptrs, limit, text in lines:
        o, raw = a - base, encode_c(text) + b"\0"
        room = limit + 1 if ptrs is None else len(slot(b, o, 4))
        if len(raw) <= room:
            out[o:o + room] = raw.ljust(room, b"\0")
            continue
        if ptrs is None or bss is None:
            raise ValueError(f"{mod} {a:08x}: {len(raw)} bytes do not fit {room}: {text!r}")
        for p in ptrs:
            if struct.unpack_from("<I", b, p - base)[0] != a:
                raise ValueError(f"{mod} {p:08x} does not point at {a:08x}")
            struct.pack_into("<I", out, p - base, base + len(b) + bss + len(extra))
        extra += raw + bytes(-len(raw) % 4)
    return bytes(out + bytes(bss) + extra) if extra else bytes(out)


BSS = {"arm9": None, 1: OVL1_BSS, 2: 0x3D00, 3: 0x820, 4: 0x560, 5: 0x5C0, 6: 0x20}  # arm9 can't grow: overlays follow it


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
    speakers = {encode(e["jp"]): e["en"] for e in script.get("speakers", []) if e["en"]}
    for name, b in files.items():
        if name.endswith(".mes") and name[:-4] not in DEAD and speakers:
            mes[name] += [(int(i), speakers[s]) for i, s in MES_LINE.findall(b) if int(i) % 2 and s in speakers]
    for e in entries:
        text = e["en"] or en[e.get("same", e["id"])]
        where, at = e["id"].split(":")
        if not text or where == "speaker":
            continue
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


def load():
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(SCRIPT.glob("*.json"))}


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
