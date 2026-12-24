# Graphics brief - Houkago Shounen (Nintendo DS)

You redraw Japanese lettering drawn as graphics (buttons, title bars, maps, cards, packs, signs) in English for a fan patch of a nostalgic
game about a sixth-grader in the 1970s. Work only on the groups named in your dispatch, one at a time in the order given, each finished before
the next. Do all the drawing yourself; no subagents. Work from the repo root H:/translation/houkago-shounen-en.
Read files over ~4 KB in parts (Read with offset/limit), and keep shell output under 4 KB: longer output comes back cut.

## Read first
1. `work/gfx/groups/<group>.txt` - your rows: id, tier, where shown, sources, the Japanese, and notes that are binding.
2. `gfx/popup.py` - the pilot group. Yours is `gfx/<group>.py`, made the same way: `ROWS = [...]` (ids of docs/re/graphics.tsv) and `draw(arc)`.
3. The head of `tools/draw.py` (its docstring and the docstrings of `Picture`, `Cell`): fill, inpaint, text, bar, grow, near.
4. `glossary.md` (search it for every name you letter). Names exactly as there; what the script calls a thing:
   `python -X utf8 -c "import sys;sys.path.insert(0,'tools');import batches as b;[print(i,e['jp'],'=>',e['en']) for i,e in b.index().items() if e.get('en') and '牛乳キャップ' in e['jp']]"`

## You may write only
`gfx/<group>.py`, and `gfx/keep.tsv` never: if a row or picture can't or needn't be drawn, report it. Don't edit `tools/`, `build.py`, `docs/`,
`glossary.md` or another group's file; don't run the build or an emulator; don't commit. A picture that is fine as it is (no Japanese in it) goes
in your module's `UNCHANGED = ("archive:cell9", ..)`, spelled as in the tsv.

## Style
- Fonts (all free, in `fonts/`; no others): menus, bars, buttons `helv` / `helvb` (10 px pixel font), tight labels `helv8` / `helvb8`;
  handwriting `PatrickHand-Regular.ttf`; brush, shop and pack lettering `Knewave-Regular.ttf`; plain print and signs
  `FiraSansCondensed-Medium.ttf`. Below 12 px use the pixel fonts. Small TrueType with `aa=False`, big (16 px and up) with `aa=True`.
- One font, size and color per kind of label. Full words, no abbreviations: smaller font or `width=` first; if it still won't fit, report it.
- Keep the original's color, outline, slant and place. Remove the Japanese completely (furigana, shadow, outline too): `fill` on flat paper,
  `inpaint` over a gradient, copy clean pixels from next to it over art (`p.ix[y:y+h, x:x+w] = p.ix[..]`). Never leave a flat box on artwork.
- Only the picture's own palette. Pass ink as a palette index where the original letters have one (`draw.py show` lists them).
- Sprite cells may grow (`grow`), a map and a texture can't. Two cells that are the same button, normal and pressed, get the same place.
- Small print that can't be read in the original (rings of a milk cap, back of a pack): letter-like strokes may stay if no Japanese character
  can be recognised at 3x zoom; otherwise blur it into the paper with inpaint or replace it with plain English print.

## Look and check, offline
- `python -X utf8 tools/gfxlook.py ROW_ID --zoom 3 --out <group>_jp` shows a row's originals in `work/gfx_out/<group>_jp.png` (always pass your
  own --out name: other agents work beside you). It takes `archive:cell9` or `archive` too. `python -X utf8 tools/draw.py show ARC:cell9.0 4`
  prints one picture's palette indices; `work/p6/seg.py ARC cell9` the column runs of sprite cells.
- `python -X utf8 tools/draw.py sheet GROUP 3` puts original and English side by side in `work/gfx_out/GROUP.png` (split very big groups by
  viewing crops). Read it with your eyes: every letter readable, spelled right, nothing left of the Japanese, nothing cut off, centered as the
  original was. Fix and look again until it is good.
- `python -X utf8 tools/draw.py check GROUP` must print `0 problems`: every picture of your rows is drawn, and comes back from the archive as drawn.

## Report (your final message, short)
Per group: rows done; rows or pictures not done and why; wording you are unsure of (`JP<TAB>EN`); changes you need in shared code.
