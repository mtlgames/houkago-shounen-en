# Font

- `data/font12.char` (raw, not compressed): 3,563 glyphs, 12x12, 1 bit a pixel, 18 bytes a glyph, 64,134 bytes.
  **verified:** `test_font_covers_script`, and the rendered sheet reads correctly.
- Code table: 3,563 u32 at ARM9 `0x020513AC`, sorted Shift-JIS codes; glyph index = position. **verified:** same test;
  every two-byte character in the `.mes` files is in it.
- Lookup `0x020247F8(ptr)`: reads two bytes big-endian, binary search, returns -1 for a missing code. **verified** by
  disassembly and by hooking it (`tools/lua/textlog.lua`).
- Glyph copy `0x020248A4`, blit `0x02024A94`. Fixed advance: the callers step by 12 px. **verified** by disassembly for
  the renderers below; other callers are not all read.

| Renderer | Used for | State |
|---|---|---|
| `0x020262E8` | one dialogue character, glyph buffer `0x0206CBC4` (0x90 bytes) | verified, hook hits in dialogue |
| `0x0202B878`, `0x0202BA80` | menu strings in 12-px cells | verified by disassembly, screens not matched |
| `0x020263DC` and the function after it | choices and banners | guess |

For phase 5: half-width letters need either a variable-width hook in these renderers or paired letters in the 12-px
cells. All of them share the lookup and the glyph copy, so those two are the hook points to try first.
