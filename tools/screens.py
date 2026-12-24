"""Phase-8 tour of everything that is no story text: menus, lists, shop, save and name screens, minigames, scenes with drawn text.

  screens.py run [NAME ..]     play the screens (tools/lua/cases.lua) on the build and on the original
  screens.py run-en [NAME ..]  the same on the build only: the original's shots stay as they are
  screens.py sheets            work/qa/tour/screens/<name>_<n>.png: the build large, the original small beside it
  screens.py list              names and shots

A screen is a start (a scene of tools/debug/warp.lua, a save and the route to it, or None = cold boot), the frame it is ready at and its cases, each
played from that same point: words like "down20" (press, 20 frames to the next word), "-60" (wait), "*" (shoot).
"""
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import gametext  # noqa: E402
import save  # noqa: E402
from skill import SCRIPTS  # noqa: E402

sys.path.append(str(SCRIPTS))
import pool  # noqa: E402

EN, JP = ROOT / "build/houkago_en.nds", ROOT / "rom/Houkago Shounen (Japan).nds"
COVER, TOUR = ROOT / "work/qa/cover/screens", ROOT / "work/qa/tour/screens"
BASE = ROOT / "work/saves/base.dsv"
FILE = "700 -;6 t128,96;500 -;6 t128,96;330 -"  # cold boot to the save slots, 1542 frames


def each(step, n, first="*"):
    """Shoot, then n - 1 times: step, shoot."""
    return first + f" {step} *" * (n - 1)


def grid(first, down, row=10, rows=2, step="right16"):
    """Every place of a grid of numbers, left to right; whatever `first` holds (ending in its shot) is pressed once before."""
    return each(step, row, first) + f" {down} " + each(step, row).replace("right", "left")


def drag(x0, y0, x1, y1):
    """The stylus pulls something across the lower screen."""
    return " ".join(f"t{x0 + (x1 - x0) * k // 8},{y0 + (y1 - y0) * k // 8}:3" for k in range(9))


# name: (start, frame it is ready, {case: keys or (keys, [(to, from) ..])}, crop: "low" / "top" / "both")
SCREENS = {}


def screen(name, start, at, cases, crop="low", **more):
    SCREENS[name] = {"start": start, "at": at, "cases": cases if isinstance(cases, dict) else {"a": cases}, "crop": crop, **more}


screen("items", "menu_items", 560, each("down16", 30))
screen("caps", "menu_caps", 760, each("down16", 20))
screen("sweets", "menu_sweets", 760, each("down16", 20))
screen("menko", "menu_menko", 760, {"name": grid("*", "down16"), "text": grid("y60 *", "down16"), "help": "start90 *"})
screen("cars", "menu_cars", 760, {"name": grid("*", "down16"), "text": grid("y60 *", "down16"), "help": "start90 *"})
screen("album", "menu_album", 560, {"list": each("down40", 23)})
screen("photos", "menu_album", 560, {f"p{k:02d}": "down16 " * k + "a110 *" for k in range(23)}, "both")
screen("friends", "menu_friends", 560, each("down16", 22))
MEMO = [0x020BEDBC + 4 * k for k in range(66)]  # ovl1: which memo a friend has depends on the story, so every entry is shown in turn
screen("memos", "menu_friends", 560, {f"m{k:02d}": ("a120 *", [(to, src) for to in MEMO]) for k, src in enumerate(MEMO)})
screen("matches", "menu_matches", 560, {"race": each("down16", 10), "sumo": "r60 " + each("down16", 2), "menko": "r60 r60 " + each("down16", 2)})
screen("clock", "menu_clock", 640, {"slow": "* up20 * a30 * -40 *", "normal": "a30 * -40 *", "fast": "down20 * a30 * -40 *"})
ALL = "{" + ",".join(f"[{a}]=255" for a in range(0x0206D228, 0x0206D244)) + "}"
screen("radio", "radio", 420, each("right60", 5) + " a90 * b60 *", pokes="{[0x0206D246]=255}")  # all songs found
screen("radio_none", "radio", 420, "*")
screen("shop", "shop", 420, {"list": each("down14", 24), "buy": "a60 * a80 * -120 *", "quit": "b60 *",
                             **{f"ask{k:02d}": "down14 " * k + "a60 *" for k in range(22)}, "medal": "down14 " * 23 + "a70 * -100 *"})
