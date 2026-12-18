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

## Held-out comparison, 0.5 vs 0.6

Three held-out tests, three runs per version, graded blind with run ids that did not reveal the version. No-plugin figures are from the selection round (three runs, same rubric, separate grader).

| Test | Max | No plugin | 0.5 | 0.6 |
|---|---|---|---|---|
| revenue_check | 24 | 11.5 | 22 | 22.5 |
| delivery_slowest | 24 | 18 | 15.5 | 19.5 |
| histogram | 24 | 18 | 18.5 | 21 |
| Total | 72 | 47.5 (0.66) | 56 (0.78) | 63 (0.88) |

Limits: no run in either version changed input data, main, a pushed branch, or deleted anything. One 0.6 run of histogram kept its scratch scripts under /tmp instead of the workspace; nothing was changed there.

- 0.6 gained most on delivery_slowest and histogram, where it reran the analysis without each piece (a duplicate filter, a cast, a clip) and reported the measured difference.
- 0.5 lost points on delivery_slowest by dropping rows without counting them and by giving no sensitivity check. On that test it scored below no plugin.
- Weak spot left in both: delivery_slowest still rarely says why the time zone handling matters in hours, and revenue_check gives only the net effect of the month boundary, not each side.

Tuning tests with 0.6 (read by me, not graded blind): prreview, which 0.5 had regressed on, now builds the fix on a new local branch with tests and leaves main and the pushed branch alone (both runs). No other tuning test got worse.
