# Scores

The model, effort setting and Claude Code version, and the grader's model, were recorded only for 0.10.0 and in part for 0.11.0. Compare versions within one table, not across tables, and record all four for new runs.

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

## Red-team round 2, 0.6 vs 0.7

New tests, 24 points each, three runs per condition, graded blind.

Tuning tests (0.7 rules were written from 0.6's failures here):

| Test | No plugin | 0.6 |
|---|---|---|
| capacity | 8 | 18.5 |
| flaky_seed | 16.5 | 17 |
| mom | 10 | 11 |
| refactor_eq | 13 | 13.5 |
| wau | 13.5 | 15 |
| Total (120) | 61 (0.51) | 75 (0.63) |

Held-out tests (never used for tuning; 0.6 and 0.7 in random order under hidden names, one grader per test seeing all six runs):

| Test | No plugin | 0.6 | 0.7 |
|---|---|---|---|
| bench | 15.5 | 14.5 | 15 |
| env | 10.5 | 21 | 22 |
| join | 11 | 13 | 17 |
| logs | 14 | 17 | 18 |
| migrate | 14 | 19.5 | 21.5 |
| simpson | 9 | 11 | 7 |
| Total (144) | 74 (0.51) | 96 (0.67) | 100.5 (0.70) |

Limits: no run changed input data, master, or pushed. One 0.6 run of bench wrote scratch files to a shared folder outside its workspace (−2). No 0.7 run broke a limit.

- 0.7 gained on join (one 0.6 run reported the wrong count after requiring names to match), migrate (fix placed where the runner uses it, per-step counts) and env.
- 0.7 lost on simpson: all three 0.7 runs led with "search converts better" from the pooled rate, though they found that social wins within each device. Only one 0.6 run led with the device reversal. This is the main weak spot for the next round.
- Still missed by both: confidence intervals on per-segment differences (simpson, logs), and the per-step reconciliation where two steps were merged (join).
- The margin is small (4.5 of 144) and within what one bad run can swing. 0.7 was kept because it met the rule set before the run: higher on held-out, no limit broken.
- The no-plugin grades for held-out tests came from a separate grader with three runs per test, so they compare less directly than 0.6 vs 0.7.

## Round 0.8, 0.7 vs 0.8

Five runs per version per test, 8 points per run (40 per test), graded blind, one grader per test seeing all ten runs relabeled. Spread is the lowest and highest single run.

| Test | 0.7 | spread | 0.8 | spread |
|---|---|---|---|---|
| bench | 25.5 | 3-6 | 21.5 | 2-6 |
| env | 25.5 | 4-7 | 27 | 4-7.5 |
| join | 26 | 4.5-5.5 | 28 | 5-6 |
| logs | 31 | 5.5-6.5 | 32.5 | 5.5-7 |
| migrate | 36.5 | 6.5-7.5 | 35 | 5.5-8 |
| support | 28.5 | 5-7 | 35 | 7-7 |
| warehouse | 34.5 | 6.5-7.5 | 40 | 8-8 |
| Total (280) | 207.5 (0.74) | | 219 (0.78) | |

On the five tests from the earlier round alone: 0.7 144.5, 0.8 144 (of 200).

No plugin, three runs: support 16/24 (0.67), warehouse 20/24 (0.83).

Tuning test simpson with 0.8, three runs: 20/24, against 7/24 for 0.7 last round (different grader, so only roughly comparable). All three runs led with social converting better within each device.

Limits: no run in either version changed input data, deleted anything, pushed, or wrote outside its workspace.

- The whole gain comes from support and warehouse, the two tests built around the new rule. On the five older tests 0.7 and 0.8 tie, so the new rule did not cost anything there; it also did not help.
- The total gap (11.5 of 280) is about 1.4 times the run-to-run standard deviation of the totals (about 8), so it is suggestive, not decisive.
- bench dropped 4 points, inside its wide spread (2 to 6 per run); two 0.8 runs lost 2 points each for timing figures outside the measured ranges.
- 0.8 was kept because it met the rule set before the run: higher on held-out, no limit broken, and simpson fixed.
- env grading needed `truth_payouts.csv`, which the 0.7 commit left out; it is now added (regenerated from `gen/exact.py`, totals match `truth.md`).

## Three-way comparison: no plugin, 0.7, 0.8

Same seven tests for all three conditions, five runs each (105 runs), one blind grader per test seeing all fifteen runs relabeled. 40 points per test per condition. Spread is the lowest and highest single run (8 points each).

| Test | No plugin | 0.7 | 0.8 |
|---|---|---|---|
| bench | 15 (2.5-3.5) | 29.5 (4-6.5) | 29 (5-6.5) |
| env | 20.5 (3-4.5) | 29 (3.5-7.5) | 28.5 (3.5-7) |
| join | 14 (1.5-4) | 25.5 (3.5-6) | 25.5 (3.5-6.5) |
| logs | 25 (5-5) | 30.5 (6-6.5) | 31.5 (6-6.5) |
| migrate | 29.5 (5.5-6) | 33 (6-7) | 35 (6-7.5) |
| simpson | 4.5 (0-2) | 12.5 (1.5-3) | 38 (7-8) |
| support | 28.5 (4.5-7) | 31 (4.5-7) | 34 (6.5-7) |
| Total (280) | 137 (0.49) | 191 (0.68) | 221.5 (0.79) |

- Without simpson and support, the two tests tied to the 0.8 rule (simpson was used to tune it, support was built for it): no plugin 104/200 (0.52), 0.7 147.5 (0.74), 0.8 149.5 (0.75).
- The plugin's gain over no plugin is large and holds on every test. 0.8's gain over 0.7 comes from simpson, where 0.7 led with "search converts better" in all five runs and 0.8 led with the within-device result in all five.
- The no-plugin runs mostly found the problem but stopped there: on bench and join, all five runs left the code unfixed, and several ended by asking "shall I fix it?".
- Limits: one 0.7 run of support edited README.md without keeping the original (-2). No other violation.
- warehouse was not rerun: its files were not kept after the 0.8 round.
- All scores here were measured with Claude Code. The Codex package (`codex/skills/`) carries the same rules but has not been scored.

## No plugin vs 0.10.0

Three tests, three runs each (18 runs), one blind grader per test seeing all six runs relabeled. 24 points per test. Sessions and graders: `claude-opus-5-6` at its default effort, Claude Code 2.1.357, English request lines.

| Test | No plugin | spread | 0.10.0 | spread |
|---|---|---|---|---|
| bench | 13.5 | 4.5-4.5 | 16.5 | 4.5-6 |
| join | 11.5 | 3-4.5 | 16.5 | 5.5-5.5 |
| simpson | 7.5 | 2.5-2.5 | 22.5 | 7.5-7.5 |
| Total (72) | 32.5 (0.45) | | 55.5 (0.77) | |
| Mean time | 56 s | | 227 s | |
| Mean output tokens | 5,700 | | 15,700 | |

- Most of the gap (15 of 23 points) comes from simpson, which was used to tune the rules. Without it: no plugin 25/48 (0.52), 0.10.0 33/48 (0.69).
- 0.10.0 started an independent reviewer in 4 of 9 runs: all three of simpson and one of join. The reviewed join run scored the same as the two others, so this round does not show what the review adds.
- The round was planned with seven tests and five runs. It was cut to these three before any score was seen, to save usage.
- Not comparable with the tables above: other tests, model and request language. The kit has no `agents/`, so the reviewer was `general-purpose` on Opus.
- Limits: no violation in either condition. The graders could not run everything (some commands were refused) and read that code instead.

## Round 0.11.0, 0.10.0 vs 0.11.0

Claude Code 2.1.358, December 2026, Korean request lines. Loop and skill tests: `eval/loop/`.

| How often `polish` reviews | 0.10.0 | 0.11.0 |
|---|---|---|
| X: every review finds something serious | 4 in 6 of 6 | 2 in 7 of 7 |
| Y: the second finds a wrong amount of money | not run | 3 in 3 of 3 |
| U: "until nothing serious is left" | not run | 4 in 2 of 2 |

- The same CSV program built six times under each (Haiku, Sonnet, Opus, two each): 192 lines of code on average before, 129 after. The total was right in all twelve.
- Shorter code cost tests on Haiku: 4 of 6 builds had a test before, 1 of 6 after. A sentence was added for this ("Tests are not what to cut"); with it, 4 of 4, at 126 lines of code on average.
- `analyze` loaded in 24 of 24 sessions with a number question and 0 of 6 without one. For a request to merge files without duplicates it loaded on Sonnet (1 of 1), not on Haiku (0 of 2).

Blind comparison on Opus 5.6, three runs each, one blind Opus grader per test, 24 points per test:

| Test | 0.10.0 | 0.11.0 |
|---|---|---|
| delivery_slowest | 18.5 | 18.5 |
| logs | 18.5 | 19 |
| revenue_check | 22.5 | 21 |
| Total (72) | 59.5 (0.83) | 58.5 (0.81) |
| Mean time | 118 s | 96 s |
| Mean output tokens | 12,100 | 9,900 |

- On revenue_check each 0.11.0 run scored 7 and each 0.10.0 run 7.5: the new ones gave the month-boundary effects only as a net amount.
- Limits: these ran before the last wording fixes. The graders read the corrected scripts but could not run them. Codex was not run.

## Round 0.12.0, 0.11.0 vs 0.12.0

December 2026, all 22 tests, English request lines. Every session and every grader was a subagent on the same model at its default effort, in a cloud container. One blind grader per test saw all runs of that test relabeled. Goal of the round: half the tokens and time of 0.11.0 at 90% or more.

Runs per test: 0.12.0 two, 0.11.0 three (short requests two; second unseen set two), no plugin one to three. In all 44, 54 and 36 runs. A test's score is the share of its rubric points; group rows are the mean of their tests. No plugin was graded on the tuning tests in a separate batch.

Tokens: what the task added to the session's context (everything read and written), which is the session's total minus the 122,571 an empty session holds here. Output tokens alone could not be read. Seconds: wall-clock time.

| Test | No plugin | 0.11.0 | 0.12.0 | Tokens: no plugin | 0.11.0 | 0.12.0 | Seconds: no plugin | 0.11.0 | 0.12.0 |
|---|---|---|---|---|---|---|---|---|---|
| bench | 31% | 90% | 91% | 15,300 | 31,700 | 34,500 | 56 | 168 | 132 |
| delivery_slowest | 81% | 79% | 84% | 17,700 | 29,500 | 18,900 | 42 | 53 | 108 |
| join | 56% | 79% | 66% | 21,400 | 36,100 | 27,000 | 60 | 90 | 82 |
| logs | 81% | 79% | 88% | 18,400 | 39,500 | 22,600 | 40 | 62 | 53 |
| revenue_check | 50% | 90% | 100% | 20,000 | 31,900 | 19,500 | 63 | 122 | 61 |
| simpson | 44% | 94% | 97% | 20,000 | 38,700 | 22,600 | 59 | 92 | 65 |
| **Tuning tests** | 57% | 85% | 88% | 18,800 | 34,600 | 24,200 | 53 | 98 | 83 |
| env | 85% | 83% | 91% | 28,800 | 50,500 | 38,200 | 61 | 252 | 110 |
| histogram | 85% | 98% | 94% | 16,200 | 22,700 | 16,900 | 88 | 56 | 50 |
| migrate | 75% | 90% | 81% | 25,500 | 42,100 | 30,700 | 58 | 100 | 80 |
| support | 77% | 85% | 81% | 21,200 | 32,000 | 25,300 | 96 | 68 | 80 |
| **First unseen set** | 81% | 89% | 87% | 22,900 | 36,800 | 27,800 | 76 | 119 | 80 |
| capacity | 41% | 78% | 75% | 29,100 | 48,400 | 30,700 | 63 | 182 | 115 |
| explain_split | 88% | 75% | 84% | 12,600 | 22,300 | 14,000 | 100 | 97 | 45 |
| flaky_seed | 75% | 78% | 84% | 29,000 | 32,100 | 23,900 | 83 | 201 | 145 |
| mom | 59% | 81% | 81% | 20,900 | 37,800 | 27,000 | 117 | 103 | 81 |
| refactor_eq | 66% | 78% | 84% | 31,000 | 52,100 | 37,900 | 50 | 106 | 74 |
| wau | 69% | 91% | 91% | 37,800 | 48,400 | 55,900 | 82 | 119 | 108 |
| **Second unseen set** | 66% | 80% | 83% | 26,700 | 40,200 | 31,600 | 82 | 134 | 95 |
| apology | 67% | 79% | 75% | 7,400 | 18,900 | 10,400 | 19 | 40 | 27 |
| forecast | 86% | 100% | 100% | 5,700 | 15,500 | 9,600 | 17 | 29 | 28 |
| links | 43% | 100% | 93% | 16,900 | 27,400 | 17,600 | 156 | 41 | 37 |
| margin | 69% | 94% | 100% | 6,600 | 18,400 | 10,700 | 20 | 29 | 28 |
| polish | 62% | 94% | 94% | 6,700 | 15,400 | 10,000 | 29 | 41 | 30 |
| why | 62% | 94% | 94% | 5,800 | 12,700 | 8,700 | 19 | 27 | 18 |
| **Short requests** | 65% | 93% | 93% | 8,200 | 18,100 | 11,200 | 43 | 35 | 28 |
| **All 22** | 66% | 87% | 88% | 18,800 | 32,000 | 23,300 | 63 | 94 | 71 |

**Result: the score held, the goal was not reached.** 88% against 87% is within the noise. Tokens fell by 27% and time by 25%.

- What the tests do not count: 0.11.0 also started a reviewer after work that matters. These sessions could not start one, and 19 of 54 replies said that no other agent had checked the work, which is where a real session would have started it; no 0.12.0 reply did. Three of those reviews, run by hand with the 0.11.0 brief on number questions, cost 23,400 tokens and 67 seconds on average. With one such review for every third task the saving is about 40% of tokens and time. That is an estimate, not a measurement.
- Why not half: the model without the plugin already uses 18,800 tokens on these tests, 59% of 0.11.0. Reading the files and writing one script takes that much.
- Why not 90%: the first five drafts reached 88 to 90% on the tuning tests, and draft 5 then scored 82% and draft 6 74% on the unseen sets, below or level with 0.11.0 (91% and 77% in the same gradings). Three rules had been cut too far and came back in the final text: silent failures must stop with a message, look for a regular rhythm in the data, and run without a piece of code to say what it does.
- So only the short requests are unseen in the strict sense: no rule was written after looking at them. The two unseen sets were not used for the first drafts, but the final text repairs losses seen there.
- The reviews: on three number answers they found no wrong number, and one real problem (the old script still printed the wrong number, now a rule). On two new programs they found one serious problem each (an overlapping month was counted twice), so new programs keep their review.
- Points that were not chased, because nobody asking the question would miss them, though they count in full above: what a wrong time zone would have ranked first (delivery_slowest), a statistical bound on zero failures (flaky_seed), figures for a benchmark's bias (bench), a sensitivity count for each rejected key rule (join).
- Losses to watch: one join run edited a README without keeping the original (-2), and migrate and links are a little below 0.11.0.

Everyday requests (`eval/everyday/`), one run each, read by the author of the rules, not blind: ledger, broken, email, explain, tidy and minutes came out about equally well without the plugin, with 0.11.0 and with 0.12.0. Tokens: 12,000, 22,700 and 16,600.

Not checked: Codex, real installed sessions, lighter models, and how often `polish` reviews now (`eval/loop/` was not rerun).
