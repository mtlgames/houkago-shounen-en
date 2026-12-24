# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9 done: release 1.0 is built and verified, not published. Build: sha1 `050fbdba6fe211ab68251ceedc225ad403e9c815` (2026-12-25).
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
  - Phase 6: all 22,663 entries in English, line review and story pass (17 chapters) applied, `docs/polish.md` ticked. Graphics
    text is drawn by `gfx/*.py` through `tools/draw.py` in every build; 68 rows are drawn, 6 stay
    (`gfx/keep.tsv`: 3 logos, 3 unreadable signs, D13). Textures the game stores again in other archives follow by themselves
    (`gfx/copies.txt`; `tools/draw.py copies` after a new one). Four nameplates that are wrong in the original are corrected
    (`PLATES` in `tools/gametext.py`). Check: `tools/phase6_check.py`. The phase-6 review's findings are fixed.
  - Phase 7: `tools/check.py` is the one-command check. New in it: `tests/test_build.py` builds a ROM, unpacks it and holds it to the
    dump: every string slot shows the script's English, no write outside text, pointers, hooks and drawn pictures, no stale
    pointer, no Japanese the game can reach. 156 lines of names and punctuation (`Osamu。`) had no English: `gametext.load` now
    gives them Latin punctuation. Four drawn pictures were missing from `docs/re/graphics.tsv`; added. The phase-7 review's
    findings are fixed except one minor: the lint and the story chapters read `script/` itself, so those 156 lines show blank
    there (`test_marks` and the width gate cover them).
  - Phase 8: `tools/tour.py` shows all 20,979 story texts in the game's box, `tools/screens.py` plays 201 screens (menus, shop, save,
    names, minigames, every scene's start) beside the original. All 691 sheets have a passing verdict, 22,555 texts were seen shown,
    9 are waived with the reason (`docs/text_unshown.tsv`). Check: `tools/phase8_check.py`. What reviewers must not report, with why:
    `docs/visual-qa-brief.md`.
  - Phase 9: `release/HoukagoShounen_EN_v1.0.zip` (xdelta patch + README) from `tools/release.py`, every gate passed. Playtests of the
    32 days, minigames, shop and menus: every finding fixed or ruled in `docs/bugs.md`. English DS-menu title (D14).
- **Next:** the user publishes `release/HoukagoShounen_EN_v1.0.zip`. Never publish without the user. After a fix: the steps below, then
  `tools/release.py` with a new `--version`.
  - After any change to the build: `tools/screens.py run-en`, `tools/tour.py texts`, both `sheets`, then `qa_gate.py init --build build/houkago_en.nds`, `todo`,
    `vqa.py` (~25 min; unchanged text blocks are skipped, unchanged sheets keep their verdict). Wait for both runs to end first.
  - After any script edit run `tools/phase6_check.py`: it re-makes the story chapters, and a changed one needs a new verdict.
  - Look at scenes with `tools/debug/shoot.py SCENE ..` (6 emulators side by side), at pictures with `tools/draw.py sheet GROUP`.
- **Open bugs:** none.
- **Not proven yet:**
  - Still Japanese on purpose: the title logo (D5), the kana tabs of the name entry (D12), full-width `？？？？` for unknown names in
    menus. Ten single kana (ovl1 `0x020BEF28`) sit in a table no code points to.
  - Scenes were reached by warp and shown line by line, not played through from start to end, and nothing was tried on a real DS.
  - 12 scripts are left out as unreachable (D10).
  - Names a player types with 7 wide letters can push a line past the box, as they do in the original (more often there).
  - The string viewer shows `.ws`/`.mes` text only, not overlay text; `boxshots.py` has routes to the menus.
- **Waiting on the user:** nothing blocking. Keyboard input in the DeSmuME window (`tools/desmume/`) was not tried by
  hand (unattended run); scripted input is proven by the selfcheck.
  - Staff roll names (`gfx/credits.py`) are the agent's most likely readings; no official romaji was found (e.g. director
    鴻上謙史 as "Kenji Kokami"). Send corrections if you know better.
