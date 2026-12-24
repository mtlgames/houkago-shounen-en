# Houkago Shounen (NDS) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Hooks:    `git config core.hooksPath tools/hooks` (once per clone)
- Build:    `python -X utf8 build.py`        -> build/houkago_en.nds (checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`  (tests, an audit of a fresh build against the dump, lint, fit, graphics rows; ~1 min; the pre-commit hook runs this)
- Fit:      `python -X utf8 tools/fit.py`    (English against `docs/boxes.tsv`; shots: `tools/debug/boxshots.py`)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/houkago_en.nds --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Setup:    `python -X utf8 tools/phase0_check.py` (doctor.py + smoke, no shell substitution)
- Warp:     any scene of `tools/debug/scenes.tsv` from a cold boot, its state in `work/states/<scene>.dst`; string viewer, save editor: `docs/re/debug.md`. Never ask the user to play to a scene
- Release:  `python -X utf8 tools/release.py --version X.Y` -> `release/` (zip = patch + `docs/release/README.md`; every gate; `--force` rebuilds a version); never publish without the user

## Paths
- Original ROM: `rom/Houkago Shounen (Japan).nds` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: this repo's own DeSmuME QA fork in `tools/desmume/` (qa-5, `fetch_emu.py desmume`; gitignored; URL in its `SOURCE.txt`). Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/` (format, room for longer text: `docs/script-format.md`; in and out: `tools/gametext.py`). Letter-cell table: `tools/latin.py`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the plugin's agent types (translator, reviewer, visual-qa, playtester, graphics) as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
