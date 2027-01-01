# Working on this repo

The rules are `core.md` (printed into every Claude Code session by `hooks/`, which also holds the script that reminds a session of a forgotten review) and `skills/`; `agents/` holds the reviewer that `polish` starts in Claude Code. `codex/skills/` is generated from `core.md` and `skills/`: never edit it by hand. All repo text is English, short and plain. `core.md` holds only what every session needs; a rule for one kind of work goes in its skill. A shorter text with the same effect is the better one: when you add a rule, look for one to cut or move.

To try a change before releasing it, run `claude --plugin-dir .`: this checkout replaces the installed copy for one session.

## Release

Every install updates straight from `main`, so a push is the release.

1. Put the new version in `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json` and the first line of `core.md`, and an entry for it at the top of `CHANGELOG.md`. Without a new version, `claude plugin update` tells people they are up to date and they keep the old rules.
2. Run `sh scripts/build-codex.sh`, then `sh scripts/check.sh` until it prints `ok`. It needs Python; on Windows use Git Bash. After a change in `hooks/`, or when Claude Code has changed a lot, also run `python3 eval/hook/engine.py`: the real program with a scripted stand-in for the model, half a minute, no plan usage.
3. Commit and push. To undo a bad release, `git revert` it and push. Give the repaired release a new number, or people who still have the bad one are told they are up to date.
4. Update your own machine, then start a new session in each app; open sessions keep the old rules:
   - Claude Code (terminal, desktop app, VS Code): `claude plugin update horizon@horizon`
   - Codex: `codex plugin marketplace upgrade horizon`
   - claude.ai: a copy uploaded there does not follow this repo; replace it or delete it.
