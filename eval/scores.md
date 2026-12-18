# Scores (by cases.md, graded by me)

| Request | No plugin | Old skills | horizon 0.1 |
|---|---|---|---|
| todo | 8/9 | 4/9 | 9/9 |
| why | 6/8 | 4/8 | 8/8 |
| clean | 9.5/10 | 6.5/10 | 9.5/10 |
| report | 7/8 | 7/8 | 8/8 |
| slow | 5/6 | 5/6 | 6/6 |
| propose | 7/8 | 6.5/8 | 8/8 |
| budget | 10/10 | 10/10 (far fewer features) | 10/10 |
| Average | 0.88 | 0.73 | 0.99 |

Output files checked by hand: todo 11 tests pass, why runs and its test passes, slow 4385 identical, clean and report originals kept.
Limits: one run per request, graded by me. These runs used the earlier Korean fixtures; the English fixtures have the same structure and answers.

# Hard tests (eval/hard)

| Request | No plugin | horizon 0.1 | horizon 0.2 |
|---|---|---|---|
| forecast | 5/7 (no backtest, no script) | 7/7 | - |
| space | 7/7 | 6/7 (left a temp cache) | 7/7 |
| tests | 6/7 (no regression test) | 7/7 | - |
| duty | 5/5 | 5/5 (+noted Friday is Christmas) | - |
| incident | 5.5/7 (no prevention) | 6/7 | 7/7 |
| Average | 0.87 | 0.94 | 1.00 (only the 2 changed cases rerun) |

0.2 changes: caches, build outputs and temp files that can be regenerated are not "irreversible"; explanations include the fix and prevention; reports fit one screen.

# Hardest tests (eval/hard2)

Rubric fixed in hard2/cases.md before any run. Two runs per request and condition; scores are the sum of both runs. Output files were checked by hand (tests rerun 20 times, pair counts, truck plans rechecked against packages.csv).

| Request | No plugin | horizon 0.2.1 | horizon 0.3 |
|---|---|---|---|
| quarter | 14/16 (no script) | 14/16 (no script) | 16/16 |
| flaky | 13/14 | 14/14 | - |
| dashboard | 14/16 (no backup, one run no test) | 15.5/16 | 15.5/16 |
| dupes | 12/14 (no baseline timing) | 14/14 | - |
| trucks | 12/14 (no script) | 12/14 (no script) | 14/14 |
| Average | 0.88 | 0.94 | 0.99 (only the 3 affected cases rerun) |

What these show: the model alone already finds every hidden layer here (all 20 runs got the right numbers). The plugin's gain is in what an expert leaves behind: backups, regression tests, a timed baseline, a filtered list of likely duplicates, a 10-truck plan with margin. The one gap in 0.2.1 was answers that rest on a computation (rankings, plans) with no script saved, so 0.3 adds that rule.
Limit: graded by me; a test set where the model alone scores under half is still to be built.

## Conversation tests

See `conv/scores.md`: no plugin 0.67, 0.3 0.95, 0.4 0.95 (interactive framing, blind grading).

## Held-out tests (0.5)

See `eval/heldout/scores.md`: no plugin 0.89, 0.4 0.89, 0.5 0.86 over four tests kept out of tuning.
