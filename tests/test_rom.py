"""The dump is the supported one, and unpacking then repacking all of it gives it back (skipped without the dump).
This is also the phase-3 check."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import ndspy.codeCompression
import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import bioslz  # noqa: E402
import build  # noqa: E402
import check_rom  # noqa: E402
import gfx  # noqa: E402
import layers  # noqa: E402
import ndsrom  # noqa: E402

needs_dump = pytest.mark.skipif(not build.ROM.is_file(), reason="needs the original dump in rom/")


@needs_dump
def test_dump():
    check_rom.check()


@needs_dump
def test_container_identity():
    orig = build.ROM.read_bytes()
    assert ndsrom.save(ndspy.rom.NintendoDSRom(orig), orig) == orig


@needs_dump
def test_identity_build():
    """Every data/ file, archive member, overlay and the ARM9 go through the unpackers and the build's packers."""
    orig = build.ROM.read_bytes()
    rom = ndspy.rom.NintendoDSRom(orig)
    folder = rom.filenames["data"]
    raw = rom.files[folder.firstID:folder.firstID + len(folder.files)]
    with ProcessPoolExecutor(6) as ex:
        files = dict(zip(folder.files, ex.map(layers.plain, raw, chunksize=16)))
    assert len(files) == 1177 and sum(files[n] != r for n, r in zip(folder.files, raw)) == 1168
    for name, data in files.items():
        if name.endswith(".bin"):
            files[name] = gfx.pack(gfx.members(data))
    code = {n: o.data for n, o in rom.loadArm9Overlays().items()}
    code["arm9"] = ndspy.codeCompression.decompress(rom.arm9)
    assert len(code) == 8 and all(len(code[n]) > len(rom.files[o.fileID]) for n, o in rom.loadArm9Overlays().items())
    new = build.build_bytes(orig, files, code)
    got = ndspy.rom.NintendoDSRom(new)
    assert [n for n, a, b in zip(folder.files, raw, got.files[folder.firstID:]) if a != b] == []
    assert new == orig  # not reached with a bad file, whose name says more than a 64 MiB diff


@needs_dump
def test_edits_land():
    """A longer script file and changed code come back out of the build, and nothing else changes."""
    orig = build.ROM.read_bytes()
    rom = ndspy.rom.NintendoDSRom(orig)
    i = rom.filenames.idOf("data/S_001a.mes")
    longer = layers.plain(rom.files[i]) + bytes(range(256)) * 20
    arm9 = bytearray(ndspy.codeCompression.decompress(rom.arm9))
    arm9[0x50C00:0x50C04] = b"EDIT"
    ovl6 = rom.loadArm9Overlays()[6]
    got = ndspy.rom.NintendoDSRom(build.build_bytes(orig, {"S_001a.mes": longer}, {"arm9": bytes(arm9), 6: ovl6.data + b"EDIT"}))
    assert layers.plain(got.files[i]) == longer
    assert got.loadArm9Overlays()[6].data == ovl6.data + b"EDIT"
    new9 = ndspy.codeCompression.decompress(got.arm9)
    end = int.from_bytes(new9[0xB7C:0xB80], "little")
    assert end == 0x02000000 + len(got.arm9)
    assert new9[:0xB7C] + new9[0xB80:] == bytes(arm9[:0xB7C] + arm9[0xB80:])
    assert [k for k, (a, b) in enumerate(zip(rom.files, got.files)) if a != b] == [ovl6.fileID, i]


@pytest.mark.parametrize("data", [b"", b"a", b"aaa", b"a" * 5000, b"abcabcabcx" * 900, bytes(range(256)) * 20])
def test_lz10_roundtrip(data):
    packed = bioslz.compress(data)
    assert bioslz.decompress(packed) == (data, len(packed))
