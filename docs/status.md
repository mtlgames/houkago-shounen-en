# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate, not started. Last build: Japanese text on the English engine (2026-12-24).
- **Done:**
  - Phase 0: hooks, guard, dump check, build and check commands, DeSmuME QA fork qa-5, xdelta3, boot route, rulings D1-D9.
  - Phase 1: formats, text locations, control codes, font, archives and the graphics-text survey are in `docs/re/`
    (start at its README). `tests/test_recon.py` checks them against the dump. `tools/unpack.py` fills `work/`.
  - Phase 2: warp, scene list with a state and proof shot each, string viewer, save editor: `docs/re/debug.md`. The `.ws`
    script code and the save file are mapped in `docs/re/scripts.md`.
  - Phase 3: `tests/test_rom.py` unpacks every data file, archive member, overlay and the ARM9, repacks them through
    `build.build_bytes` and gets the dump back.
  - Phase 4: all text is in `script/` (`docs/script-format.md`). `tools/gametext.py` takes it out and puts English back, moving
    strings that grow. `build.py` uses it. `tests/test_text.py` covers roundtrip, coverage, longer text and dead scripts.
  - Phase 5: proportional English in every renderer (`docs/re/engine.md`), marker build, 46 boxes measured with a shot each
    (`docs/boxes.tsv`), width gate `tools/fit.py`.
- **Next:** phase 6: glossary, batches (`tools/batches.py` is not written yet), translate, review.
  - Give the translators the limits of `docs/boxes.tsv`; `tools/fit.py` checks them. Names up to 7 letters stay editable in
    the name entry (`docs/re/engine.md`, Names).
  - Shop rows hold name and price in one string: line up the prices with spaces (3 px each), best by a tool.
  - Text drawn as graphics (`docs/re/graphics.tsv`) is still Japanese, including the buttons, menus and headings around the boxes.
- **Open bugs:** none.
- **Not proven yet:**
  - 12 scripts are left out as unreachable (D10). `scenes.tsv` still lists 10 of them; their Japanese is expected, so drop them
    from the QA scenes in phase 8.
  - The string viewer shows `.ws`/`.mes` text only, not overlay text; `boxshots.py` has routes to the menus.
- **Waiting on the user:** nothing blocking. Keyboard input in the DeSmuME window (`tools/desmume/`) was not tried by
  hand (unattended run); scripted input is proven by the selfcheck.
