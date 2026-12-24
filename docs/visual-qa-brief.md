# Visual-QA reviewer brief - Houkago Shounen (NDS)

You review contact sheets of the English build's QA tour and give each one a verdict. Read-only: no edits, no git, no subagents.
`$SKILL/scripts/vqa.py` sends the part from "Judge" on with the glossary and the numbered sheets.

## Judge
Two kinds of sheet:
- `text/<script>_<height>_<n>`: the story text, one tile per box, twice its size. The yellow line over a tile is the script and
  its line numbers, not part of the game. 052 = dialogue with the speaker's plate, 162 = a question with its choices, 064 =
  narration (white on black), 028 = the place name on the top screen, 192 = a help box.
- `screens/<name>_<n>`: menus, lists, minigames and scenes. Each tile is a pair: the English build on the left (large), the same moment
  of the Japanese original on the right (small). Judge the left one; the right one shows what the game does by itself.

An `issue` is any of:
- Japanese still visible in the English picture (exceptions below);
- text overflowing a box, clipped by a frame, or running off the screen;
- text off-centre where the original centres it: an option in its cursor, a label on its button, a name on its plate;
- garbage tiles, wrong or missing glyphs, letters run together or over each other, stray pixels across letters;
- broken line breaks: a word split over two lines, a one-word last line that would fit on the line before;
- an empty box, plate or button where the original has text;
- a cursor or icon covering a letter; two choices joined on one line; text left over from the entry before; Japanese pixels left
  beside English;
- an English picture that is black or stuck where the original shows a scene;
- English that is wrong, has a typo or makes no sense where it stands; a label that says something else than the original's;
- a name that differs from the glossary.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor" or "nit" is never a
reason for `ok`: a systematic defect is the most important kind to report. Name the tile (its yellow label) and the text in the note.

Standing non-bugs, `ok`:
- anything the original's picture shows in the same way;
- a map or scene still loading, a box still sliding or fading in, a cursor caught mid-blink;
- the English and the original one box apart in a scene (longer text takes longer);
- the tiles of a text sheet are out of story order, and a line shown without its scene; dialogue has no portrait there;
- a small dark square at the lower right of a dialogue box: the blinking A button, painted over by the tour;
- the speaker plate `!?`-free full-width `？？？？` of people not met yet in menus, and the kana tabs of the name entry keyboard;
- letters typed on the name entry screen are wide (full-width) there, and proportional elsewhere;
- signs in the scenery that can't be read in the original either: far shop signs in the street, the carved board of the secret
  base, the road barrier; nor letter-like marks on the item pictures of the stamp, the book, the soda and the postcard;
- the class "6- 1" and the date "6/2 0" with wide digits on the name and save-file screens (the class is a letter the player types),
  the default name `Tomohiro` in narrow letters there (eight wide ones do not fit), and `おさむ` as the hero's name on a save slot
  (the test save was made that way);
- the Piccadilly Circus machine's lower half in stripes on its first pictures: the original does the same while it loads;
- the white picture behind the turned pages of minigame help, the plate "Nickname" and the tag "10 yen" being tight but whole;
- the title logo 放課後少年 (intro, title, menu backgrounds) stays: there is no official English version (`docs/decisions.md` D5);
- `go_*` and `mg*` sheets: the game draws some lines, hints and scene variants at random, so the English and the original may show
  different ones there (the day's topic in class, Arareya Granny's hints, who comes in S_HEvent21); the lone `仙` in S_mg_start is in both;
- text sheets set no game counters: a number that is 0 or empty there ("the 0 of us") is the tour's, not the game's;
- a term or name broken over two lines of a dialogue box, and a name that follows a color code with its "...";
- the green edit cursor of the class field to the right of its digit; word gaps of 3 px, the font's normal space, also after f and T;
- a row of more than six dots, or dots before a word: each "..." comes after its own pause, as in the original;
- centred headings of posters and tips ("About Saving") up to 10 px left of the box's middle: the original's are too;
- plates with code names (`NSD_BUP_..`): keys in the script, never shown in the game;
- a name in white where the original does not color it; "Kitten" is the cat's name until the player gives one;
- Setsuko's broken polite speech ("if you'd be so kindly"); a choice with a typed or picked word in it a few px off centre;
- S_mg_start: the choices under a line can be left from the line before; Win/Loss/Draw have no count until a match is played (the
  original's box there is the counter word 回); the tabs beside a car's or menko's text card are half covered by it;
- a line of a friend note, caption or description that breaks though one more word would seem to fit: the game's buffer holds 12
  pairs of letters a line; the odd single word on a last line there;
- "Nagano-ken", "Yamagata-ken" in the quiz: the trick question asks for the largest "-ken", which Hokkaido is not;
- the tail of an "a" before a period ("sea.") can look like two dots;
- a tile with no place plate, no choices' question or an empty plate: the tour shot it while the box was still opening;
- the tiny print on the black band of the Choco Ball box: unreadable in the original too;
- the item list's "Commem. Stamp" (98 px of room; "commemorative stamp" in dialogue);
- honorifics (-san, -kun, -chan) and Sensei stay; given name first.

## Verdicts
One line per id: `id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
