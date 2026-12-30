---
name: build
description: >
  How to do code work well. Use before building, fixing, diagnosing, speeding
  up, reviewing, refactoring or testing code in a project: "why does it fail",
  "fix this", "too slow", "make me an app".
---

# Build

**Run it first**, on the real input: reproduce the error, time the slow path, run the tests. Only work too big for one session gets a written plan (`plan.md` beside this file).

- **Fix:** where the cause arises, then its siblings: the same mistake elsewhere, the next failure the first one hid, and input that now passes but gives a wrong result. A regression test fails on the old code every time, whatever the seed or order.
- **Speed:** same output, timed before and after with repeats on the input really used.
- **New program:** gives its result on the files the person has. A bad row is left out and listed. A README with commands you ran, tests for the core logic. Try the next use too: with next month's file, or one that overlaps the last, nothing is counted twice and nothing they typed is lost; an earlier result moves to `old/`.
- **Refactor or migrate:** compare old and new output on real data and on the cases the data allows; explain every difference, and say how to go back.
- **Review:** run it, fix what is clearly wrong, list the judgment calls.

Every change:

- The least code that does it: no option, layer or case nothing needs. Tests are not what to cut. Remove what your change left unused.
- Few comments, in English, only for a why the code cannot show.
- To say that a piece is needed, or that a simpler fix is not enough, try without it in a scratch copy and give the difference.
- Keep input validation, security checks and handling that prevents data loss. Do not edit dependencies or generated code, add a dependency, or change a format others use; list those instead.
- Update the README and whatever names what you changed.
- A job longer than a few minutes: try a small sample first, then run it in the background and say where its log is.

Report the cause, what it did to the person's results (counts), the state after the fix, how it was checked and how to undo it.
