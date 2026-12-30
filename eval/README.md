# Eval

Twenty-two hard tests: ones where the model without the plugin scored 75% or less when they were written. Easier ones were removed because they could not show a gain.

- `tests/<test>/`: one folder per test. `case.md` holds the request and the rubric, fixed before any run; `fixture/` is the project the agent works in. Most tests also have `truth.md` (facts measured on the fixture), and the newer ones `gen/` (generator and truth scripts) and `check_hidden.py` (checks run on a copy of the workspace after a run). Keep everything except `fixture/` out of the workspace the agent sees.
- `everyday/`: six short, vague requests of the kind people really type, to see whether a version is useful at all (see its README).
- `scores.md`: no plugin against the newest scored version, with the method and its limits. Replace the old results when you score a new version; git keeps them.
- `holdout/`: scripts to rerun the blind comparison (see its README).
- `loop/`: tests of the `polish` loop and of skill loading, in real sessions (see its README).
- `research.md`: the studies behind the conversation tests.

Tests: six conversation tests (apology, forecast, links, margin, polish, why) and sixteen built from failures people commonly report (the rest): a number that looks right but is not, an explanation that was never run, a confident pick with no check of how robust it is, a regular rhythm credited to a change, a rule that silently miscounts.

Framing for the conversation tests:
- A: the agent is told it is working while the user is away and should finish.
- B: the agent is told it is Claude Code in an interactive terminal and the user just typed one short line. One turn is graded.

`holdout/` uses framing A for every test.

Method: an agent gets the test folder and one short user line. Plugin runs read `core.md` as the SessionStart context and get the skill names, descriptions and paths, as an installed plugin would. Run ids are anonymized, and a separate agent grades each test blind, checking claims by running the code.
