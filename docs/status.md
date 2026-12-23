# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started. Last build: identity build, byte-identical to the dump (2026-12-24).
- **Done:** phase 0: hooks, guard, dump check, build and check commands, DeSmuME QA fork qa-5, xdelta3, boot route, rulings
  D1-D9. `emu.py --selfcheck` passes on the original (boot, input, Lua).
- **Next:** phase 1. Head start from setup:
  - Game code YHGJ, 64 MiB, 1185 files, 7 ARM9 overlays. NitroFS `data/` holds mostly `.bin` files plus `.mes` files; the
    first byte of the common ones is 0x10, which looks like LZ10 (guess, not decoded).
  - `tools/routes/boot.txt` goes Konami logo, intro, title, file select, name entry. Japanese seen on the way: intro
    text, title logo, touch prompt, file-select and name-entry labels, kana keyboard.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Keyboard input in the DeSmuME window (`tools/desmume/`) was not tried by
  hand (unattended run); scripted input is proven by the selfcheck.
