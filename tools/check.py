"""One-command check (the pre-commit hook runs it): every test file under tests/ and the text lint, side by side. Exit 1 on any failure."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLOW = "test_longer_text"  # a third of test_text.py: its own process
files = sorted((ROOT / "tests").glob("test_*.py"))
PYTEST = ["-m", "pytest", "-q", "-p", "no:cacheprovider"]
jobs = [(f.name, [*PYTEST, str(f), "--deselect", f"tests/test_text.py::{SLOW}"]) for f in files]
jobs += [(SLOW, [*PYTEST, f"tests/test_text.py::{SLOW}"]), ("lint", ["tools/batches.py", "lint"])]
runs = [subprocess.Popen([sys.executable, "-X", "utf8", *args], cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8") for _, args in jobs]
for (name, _), run in zip(jobs, runs):
    print(name, run.communicate()[0], sep="\n")
sys.exit(not files or any(run.returncode for run in runs))
