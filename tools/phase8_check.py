"""Phase 8 is done when this exits 0: every sheet of the tour of this build has a passing verdict, and every text was shown.

The tour: tools/tour.py texts, sheets, strings; tools/screens.py run, sheets. Then the skill's qa_gate.py init, todo and vqa.py.
"""
import subprocess
import sys
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
CHECKS = (["qa_gate.py", "check", "work/qa/manifest.tsv", "work/qa/verdicts", "--polish", "docs/polish.md"],
          ["textcover.py", "work/qa/cover", "build/strings.tsv", "--waive", "docs/text_unshown.tsv"])

if __name__ == "__main__":
    sys.exit(any([subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / c[0]), *c[1:]], cwd=ROOT).returncode for c in CHECKS]))
