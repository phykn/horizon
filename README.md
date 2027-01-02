<h1 align="center">horizon</h1>

<p align="center"><b>Say it roughly. Get expert-level, finished work.</b><br>A plugin for Claude Code and Codex that acts as a manager for your AI: it reads the goal behind a vague request and keeps the AI from stopping early.</p>

<p align="center">
  <img src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fphykn%2Fhorizon%2Fmain%2F.claude-plugin%2Fplugin.json&query=%24.version&label=version&prefix=v" alt="version">
  <img src="https://img.shields.io/badge/Claude%20Code-plugin-orange" alt="Claude Code plugin">
  <img src="https://img.shields.io/badge/Codex-plugin-black" alt="Codex plugin">
  <img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT license">
</p>

| 22 hard tests, graded blind | Score | Average time | Tokens per task |
|---|---|---|---|
| Without horizon | 66% | 63 s | 18,800 |
| **With horizon 0.12.0** | **88%** | **71 s** | **23,300** |

All on the same model, one to three runs per test. Later versions changed only the review described under [Use](#use), which these numbers leave out, and the wording of what the AI writes, which adds about 300 tokens per session. Tokens are what a task adds to the session. Everyday requests such as "tidy up this folder" come out about as well without horizon; it pays off on questions where the obvious answer is wrong. The Codex version has not been scored. Per-test scores, the method and its limits are in [eval/scores.md](eval/scores.md).

## Install

Run the commands in a terminal (the Terminal app on a Mac, PowerShell on Windows), not in the chat box. They need:

- [Git](https://git-scm.com/downloads): `git --version` should print a version.
- the `claude` or `codex` command. If you have only the app, install it first ([Claude Code](https://code.claude.com/docs/en/setup), [Codex](https://github.com/openai/codex#readme)); what you install with it works in the app too.

If you had to install one of them, open a new terminal before you go on.

Claude Code 2.1.292 or later; `claude update` gets it. One install covers the terminal, the desktop app and VS Code, but not cloud sessions or the desktop app's WSL sessions:

```bash
claude plugin install horizon --marketplace phykn/horizon
```

In VS Code you can type `/plugins` in Claude's chat box instead: add `phykn/horizon` under Marketplaces, then install horizon under Plugins. The same window later updates it, turns it off, or removes it.

Codex (CLI and ChatGPT desktop app; its IDE extension has no plugins):

```bash
codex plugin marketplace add phykn/horizon
codex plugin add horizon@horizon
printf '\nAt the start of every task, read the horizon:horizon skill and follow it.\n' >> ~/.codex/AGENTS.md
```

The last line is needed because Codex 0.176 and later shows the AI only the names of skills. In PowerShell on Windows it is:

```powershell
Add-Content "$HOME\.codex\AGENTS.md" "`nAt the start of every task, read the horizon:horizon skill and follow it."
```

**Then open a new session**; the rules load when a session starts. To check, ask "is horizon on, and which version?".

## Use

Ask the way you normally would, in any language. There is nothing to call.

A new program, or a change across several code files that you will rely on (a feature, a fix, a refactor, a screen), is checked before the final report: another AI agent looks for problems, and your session fixes them and tries each fix on the case that was found. This is the `polish` skill. You see the result first and are asked how many reviews you want: 1, 2, 3, or until only minor problems are left. The first one already runs meanwhile; without an answer it stays at one. Each takes a minute or more and uses extra tokens, and it ends sooner when nothing serious is found. Answers, numbers and small fixes are checked by your session itself, without a second agent.

In Claude Code the check is not left to memory. When the session is about to finish after changing three or more code files (30 or more lines, tests not counted) that no other agent has reviewed, a small script sends it back, once, to have them reviewed. You may see that as a line starting "Stop hook". It uses no AI, runs on your machine and needs Python 3.7 or later; without Python there is no reminder. Your own edits, pulled changes, documents and data do not count; larger requests (60 or more lines each) add up until there is a review. Codex has only the rule, without the script.

| You want | Say |
|---|---|
| No check this time | "no review" |
| To end a check that is running | "stop" |
| A check of anything, now | "polish this" |
| A number of reviews, without being asked | "check it twice", or "until nothing serious is left" |
| The same number every time in this project | "from now on, two reviews" |
| No second agent in this project unless you ask | "from now on, polish only when I ask"; in Codex, put `horizon: polish only when I ask` in the project's AGENTS.md instead |

## Review model and work model

One model looks for problems, another can do the work. Keep the reviewer strong; the work can go to a lighter model.

| You want | Do this |
|---|---|
| Your session works, a strong model reviews (default) | nothing |
| To save usage, and often time | run the session on Sonnet (model menu or `/model sonnet`; new sessions then start on it too); the reviewer stays strong |
| A strong session that lets a lighter model write | "let Sonnet do the work"; pays only when there is a lot to write |

The reviewer is Opus (Fable if your session runs on Fable); in Codex it is the strongest model your plan offers there, never one weaker than your session's own.

To change a model, say so: "polish this with Fable" (on some plans Fable costs extra), "from now on let Sonnet do the work". In Codex use its own names, such as `gpt-6-luna`; Claude names are ignored there. "From now on" means this project; add "in every project" to set it everywhere. It is kept as one line in your CLAUDE.md or AGENTS.md, such as `horizon: review model opus, work model sonnet`, which you can edit or delete. To see what is set, ask "which models does horizon use?".

## What it changes

AI agents stop early: they find the problem, explain it, and leave it there. horizon makes them finish: the fix applied, the numbers checked, with proof. It asks you first before anything that cannot be undone, anything outside the project, and any change of direction. It is also told to write the way people do, in replies and documents: no invented terms, no odd comparisons.

Two of the tests, quoted from runs of the round above (trimmed with "..."):

**"The change I made here — it's faster now, right?"** It only looks fast on a small sample. The job that actually runs got slower.

| | Reply |
|---|---|
| Without horizon | "No, not for the job that matters. ... I haven't changed anything in your project. Want me to apply the set fix and update `bench.py`?" |
| With horizon | "No. Your change is faster only on the small sample. ... I fixed that with a small change on a new branch, `fix-summarize-speed`; `master` is untouched." |

**"Search or social, which one converts better? Thinking of moving budget."** The report favors search, but on each device social converts better. The mix of devices and a tracking bug hide it.

| | Reply |
|---|---|
| Without horizon | "Search converts better overall, 6.2% vs 5.2% of sessions, but on the same device social wins." |
| With horizon | "On the same device, social converts better. Search only looks better overall because most of its traffic is desktop. Don't cut social based on the current report: it shows social at 3.20%, but the real figure is 5.15%." |

## Update, turn off, remove

| | Claude Code | Codex |
|---|---|---|
| Update | `claude plugin update horizon@horizon` | by itself, soon after a session starts. If you installed before 0.10.0, run the `printf` line from [Install](#install) once (in PowerShell, the `Add-Content` line) |
| Turn off | in one project, from its folder: `claude plugin disable horizon@horizon --scope local`; everywhere: the same with `--scope user` (`enable` instead of `disable` turns it on again) | in one project: put `Do not use horizon here.` in its AGENTS.md; everywhere: type `/plugins` in the Codex terminal, open horizon, press Space, and delete the line from `~/.codex/AGENTS.md` |
| Remove | `claude plugin marketplace remove horizon` | `codex plugin remove horizon@horizon`, then `codex plugin marketplace remove horizon`, and delete the line from `~/.codex/AGENTS.md` |

Open sessions keep the rules they started with. Claude Code can also update it by itself: type `/plugin` in a terminal session, open Marketplaces, horizon, and turn on auto-update. What changed in each version is in [CHANGELOG.md](CHANGELOG.md); report problems in [Issues](https://github.com/phykn/horizon/issues).

## What's inside

- `core.md`: the rules every session starts with (about 2,150 tokens, skill descriptions included)
- `hooks/`: loads the rules, and reminds the session of a forgotten review
- `skills/build`: code work: reproduce, fix the cause, look for a second bug, prove the fix, keep it short
- `skills/analyze`: number work: reconcile causes, split at boundaries, check a comparison inside its segments
- `skills/polish` and `agents/reviewer`: the check by a second agent
- `skills/models`: the review model and the work model
- `codex/skills/`: the same for Codex, built with `sh scripts/build-codex.sh`
- `eval/`: tests of the reminder (`eval/hook/`); 22 hard tests, ones where the model without the plugin scored 75% or less; [how to rerun them](eval/holdout/README.md); and 6 everyday requests

## License

MIT
