"""Build build/houkago_en.nds from the checked dump and the English in script/."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import ndspy.code
import ndspy.rom

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import check_rom  # noqa: E402
import gametext  # noqa: E402
import layers  # noqa: E402
import ndsrom  # noqa: E402

ROM = ROOT / "rom" / "Houkago Shounen (Japan).nds"
OUT = ROOT / "build" / "houkago_en.nds"


def build_bytes(orig, files={}, code={}):
    """The edits are unpacked contents: files = {name in data/: bytes}, code = {"arm9" or overlay number: bytes}."""
    rom = ndspy.rom.NintendoDSRom(orig)
    ids = [rom.filenames.idOf("data/" + name) for name in files]
    with ProcessPoolExecutor(6) as ex:
        arm9 = ex.submit(layers.pack_arm9, code["arm9"], rom.arm9PostData) if "arm9" in code else None
        numbers = [n for n in code if n != "arm9"]
        blocks = ex.map(layers.compress_code, [code[n] for n in numbers])
        packed = ex.map(layers.like, [rom.files[i] for i in ids], files.values(), chunksize=4)
        overlays = rom.loadArm9Overlays()
        for i, b in zip(ids, packed):
            rom.files[i] = b
        for n, b in zip(numbers, blocks):
            # a grown overlay carries its zeroed variables (BSS) itself, so it only ever takes over from that size
            overlays[n].bssSize = max(0, overlays[n].bssSize - (len(code[n]) - overlays[n].ramSize))
            overlays[n].ramSize, overlays[n].compressedSize = len(code[n]), len(b)
            rom.files[overlays[n].fileID] = b
        if arm9:
            rom.arm9 = arm9.result()
    rom.arm9OverlayTable = ndspy.code.saveOverlayTable(overlays)
    return ndsrom.save(rom, orig)


if __name__ == "__main__":
    check_rom.check()
    OUT.parent.mkdir(exist_ok=True)
    orig = ROM.read_bytes()
    OUT.write_bytes(build_bytes(orig, *gametext.insert(*gametext.unpack(orig), gametext.load())))
    print(OUT.relative_to(ROOT))
