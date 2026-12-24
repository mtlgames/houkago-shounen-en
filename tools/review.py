"""One review agent per file, 6 side by side (docs/decisions.md D8). Skips a NAME whose report exists.

    review.py NAME ..            pairs files work/review/NAME.txt               -> work/review/NAME.md
    review.py --story NAME ..    chapters work/qa/story/chapters/NAME.txt       -> work/qa/story/reports/NAME.md
    review.py --repeat NAME ..   reused lines work/p6/same/NAME.txt             -> work/p6/same/NAME.md
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
KINDS = {"": ("work/review", "work/review", "docs/reviewer-brief.md"),
         "--story": ("work/qa/story/chapters", "work/qa/story/reports", "docs/story-reviewer-brief.md"),
         "--repeat": ("work/p6/same", "work/p6/same", "work/p6/repeat-brief.md")}


def done(report):
    return report.exists() and "### Assessment" in report.read_text(encoding="utf-8")


def one(name):
    report = out / f"{name}.md"
    if done(report):
        return f"{name}: have it"
    prompt = f"{brief}\n\n# Dispatch\nRepo root {ROOT.as_posix()}. Review {(src / name).as_posix()}.txt per the brief above.\n"
    for _ in range(2):
        r = subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/review_agent.py", "claude:claude-opus-5-6:high", "--out", str(report)],
                           input=prompt, encoding="utf-8", capture_output=True, cwd=ROOT)
        if done(report):
            return f"{name}: {report.read_text(encoding='utf-8').split('### Assessment')[1].strip()[:160]}"
    return f"{name}: FAILED {r.returncode} {(r.stderr or r.stdout)[-300:]}"


names = sys.argv[1:]
kind = names.pop(0) if names[0].startswith("--") else ""
src, out = ROOT / KINDS[kind][0], ROOT / KINDS[kind][1]
out.mkdir(parents=True, exist_ok=True)
brief = (ROOT / KINDS[kind][2]).read_text(encoding="utf-8")
with ThreadPoolExecutor(6) as pool:
    lines = list(pool.map(one, names))
print("\n".join(lines))
sys.exit(any(": FAILED" in line for line in lines))
