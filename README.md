<h1 align="center">horizon</h1>

<p align="center"><b>Say it roughly. Get expert-level, finished work.</b><br>A Claude Code plugin that acts as a manager for your AI: it reads the goal behind a vague request and keeps the AI from stopping early.</p>

## Why

AI agents are modest. Asked "why does this error?", they explain and stop. Asked to "look over" a report, they list the mistakes and ask whether to fix them. horizon makes them deliver the outcome: the fix applied, the corrected report, the working app, with proof. It draws only three lines: nothing irreversible, nothing outside the workspace, no change of direction without a yes.

## What's inside

- `core.md`: short rules loaded at every session start (understand the goal, deliver the outcome, expert depth, the three limits, short reports)
- `frame`: turns a vague request into the bar an expert would hold the result to, then works to it
- `build`: code work to expert standard: reproduce, fix at the source, find the hidden second bug, prove it
- `review`: independent reviewer loop for work others will rely on

## Install

```text
/plugin marketplace add phykn/horizon
/plugin install horizon@horizon
```

## Eval

`eval/` holds seven vague requests, the expert bar for each (`eval/cases.md`), and scores for no plugin, the old skills, and horizon (`eval/scores.md`). `eval/hard` and `eval/hard2` hold harder sets with hidden problems in data and code; `eval/hard2/gen` rebuilds their fixtures and answers. `eval/conv` tests the interactive case, where a user types one short line and reads the reply; it is where the plugin's gain is largest (0.67 without it, 0.95 with it). `eval/heldout` holds four tests kept out of tuning for 0.5; there all three conditions scored close (0.89, 0.89 for 0.4, 0.86 for 0.5), so 0.5's changes are about safety and fit, not a measured score gain.
