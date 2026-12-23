# Text: encoding, files, pointers, control codes

`python -X utf8 tools/unpack.py` writes everything below to `work/` (`dec/` text and script files, `code/` ARM9 and
overlays). Disassemble with `tools/armx.py fn MOD:ADDR [N]` and `tools/armx.py xref ADDR`.

## Encoding: verified

Shift-JIS (cp932), two bytes a character, 12-px cells, no table file needed. Proof: all 45,404 `.mes` lines decode
(`tests/test_recon.py::test_mes_lines`), and `tools/lua/textlog.lua` on a cold boot logged 33 of 33 `S_op` messages
passing the glyph lookup.

Single-byte characters are not text. The glyph lookup (font.md) always reads two bytes, so plain ASCII or half-width
kana has no glyph. The dump holds one half-width run, `･･･` in `S_0260_e01.mes` line 134.

## Where the text is

| Where | Count | Format | State |
|---|---|---|---|
| `data/*.mes` (99, LZ10 except two) | 45,404 lines, 41,226 with text, 13,907 distinct | `NNNNNN:"text"` CRLF, ids 1..n per file | verified, `test_mes_lines` |
| `data/*.ws` (99) data segment | 2,184 kana strings, 569 distinct | NUL-terminated, reached by pointers in the script code | verified, `test_ws_strings_have_pointers` |
| ARM9 `0x0204BD48`, `0x02050D54`-`0x02050D68`, `0x020552E8`-`0x02055358` | 12 | NUL-terminated, u32 pointers | verified by reading |
| ovl1 `0x020B1DA7`-`0x020C4488` | 374 | same: names, items, menus, save text | verified by reading |
| ovl2 `0x0208271C`-`0x02083830` | 58 | same: file select, time setting, name entry | verified by reading |
| ovl3 `0x02085300`-`0x0208724C` | 221 | same: minigame talk and help | verified by reading |
| ovl4 `0x020817B4`-`0x020838DC` | 213 | same: minigame talk and help | verified by reading |
| ovl5 `0x02081920`-`0x020837C0` | 213 | same: menko talk and help | verified by reading |
| ovl6 `0x02079AB0`-`0x0207A5FC` | 30 | same: name entry | verified by reading |

The code counts are pointed-to strings with at least one kana. `script/` ([format](../script-format.md)) lists all of them, all-kanji
and all-symbol ones included; `tests/test_text.py` checks that no string is left over. The same strings repeat across ovl3/4/5.

**Line pairs:** in every `.mes`, an odd line is the speaker of the even line after it. All 21,989 say calls pass (n, n + 1).

**The loader's special bytes** (ovl1 `0x0207ED10`): a quote, CR or LF ends a line, and a colon makes it read the six bytes before
as a line id. None may appear in a message; `mes_insert` refuses them. Phase 5 has to give English other codes for `"` and `:`.

**Fixed arrays:** some code strings are copied byte by byte or indexed, so they can't move or grow (`by_address` in
`gametext.py` finds them): 23 default names at `0x0204BD48`, 16 bytes each; the file-select defaults at `0x0208271C` and
`0x0208273C`; `0x020826DC`, `0x020826E7`, `0x020B1DA7`; and digit and kana tables of 3 bytes a glyph.

`dbg_mes`, `dbg_sel`, `dbg_snd` are developer scripts. `S_001a.mes` has raw blank lines after line 101 (test scene).

## Message ids: verified

A script draws a `.mes` line by its id. `textlog.lua` logs each id (`M` lines); the logged ids matched the file's lines.

## `.ws` scripts: verified; code and system calls in [scripts.md](scripts.md)

Header text `(C)2005 WILL CO.LTD. SCRIPT DATA`, then from 0x24 four u32: code size, data-segment offset, data size,
total size. In all 99 files the data segment starts at the code end rounded to 16. Strings are referenced from the code
as offsets into the data segment. A string can move only with every pointer to it.

## Control codes in messages: verified by disassembly

The main loop is ovl1 `0x020842AC`; on `!` it calls `0x02084A18`, the only caller. Digits are fixed width.

| Code | Digits | Effect | Uses |
|---|---|---|---|
| `!co` | 2 | text colour (11 person, 12 place, 13 thing, 15 normal: seen in the script) | 16,616 |
| `!wa` | 3 | wait (context +0x30) | 720 |
| `!sp` | 2 | text speed (context +0x28), a guess from the name | 23 |
| `!se` | 2 | play a sound (`0x02027090`), a guess from the name | 0 |
| `!na` | 2 | insert name N from the 15-byte table at `0x0206CC65` | 1 |
| `!nc` | 2 | insert the string at `0x0206CDBE`, number read and ignored | 0 |
| `!ng` | 2 | insert the string at `0x0206CDCD`, number read and ignored | 0 |
| `!<kana>!` | - | insert a variable, looked up by its Japanese name | about 19,000 |

- **A stray `!` can hang the game.** After `!c`, `!s` or `!n` an unknown second letter reaches an endless loop
  (`0x02084ABC`, `0x02084B24`, `0x02084BCC`). `!w` plus anything but `a` eats both letters; any other ASCII letter is eaten.
  `gametext.english` turns every `!` that is not part of a known code into a letter cell, so English may use it freely.
- `!<kana>!`: `0x02084FBC` copies the name up to the next `!` into a 15-byte stack buffer and `0x02085944` compares it
  with the 29 names at `0x020B1E58` (16 bytes each). Keep these keys in Japanese in the English script; translate the
  values they insert.
  - 0-22: character names, value from the 15-byte table at `0x0206CC65` through `0x020859A0`, which adds a suffix by
    who speaks: signed byte `[speaker * 23 + name]` of the table at `0x020B2028`. -1 or 0 none, 1 君, 2 ちゃん, 3 さん,
    4 first character + っちゃん, 5 first two characters + ちゃん (4 and 5 cut the name with limits of 3 and 5 bytes;
    that these count the NUL is a guess). For the hero (name 0), a byte of 0x41 or more at `0x0206D210 + speaker`
    (friendship, a guess) replaces the result with the nickname at `0x0206CDBE`. Verified by disassembly otherwise.
    English takes 4 and 5 from a table of finished nicknames ([engine.md](engine.md)).
  - 23 夢 (dream, `0x0206CDD0`), 24 時, 25 分, 26 おまいり, 27 数, 28 数２: numbers drawn as full-width digits.
- Code strings have codes of their own, seen in the text and not traced: `@` line break (one string has `*`), `cNN`..`c14` colour,
  `c`..`c` highlight, `c*NNc` the name with index NN, `%s`.
- `\n` is a line break. `|KUCHIPAKU_OFF` occurs once; the drawer ignores it.
- `S_0260.mes` has one `co12基地co15` without its `!`: a typo in the original that shows on screen.

## Names: verified

Default values in ARM9 from `0x0204BD48`, 15 bytes each including the NUL, so 7 full-width characters. The player can
change the hero's name, nickname, class, dream, and the cat's and friends' names, and the save keeps them.

## Layout: partly verified

Seen in the running game: dialogue starts at x = 14, lines are 16 px apart. The longest original lines are 2 lines of
19 characters. Phase 5 measures every box.
