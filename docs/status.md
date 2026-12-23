# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build, not started. Last build: no English yet, byte-identical to the dump (2026-12-24).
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
- **Next:** phase 5: font decision, then a marker build and the box measurements.
  - The renderer reads two bytes a character and has no ASCII (`docs/re/font.md`). A plain `!`, `"` or `:` breaks a message
    (`docs/re/text.md`), so English needs its own encoding step: `gametext.encode` is the place.
  - Free RAM for hooks: behind overlay 1, as `gametext.insert` does (`docs/re/containers.md`). `warp.lua` itself uses
    `0x02001000`-`0x02001A00`.
  - Code strings have no `box` yet; the marker build shows where each one appears.
- **Open bugs:** none.
- **Not proven yet:**
  - Free heap in heavy scenes with longer text. The relocated test ROM ran only the scenes named in `docs/re/containers.md`.
  - 12 scripts are left out as unreachable (D10). `scenes.tsv` still lists 10 of them; their Japanese is expected, so drop them
    from the QA scenes in phase 8.
  - The string viewer shows `.ws`/`.mes` text only, not overlay text, and reads the original offsets, so it can't show a `.ws`
    string that moved.
- **Waiting on the user:** nothing blocking. Keyboard input in the DeSmuME window (`tools/desmume/`) was not tried by
  hand (unattended run); scripted input is proven by the selfcheck.
