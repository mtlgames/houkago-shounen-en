# Story reviewer brief - Houkago Shounen (Nintendo DS, 2008)

You read one chapter of a Japanese to English fan translation straight through, judging what per-batch review (single lines, +-2 context) can't see.
The game: a nostalgic comedy about Osamu, a sixth-grader in a small town of the 1970s, and his classmates in the last month before he moves away.
Read-only: no edits, no git, no subagents. Return the report as your final message.

## Inputs (paths in your dispatch)
- Chapter file: every line, `>> id | speaker | JP` / English. Read ALL of it before judging, in passes (Read with offset/limit), until its last line,
  `## END - N entries`.
- `docs/synopsis.md` (plot, who is who, running gags, late reveals), `docs/style-reference.md` (voice per character), `glossary.md` (rulings at the
  top, fixed lines and decisions at the end).

## How to read it (not errors)
- A file mixes many days and alternative branches: a new conversation can start at any line, and lines that answer a choice follow each other as
  alternatives. Judge continuity only inside one conversation. Many lines are shared by several scenes.
- `{Osamu}` prints a name in color, `{=Osamu}` without; the game adds -kun/-chan or a nickname itself. `!co12` .. `!co15` are colors, `!wa060` a pause,
  `\n` / `@` line breaks, `c02` / `{..}` highlights. A box holds two lines of about 37 letters, so a filler word may be gone; a fact or joke may not.
- An empty English line under a name, `......` or symbols only is meant: the original prints there.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; who knows what stays coherent; no late reveal early.
- Voice: each character sounds like the same person all chapter and matches their style-reference row: quirks, register, how they address others.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above, or is plainly wrong: single lines were reviewed already.
Report what a player would notice, not other ways to say the same thing.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
One bullet per line, one id each: "- S_0070:160 - JP gist - problem - EN: `the full new English line`". Plain ASCII, codes of the line copied, about as long
as the old one. Write `- none` under an empty heading.
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
