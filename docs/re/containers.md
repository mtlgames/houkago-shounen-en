# Header, compression, archives, free space

## Cartridge: verified

Game code YHGJ, 64 MiB, 1,185 files, SHA-1 in `rom.sha1`. ARM9 loads at `0x02000000`, entry `0x02000800`, compressed;
0x5D8B8 bytes unpacked. Its `2106C0DE` footer is present.

| Overlay | RAM | Size | BSS | Content |
|---|---|---|---|---|
| 0 | `0x020755C0` | 0x20 | 0 | stub |
| 1 | `0x020755C0` | 0x4EF40 | 0x4DE0 | story: dialogue, field, menus |
| 2 | `0x020755C0` | 0xE300 | 0x3D00 | title, file select |
| 3, 4, 5 | `0x020755C0` | 0x11CC0, 0xE340, 0xE220 | 0x820, 0x560, 0x5C0 | minigames |
| 6 | `0x020755C0` | 0x5060 | 0x20 | name entry |

All seven are compressed and share one address, so only one is loaded at a time.

## Compression: verified

Almost every file in `data/` is BIOS LZ10. Stored plain: `dlp_icon.char/.pltt`, `font12.char/.pltt`, `S_0140b.mes/.ws`,
`S_item.mes/.ws`, `sound_data.sdat`. `tools/bioslz.py` unpacks and packs. The original packer is greedy: longest match,
farthest on a tie, distance 2 or more. `test_identity_build` repacks all 1,168 files to the same bytes.

ARM9 and overlays use Nintendo's backward LZ. ndspy packs the same stream; `layers.compress_code` corrects the footer,
which counts trailing literals as compressed (raw prefix a multiple of 4). The same test covers all eight blocks.
The end address of the packed ARM9 is at `0x02000B7C`; the build updates it.

## WDFF archives: verified

`*_data_LZ.bin`, after LZ10: `WDFF`, u32 size, u32 1, u32 0, then the payload XORed with `(KEY[i % 14] + i) & 0xFF`,
`KEY = b"WILL CO.,LTD.\0"` (decoder at ARM9 `0x02006744`). 958 are encrypted, 16 are plain. `tools/wdff.py` does both
directions; `test_archives` rewraps every one byte-for-byte.

Payload: u32 count, then (offset, size) pairs, offsets counted from byte 4, each member zero-padded to 4 bytes
(`gfx.members`, `gfx.pack`; `test_identity_build`). Members: 3D models, textures (stored
bottom-up), 4bpp tiles, palettes, 16-bit tilemaps, sprite cell sets. `tools/gfx.py dump` turns them into PNGs.

## Free space

- **ROM:** data ends at `0x38BF4C0`; `0x740B41` bytes of 0xFF padding follow. Verified as unused: it is outside the
  header's used size and every file in the file table. Files can grow and move, NitroFS holds the offsets.
- **RAM:** no free run found in ARM9 or the overlays. The one zero run in ARM9, `0x02000BA1`-`0x02003000`, is a
  **guess**: not poisoned, don't use it before a trap-byte tour.
- **Room behind overlay 1:** the main heap runs `0x020C92E0`-`0x023E0000`, start literal at `0x02037184` (the only copy).
  `0x020C92E0` is exactly the end of ovl1 with its BSS. `gametext.insert` raises the literal when overlay 1 grows; hooks can
  go there the same way. Overlays 2-6 end far below it and can grow without touching the heap.
- **Tested (2026-12-24):** a ROM with every movable string moved (overlay 1 larger by 17 KB beyond its BSS) and 12 KB more in
  each reached `.mes` looked like the original for 1,300 frames in `S_op`, `S_0010`, `S_0130`, `S_0150`, `S_HEvent02`, `S_end`,
  `S_mg_start`, `mg1`-`mg3`, `menu_sweets`, `menu_friend`, `name`, `title` and `save`. Free heap was not measured, nor were other
  scenes run.

## Debug leftovers: verified as present, not started

ARM9 `0x02050C00`-`0x02050D44` holds a debug menu's labels (MAIN, SCRIPT, TITLE, NAME_INPUT, MG_001, MG_002, TEST and
staff test entries), and there are `dbg_*.mes/.ws` scripts. `tools/debug/warp.lua`
starts the same states, so the menu was not revived ([debug.md](debug.md)).

## Prior work

Two web searches on 2026-12-24 (English and Japanese/Chinese terms) found no patch or format notes for this game. They
do not prove there is none.
