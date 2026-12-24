"""One-command check (the pre-commit hook runs it), side by side: every test file under tests/ (test_build.py audits a fresh build
against the dump), text lint, width gate, graphics rows, docs/polish.md ticked. Exit 1 on any failure."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLOW = "test_longer_text"  # a third of test_text.py: its own process
files = sorted((ROOT / "tests").glob("test_*.py"))
PYTEST = ["-m", "pytest", "-q", "-p", "no:cacheprovider"]
jobs = [(f.name, [*PYTEST, str(f), "--deselect", f"tests/test_text.py::{SLOW}"]) for f in files]
jobs += [(SLOW, [*PYTEST, f"tests/test_text.py::{SLOW}"]), ("lint", ["tools/batches.py", "lint"])]
if (ROOT / "rom").is_dir() and any((ROOT / "rom").glob("*.nds")):  # these read the dump
    jobs += [("fit", ["tools/fit.py"]), ("graphics", ["tools/draw.py", "check"])]
runs = [subprocess.Popen([sys.executable, "-X", "utf8", *args], cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8") for _, args in jobs]
failed = []
for (name, _), run in zip(jobs, runs):
    print(name, run.communicate()[0], sep="\n")
    if run.returncode:
        failed.append(name)
if "[ ]" in (ROOT / "docs/polish.md").read_text(encoding="utf-8"):
    failed.append("docs/polish.md has open items")
sys.exit(f"failed: {', '.join(failed)}" if failed or not files else 0)
