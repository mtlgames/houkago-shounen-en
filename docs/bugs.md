# Bugs

Playtester reports: open `- [ ]`, fixed `- [x] (fixed in <build>)`, ruled `- [~]` with the reason. Sessions are in `work/playtest/`.
Release-candidate playtests (2026-12-25, build `7fc8e7de`): p0 cold boot; p1-p7 the 32 days, each from its own start; p8 minigames,
shop, radio, menus.

- [x] (fixed in `5f7f211f`) p0 step 0006-0007: after a name typed in small letters the nickname page opened with small letters but the
  button said "Small". The game forgets them only on a change of tab; hook `capitals` in `tools/engine.py`.
- [~] p0 step 0002: intro, 4th caption, second line right of the middle. The original's is too (133 px against our 130, middle 128).
- [~] p0 step 0011-0012: white line down the left edge of the sunset. The original has the same one.
