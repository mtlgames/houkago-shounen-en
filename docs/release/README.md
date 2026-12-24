# Houkago Shounen - English patch v{VERSION}

Unofficial English fan translation of the Nintendo DS game **Houkago Shounen** (放課後少年; Japan, Konami, 2008):
story, small talk, menus, items, minigames, graphics with text and staff roll.

## How to apply

You need your own dump of the Japanese game, "Houkago Shounen (Japan).nds". It must match:

{BASE}

1. Open the `.xdelta` file in an xdelta patcher (for example Delta Patcher or xdeltaUI): original = your dump,
   output = a new `.nds`.
2. Play the patched file in a DS emulator or on a flash cart. Start from a cold boot, not from a savestate made with the
   Japanese game or another version of the patch.

The patched file should be:

{PATCHED}

Do not share patched ROMs.

## Translation status

| Part | Status |
|---|---|
| Story, small talk, ending | English |
| Menus, items, collections, radio, system messages | English |
| Minigames | English |
| Signs, maps, cards and other graphics with text | English, except three signs nobody can read in the original either |
| Name entry | English; opens on the A-Z page, the kana pages are still there |
| Staff roll | English; the readings of the names are our best guess |
| Game logo | Japanese (no official English logo exists) |

## Notes

- Tested in DeSmuME. Not tested on hardware.
- An unknown speaker's name shows as `？？？？` in menus, as in the original.
- Seven wide letters in a name you type can push a line past its box, as they do in the original.
- Bugs and typos: open an issue at https://github.com/mtlgames/houkago-shounen-en/issues (a save file helps).
- Made with extensive AI assistance (Claude by Anthropic). Corrections are welcome.

## Fonts

Fira Sans Condensed, Knewave and Patrick Hand are under the SIL Open Font License 1.1 (https://openfontlicense.org):
Copyright (c) 2012-2015, The Mozilla Foundation and Telefonica S.A.; Copyright (c) 2010, Tyler Finck;
Copyright (c) 2010-2012 Patrick Wagesreiter.

Helvetica bitmap fonts: Copyright 1984-1989, 1994 Adobe Systems Incorporated. Copyright 1988, 1994 Digital Equipment
Corporation. Adobe is a trademark of Adobe Systems Incorporated which may be registered in certain jurisdictions.
Permission to use these trademarks is hereby granted only in association with the images described in this file.
Permission to use, copy, modify, distribute and sell this software and its documentation for any purpose and without fee
is hereby granted, provided that the above copyright notices appear in all copies and that both those copyright notices
and this permission notice appear in supporting documentation, and that the names of Adobe Systems and Digital Equipment
Corporation not be used in advertising or publicity pertaining to distribution of the software without specific, written
prior permission. Adobe Systems and Digital Equipment Corporation make no representations about the suitability of this
software for any purpose. It is provided "as is" without express or implied warranty.

Houkago Shounen is (c) Konami. This project is not affiliated with them.
