# Changelog

Scores for each round are in [eval/scores.md](eval/scores.md).

## 0.8.0
- Before leading with a comparison between groups, check it inside the segments whose mix differs; if segments disagree or shift at a date, look for a data defect first.
- Give a confidence interval or test for each difference a decision rests on.
- Lead with the result that survived the checks.
- Codex package (`codex/skills/`), eval rerun scripts, eval tests moved to one folder each (`eval/tests/`).

## 0.7.0
- Measure each step as one number per period, split at boundaries, rule out data rhythms and contaminated controls, check counting rules.
- State consequences and new state as counts; tests must fail on the old code every time; backups stay inside the workspace.
- Second red-team round of tests.

## 0.6.0
- Run before claiming; when the honest answer is "no", fix it.
- First red-team round of tests.

## 0.5.0
- Tighter limits and fit after a self-review; held-out tests.

## 0.4.0
- Conversation tests; guard rules for overwrites, counts, project rules and drafts.

## 0.3.0
- Save the script behind computed answers; hardest eval set.

## 0.2.0
- Regenerable files are not irreversible; explain with next steps; harder eval. English only across the repo (0.2.1).

## 0.1.0
- Core rules, the frame, build and review skills, and the first eval.
