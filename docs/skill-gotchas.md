# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- `setup.md` §Emulators: `emu.py` slots are shared machine-wide, so with other projects running a 40-second smoke can queue for minutes. Run smokes and phase checks as background tasks, and pack many shots into one run (`--shot-every`) instead of starting several.
