# English text engine

`tools/engine.py` patches the ARM9 and overlays 1-6; `tools/latin.py` holds the letters. `tests/test_engine.py` runs the hooks
in Unicorn, `tools/debug/boxshots.py` shows every box in the game. State: **verified** unless a line says otherwise.

## Letters
- The game reads two bytes a character and draws 12 x 12 cells. A cell of ours (lead bytes `0xEB`-`0xFC`, glyphs behind the
  original 3,563) holds one to three Helvetica letters and has a width of its own. `latin.encode` picks the fewest cells.
  Never reorder `latin.CELLS`: codes may sit in save files.
- `"`, `!` and `:` are cells too, so in English they are plain text, not the control codes of [text.md](text.md).
- Full-width letters, digits and `－` (typed by the player, or numbers the game makes) draw with the same narrow letters.
  Only the name entry keeps the 12-px ones (`raw`), because its cursor steps 12 px.

## Hooks
They sit in the game's glyph code table (`0x020513AC`, u32 made u16), then nicknames, a memo buffer and room for ARM9 strings
that grow. All renderers share one lookup (`0x020247F8`) and one blit (`0x02024A94`):
- `lookup` finds the glyph and its width; `blit` moves a character left by what the ones before it on its line saved. It
  knows "the next character" by address, step (12 or 13 px), row and canvas, and a drop shadow by the same address at most
  1 px away in x **and** y (some renderers copy every character to one address).
- `pen`, `plate_*`, `choice`, `row_pen`, `narration`, `measure`: places that counted characters to centre a text, size a
  name plate or break a line; they count pixels now.
- `split`, `line_*`, `memo_*`: descriptions and memos went through short stack buffers with 7 or 8 characters a line.
- `nick`: the game cut a name after one or two characters and put ちゃん behind it. It now takes a finished nickname from a
  table (`gametext.nicknames`), or the full name if the player renamed that friend.
- `SITES` lists every changed instruction with the original one; `patch` stops if the original is not there.

## Names
- Default names (`gametext.TYPED`) up to 7 letters are stored one full-width code a letter, as the name entry types them, so
  the player can edit them. A longer one is packed; the entry then deletes up to 3 letters at once.
- Limit of the name entry: 7 characters (dreams 10). It opens on the A-Z tab; `Y` switches between capitals and small letters.

## Boxes
`docs/boxes.tsv` has the limits, `tools/fit.py` checks the English against them and is the width gate.
- Buffers that crash or drop text when too long: `place` (24 bytes of stack), `friend`, `hero`, `shopkeeper`, `card` (a name
  over 11 cells is drawn off the screen), `memo` (255 bytes with the names put in).
- Shop rows are one string, name and price; the spaces between them line the prices up.
- The game compares the place names `自分の部屋` and `たつやの部屋` of the scripts with copies in the ARM9 and draws the name +
  `room` instead, so all copies need the same English (`fit.py` checks).
