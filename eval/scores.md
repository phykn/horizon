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
