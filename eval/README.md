# Eval

Six hard tests: ones where the model without the plugin scored 75% or less. Easier tests were removed because they could not show a gain.

- `cases.md`: the requests and rubrics, fixed before any run, and how each run is framed.
- `fixtures/<test>`: the files for each test. `truth_links.json` lists the broken links for `links`.
- `scores.md`: results.
- `research.md`: the studies behind the conversation tests.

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
