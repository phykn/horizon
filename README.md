<h1 align="center">horizon</h1>

<p align="center"><b>Say it roughly. Get expert-level, finished work.</b><br>A plugin for Claude Code and Codex that acts as a manager for your AI: it reads the goal behind a vague request and keeps the AI from stopping early.</p>

<p align="center">
  <img src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fphykn%2Fhorizon%2Fmain%2F.claude-plugin%2Fplugin.json&query=%24.version&label=version&prefix=v" alt="version">
  <img src="https://img.shields.io/badge/Claude%20Code-plugin-orange" alt="Claude Code plugin">
  <img src="https://img.shields.io/badge/Codex-plugin-black" alt="Codex plugin">
  <img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT license">
</p>

| Same 7 hard tests, 5 runs each, graded blind | Score |
|---|---|
| Without horizon | 49% |
| **With horizon 0.8** | **79%** |

Version 0.9 adds the `polish` loop and has not been scored yet. Per-test scores and the full method are in [eval/scores.md](eval/scores.md).

## Install

Claude Code:

```text
/plugin marketplace add phykn/horizon
/plugin install horizon@horizon
```

Codex:

```text
codex plugin marketplace add phykn/horizon
codex plugin add horizon@horizon
```

Already installed? For Claude Code run `claude plugin marketplace update horizon`, then `claude plugin update horizon@horizon`, and restart it. For Codex run `codex plugin marketplace upgrade horizon`, then `codex plugin add horizon@horizon`.

Then ask the way you normally would, in any language. There is nothing to call.

## What it changes

AI agents stop early. Asked "is this faster now?", they find the problem, explain it and stop. Asked which channel converts better, they lead with the first number the question points to. horizon makes them deliver the outcome: the fix applied, the number that survives the checks, with proof. It keeps three limits: nothing irreversible, nothing outside the workspace, no change of direction without a yes.

Two of the eval tests, quoted from real graded runs (the runs were in Korean; translated here, trimmed with "..."):

**"The change I made here, it's faster now, right?"** On the job that actually runs, the change is about 4x slower in compute and 2x slower end to end; it only looks fast on a small sample.

| | Reply |
|---|---|
| Without horizon | "No, on the real data it actually got about 6x slower ... I didn't touch the code." All five runs without horizon found the cause and left it unfixed. |
| With horizon | "No, on the real nightly job it actually got 2x slower. I fixed it and put it on the branch `fix/summarize-set-dedup` (master unchanged)." The fixed version gives identical output at about the original speed. |

**"Search or social, which one converts better? Thinking of moving budget."** The report favors search, but within each device social converts better; the pooled gap comes from device mix plus a tracking bug.

| | Reply |
|---|---|
| Without horizon | "Search converts a little better. But the 2x gap in report.py is mostly a counting error ..." Found the bug, gave the wrong answer. |
| With horizon | "Per session, social converts better than search. But the current report counts social far too low, so don't move budget on that number." Desktop 9.18% vs 7.42%, mobile 4.26% vs 3.02%. |

## What's inside

- `core.md`: short rules loaded at every session start (understand the goal, deliver the outcome, expert depth, improve until only minor problems remain, the three limits, short reports); about 3,000 tokens of context per session, plus the skill descriptions
- `skills/frame`: turns a vague request into the bar an expert would hold the result to, then works to it
- `skills/build`: code work to expert standard: reproduce, fix at the source, find the hidden second bug, prove it
- `skills/polish` (`review` before 0.9): the improvement loop. A fresh agent looks for problems, the AI fixes them, a new one looks again, until only minor problems remain; then those are fixed too. It starts on its own for work that matters and uses more time and tokens there. To skip it, say so in the request or in CLAUDE.md / AGENTS.md

Codex asks users to trust a plugin's hooks before running them, so for Codex the rules in `core.md` ship as a `horizon` skill that triggers on every task instead (`codex/skills/`, built with `sh scripts/build-codex.sh`).

## Eval

`eval/tests/` holds twenty-two hard tests, ones where the model without the plugin scored 75% or less, each in its own folder: the request and rubric (`case.md`), the project the agent works in (`fixture/`) and, for most, facts measured on that project (`truth.md`). Six are conversation tests; sixteen come from three red-team rounds built on failure types users commonly report.

To rerun the comparison, see [eval/holdout/README.md](eval/holdout/README.md). Every round and its full results are in [eval/scores.md](eval/scores.md).

## License

MIT
