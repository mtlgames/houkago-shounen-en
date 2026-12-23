"""Phase 2 check: every scene of scenes.tsv, two edited saves and a sample of the string viewer, all from cold boots.

  phase2_check.py [--resume]     --resume keeps the states already made from this build. Exit 1 on any miss.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS

PY = [sys.executable, "-X", "utf8"]
SAVES = ROOT / "work/saves"
CASES = {
    "full": ["money=9999", "owned[*]=255", "match[*]=0x06318C63", "story_day=5", "day=25"],
    "s0140": ["script=S_0140", "story_day=7", "day=27"],
}


def run(*args):
    if subprocess.call([*PY, *map(str, args)], cwd=ROOT):
        sys.exit(f"FAIL: {' '.join(map(str, args))}")


save = ROOT / "tools/debug/save.py"
run(save, "base", SAVES / "base.dsv")
for name, fields in CASES.items():
    run(save, "edit", SAVES / "base.dsv", SAVES / "edited" / f"{name}.dsv", *fields)
route = [r for r in (ROOT / "tools/routes/continue.txt").read_text(encoding="utf-8").splitlines() if r[:1] != "#"]
run(ROOT / "tools/debug/view.py", "S_0020", "1-60")
run(f"{SCRIPTS}/scene_states.py", "regen", "tools/debug/scenes.tsv", "--rom", "build/houkago_en.nds", "--warp",
    "tools/debug/warp.lua", "--out", "work/states", "--jobs", 10, "--sav-cases", "work/saves/edited/*.dsv",
    "--sav-route", ";".join(route), "--sav-flag", "0206137F=09", *sys.argv[1:])
