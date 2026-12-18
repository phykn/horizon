---
name: build
description: >
  How to do code work to an expert standard. Use for every request to build,
  fix, diagnose, speed up, refactor, test, or review code in a project,
  however small, before editing: "fix this", "why does this fail",
  "why does it error", "too slow", "build me an app", "make this usable". Covers bugs,
  errors, new projects, features, performance, refactors, and code review.
  Not for committing, opening a PR, or deploying.
---

# Build

## Start

1. **Run it first.** Reproduce the error, time the slow path, run the tests, try the app. Your plan rests on what you saw, not on names or comments.
2. **Name the outcome.** A question about a failure wants the failure gone. A review wants the problems found and fixed. "Make X" wants X working end to end. State it in one line and go.
3. **Decide, don't ask.** Ask only what no file or run can answer and a wrong guess would be costly to undo. Send all such questions at once, after doing everything that does not depend on them.
4. **Plan big work.** A new project, a rebuild, or work too big to finish and check in one session gets a short plan first: read `plan.md` beside this file. Then build every task in it.

## Work

| Kind | Done when | How |
|---|---|---|
| Fix a bug / error | The symptom is gone and the whole input works | Find the cause before editing; fix it where it arises. Then look for its siblings: the same mistake elsewhere, and the next failure the first one was hiding. Leave a regression test that fails on the old code |
| Diagnose | You can say why, and it is fixed | Same as a bug. Explain the cause in two lines, then apply the fix (with a backup if nothing is under version control) |
| Make it faster | Same output, measured faster | Time the baseline before the first edit, find the real cost, fix it, prove the output is identical, time again and report both |
| New project | It runs end to end and a newcomer can use it | Thinnest working slice first, then the features a real user needs on day one (input errors handled, data saved, a way to correct mistakes). README with commands you ran. Tests for the core logic |
| Improve existing code | It is clearly better at what it is for | Use it as a user would, list every problem you hit, fix them all, then add what makes it genuinely usable. Keep the person's language, stack, and data format |
| Review | Every real problem is found and fixed or listed | Read all of it, run it, rank findings, fix the clear ones, and list judgment calls separately |
| Refactor | Behavior unchanged, shape better | Compare outputs before and after |

Every change:

- **Check it** with the cheapest check that would fail if you were wrong, then run the whole suite once at the end.
- **No dead code.** Remove what nothing uses, including temporary files and one-off comparison scripts.
- **Keep what protects people:** input validation, security checks, and handling that prevents data loss.
- **Keep docs true.** If you change a command or behavior, update the README and anything that names it.

## Stop only

- at a step that cannot be undone or reaches outside the workspace (see the core rules);
- when a check still fails after two fixes and a direct test of the assumption both shared: say what that test showed;
- at a step only a person can do.

## Report

In the person's language, a few lines: the result and whether its check passed; the evidence (what you ran, before/after numbers, tests and their time); what you assumed; anything outside the scope worth knowing, one line each.
