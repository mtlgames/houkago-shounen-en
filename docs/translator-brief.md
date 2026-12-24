# Translator brief - Houkago Shounen (Nintendo DS, 2008)

You translate part of the Japanese script of 放課後少年 into English for a fan patch. A nostalgic comedy: Osamu, a sixth-grader in a small
town of the 1970s, and his classmates, in the last month before he moves away.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next. Do all
translation yourself; do not dispatch subagents. Work from the repo root H:/translation/houkago-shounen-en.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file comes back cut. Shell output is cut the same way.

## Read first
1. `docs/style-reference.md` - character voices, how names print, example pairs. Match these voices.
2. `docs/synopsis.md` (up to the chapter list) - plot, who is who, late reveals. Don't give a reveal away early.
3. `glossary.md` - rulings, style rules, fixed lines; binding. `build/terms_<batch>.txt` has the rows a batch uses.
4. The notes on your scripts in `work/p6/syn/*.md` (one reader's notes per group of scripts; find yours with `grep -l S_0070 work/p6/syn/*.md`,
   read "Scripts" and "Hard lines"). Their ideas for puns are suggestions; where they differ from the glossary, the glossary wins.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>form<TAB>limit<TAB>Japanese`. Lines starting with `# ` are context: the script file, and repeated lines translated
elsewhere. Do not output them. Lines of a file run in id order, but a file mixes many days: a new conversation starts often. Two boxes of the
same speaker in a row are often one sentence; make the pieces read in sequence.
- form `say`, `ask` (question above a menu), `choice` (one row of it; 204 px), `narration`, `help`, or empty (menus, items, minigames).
- limit `216pxx2` = two lines of 216 px, together about 75 letters. Letters are 3-10 px wide, so check by tool, not by counting.

## Codes
- `{Osamu}` prints a name in color, `{=Osamu}` without. Copy each one exactly as often as the Japanese has it. The game adds -kun/-chan itself:
  never write an honorific behind it. Possessive `{Osamu}'s` is fine. `{Sensei}` prints "Kiyomi-sensei", `{Granny}` "Granny", `{Mom}` "Mom",
  `{Dad}` "Dad", `{Cat}` the kitten's name, `{=Dream}` the player's dream (free text, "to be a/an" before it can't be known), `{=N}` a number.
- `!co12` place color, `!co13` thing color, `!co11` person color, `!co15` back to normal: put them around the same thing in English.
- `!wa030` a pause of 30 frames, `!sp00` text speed: keep them all, at the matching spot. `!sp..` and speaking colors usually start the line.
- `[09]` is a typo in the Japanese: leave it out.
- Menus, items, minigames (empty form): `@` is a line break, `c..c` marks a highlight and becomes `{..}` in English, `c02`..`c14` colors, `c*03c` a
  name, `%s` an inserted value. Copy them.
- Boxes of several lines (`sweet_text`, `item_text`, `album_text`, `menko_text`, `car_text`, `memo`, `card_text`): write plain text without `@`, the tool breaks the
  lines. They are Osamu's own notes: his voice, short. One-line forms next to each other (`clock_help`, `prompt`, `game_help`, `game_say`) are
  one text cut in rows: spread your English over the rows; an empty row is written as one space.
- Don't write `\n`: the tool breaks lines by itself. Write it only where a break must fall (rare).

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `--`. `♪` is allowed. No `~`.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run one line: `python -X utf8 tools/batches.py fit "text" --id S_0070:220`.
A line that is too long: say it shorter, in the same voice; keep the meaning. Don't drop a joke or a name to fit.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt wordplay so the joke still lands (no
  translator notes).
- Keep the speaker audible. A line any speaker could have said is a mistake: use the devices in the style reference.
- Natural spoken English of children: contractions, short sentences, no "It is that..." calques. やっぱり, ちょっと, なんか, さすが and まあ rarely need a word.
- だ/です endings carry no "you know". Vary "Huh?", "What?", "Eh?" by speaker. Don't start every line with "Well," or "Oh,".
- Two characters who say the same Japanese line say it in their own voices.
- The Japanese leaves subjects out: work out who does what from the neighbors before you write "I", "you" or "he". Unknown sex: Makoto is a girl; the
  kitten is "it" for strangers, "the kitty" for the girls.
- Honorifics stay where the Japanese types them behind an ordinary name (みよちゃん -> "Miyo-chan"). お兄ちゃん from Mayumi is "Onii-chan".
- The repeated "same" lines use your translation too, so a line should not depend on a detail of one day that isn't in the Japanese.

## Consistency
Never edit `glossary.md`, `script/` or `tools/`. For a recurring name or term not in the glossary, pick a form, use it consistently, and report it.

## Report (reply with only this)
Batches written and entry counts; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
