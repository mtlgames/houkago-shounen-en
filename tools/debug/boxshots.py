"""The shot of every box in docs/boxes.tsv, taken from the marker build: work/qa/boxes/<shot>.png (docs/re/debug.md).

  boxshots.py [SHOT ..]    build the two ROMs, warp, play the routes, save the shots (all, or only these)

SHOTS says which screen shows which groups; docs/boxes.tsv names the file. marker.nds fills each text to its limit, named.nds
is Japanese but for names, to show what the game puts together itself: suffixes, nicknames, a room named after its owner.
"""
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import save  # noqa: E402
import skill  # noqa: E402
import view  # noqa: E402

OUT, RUN, BASE = ROOT / "work/qa/boxes", ROOT / "work/qa/boxes/run", ROOT / "work/saves/base.dsv"
ROMS = {"marker": [], "named": [
    "--set", "arm9:0204bd48=Osamu", "--set", "arm9:0204bd58=Atsushi", "--set", "arm9:0204bd68=Kazu",
    "--set", "arm9:0204bd78=Yoshio", "--set", "arm9:0204bda8=Takeshi", "--set", "arm9:0204bde8=Mayumi",
    "--set", "arm9:0204be48=Setsuko", "--set", "arm9:0204be58=Miyo", "--set", "arm9:02050d60='s room",
    "--set", "ovl1:020be398=-kun", "--set", "ovl1:020be39c=-chan", "--set", "ovl1:020be3a4=-san", "--set", "ovl1:020be3ac=cchan",
    "--set", "ovl1:020b1da7=Rice Cracker Granny", "--set", "ovl2:020837f8=Osamu", "--set", "ovl2:02083800=Osa-kun",
    "--set", r"S_0130:498=!おさむ! !あつし! !よしお!\n!たけし! !まゆみ! !せつこ! !みよ!"]}
FILE = "700 -;6 t128,96;500 -;6 t128,96;330 -"  # cold boot to the save slots
SAVES = {"file": [], "full": ["owned[*]=255", "won=255"]}  # fields set in the save base.dsv


def keys(button, n, wait):
    return ";".join([f"4 {button};{wait} -"] * n)


# shot: (ROM, scene or save, route from there); a scene "S_0130 op0504" is the first such text in the string viewer
SHOTS = {
    "say": ("marker", "S_0130", "20 -"),
    "ask": ("marker", "S_0010 op0502", ""),
    "narration": ("marker", "S_op", "440 -"),
    "help": ("marker", "S_0130 op0628", ""),
    "suffix": ("named", "S_0130 497,498", ""),
    "shopkeeper": ("named", "S_0050 117,118", ""),
    "room": ("named", "day_05", "20 -"),
    "name": ("marker", "file", "4 a;200 -"),
    "slot_new": ("marker", "file", "4 -"),
    "name_ask": ("marker", "file", "4 a;200 -;4 start;40 -;4 a;100 -"),
    "slot": ("marker", "file", "4 down;30 -;4 a;150 -"),
    "erase": ("marker", "file", "4 down;30 -;4 a;120 -;4 down;30 -;4 a;120 -"),
    "erased": ("marker", "full", "4 down;30 -;4 a;120 -;4 down;30 -;4 a;90 -;4 left;20 -;4 a;200 -"),
    "card_none": ("marker", "file", f"4 down;30 -;4 a;120 -;{keys('down', 3, 30)};4 a;160 -"),
    "card": ("marker", "full", f"4 down;30 -;4 a;120 -;{keys('down', 3, 30)};4 a;160 -"),
    "save": ("marker", "save", "10 -"),
    "items": ("marker", "menu_items", "10 -"),
    "sweets": ("marker", "menu_sweets", "60 -"),
    "caps": ("marker", "menu_caps", "60 -"),
    "album": ("marker", "menu_album", "10 -"),
    "menko": ("marker", "menu_menko", "30 -;4 y;60 -"),
    "menko_text": ("marker", "menu_menko", "60 -;4 y;90 -"),
    "cars": ("marker", "menu_cars", "30 -;4 y;60 -"),
    "cars_text": ("marker", "menu_cars", "60 -;4 y;90 -"),
    "memo": ("marker", "menu_friend", "60 -"),
    "friends": ("marker", "menu_friends", "10 -"),
    "no_items": ("marker", "S_0010", "4 x;60 -;4 a;200 -"),
    "unknown": ("marker", "S_0010", "4 x;60 -;4 right;20 -;4 a;120 -;4 a;200 -"),
    "clock": ("marker", "menu_clock", "60 -;4 a;30 -"),
    "clock_done": ("marker", "menu_clock", "60 -;4 down;30 -;4 a;60 -"),
    "radio": ("marker", "radio", "30 -"),
    "shop": ("marker", "shop", "60 -"),
    "shop_ask": ("marker", "shop", "60 -;4 a;60 -"),
    "shop_say": ("marker", "shop", f"60 -;{keys('down', 23, 14)};60 -;4 a;70 -"),
    "game": ("marker", "mg1", "60 -;4 y;90 -"),
    "game_help": ("marker", "mg1", "60 -;4 y;90 -;4 y;60 -;4 a;200 -"),
}


