"""Build build/houkago_en.nds from the checked dump. No edits yet, so the output is byte-identical to the original."""
import sys
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import check_rom  # noqa: E402
import ndsrom  # noqa: E402

ROM = ROOT / "rom" / "Houkago Shounen (Japan).nds"
OUT = ROOT / "build" / "houkago_en.nds"


def build_bytes(orig):
    return ndsrom.save(ndspy.rom.NintendoDSRom(orig), orig)


if __name__ == "__main__":
    check_rom.check()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_bytes(build_bytes(ROM.read_bytes()))
    print(OUT.relative_to(ROOT))
