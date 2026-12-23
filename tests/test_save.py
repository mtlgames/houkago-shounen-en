"""Save editor (tools/debug/save.py) on a save image built here; the header bytes and their checksum are game-written."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "debug"))
import save

HEADER = bytes.fromhex("01000000303c00001c3908022857c3ff")


def image():
    d = bytearray(b"\xff" * 0x10000)
    d[:16] = HEADER
    for i in (1, 3):
        a = 0x10 + i * save.STEP
        d[a : a + save.STEP] = bytes(save.SIZE) + save.MAGIC.ljust(16, b"\0")
    save.fix(d)
    return bytes(d)


def test_checksum_matches_the_game():
    assert save.checksum(HEADER[:14]) == 0xFFC3


def test_edit_changes_every_copy_and_keeps_checksums():
    d = save.edit(image(), ["name=おさむ", "money=9999", "script=S_0140", "owned[*]=255", "match[29]=7"])
    assert [i for i, _ in save.slots(d)] == [1, 3]  # exits on a bad checksum
    for _, a in save.slots(d):
        assert d[a + 5 : a + 12] == "おさむ".encode("cp932") + b"\0"
        assert d[a + 0x59C : a + 0x59E] == b"\x0f\x27"
        assert d[a + 0x188 :].startswith(b"data/S_0140.ws\0")
        assert d[a + 0x5C8 : a + 0x5E4] == b"\xff" * 28 and d[a + 0x5EC + 29 * 4] == 7
    assert d[0x10 : 0x10 + save.STEP] == b"\xff" * save.STEP  # the empty slot stays empty


@pytest.mark.parametrize("bad", ["money=65536", "name=" + "あ" * 8, "nope=1", "match[30]=1"])
def test_edit_refuses(bad):
    with pytest.raises(SystemExit):
        save.edit(image(), [bad])
