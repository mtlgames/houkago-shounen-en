# `.ws` scripts and the story engine

Header fields: [text.md](text.md). `python tools/wsdis.py` lists a script's code (`asm`), its system calls (`ops`) and every
call site of one call with its arguments (`find`). Addresses are for the retail dump.

## The code is 16-bit x86, run by an emulator in ARM9: verified

`tools/wsdis.py` disassembles all 99 scripts; `tools/debug/warp.lua` runs any of their functions.

- Entry `0x0201AE58`(offset): runs script code from that offset, relative to the code segment (file + 0x200).
  `0x02024668` sets ax, bx, cx, dx. Label 0 is the set-up, called right after loading.
- System call: the script's library wrapper stores the call number in a data word, 0 in the next word, then reads the
  result. The dispatcher `0x0201DE6C` maps the number to its handler. Arguments are in ax, bx, cx, dx.
- Loader `0x0207ED10` (overlay 1): name ending `.ws` -> loads the `.mes` of the same name, indexes its lines by id, loads
  the `.ws`, runs label 0. Script buffer pointer `0x020C8654`, `.mes` buffer `0x020C8658`, line index `0x020C865C`.
- The loader sizes and unpacks the `.mes` as LZ10 whatever its first byte is. **A `.mes` must be stored LZ10-compressed.**

`S_0140b.mes` and `S_item.mes` are stored uncompressed on the retail cart, so the game can't load these two scripts: warping
to either one hangs in the line index loop (`0x0207EEA0`) with a garbage length. So a player should never see their text.
`S_0140b` looks like an earlier version of `S_0140` (a guess, from the name).

## System calls that show text: verified in the game's own box (`tools/debug/view.py`)

| Call | Handler | Arguments |
|---|---|---|
| 0501 | `0x0201BF18` | say: speaker line id, text line id, box side, style |
| 0502 | `0x0201BF9C` | menu: speaker, question, row of pointers to the choices ending in 0; dx unknown |
| 0504 | `0x0201C134` | narration, time |
| 0506 | `0x0201C17C` | say: speaker, text |
| 0003 | `0x0201AF84` | place name of the scene (from the strings passed; not traced further) |
| 0B06 | `0x0201DAA4` | the same with another handler |
| 0628 | not traced | help box: four lines, one string each |
| 0002 | `0x0201AF60` | `printf` for the developers, not shown |

All but 0501 take strings of the script's data segment.

## Data segment: verified by `tests/test_text.py`

- The game copies it into a zeroed 64 KB segment (`0x0202438C`), length = data size + (code size & 15). The scripts use one or two
  words behind it as variables, never more than 0x40 bytes, so longer strings go behind that.
- Every string shown has exactly one pointer: a `mov reg, imm16` at the call, or a word of a menu row. Many scripts also carry
  menus nothing refers to, such as the library's yes/no at 0xCCA.
- Menu rows sit in a group before their strings. A call takes one row, a computed row of the group (`add cx, table`), or a row
  picked by a helper function.
- A coordinate can equal a string's address (0xCCC is 0.8 in 1/4096ths). Rewrite a pointer only where a call uses it.

## Which scripts run: verified by `test_dead_scripts`

ARM9 starts only `S_op`; every other script is started by name from a script. 12 are never named by one that runs: `S_001a`,
`S_001a_e01`, `S_001c`, `S_002a`, `S_002b`, `S_0140b`, `S_HEvent`, `S_item`, `S_nsd`, `dbg_mes`, `dbg_sel`, `dbg_snd`.

Others used here: 0601/0602 set and get a variable, 0605/0606 flags, 0B03 start minigame N (0-14), 0B0B shop, 0B0C radio,
0B0D and 0B0E eremeka crane. Handlers of the rest are in the dispatcher.

## State in RAM: verified by warping

| Address | Meaning |
|---|---|
| `0x0206137D` / `0x0206137F` | next / current game state: 9 story, 10 title, 11-13 `mg1`-`mg3`, 14 name entry |
| `0x0204B7CC` | table of state entry functions, 4 bytes each |
| `0x020C83B4` | story engine struct; +0x70 a counter that stays above 0 in events, +0x84 the script's opening-event callback |
| `0x020C8474` | what the engine shows: 0 field, 2 choice, 3 menu, 7 minigame, 13 dialogue |
| `0x020C84F4` | dialogue box: +0 state (3 typing, 2 finished), +0x28 frames per character, +0x30 wait |
| `0x0206CC60` | save block, 0x3C30 bytes; fields in `tools/debug/save_layout.tsv`; new-game init `0x02024EC4` |

## Save file: verified (the editor's saves load through Continue)

EEPROM, 64 KB. 0x00: header of 16 bytes: u32 last slot, u32 size 0x3C30, 6 bytes of garbage, u16 checksum of the first 14.
0x10 + N * 0x3C40: slot N (0-2 the player's, 3 the backup of the last one written): the save block, then a 16-byte trailer
that starts with `NYHGJ01` and ends with the u16 checksum of the block.

Checksum `0x02027C48`, seed 0x5678: high byte = xor of all bytes, low byte = sum of all bytes. When the low byte is 0x80 or
more the high byte reads FF, because the game sign-extends it.
