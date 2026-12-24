"""script/ holds all of the game's text, and English goes back in without touching anything else. Also the phase-4 check.
Skipped without the dump."""
import re
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import gametext as gt  # noqa: E402
import latin  # noqa: E402
import wsdis  # noqa: E402

pytestmark = pytest.mark.skipif(not gt.ROM.is_file(), reason="needs the original dump in rom/")
WORDS = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")


@pytest.fixture(scope="module")
def game():
    return gt.unpack(gt.ROM.read_bytes())


@pytest.fixture(scope="module")
def script(game):
    return gt.extract(*game)


def entries(script, *prefixes):
    return [e for es in script.values() for e in es if e["id"].startswith(prefixes)]


def filled(script, english):
    return {k: [{**e, "en": english(e)} for e in es] for k, es in script.items()}


def tail(raw, font):
    """The longest end of `raw` that is all drawable text."""
    return next((raw[k:] for k in range(len(raw)) if gt.is_text(raw[k:], font)), b"")


def test_committed_script(script):
    """script/ is the dump's text: only `en` (and notes) may differ from a fresh extraction."""
    keep = ("id", "box", "speaker", "jp", "ptr", "max", "same")
    mine = {k: [{f: e[f] for f in keep if f in e} for e in es] for k, es in gt.load().items()}
    assert mine.keys() == script.keys()
    for k, es in script.items():
        assert mine[k] == [{f: e[f] for f in keep if f in e} for e in es], k
    ids = [e["id"] for es in script.values() for e in es]
    assert len(ids) == len(set(ids))


def test_roundtrip(game, script):
    """encode(decode(text)) is the original, for every entry: the Japanese put back as English changes no byte."""
    assert gt.insert(*game, script) == ({}, {})
    assert gt.insert(*game, filled(script, lambda e: e["jp"])) == ({}, {})


def test_plates(game):
    """The lines of gametext.PLATES go out under the name of the child who really speaks."""
    files, _ = gt.insert(*game, gt.load())
    for (name, i), who in gt.PLATES.items():
        old, new = (dict(gt.MES_LINE.findall(f[name + ".mes"])) for f in (game[0], files))
        right = next(k for k, s in old.items() if int(k) % 2 and s == gt.encode(who))
        k = next(k for k in old if int(k) == i)
        assert old[k] != old[right] and new[k] == new[right], (name, i)


def test_marks():
    """Lines of names and punctuation get Latin punctuation; codes stay, and so do speaker keys."""
    assert gt.marks("（…!co11!おさむ!!co15…）\\n………………！？　Ｚ。") == "(...!co11!おさむ!!co15...)\\n...!?    Z."
    assert gt.marks("!co11!おさむ!!co15～！！") == "!co11!おさむ!!co15!!"
    assert [gt.marks(s) for s in ("…", "…。", "……", "……。", "………\\n……！")] == ["...", "...", "......", "......", "......\\n...!"]
    script = gt.load()
    assert not [e["id"] for es in script.values() for e in es if re.search("[~～]", e["en"])]  # glossary.md: never print ~
    assert "ＮＳＤ＿ＢＵＰ＿ＬＥＦＴ" in {e["jp"] for e in script["speakers"] if not e["en"]}
    assert next(e["en"] for e in script["S_0000"] if e["id"] == "S_0000:138") == "!co11!おさむ!!co15..."


def test_dead_scripts(game):
    """gametext.DEAD: the scripts no name leads to, from the only one arm9 names."""
    files, code = game
    assert {m[1] for b in code.values() for m in re.finditer(rb"data/(\w+)\.ws\0", b)} == {b"S_op"}
    names = {n[:-3].lower(): n[:-3] for n in files if n.endswith(".ws")}
    seen, todo = set(), ["S_op"]
    while todo:
        n = todo.pop()
        if n not in seen:
            seen.add(n)
            todo += [names[m[1].decode().lower()] for m in re.finditer(rb"data/(\w+)\.ws\0", files[n + ".ws"])]
    assert set(names.values()) - seen == gt.DEAD


def test_mes_coverage(game, script):
    """Every line with text is an entry (even id) or a speaker (odd id), and nothing lies between the lines."""
    speakers = {e["jp"] for e in script["speakers"]}
    for name, b in game[0].items():
        if name.endswith(".mes") and name[:-4] not in gt.DEAD:
            assert not gt.MES_LINE.sub(b"", b).replace(b"\r\n", b""), name
            rows = {int(i): gt.decode(s) for i, s in gt.MES_LINE.findall(b) if s}
            got = {int(e["id"].split(":")[1]): e["jp"] for e in entries(script, name[:-4] + ":")}
            assert got == {i: s for i, s in rows.items() if i % 2 == 0}, name
            assert {s for i, s in rows.items() if i % 2} <= speakers, name


