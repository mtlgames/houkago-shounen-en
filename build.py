"""Build build/houkago_en.nds from the checked dump and the English in script/."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import ndspy.code
import ndspy.rom
from ndspy import _common

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import check_rom  # noqa: E402
import draw  # noqa: E402
import engine  # noqa: E402
import gametext  # noqa: E402
import layers  # noqa: E402
import ndsrom  # noqa: E402

ROM = ROOT / "rom" / "Houkago Shounen (Japan).nds"
OUT = ROOT / "build" / "houkago_en.nds"
TITLE = "Houkago Shounen\nKonami Digital Entertainment"  # in the DS menu; the dump has the kana title in all 6 languages


def banner(old):
    """The DS-menu icon with the English title in each language, and its checksum."""
    out = old[:0x240] + TITLE.encode("utf-16-le").ljust(0x100, b"\0") * 6 + old[0x840:]
    return out[:2] + _common.crc16(out[0x20:0x840]).to_bytes(2, "little") + out[4:]


def build_bytes(orig, files={}, code={}, icon=None):
    """The edits are unpacked contents: files = {name in data/: bytes}, code = {"arm9" or overlay number: bytes}, icon = the banner."""
    rom = ndspy.rom.NintendoDSRom(orig)
    rom.iconBanner = icon or rom.iconBanner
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


def build(orig, script):
    """The English ROM with the text of `script` ({stem: [entry]}, as gametext.load gives it)."""
    files, code = gametext.unpack(orig)
    new_files, new_code = gametext.insert(files, code, script)
    rom = ndspy.rom.NintendoDSRom(orig)
    new_files["font12.char"] = rom.getFileByName("data/font12.char")
    for mod in engine.SITES:
        new_code.setdefault(mod, code[mod])
    engine.patch(new_files, new_code, code["arm9"], gametext.nicknames(script))
    new_files.update(draw.files(draw.reader(orig)))
    return build_bytes(orig, new_files, new_code, banner(bytes(rom.iconBanner)))


if __name__ == "__main__":
    check_rom.check()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_bytes(build(ROM.read_bytes(), gametext.load()))
    print(OUT.relative_to(ROOT))