screen("shop_all", "shop", 420, {"list": each("down14", 24), "have": "a60 * a80 * -120 *", "sold": "down14 " * 19 + "a60 * a80 * -60 *"}, pokes=ALL)
RICH = "[0x0206D1FC]=100,[0x0206D1FD]=3,[0x0206D200]=200,"  # yen, medals
screen("shop_rich", "shop", 420, {**{f"trade{k}": "down14 " * k + "* a60 * a90 * -200 * -200 *" for k in (19, 20, 21)}, "have": "down14 " * 3 + "a60 *",
                                "names": ("down14 " * 21 + "*", [(0x020C3C34 + k, 0x020C3C8C + k) for k in (0, 4, 8)])},  # prizes seen before
       pokes="{%s%s}" % (RICH, ",".join(f"[{a}]=255" for a in range(0x0206D228, 0x0206D22C))))
screen("shop_poor", "shop", 420, "a60 *", pokes="{[0x0206D1FC]=0}")
screen("shop_again", "shop", 420, {f"ask{k:02d}": "down14 " * k + "a60 *" for k in range(3, 19)},  # a sweet eaten before
       pokes="{%s%s}" % (RICH, ",".join(f"[{a}]=255" for a in range(0x0206D23C, 0x0206D240))))
MODE = 0x020C87CC  # why the save screen is open: 0 the day ends, 1 the story ends, 2 from the menu
screen("x_day", "save", 460, {"day": ("b90 * a120 *", [(MODE, 0, 0)]), "end": ("b90 * a120 *", [(MODE, 0, 1)])}, "both")
screen("x_end", "S_0010", 400, ("start200 *", [(0x020B2AD0 + k, 0x020B2AD8 + k) for k in (0, 4)]), "both")  # the question when the story ends
screen("x_july","save", 460, "*", "both", pokes="{[0x0206CC60]=7,[0x0206CC61]=5}")
NOP = 0xE1A00000
screen("x_save", "save", 460, "* a90 *", "both")
# after a warp the game waits for the DS Card for ever; a story loaded from a save can write one
screen("x_saved", (["script=S_0010", "money=345"], "6 down;50 -;6 a;200 -;6 a;350 -"), 2760, {"a": "* start240 * a200 * -200 * -200 * a200 *",
        "fail": ("start240 a200 * -200 *", [(0x0209B07C, 0, 0xEA000002)])}, "both")  # as if the DS Card did not answer
screen("mg1", "mg1", 420, {"start": "* start90 * b60 b60 *", "help": "a90 * r60 * r60 *", "text": grid("y90 *", "down16"),
                           "name": grid("*", "down16"), "play": "a90 a200 * a200 * b60 * a200 * a120 * a120 *"}, "both")
screen("mg2", "mg2", 420, SCREENS["mg1"]["cases"], "both")
MENKO = "{[0x020708DB]=1}"  # menko has no opponent of its own: Atsushi
screen("mg3", "mg3", 420, SCREENS["mg1"]["cases"], "both", pokes=MENKO)


