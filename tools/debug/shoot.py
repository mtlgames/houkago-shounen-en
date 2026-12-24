"""Warp to scenes and shoot them, 6 emulators side by side: shoot.py SCENE .. [--rom ROM] [--frames 900] [--out NAME] -> work/qa/NAME.png

SCENE = a name of scenes.tsv. The sheet holds both screens of every scene, 6 in a row, in the order given.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402


def take(args, flag, default):
    if flag not in args:
        return default
    i = args.index(flag)
    value = args[i + 1]
    del args[i:i + 2]
    return value


def shoot(scene):
    folder = ROOT / "work/qa" / out / scene
    r = subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", rom, "--out", str(folder), "--script", "tools/debug/warp.lua",
                        "--var", f"SCENE='{scene}'", "--frames", frames], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    shot = folder / "final.png"
    return Image.open(shot).convert("RGB") if r.returncode == 0 and shot.exists() else None


args = sys.argv[1:]
rom, frames, out = take(args, "--rom", "build/houkago_en.nds"), take(args, "--frames", "900"), take(args, "--out", "shoot")
with ThreadPoolExecutor(6) as pool:
    shots = list(pool.map(shoot, args))
sheet = Image.new("RGB", (min(len(args), 6) * 260, -(-len(args) // 6) * 398))
d = ImageDraw.Draw(sheet)
for n, (scene, im) in enumerate(zip(args, shots)):
    x, y = n % 6 * 260, n // 6 * 398
    if im:
        sheet.paste(im, (x, y + 12))
    d.text((x, y), scene + ("" if im else " FAILED"), (255, 255, 0))
sheet.save(ROOT / "work/qa" / f"{out}.png")
print(ROOT / "work/qa" / f"{out}.png", [s for s, im in zip(args, shots) if not im] or "all shot")
sys.exit(None in shots)