def emu(rom, out, *args):
    out.mkdir(parents=True, exist_ok=True)
    with (out / "emu.log").open("w", encoding="utf-8") as log:
        return subprocess.call([sys.executable, "-X", "utf8", f"{skill.SCRIPTS}/emu.py", str(rom), "--out", str(out), *args],
                               stdout=log, stderr=log, cwd=ROOT)


def rom_of(name):
    return ROOT / f"build/{name}.nds"


def build(name):
    return subprocess.call([sys.executable, "-X", "utf8", str(ROOT / "tools/debug/marker.py"), "--out", str(rom_of(name)),
                            *ROMS[name]], cwd=ROOT, stdout=subprocess.DEVNULL)


def state(job):
    """A savestate at the start of the routes of one scene."""
    rom, scene = job
    dst = RUN / rom / f"{scene}.dst"
    if scene in SAVES:
        sav = RUN / rom / f"{scene}.dsv"
        sav.parent.mkdir(parents=True, exist_ok=True)
        sav.write_bytes(save.edit(BASE.read_bytes(), SAVES[scene]))
        start = ["--sav", str(sav), "--route-str", FILE]
    else:
        start = ["--script", "tools/debug/warp.lua", "--var", f"SCENE='{scene}'", "--frames", "500"]
    return emu(rom_of(rom), RUN / rom / f"at_{scene}", *start, "--state-out", str(dst))


def shot(name):
    rom, scene, route = SHOTS[name]
    out = RUN / name
    if " " in scene:  # a text of a script, in the string viewer
        script, want = scene.split()
        if want == "op0628":  # not a kind the viewer knows: menu, wait, four lines, wait
            r = next(r for _, op, r in view.rom_calls(script, rom_of(rom)) if op == 0x628)
            calls = "{{op=0x625},{op=0x901,60},{op=0x628,%d,%d,%d,%d},{op=0x901,200}}" % (r["ax"], r["bx"], r["cx"], r["dx"])
            rc, png = emu(rom_of(rom), out, "--script", "tools/debug/warp.lua", "--var", f"SCENE='{script}'", "--var",
                          f"VIEW={calls}", "--frames", "420"), out / "final.png"
        else:
            pick = [i for i in view.items(script, rom_of(rom)) if i[1] == want or i[1].startswith(want + ":")][:1]
            rc = view.run(script, rom_of(rom), out, pick, 0)[1] if pick else 1
            png = next((out / "b00000").glob("v*.png"), None)
    else:
        rc, png = emu(rom_of(rom), out, "--state-in", str(RUN / rom / f"{scene}.dst"), "--route-str", route), out / "final.png"
    if rc or not png or not png.exists():
        return f"{name}: no shot (exit {rc})"
    shutil.copyfile(png, OUT / f"{name}.png")


def main():
    names = sys.argv[1:] or list(SHOTS)
    os.environ.setdefault("EMU_SLOTS", "12")
    shutil.rmtree(RUN, ignore_errors=True)
    OUT.mkdir(parents=True, exist_ok=True)
    if not BASE.exists():
        save.base(BASE, ROOT / "build/houkago_en.nds")
    roms = {SHOTS[n][0] for n in names}
    states = {SHOTS[n][:2] for n in names if " " not in SHOTS[n][1]}
    with ThreadPoolExecutor(6) as ex:
        if any(ex.map(build, roms)):
            sys.exit("no marker build")
        for (rom, scene), rc in zip(states, ex.map(state, states)):
            if rc:
                sys.exit(f"{scene} of {rom}.nds did not load, see {RUN / rom / f'at_{scene}'}")
        bad = [b for b in ex.map(shot, names) if b]
    print(*bad, f"{len(names) - len(bad)} of {len(names)} shots in {OUT}", sep="\n")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
