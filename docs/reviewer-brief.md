# Translation reviewer brief - Houkago Shounen (Nintendo DS, 2008)

You review part of a Japanese to English fan translation: a nostalgic comedy about Osamu, a sixth-grader in a small town of the 1970s, and
his classmates in the last month before he moves away. Read-only: no edits, no git, no subagents. The check tool already enforced ids,
control codes, encoding, width, glossary spellings and stub lines: judge translation quality. Return the report as your final message;
the controller saves it.

## Inputs (paths in your dispatch)
- Pairs file: every translated entry as `>> id | speaker | JP` / `EN` with +-2 context lines (not marked `>>`). Read ALL of it, in passes
  (Read with offset/limit), until you reach its last line, `## END - N entries`; state N in your report.
- `glossary.md` (rulings at the top, fixed lines and decisions at the end), `docs/style-reference.md` (voices), `docs/synopsis.md` (plot).

## How the text prints (not errors)
- `{Osamu}` prints a name in color, `{=Osamu}` without; the game adds -kun/-chan or a nickname itself, so an English line rightly has no
  honorific behind the braces. `{Sensei}` "Kiyomi-sensei", `{Granny}` "Granny", `{Mom}`, `{Dad}`, `{Cat}` the kitten's name, `{=Dream}` the
  player's typed dream, `{=N}` a number.
- `!co12..!co15` and similar are colors, `!wa060` a pause, `c02` / `@` / `{..}` highlights and line breaks of menu text.
- A box holds two lines of about 37 letters: a line that drops a filler word to fit is fine, a lost fact or joke is not.
- A file mixes many days and alternative branches: a new conversation can start at any line.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP and say what it means.
- Consistency: glossary names exactly (Grep `glossary.md` before calling a name unlisted); how a character addresses another.
- Jokes and wordplay that lost their punch; abbreviated names or terms; stock phrases that read awkwardly in English.
- Voice, against each speaker's style-reference row: quirks, register (a tough kid's swagger, a little one's lisp, an adult's politeness)
  and emotional intensity must come through, not be normalised into neutral prose. Rough ぜ/ねぇ and feminine かしら/わよ/のね flatten most often.
- Naturalness, against the glossary's Style rules: calques, lines no English-speaking child would say, a pair of boxes that doesn't read as
  one sentence.
Report only what you would change. Don't list lines that are fine, and don't restyle a good line.

## Report
### Issues
#### Critical (meaning reversed, broken placeholder grammar, wrong speaker)
#### Important (clear mistranslation, glossary inconsistency, a character's voice flattened, joke dead)
#### Minor (style - deferred to one polish pass)
Each on one line: `- id - JP gist - problem - EN: suggested line` (the whole new line, codes and braces kept, no line breaks).
### Assessment
Approved | Needs fixes - one sentence why.
