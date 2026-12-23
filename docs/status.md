# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started. Last build: identity build, byte-identical to the dump (2026-12-24).
- **Done:**
  - Phase 0: hooks, guard, dump check, build and check commands, DeSmuME QA fork qa-5, xdelta3, boot route, rulings D1-D9.
  - Phase 1: formats, text locations, control codes, font, archives and the graphics-text survey are in `docs/re/`
    (start at its README). `tests/test_recon.py` checks them against the dump. `tools/unpack.py` fills `work/`.
- **Next:** phase 2.
  - Try the debug menu left in ARM9 first (`docs/re/containers.md`, Debug leftovers), else warp by loading a `.ws` by name.
  - It needs a scene list, a state and proof shot for each scene from a cold boot, a save editor, and a string viewer.
- **Open bugs:** none.
- **Not proven yet:** screens past the opening were never visited; free RAM for hooks and longer `.mes` files are untested.
- **Waiting on the user:** nothing blocking. Keyboard input in the DeSmuME window (`tools/desmume/`) was not tried by
  hand (unattended run); scripted input is proven by the selfcheck.
