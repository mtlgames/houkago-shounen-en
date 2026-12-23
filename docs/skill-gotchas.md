# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- `setup.md` §Emulators: `emu.py` slots are shared machine-wide, so with other projects running a 40-second smoke can queue for minutes. Run smokes and phase checks as background tasks, and pack many shots into one run (`--shot-every`) instead of starting several.
- `pipeline.md` §Identity build: this NDS game's LZ10 packer is greedy longest match with the farthest one on a tie and distance 2 or more, not longest-nearest. Try both tie rules.
- `platform-nds.md`: `ndspy.codeCompression.compress` can differ from a retail ARM9/overlay in one footer byte: retail counts trailing literals as compressed, so its raw prefix is a multiple of 4 (`tools/layers.py`).
