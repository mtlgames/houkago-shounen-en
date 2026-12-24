# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- `setup.md` §Emulators: `emu.py` slots are shared machine-wide, so with other projects running a 40-second smoke can queue for minutes. Run smokes and phase checks as background tasks, and pack many shots into one run (`--shot-every`) instead of starting several.
- `pipeline.md` §Identity build: this NDS game's LZ10 packer is greedy longest match with the farthest one on a tie and distance 2 or more, not longest-nearest. Try both tie rules.
- `platform-nds.md`: `ndspy.codeCompression.compress` can differ from a retail ARM9/overlay in one footer byte: retail counts trailing literals as compressed, so its raw prefix is a multiple of 4 (`tools/layers.py`).
- `pipeline.md` §Extract: a script can carry menus and whole scripts nothing refers to. Follow the names from the first script the code starts and leave out what is never reached; coverage tests need that list or they never go green.
- `pipeline.md` §Extract: to test relocation in-game before any English exists, make the inserter think nothing fits. Every string moves, the text stays the same, and each scene can be compared with the original by pixels.
- `pipeline.md` §Checks: `batches.py lint` takes a line without kana or kanji for "nothing to translate", so lines of only a name code and Japanese punctuation (`。`, `（…）`) ship as they are. Scan the build for `。、（）…！？` in story text too.
- `pipeline.md` §Checks: after writing a ROM audit, flip bytes in the build and see it fail. Ours never compared palettes (`not generator` is always False) and was green.
- `platform-nds.md`: `char s[] = "..."` in ARM code is a fixed-size byte copy from the constant pool, so moving or growing that string silently truncates it. Look for `ldrb` or `add` on the loaded pointer before the first `bl`.