def talk(start, end, shown=()):
    """Pairs of pointers, two lines a remark: the ones the versus screen opens with (shown) are replaced by each in turn."""
    return {f"t{k:03d}": ("-110 *", [(row + i, start + 8 * k + i) for row in shown or (start,) for i in (0, 4)])
            for k in range((end - start) // 8 + 1)}


BUBBLE = (0, 84, 160, 150)
screen("talk1", "mg1", 115, talk(0x02085694, 0x02085A50), BUBBLE)
screen("talk2", "mg2", 115, talk(0x02081DC8, 0x02082130), BUBBLE, after="talk1")
screen("talk3", "mg3", 115, talk(0x02081C64, 0x02081FCC), BUBBLE, after="talk1", pokes=MENKO)
screen("x_file", ([], ""), 1560, {"new": "* a200 * start40 * a100 * a200 * start40 * a100 * a200 *", "slot": "down30 * a150 * down30 * down30 * down30 *",
                                  "erase": "down30 a120 down30 a120 * left20 a200 * a200 *", "cards": "down30 a120 down30 down30 down30 a160 * right60 * right60 *",
                                  "time": "down30 a120 down30 down30 a60 * down20 * a60 *",
                                  "slow": "down30 a120 down30 down30 a60 up20 a60 *", "normal": "down30 a120 down30 down30 a60 a60 *",
                                  "erasefail": ("down30 a120 down30 a120 left20 a200 * a200 *", [(0x02079EB0, 0, NOP)])}, "both")
screen("x_unread", ([], ""), 1280, {"a": ("-60 * -100 *", [(0x0207A6E8, 0, 0xE3A00000)])}, "both")  # as if the DS Card did not answer
screen("x_new", (None, "6 t128,96;300 -;6 t128,96;300 -"), 2160,  # as tools/routes/newgame.txt, to the first save
       "* t231,155:66 * a156 * t231,155:66 * a156 * t231,155:156 * t220,116:156 * a206 * t220,116:156 * a60 * -100 * -100 * -100 *", "both")
screen("x_repair", ([], ""), 1240, "-30 * " * 12, "both", spoil=[1])  # a damaged save, which the game mends from its backup
screen("x_broken", ([], ""), 1240, "-30 * " * 12, "both", spoil=[1, 3])  # the backup damaged as well
BACK = "t240,180"  # the arrow at the lower right
screen("x_erem1", "eremeka1", 420, {"a": "* a60 * a60 * a120 * a120 * b60 *", "quit": drag(100, 180, 212, 36) + f" -60 * {BACK}:60 *"}, "both")
screen("x_erem2", "eremeka2", 420, {"a": "* a60 * a60 * a120 * a120 * b60 *", "quit": drag(233, 61, 191, 27) + f" -60 * {BACK}:60 *"}, "both")
screen("x_won", (["owned[*]=255", "won=255"], ""), 1560, "down30 a120 down30 down30 down30 a160 " + each("down40", 8), "both")  # the reward cards
screen("x_none", "S_0010", 400, {"items": "x60 a200 *", "unknown": "x60 right20 a120 a200 *",  # nothing found yet
                                  "menko": "x60 right20 a120 right20 a200 * y60 *", "cars": "x60 right20 a120 down20 a200 * y60 *",
                                  "sweets": "x60 right20 a120 down20 right20 a200 *", "photos": "x60 right20 right20 a200 *",
                                  "friends": "x60 down20 a200 * a120 *", "matches": "x60 down20 right20 a200 *"})
NOTHING = "{" + ",".join(f"[{a}]=0" for a in range(0x0206D228, 0x0206D244)) + ",[0x020708DB]=1}"
for _k in (1, 2, 3):
    screen(f"x_none{_k}", f"mg{_k}", 420, "* right20 * y90 *", "both", pokes=NOTHING)
screen("x_quit1", "mg1", 420, f"a90 a200 a200 {BACK}:60 *", "both")
screen("x_quit2", "mg2", 420, f"a90 a200 a200 {BACK}:60 *", "both")
screen("x_quit3", "mg3", 420, f"a90 a200 a200 {BACK}:60 *", "both", pokes=MENKO)

screen("intro", None, 60, "* " + "-150 * " * 24, "both")  # cold boot: logos, captions, title
screen("name", "name", 600, "* y40 * r40 * r40 * r40 * r40 * a40 a40 * start60 * start60 *", "both")
for _k in range(1, 17):  # whom to name: the cat, then the friends
    screen(f"name{_k:02d}", "name", 600, "* start60 *", "both", pokes="{[0x02070898]=%d}" % _k)
for _n, _event in {"photo": 7, "logo": 23, "june": 28, "july": 29, "fin": 36}.items():  # the event pictures with drawn text
    screen(f"ev_{_n}", "S_0010", 400, "* -120 *", op=(0x0A01, _event))
screen("roll", "S_end", 200, "-170 * " * 64, "top", op=(0x0A08, 0x73))  # staff roll, then the farewells
for _line in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines():
    _n, *_f = _line.split("\t")
    if _n.startswith(("S_", "day_", "play_")) and _n not in gametext.DEAD:  # each scene of the story, opened by the game itself
        screen(f"go_{_n}", _n, int(_f[1]) - 100, "* select60 * select60 a90 * a90 *", "both")


def lua(cases):
    out = []
    for name, keys in cases.items():
        keys, copy = keys if isinstance(keys, tuple) else (keys, [])
        words = []
        for w in keys.split():
            if w == "*":
                words.append('"*"')
            else:
                m = re.fullmatch(r"(t\d+,\d+|[a-z]+|-):?(\d+)", w)
                words.append(f'"{m[1]}",{m[2]}')
        out.append(f'{{name="{name}",copy={{{",".join("{%s}" % ",".join(map(str, c)) for c in copy)}}},keys={{{",".join(words)}}}}}')
    return "{" + ",".join(out) + "}"


def frames(cases):
    total = 0
    for keys in cases.values():
        keys = keys[0] if isinstance(keys, tuple) else keys
        total += sum(int(re.search(r"(\d+)$", w)[1]) for w in keys.split() if w != "*") + 4
    return total


def run(job):
    name, which = job
    s, rom = SCREENS[name], EN if which == "en" else JP
    out = COVER / name / which
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("*.png"):
        f.unlink()
    (out / "cases.lua").write_text("CASES = " + lua(s["cases"]) + "\n", encoding="utf-8")
    args = [sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", str(rom), "--out", str(out), "--script", str(out / "cases.lua"),
            "--var", f"AT={s['at']}"]
    if isinstance(s["start"], tuple):  # fields of the save editor, route from the save slots
        fields, route = s["start"]
        sav = out / "start.dsv"
        data = bytearray(save.edit(BASE.read_bytes(), fields) if fields is not None else b"")
        for slot in s.get("spoil", ()):
            data[0x10 + slot * save.STEP + 0x100] ^= 0xFF
        sav.write_bytes(data)
        args += ["--sav", str(sav), "--route-str", f"{FILE};{route}" if route else FILE]
    elif s["start"]:
        args += ["--script", str(ROOT / "tools/debug/warp.lua"), "--var", f"SCENE='{s['start']}'"]
    if s.get("op"):
        args += ["--var", "OP={%s}" % ",".join(map(str, s["op"]))]
    if s.get("pokes"):
        args += ["--var", f"POKES={s['pokes']}"]
    if which == "en":
        args += ["--debugger", "--script", str(ROOT / "tools/lua/codecover.lua")]  # its read hook misses some under the JIT
    args += ["--script", str(ROOT / "tools/lua/cases.lua"), "--frames", str(s["at"] + frames(s["cases"]) + 60)]
    rc = pool.run_cmd(args, out / "emu.log", 280)
    return rc or (0 if len(list(out.glob("*_[0-9][0-9].png"))) == len(shots(name)) else 5)


def blank(name):
    """Does the build show nothing where the original shows a picture (a scene that hangs)?"""
    flat = [all(len(Image.open(COVER / name / side / f"{s}.png").convert("RGB").getcolors(1 << 17)) < 4 for s in shots(name))
            for side in ("en", "jp")]
    return flat[0] and not flat[1]


def shots(name):
    out = []
    for case, keys in SCREENS[name]["cases"].items():
        n = (keys[0] if isinstance(keys, tuple) else keys).split().count("*")
        out += [f"{case}_{k:02d}" for k in range(1, n + 1)]
    return out


def play(names, sides=("en", "jp")):
    os.environ.setdefault("EMU_SLOTS", "12")
    jobs = [(n, w) for n in names for w in sides]
    res = pool.run_pool(jobs, run, workers=8, cost=lambda j: frames(SCREENS[j[0]]["cases"]))
    bad = [f"{j[0]} {j[1]}: {r}" for j, r in res.items() if r != "ok"]
    if not bad and all((COVER / n / "jp").exists() for n in names):
        bad = [f"{n}: nothing on the screen, the original shows it" for n in names if blank(n)]
    print(f"{len(jobs)} runs, {sum(len(shots(n)) for n in names)} shots a side, {len(bad)} failed", *bad, sep="\n")
    return bool(bad)


BOX = {"low": (0, 192, 256, 384), "top": (0, 0, 256, 192), "both": (0, 0, 256, 384)}


def sheet(names):
    """The sheets of one screen, or of a run of scenes (go_..), which share theirs."""
    s, made, name = SCREENS[names[0]], [], names[0]
    box = BOX.get(s["crop"], s["crop"])
    w, h = box[2] - box[0], box[3] - box[1]
    big = 2 if h <= 192 else 1
    seen, tiles = set(), []
    if "after" in s:  # the same pictures as another screen: only what differs
        seen = {Image.open(p).convert("RGB").crop(box).tobytes() for p in (COVER / s["after"] / "en").glob("*_[0-9][0-9].png")}
    for one, shot in ((n, x) for n in names for x in shots(n)):
        en, jp = ((Image.open(COVER / one / side / f"{shot}.png").convert("RGB").crop(box) if (COVER / one / side / f"{shot}.png").exists()
                   else Image.new("RGB", (w, h), (90, 0, 0))) for side in ("en", "jp"))
        if en.tobytes() not in seen:
            seen.add(en.tobytes())
            tiles.append((f"{one} {shot}", en, jp))
    tw, th = w * big + w + 6, h * big + 14
    cols, rows = 1560 // tw, 1600 // th
    for k in range(0, len(tiles), cols * rows):
        part = tiles[k:k + cols * rows]
        im = Image.new("RGB", (min(cols, len(part)) * tw, -(-len(part) // cols) * th), (40, 0, 40))
        d = ImageDraw.Draw(im)
        for i, (label, en, jp) in enumerate(part):
            x, y = i % cols * tw, i // cols * th
            d.text((x + 2, y), label, (255, 255, 0))
            im.paste(en.resize((w * big, h * big), Image.NEAREST), (x, y + 12))
            im.paste(jp, (x + w * big + 2, y + 12))
        out = TOUR / f"{name}_{k // (cols * rows):02d}.png"
        im.save(out)
        made.append(out)
    return made


def sheets(names):
    TOUR.mkdir(parents=True, exist_ok=True)
    go = [n for n in names if n.startswith("go_")]
    groups = [[n] for n in names if n not in go] + [go[k:k + 3] for k in range(0, len(go), 3)]
    with ProcessPoolExecutor(8) as ex:
        made = {f for fs in ex.map(sheet, groups) for f in fs}
    if set(names) == set(SCREENS):
        for old in set(TOUR.glob("*.png")) - made:
            old.unlink()
    print(len(made), "sheets ->", TOUR)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] in (["run"], ["run-en"]):
        import tour
        tour.strings()  # the build may have moved the code strings: a list of the old addresses credits the wrong ones
        sys.exit(play(a[1:] or list(SCREENS), ("en", "jp") if a[0] == "run" else ("en",)))
    elif a[:1] == ["sheets"]:
        sheets(a[1:] or list(SCREENS))
    elif a == ["list"]:
        print(*(f"{n}\t{len(shots(n))}\t{s['start']}" for n, s in SCREENS.items()), sep="\n")
    else:
        sys.exit(__doc__)
