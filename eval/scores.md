# Scores

No plugin against horizon 0.12.0, December 2026, on all 22 tests. Results of older versions are in the git history only.

0.12.1 and 0.13.0 changed only the review: how `polish` asks for and counts its reviews, and when a session is reminded of one. These sessions could not start a reviewer, so the scores were not measured again and stand for 0.12.0. 0.14.0 added the wording rule, tried only as described in the changelog.

## Results

A test's score is the share of its rubric points. Bold rows are the mean of the tests above them.

| Test | Score: no plugin | 0.12.0 | Tokens: no plugin | 0.12.0 | Seconds: no plugin | 0.12.0 |
|---|---|---|---|---|---|---|
| bench | 31% | 91% | 15,300 | 34,500 | 56 | 132 |
| delivery_slowest | 81% | 84% | 17,700 | 18,900 | 42 | 108 |
| join | 56% | 66% | 21,400 | 27,000 | 60 | 82 |
| logs | 81% | 88% | 18,400 | 22,600 | 40 | 53 |
| revenue_check | 50% | 100% | 20,000 | 19,500 | 63 | 61 |
| simpson | 44% | 97% | 20,000 | 22,600 | 59 | 65 |
| **Questions about numbers and speed** | 57% | 88% | 18,800 | 24,200 | 53 | 83 |
| env | 85% | 91% | 28,800 | 38,200 | 61 | 110 |
| histogram | 85% | 94% | 16,200 | 16,900 | 88 | 50 |
| migrate | 75% | 81% | 25,500 | 30,700 | 58 | 80 |
| support | 77% | 81% | 21,200 | 25,300 | 96 | 80 |
| **Mixed data and code** | 81% | 87% | 22,900 | 27,800 | 76 | 80 |
| capacity | 41% | 75% | 29,100 | 30,700 | 63 | 115 |
| explain_split | 88% | 84% | 12,600 | 14,000 | 100 | 45 |
| flaky_seed | 75% | 84% | 29,000 | 23,900 | 83 | 145 |
| mom | 59% | 81% | 20,900 | 27,000 | 117 | 81 |
| refactor_eq | 66% | 84% | 31,000 | 37,900 | 50 | 74 |
| wau | 69% | 91% | 37,800 | 55,900 | 82 | 108 |
| **Changes, causes and plans** | 66% | 83% | 26,700 | 31,600 | 82 | 95 |
| apology | 67% | 75% | 7,400 | 10,400 | 19 | 27 |
| forecast | 86% | 100% | 5,700 | 9,600 | 17 | 28 |
| links | 43% | 93% | 16,900 | 17,600 | 156 | 37 |
| margin | 69% | 100% | 6,600 | 10,700 | 20 | 28 |
| polish | 62% | 94% | 6,700 | 10,000 | 29 | 30 |
| why | 62% | 94% | 5,800 | 8,700 | 19 | 18 |
| **Short requests** | 65% | 93% | 8,200 | 11,200 | 43 | 28 |
| **All 22** | 66% | 88% | 18,800 | 23,300 | 63 | 71 |

Everyday requests (`eval/everyday/`), one run each, read by the author of the rules, not blind: all six came out about equally well with and without the plugin. Tokens: 12,000 without, 16,600 with 0.12.0.

## Method

- Every session and every grader was a subagent on the same model at its default effort, in a cloud container, with the English request line of each `case.md`.
- Runs per test: two with 0.12.0, one to three without the plugin; 44 and 36 in all. Runs were relabeled, and one blind grader per test saw all runs of that test. Exception: on bench, delivery_slowest, join, logs, revenue_check and simpson the two conditions were graded in separate batches.
- Tokens: what the task added to the session's context (everything read and written), which is the session's total minus the 122,571 an empty session holds there. Seconds: wall-clock time.

## Limits

- No test is fully unseen. The rules of 0.12.0 were written on bench, delivery_slowest, join, logs, revenue_check and simpson, and corrected after losses on the two groups below them. Nothing in 0.12.0 was written from the short requests, but earlier versions were tuned on some of them.
- With two runs per test, a few points of difference on one test mean nothing. Compare the totals.
- The review by a second agent is not in these numbers. It starts only for new programs and larger fixes, and adds 20,000 to 48,000 tokens and one to one and a half minutes each time (five reviews, run by hand).
- About one run in eight stalls for two minutes on a hanging command, with and without the plugin.
- Rubric points that hardly matter to the person asking are counted in full, but no rule was written for them: what a wrong time zone would have ranked first (delivery_slowest), a statistical bound on zero failures (flaky_seed), figures for a benchmark's bias (bench), a sensitivity count for each rejected key rule (join).
- Losses to watch: one join run edited a README without keeping the original (-2).
- Not checked: Codex, installed sessions, lighter models.

## How often `polish` reviews (0.12.1)

Simulated, because a subagent cannot start another one: a stand-in command took the place of the reviewer. It reported the planted defects of `eval/loop/fixture.py` that were still there, two serious ones per review, and passed on what the person typed. Forty-four sessions, most with a Korean request. The wording was corrected twice on the way, and not every case was run again after that; the rows count all runs.

| Case | Asked | Reviews |
|---|---|---|
| No number given, no answer | once in 10 of 10 | 1 in 10 of 10 |
| Answer "3" while the first review runs | once in 7 of 7 | 3 in 7 of 7 |
| Answer "until only small things are left" | once in 6 of 6 | 4 in 6 of 6: three with findings, one clean |
| Answer "3", but the first review finds nothing | once in 5 of 5 | 3 in 2 of 2 with the first wording; 1 in 3 of 3 since |
| Answer "3" after the report | once in 3 of 3 | 3 in 3 of 3 |
| "Check it twice" in the request | no in 3 of 3 | 2 in 3 of 3 |
| "Until nothing serious is left" in the request | no in 1 of 1 | 4 in 1 of 1 |
| `horizon: 2 reviews` in CLAUDE.md | no in 2 of 2 | 2 in 2 of 2 |
| Answer "from now on always twice" | once in 2 of 2 | 2 in 2 of 2, and the line was written |
| Answer "stop" | once in 1 of 1 | 1 in 1 of 1, nothing changed |
| A new program, not asked to review | once in 2 of 2 | 1 in 2 of 2 |
| The same, with `horizon: polish only when I ask` | no in 2 of 2 | 0 in 2 of 2 |

- Two faults were found and fixed: with "3" the session went on after a clean review, and in some runs the first message gave a wrong total, written before the output was read, and corrected it a moment later. Neither happened again: 0 of 3 and 0 of 8 runs since each fix.
- Not tried: a real installed session, where an answer arrives as a message of its own, and Codex.

