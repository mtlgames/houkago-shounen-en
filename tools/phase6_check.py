"""Phase 6 check: every line English and clean, every chapter with a current story verdict, every graphics row drawn or kept on purpose."""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from skill import SCRIPTS

GATE, STORY = os.path.join(SCRIPTS, "qa_gate.py"), "work/qa/story/"
CHAINS = [[["tools/batches.py", "lint"]],
          [["tools/fit.py"]],
          [["tools/draw.py", "check"]],
          [["tools/batches.py", "chapters"],
           [GATE, "init", STORY + "manifest.tsv", STORY + "chapters", "--glob", "*.txt"],
           [GATE, "check", STORY + "manifest.tsv", STORY + "verdicts"]]]


def chain(steps):
    """Run steps in order, stop at the first that fails -> (its command or None, all output)."""
    text = ""
    for args in steps:
        r = subprocess.run([sys.executable, "-X", "utf8", *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8")
        text += r.stdout
        if r.returncode:
            return " ".join(args), text
    return None, text


with ThreadPoolExecutor(len(CHAINS)) as pool:
    results = list(pool.map(chain, CHAINS))
for _, text in results:
    print(text, end="")
failed = [f"failed: {args}" for args, _ in results if args]
sys.exit("\n".join(failed) or None)
