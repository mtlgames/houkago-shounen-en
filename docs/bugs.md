# Bugs

Playtester reports: open `- [ ]`, fixed `- [x] (fixed in <build>)`, ruled `- [~]` with the reason. Sessions are in `work/playtest/`.
Release-candidate playtests (2026-12-25, build `7fc8e7de`; rc2 = `baa7f954`): p0 cold boot; p1-p7 the 32 days, each from its own
start; p8 minigames, shop, radio, menus. Played besides, on rc1: a purchase at the shop, going to bed and the next morning, the ending
from a loaded save with its save after it. Thin: most evenings, the in-story minigames `play_05`-`play_12` (their warps show the text but
don't start the game).

- [x] (fixed in `050fbdba`) screen tour: the erased kana of "Old Man Thunder" cut the pipes, the path and a tree in a straight line, and
  "Showa Station" cut the station's tower. The scenery is kept or redrawn now, the station's label stands right of the tower (`gfx/maps.py`).
- [x] (fixed in `5f7f211f`) p0 step 0006-0007: after a name typed in small letters the nickname page opened with small letters but the
  button said "Small". The game forgets them only on a change of tab; hook `capitals` in `tools/engine.py`.
- [x] (fixed in rc2) p4 d14 step 0025: "My House" on the town map read "Hy House"; the M of the map labels is drawn by hand now (`gfx/maps.py`).
- [x] (fixed in rc2) p5 d23 step 0016: "20 yen" on the capsule machine was squashed; smooth letters (`gfx/scenes.py`).
- [x] (fixed in rc2) p5 d23 step 0008: "...shall I be the one to tell everyone, tomorrow?": comma out.
- [x] (fixed in rc2) p3 d12 step 0008-0009: "good news" for Yocchan's idea is "good idea"; 修学旅行 is "school trip" and 秋祭り "autumn festival" in every script.
- [x] (fixed in rc2) p8 shop step 0001: the purchase question's "Quit" only goes back to the list: "Cancel" (`gfx/shop.py`).
- [x] (fixed in rc2) p8 mg1 step 0001: the help explained Slide by itself: "How smoothly it slides. A high Slide goes farther." (`gfx/menu.py`).
- [x] (fixed in rc2) p0 step 0052: "yeeet" reads as modern slang; also in S_day26.
- [x] (fixed in rc2) p0 step 0069: "Hy House", as p4.
- [x] (fixed in rc2) p2 d07 step 0001: "Daisuke-kun" had no full stop.
- [x] (fixed in rc2) p6 d26 step 0015: "I'm gonna be... Teacher!" after two dreams with an article: "My dream... Teacher! I'm gonna do it!"
- [x] (fixed in rc2) p1 d01 step 0020: Yocchan's stiff "I got praised, so..." reworded.
- [x] (fixed in rc2) p1 d02 step 0002: green comma in Kaoru's list (a color code missing in the original too).
- [x] (fixed in rc2) p2 d07 step 0017: "everyone and I are better friends": "we're all better friends".
- [x] (fixed in rc2) p3 d11 step 0009: "They're right..." though only Mayumi told him: "It's true...".
- [x] (fixed in rc2) p3 d10 step 0023: "How long are you going to sulk!?"
- [x] (fixed in rc2) p7 d30 step 0017: "Do take care of yourself, even after you change schools."
- [~] p7 d31 step 0058-0060: "Saving..." for ever after the staff roll. The warp's doing (no DS Card save behind it, see `x_saved` in
  `tools/screens.py`): the ending played from a loaded save (`work/playtest/endsave`) saves and returns to the title.
- [~] p4 d18 step 0017: "What's up, Kazu?" has Atsushi's plate and Osamu's portrait, as in the original (S_0300:132).
- [~] p8: buying from the warped shop ends on a white screen, menko hangs in the rival's turn. The warp's doing: the original does the
  same from the same warps. A purchase at the real shop (`work/playtest/buy`, day 21) works to the end.
- [~] p3 d11 step 0007: the plate says Atsushi, the portrait is Kazu ("I'll bring a flashlight"). The original's script has the same.
- [~] p0 step 0002: intro, 4th caption, second line right of the middle. The original's is too (133 px against our 130, middle 128).
- [~] p0 step 0011-0012: white line down the left edge of the sunset. The original has the same one.
