# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-24 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). Owner's standing answer. |
| D2 | 2026-12-24 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-24 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-24 | Abbreviations | engine work first (default), abbreviate | Skill default: full names and terms; engine work before shortening. |
| D5 | 2026-12-24 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards). The original logo stays only if there is no official English version. |
| D6 | 2026-12-24 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through every checkpoint. |
| D7 | 2026-12-24 | Existing saves or savestates | supply, none | None provided; build the debug tool as usual. |
| D8 | 2026-12-24 | Review agent | `agent:model:effort` | `claude:claude-opus-5-6:high`, run with `review_agent.py` (set by the harness, wins over any other value). |
| D9 | 2026-12-24 | Publishing | release now, stop at the zip | Never run `gh release create` or change the repo's visibility; stop at a built, verified release zip. |
| D10 | 2026-12-24 | Text of scripts no player can reach | translate, leave out | Leave out (agent's default, not asked): 12 scripts, listed as `DEAD` in `tools/gametext.py`, can't be started by the game (`test_dead_scripts`). |
| D11 | 2026-12-24 | English font | proportional, half-width pairs | Proportional Helvetica 10 (`fonts/helvR10.bdf`), up to 3 letters a cell (agent's default, not asked): fits about twice the text of the Japanese cells, so no abbreviations (D4). |
| D12 | 2026-12-24 | Name entry | keep the kana tabs, replace them | Keep all tabs, open on A-Z (agent's default, not asked). A friend the player renames is called by the full new name, without a made-up nickname. |
| D13 | 2026-12-24 | Graphics lettering nobody can read | redraw, leave | Exception to D5 (agent's default, not asked): three rows whose signs can't be read even at 4x stay as they are: `arareya_street`, `secret_base_sign`, `road_barrier` (`gfx/keep.tsv`). Phase 8 should not expect English there. |
| D14 | 2026-12-25 | Title in the DS menu (banner) | keep the kana title, English | English in all six languages: "Houkago Shounen / Konami Digital Entertainment" (agent's default, not asked; follows D5). The icon stays. |
| D15 | 2026-12-25 | Publishing 1.0 | - | After a human QA session: "all good, publish". Replaces D9 for 1.0: GitHub release `v1.0`, repo public. Later releases still need the user's word. |
