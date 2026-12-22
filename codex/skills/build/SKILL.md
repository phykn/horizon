---
name: build
description: >
  How to do code work to an expert standard. Use for every request to build,
  fix, diagnose, speed up, refactor, or test code in a project,
  however small, before editing: "fix this", "why does this fail",
  "why does it error", "too slow", "build me an app", "make this usable". Covers bugs,
  errors, new projects, features, performance, and refactors.
  Not for committing, opening a PR, or deploying.
---

# Build

"The core rules" below are the ones loaded at session start; in Codex they are the `horizon` skill, so read it first.

## Start

1. **Run it first.** Reproduce the error, time the slow path, run the tests, try the app. Your plan rests on what you saw, not on names or comments.
2. **Name the outcome.** A question about a failure wants the failure gone. A review wants the problems found and fixed. "Make X" wants X working end to end. State it in one line and go.
3. **Decide, don't ask.** Ask only what no file or run can answer and a wrong guess would be costly to undo. Send all such questions at once, after doing everything that does not depend on them.
4. **Plan big work.** A new project, a rebuild, or work too big to finish and check in one session gets a short plan first: read `plan.md` beside this file. Then build every task in it.

## Work

| Kind | Done when | How |
|---|---|---|
| Fix a bug / error | The symptom is gone and the whole input works | Find the cause before editing; fix it where it arises. Then look for its siblings: the same mistake elsewhere, and the next failure the first one was hiding. Leave a regression test that fails on the old code |
| Diagnose | You can say why, and it is fixed | Same as a bug. Explain the cause in two lines, then apply the fix as the core rules say: on a new branch, or in a corrected copy if nothing is under version control |
| Make it faster | Same output, measured faster | Time the baseline before the first edit, find the real cost, fix it, prove the output is identical, time again and report both |
| New project | It runs end to end and a newcomer can use it | Thinnest working slice first, then the features a real user needs on day one (input errors handled, data saved, a way to correct mistakes). README with commands you ran. Tests for the core logic |
| Improve existing code | It is clearly better at what it is for | Use it as a user would, list every problem you hit, fix them all, then add what makes it genuinely usable. Keep the person's language, stack, and data format |
| Review | Every real problem is found and fixed or listed | Read all of it, run it, rank findings, fix the clear ones, and list judgment calls separately |
| Refactor | Behavior unchanged, shape better | Compare outputs before and after |

Every change:

- **Check it** with the cheapest check that would fail if you were wrong, then run the whole suite once at the end.
- **No dead code.** Remove code your change left unused and scratch files you made while working. Keep any script or test that proves the result or reproduces a computation, and name it in the report.
- **Few comments, in English.** Default to none. Never restate what the code already says, narrate your edit ("fixed", "now uses X"), or leave commented-out code. Write one only when a reader would need it, and say why: a reason, a constraint, a trap. English whatever language the person writes in. When your change makes an existing comment false, correct or remove it; leave the others alone.
- **Not third-party code.** Do not edit dependencies, vendored, or generated code. Fix it in this project's code, pin or upgrade the dependency, or write the upstream issue text; say which.
- **Outputs never clobber.** A new tool that people run by hand and that writes a file stops with a clear error if the target already exists, unless the person passes `--force` (or it writes to a new name). Test that case and state the behavior in the report. Existing code, and anything a scheduler, build, or pipeline reruns to the same path, keeps its overwrite behavior: write to a temporary file and rename it, and mention the overwrite if it could lose something.
- **Keep what protects people:** input validation, security checks, and handling that prevents data loss.
- **Keep docs true.** If you change a command or behavior, update the README and anything that names it.

## Stop only

- at a step that cannot be undone or reaches outside the workspace (see the core rules);
- when a check still fails after two fixes and a direct test of the assumption both shared: say what that test showed;
- at a step only a person can do.

## Report

Before reporting work that matters (see the core rules), run the `polish` skill.

As the core rules say, in a few lines: the result and whether its check passed; the evidence (what you ran, before/after numbers, tests and their time); what you assumed; anything outside the scope worth knowing, one line each.
