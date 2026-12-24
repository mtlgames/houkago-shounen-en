# The text in `script/`

`tools/gametext.py` reads the text out of the dump and puts the English back; `build.py` runs it. `gametext.py dump` only writes
files that are missing, so it never overwrites English. `tests/test_text.py` holds the files to the dump: change `en`, nothing else.

One JSON list per file:

| File | Text |
|---|---|
| `S_*.json` | one story script: its `.mes` lines, with the strings of its `.ws` placed where the script shows them |
| `speakers.json` | the 70 speaker names; each is used for every line of that speaker |
| `arm9.json`, `ovl1.json`..`ovl6.json` | code strings: names, items, menus, minigames ([where](re/text.md)) |

| Field | Meaning |
|---|---|
| `id` | `S_0010:102` = line 102 of `S_0010.mes`; `S_0010.ws:1368` = data offset; `ovl1:020be690` = RAM address |
| `box` | `say` dialogue, `ask` the question above a menu, `choice` one row of it, `narration`, `place` the place name of a scene, `help` one line of a four-line help box, `speaker`. Code strings have none yet |
| `speaker` | who says it, in Japanese |
| `jp`, `en` | the text; `en` empty = stays Japanese. A story line of only names and punctuation needs none: `gametext.load` gives it Latin punctuation (`marks`) |
| `same` | id of an earlier entry with the same box kind, speaker and Japanese. Its `en` is used here too, unless this entry gets its own |
| `ptr` | where the pointers to the string are; the inserter rewrites them |
| `max` | most bytes the string can have: a fixed array that can't grow |

Inside the text: `\n` is a line break in story text, `@` in code strings, `[XX]` a raw byte. The control codes (`!co11`, `!name!`,
`c02..c14`, `c*03c`, `%s`) are listed in [re/text.md](re/text.md).

## Room

A string that fits its old slot stays there. A longer one moves and its pointers follow:

- `.mes`: the file just grows.
- `.ws`: behind the script's data, up to 56 KB in all.
- Overlays: behind the overlay's variables. Overlay 1 then reaches into the main heap, so the inserter moves the heap start
  (`0x02037184`) up.
- ARM9: can't grow. Its 11 strings must fit their slots, its 23 default names 14 bytes (the save keeps 15 with the NUL).
- `max`: must fit. The build stops with the id and size if it doesn't.

## Left out

12 scripts that no player can reach: `DEAD` in `gametext.py`. Nothing the game starts leads to them, and `test_dead_scripts` proves
it. So are the developers' `printf` strings, choices of menus no code refers to, and digit and kana tables.
