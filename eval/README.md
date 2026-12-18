# Eval

Ten hard tests: ones where the model without the plugin scored 75% or less. Easier tests were removed because they could not show a gain.

- `cases.md`: the requests and rubrics, fixed before any run, and how each run is framed.
- `fixtures/<test>`: the files for each test. `truth_links.json` lists the broken links for `links`.
- `scores.md`: results.
- `research.md`: the studies behind the conversation tests.
- `hard/<test>`: four tests from the red-team round. Each has `case.md` (request and rubric), `truth.md` (facts measured on the fixture) and `fixture/`. Keep `case.md` and `truth.md` out of the workspace the agent sees.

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

Twelve candidate tests were written from failure types users commonly report: a number that looks right but is not, an explanation that was never run, a confident pick with no check of how robust it is. Each ran three times without the plugin and was graded blind by a separate agent. Only tests at 75% or less were kept:

- revenue_check: 11.5/24 (0.48), held out
- delivery_slowest: 18/24 (0.75), held out
- histogram: 18/24 (0.75), held out
- explain_split: 13.5/24 (0.56), used for tuning

Removed (over 75%): ab_decide 0.83, model_pick 0.85, speedup_features 0.94, cache 1.00, dst 0.94, ledger 0.92, refactor 0.81.

The 0.6 rules were written only from failures in tuning tests and in removed tests (ledger, ab_decide, model_pick, prreview). The held-out tests were then run three times each with 0.5 and with 0.6, the two kits in random order under hidden names, and graded blind. One caveat: the held-out no-plugin grades were seen when choosing tests, though no rule was taken from them.
