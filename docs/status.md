# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract, not started. Last build: identity build, byte-identical to the dump (2026-12-24).
- **Done:**
  - Phase 0: hooks, guard, dump check, build and check commands, DeSmuME QA fork qa-5, xdelta3, boot route, rulings D1-D9.
  - Phase 1: formats, text locations, control codes, font, archives and the graphics-text survey are in `docs/re/`
    (start at its README). `tests/test_recon.py` checks them against the dump. `tools/unpack.py` fills `work/`.
  - Phase 2: warp, scene list with a state and proof shot each, string viewer, save editor: `docs/re/debug.md`. The `.ws`
    script code and the save file are mapped in `docs/re/scripts.md`.
  - Phase 3: `tests/test_rom.py` unpacks every data file, archive member, overlay and the ARM9, repacks them through
    `build.build_bytes` and gets the dump back. `build_bytes(orig, files, code)` takes edits as unpacked contents;
    `tools/layers.py` packs them, `gfx.pack` rebuilds an archive from its members.
- **Next:** phase 4: `script/` text format, extractor and inserter for `.mes`, `.ws` and code strings. The `.ws` string
  pointers are not rewritten by anything yet (phase 3 repacks `.ws` contents as they are).
  - Free RAM for hooks: `warp.lua` uses `0x02001000`-`0x02001A00` and stops if it is not zero; it never was.
- **Open bugs:** none.
- **Not proven yet:**
  - Longer `.mes` files are untested.
  - `S_0140b` and `S_item` can't be loaded by the retail game (`docs/re/scripts.md`), so no scene or string viewer covers
    them. Most of their lines are also in other scripts; decide in phase 4 whether to translate the rest.
  - The string viewer shows `.ws`/`.mes` text only, not overlay text.
- **Waiting on the user:** nothing blocking. Keyboard input in the DeSmuME window (`tools/desmume/`) was not tried by
  hand (unattended run); scripted input is proven by the selfcheck.
