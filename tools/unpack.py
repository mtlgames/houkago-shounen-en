"""Unpack the dump into work/ for analysis: files/, dec/ (LZ10 removed), arc/ (WDFF decrypted), code/ (arm9, overlays)."""
import subprocess
import sys
from pathlib import Path

import ndspy.codeCompression
import ndspy.rom

import check_rom
import wdff

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Houkago Shounen (Japan).nds"
WORK = ROOT / "work"


def main():
    check_rom.check()
    rom = ndspy.rom.NintendoDSRom(ROM.read_bytes())
    data = rom.filenames["data"]
    for d in ("files/data", "dec", "arc", "code"):
        (WORK / d).mkdir(parents=True, exist_ok=True)
    for i, name in enumerate(data.files):
        (WORK / "files" / "data" / name).write_bytes(rom.files[data.firstID + i])
    (WORK / "code" / "arm9.bin").write_bytes(ndspy.codeCompression.decompress(rom.arm9))
    for i, o in rom.loadArm9Overlays().items():
        (WORK / "code" / f"ovl{i}_{o.ramAddress:08x}.bin").write_bytes(o.data)
    subprocess.check_call([sys.executable, str(ROOT / "tools" / "bioslz.py"), str(WORK / "files" / "data"), str(WORK / "dec")])
    n = plain = 0
    for f in sorted((WORK / "dec").glob("*.bin")):
        b = f.read_bytes()
        if b[:4] == b"WDFF":
            b = wdff.unwrap(b)
        else:
            plain += 1  # 16 archives are stored without the wrapper
        (WORK / "arc" / f.name.replace("_data_LZ", "")).write_bytes(b)
        n += 1
    print(f"{n} archives, {plain} of them stored without encryption")


if __name__ == "__main__":
    main()
