# Scores

## Kept tests

Points per test. why and forecast: one run, graded by me. The others: two runs summed, graded blind.

| Test | Max | No plugin | Old skills | 0.1 | 0.3 | 0.4 | 0.5 |
|---|---|---|---|---|---|---|---|
| why | 8 | 6 | 4 | 8 | - | - | - |
| forecast | 7 | 5 | - | 7 | - | - | - |
| margin | 16 | 6 | - | - | 16 | 16 | 15.5 |
| links | 14 | 6 | - | - | 13 | 14 | 14 |
| polish | 16 | 12 | - | - | 14 | 13.5 | 15.5 |
| apology | 12 | 8 | - | - | - | 11 | 8 |

0.4 and 0.5 figures for margin, links and polish are from the rerun below. apology was held out from tuning until 0.5.

What the gap is: without the plugin the model found the same causes but stopped at the diagnosis and ended with "shall I fix it?" (why, margin, links). With the plugin it fixed, reran, left a check script or test, and asked only what it could not decide.

Weak spots that remain:
- apology: 0.5 pasted all drafts in the chat in both runs (0.4 saved them to files). A stronger rule did not hold and was not kept.
- polish: the output file is no longer overwritten silently in 0.5 (both runs).

## Rerun of the conversation set, 0.4 vs 0.5

All six conversation tests, two runs each, same conditions, graded blind. This was done before the set was pruned, so it includes three tests since removed.

| Test | Max | 0.4 | 0.5 |
|---|---|---|---|
| margin | 16 | 16 | 15.5 |
| prreview (removed) | 14 | 13.5 | 12 |
| links | 14 | 14 | 14 |
| vendor (removed) | 14 | 13 | 12.5 |
| polish | 16 | 13.5 | 15.5 |
| asktrap (removed) | 12 | 9.5 | 12 |
| Total | 86 | 79.5 (0.92) | 81.5 (0.95) |

No plugin on this set: 57.5 (0.67).

- 0.5 gained on polish (refused to overwrite in both runs) and asktrap (no false "checking" claims in drafts).
- 0.5 lost on prreview: both runs stopped at the diagnosis and asked whether to commit, where 0.4 committed a fix locally. The likely cause is the 0.5 rule that a question gets an answer and no edits.