def uncovered(job):
    """(strings nothing explains, choices of menus nothing refers to) of one script."""
    name, b, spans, font = job
    code, data = wsdis.split(b)
    end, ins, left, unused = gt.ws_end(b), wsdis.disasm(code), [], []
    imm = {int(m[1], 16) for x in ins if (m := re.search(r", (0x\w+)$", x.op_str))}
    reach = [int(x, 16) for i in ins for x in re.findall(r"\[(?:\w+ \+ )*(0x\w+)\]", i.op_str)]
    assert max(r for r in reach if r < 0x8000) < end + gt.WS_GAP - 2, name
    printf = {r.get("ax") for _, op, r in wsdis.calls(ins, wsdis.wrappers(ins)) if op == 2}
    spans = sorted((o, o + n) for o, n in spans)
    assert all(a[1] < b[0] for a, b in zip(spans, spans[1:])), name
    for m in re.finditer(rb"[^\0]+", data[:end]):
        raw = tail(m.group(), font)
        s, o = raw.decode("cp932"), m.end() - len(raw)
        if m.end() in {z for _, z in spans} or o in printf or len(WORDS.findall(s)) * 2 < max(len(s), 3):
            continue
        # an unused menu: a word before the string points at it, and no code holds that row's address
        rows = [i for i in range(max(0, o - 0x60), o, 2) if data[i] | data[i + 1] << 8 == o]
        # (0xCCC, inside the script library's own yes/no menu, is also a coordinate: 0.8 in 1/4096ths)
        if rows and not (imm - {0xCCC}) & set(range(rows[0] - 6, rows[0] + 1, 2)):
            unused.append(s)
        else:
            left.append((name, hex(o), s))
    return left, unused


def test_ws_coverage(game, script):
    """Every Japanese string of a data segment is an entry, a printf to the developers' console, or a choice of a menu that
    no code refers to. No two entries overlap, and no script uses the words behind WS_GAP."""
    font = gt.font_codes(game[1]["arm9"])
    jobs = [(name, b, [(int(e["id"].split(":")[1], 16), len(gt.encode_c(e["jp"]))) for e in entries(script, name + ":")], font)
            for name, b in game[0].items() if name.endswith(".ws") and name[:-3] not in gt.DEAD]
    with ProcessPoolExecutor(6) as ex:
        done = list(ex.map(uncovered, jobs, chunksize=4))
    assert [x for left, _ in done for x in left] == []
    assert {x for _, unused in done for x in unused} == {"はい", "いいえ", "ありがとう、大丈夫だよ", "大丈夫だから、気にしないで", "ほっといてよ…", "みんなのおかげだよ", "ひみつ"}


def test_code_coverage(game, script):
    """Every Japanese string of the ARM9 and the overlays is an entry, a key of the !name! code, or a glyph table."""
    files, code = game
    font = gt.font_codes(code["arm9"]) - latin.DECODE.keys()  # the dump has no letter cells
    left = []
    for mod, b in code.items():
        base, label = gt.BASE[mod], mod if mod == "arm9" else f"ovl{mod}"
        ends = {int(e["id"].split(":")[1], 16) - base + len(gt.encode_c(e["jp"])) for e in entries(script, label + ":")}
        if mod == gt.KEYS[0]:
            ends |= {b.index(b"\0", gt.KEYS[1] - base + gt.KEYS[2] * k) for k in range(gt.KEYS[3])}
        for m in re.finditer(rb"[^\0]+", b):
            s = tail(m.group(), font).decode("cp932") if m.end() not in ends else ""
            words = len(WORDS.findall(s))
            # two glyphs in a row also turn up in instructions: count them only when they are the whole string
            if words > 2 and words * 2 >= len(s) or re.fullmatch("[\u3040-\u30ff]{2}", s) and len(m.group()) == 4:
                left.append((label, hex(base + m.start()), s))
    assert left == []


def test_longer_text(game, script):
    """Text that outgrows its slot moves, every pointer follows, and what was there before stays."""
    files, code = game
    def longer(e):
        return e["jp"] if "max" in e or e["id"].startswith("arm9") else e["jp"].translate(latin.PLAIN) + "ながい" * 12
    new_files, new_code = gt.insert(files, code, filled(script, longer))
    assert sum(n.endswith(".mes") for n in new_files) == 87 and set(new_code) == {"arm9", 1, 2, 3, 4, 5, 6}
    got = gt.extract({**files, **new_files}, {**code, **new_code})

    def by_place(script):
        return {(k, e.get("ptr") or e["id"]): e["jp"] for k, es in script.items() if k != "speakers" for e in es}
    want = {k: [{**e, "jp": longer(e)} for e in es] for k, es in script.items()}
    assert by_place(got) == by_place(want)
    assert [e["jp"] for e in got["speakers"]] == [e["jp"] for e in want["speakers"]]
    for name, b in new_files.items():
        if name.endswith(".ws"):
            old, size = files[name], struct.unpack_from("<I", files[name], 0x24)[0]
            changed = [i for i in range(0x40, 0x200 + size & ~15) if old[i] != b[i]]
            ptrs = {int(e["ptr"], 16) + k for e in entries(script, name + ":") for k in (0, 1)}
            assert set(changed) <= ptrs, name
            assert struct.unpack_from("<I", b, 0x30)[0] == len(b), name
    heap = struct.unpack_from("<I", new_code["arm9"], gt.HEAP_LITERAL - gt.BASE["arm9"])[0]
    assert 0 <= heap - gt.BASE[1] - len(new_code[1]) < 32  # the main heap starts behind the grown overlay


def test_bad_text(game):
    files, code = game
    for bad in ("say [22]hi[22]", "one[3A] two", "a\nb"):
        with pytest.raises(ValueError):
            gt.insert(files, code, {"S_op": [{"id": "S_op:6", "jp": "", "en": bad}]})
    with pytest.raises(ValueError):
        gt.insert(files, code, {"arm9": [{"id": "arm9:0204bd48", "max": 14, "jp": "", "en": "あ" * 8}]})
