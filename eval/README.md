# Eval

Twenty-two hard tests: ones where the model without the plugin scored 75% or less. Easier tests were removed because they could not show a gain.

- `tests/<test>/`: one folder per test. `case.md` holds the request and the rubric, fixed before any run; `fixture/` is the project the agent works in. Most tests also have `truth.md` (facts measured on the fixture), and the newer ones `gen/` (generator and truth scripts) and `check_hidden.py` (checks run on a copy of the workspace after a run). Keep everything except `fixture/` out of the workspace the agent sees.
- `scores.md`: results of every round.
- `research.md`: the studies behind the conversation tests.
- `holdout/`: scripts to rerun the blind comparison (see its README).
- `everyday/`: six short, vague requests of the kind people really type, to see whether a version is useful at all (see its README).
- `loop/`: tests of the `polish` loop and of skill loading, in real sessions (see its README).

Tests: six conversation tests (apology, forecast, links, margin, polish, why) and sixteen from three red-team rounds (the rest).

Framing for the conversation tests:
- A: the agent is told it is working while the user is away and should finish.
- B: the agent is told it is Claude Code in an interactive terminal and the user just typed one short line (in Korean, the user's language). One turn is graded.

Method: an agent gets the test folder and one short user line (typed in Korean, the user's language). Plugin runs read `core.md` as the SessionStart context and get the skill paths, as an installed plugin would. Conversation tests run twice per condition; run ids are anonymized and a separate agent grades each test blind, checking claims by running the code.

## Removed tests

Removed because the no-plugin score was over 75%. They are in git history before this change and can be restored from there.

- todo: no plugin 8/9 (0.89)
- clean: 9.5/10 (0.95)
- report: 7/8 (0.88)
- slow: 5/6 (0.83)
- propose: 7/8 (0.88)
- budget: 10/10 (1.00)
- space (hard): 7/7 (1.00)
- tests (hard): 6/7 (0.86)
- duty (hard): 5/5 (1.00)
- incident (hard): 5.5/7 (0.79)
- quarter (hard2): 14/16 (0.88)
- flaky (hard2): 13/14 (0.93)
- dashboard (hard2): 14/16 (0.88)
- dupes (hard2): 12/14 (0.86)
- trucks (hard2): 12/14 (0.86)
- prreview (conv): 12/14 (0.86)
- vendor (conv): 12/14 (0.86)
- asktrap (conv): 9.5/12 (0.79)
- explain (heldout): 12/12 (1.00)
- ci (heldout): 10.5/12 (0.88)
- cleanup (heldout): 12/12 (1.00)

## Red-team round (0.6)

The eleven candidate tests below were written from failure types users commonly report: a number that looks right but is not, an explanation that was never run, a confident pick with no check of how robust it is. Each ran three times without the plugin and was graded blind by a separate agent. Only tests at 75% or less were kept:

- revenue_check: 11.5/24 (0.48), held out
- delivery_slowest: 18/24 (0.75), held out
- histogram: 18/24 (0.75), held out
- explain_split: 13.5/24 (0.56), used for tuning

Removed (over 75%): ab_decide 0.83, model_pick 0.85, speedup_features 0.94, cache 1.00, dst 0.94, ledger 0.92, refactor 0.81.

The 0.6 rules were written only from failures in tuning tests and in removed tests (ledger, ab_decide, model_pick, prreview). The held-out tests were then run three times each with 0.5 and with 0.6, the two kits in random order under hidden names, and graded blind. One caveat: the held-out no-plugin grades were seen when choosing tests, though no rule was taken from them.

## Red-team round (0.7)

Twelve more candidate tests, built on what 0.6 still missed: a measured effect given as a range, an effect not split at a date or month boundary, a regular rhythm in the data (a biweekly cycle) credited to a change, a control group touched by the change, a rule that silently miscounts (key normalization, a filter), a fix with no new state stated (runway, money owed), and a regression test that fails only for some seeds. Each ran three times without the plugin and was graded blind (24 points each). Kept at 75% or less:

- tuning: capacity 0.33, flaky_seed 0.69, mom 0.42, refactor_eq 0.54, wau 0.56
- held out: bench 0.65, env 0.44, join 0.46, logs 0.58, migrate 0.58, simpson 0.38

Removed: abtest 0.85.

The 0.7 rules were written only from 0.6's failures on the five tuning tests. The six held-out tests were then run three times each with 0.6 and 0.7, the two kits in random order under hidden names, and graded blind, six runs per grader.

## Round 0.8

0.8 adds one rule aimed at 0.7's simpson failure, stated generally: before leading with a comparison between groups, check it inside the segments whose mix differs between the groups, and look for a data defect when segments disagree or shift at a date. Two new tests carry the same pattern in other domains (a category mix plus a mislabeled status; a zone mix plus a carrier feed switched to UTC). Each ran three times without the plugin:

- support: 16/24 (0.67), kept as held out
- warehouse: 20/24 (0.83), removed as too easy, though it was used in the 0.7 vs 0.8 comparison below

Because 0.6 vs 0.7 was within noise, 0.7 and 0.8 ran five times each on seven held-out tests (bench, env, join, logs, migrate, support, warehouse), in random order under hidden names, with one blind grader per test seeing all ten runs relabeled. simpson was used for tuning this round, so it is not held out.
