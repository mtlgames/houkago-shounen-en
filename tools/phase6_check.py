"""Phase 6 check: every line English and clean, every chapter with a current story verdict, every graphics row drawn or kept on purpose."""
import os
import subprocess
import sys

from skill import SCRIPTS

GATE, STORY = os.path.join(SCRIPTS, "qa_gate.py"), "work/qa/story/"
for args in (["tools/batches.py", "lint"],
             ["tools/batches.py", "chapters"],
             [GATE, "init", STORY + "manifest.tsv", STORY + "chapters", "--glob", "*.txt"],
             [GATE, "check", STORY + "manifest.tsv", STORY + "verdicts"],
             ["tools/fit.py"],
             ["tools/draw.py", "check"]):
    if subprocess.call([sys.executable, "-X", "utf8", *args]):
        sys.exit(f"failed: {' '.join(args)}")
