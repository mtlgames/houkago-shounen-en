# Debug tool

Everything starts from a cold boot; no user save is needed. `S="$(python tools/skill.py)"`.

- **Warp:** `python -X utf8 "$S/scripts/emu.py" build/houkago_en.nds --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='S_0010'" --frames 600 --sheet`.
  SCENE is a name from `tools/debug/scenes.tsv`: a game state (`title`, `mg1`..), a script (`S_0010`), a menu (`menu_caps`), an
  in-story minigame (`play_03`), a day of the story (`day_05`). Options are at the top of `warp.lua`. It is Lua only, so nothing
  of it is in the ROM.
- **All scenes:** `python -X utf8 tools/debug/phase2_check.py` rebuilds `work/states/<scene>.dst` and its proof shot for every
  scene, and tests the save editor and string viewer. `--resume` keeps the states already made from this build. Raise
  `EMU_SLOTS` when other projects hold the emulator slots.
- **String viewer:** `python -X utf8 tools/debug/view.py S_0020 1465-1510` shows those `.mes` lines in the game's box with their
  speaker; no range shows all. It only shows `.ws` and `.mes` text: overlay text (menus, minigames) is seen by warping.
- **Save editor:** `tools/debug/save.py` (`base`, `show`, `edit`), fields in `save_layout.tsv`. `base` makes the game write the
  first save. Load one with `emu.py --sav FILE --route tools/routes/continue.txt` (slot 2).
- **Marker build:** `tools/debug/marker.py` writes `build/marker.nds`: every text is its number and filler up to the limit of
  its box (`docs/boxes.tsv`). `--set ID=TEXT` changes single strings of the Japanese game instead.
- **Box shots:** `tools/debug/boxshots.py [SHOT ..]` builds it and shoots every box to `work/qa/boxes/` in a minute.
- **Draw log:** `--script tools/lua/boxlog.lua` logs each run of characters drawn; `tools/debug/boxlog.py` reads it.
- **Human QA:** `python -X utf8 "$S/scripts/humanqa.py" serve --orca --rom build/houkago_en.nds --play-arg=--strings=build/strings.tsv
  --play-arg=--hook=tools/lua/playlog.lua --play-arg=--hook=tools/lua/codecover.lua --play-arg=--text-convert=tools/tour.py:convert`
  (one line): the user plays, Page Down files a report that names the script line. Refresh the list first: `tools/tour.py strings`.
- **Stubs:** `tools/debug/stubs.py` prints the ARM words in `warp.lua` (needs keystone-engine).

The developers' own menu (state table `0x0204B7CC`, labels at `0x02050C00`) starts the same states as `warp.lua`, so it was not
revived.
