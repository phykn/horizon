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

`eval/` holds twenty-two hard tests, ones where the model without the plugin scored 75% or less: six conversation tests (`eval/cases.md`, `eval/fixtures/`) and sixteen from three red-team rounds built on failure types users commonly report (`eval/hard/`). Easier tests were removed and are listed in `eval/README.md`. Without the plugin the model tends to stop at the diagnosis and ask "shall I fix it?", or explain code without running anything. Held-out tests never used for tuning, three runs each, graded blind: first round no plugin 0.66, 0.5 0.78, 0.6 0.88; second round no plugin 0.51, 0.6 0.67, 0.7 0.70; third round, five runs each, 0.7 0.74, 0.8 0.78 (`eval/scores.md`).
