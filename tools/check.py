"""One-command check (the pre-commit hook runs it): every test file under tests/, side by side. Exit 1 on any failure."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
files = sorted((ROOT / "tests").glob("test_*.py"))
runs = [subprocess.Popen([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "-p", "no:cacheprovider", str(f)], cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8") for f in files]
for f, run in zip(files, runs):
    print(f.name, run.communicate()[0], sep="\n")
sys.exit(not files or any(run.returncode for run in runs))
