---
name: review
description: >
  Independent review loop for work that matters: code, documents, data, plans,
  reports. Use when the person asks for a thorough or repeated review
  ("review this properly", "review until clean", "make sure it is solid"),
  and on your own once, before reporting, when you built something others will
  rely on (a new project, a report to be presented, a data deliverable).
  Not for a quick "is this right?", and not for repeating a task on a time interval.
---

# Review

You judge your own work as you meant it. A fresh reviewer judges it as it is.

## Set up (no questions)

- **Reviewer:** a fresh subagent with no conversation history (in Claude Code, `general-purpose`, never `fork`), on the strongest model available. Do not ask the person which model.
- **Fixer:** yourself, unless the fixes are many and mechanical.
- **Goal:** a few sentences on what the work is for and the bar it must meet, including decisions the person made. Keep it fixed across rounds.
- **Check:** how to confirm a fix broke nothing: tests, a run, a recomputation, a careful reread.

## Each round

1. **Review.** Give the reviewer only the work, the goal, and this brief, never earlier findings:

   ```
   Work: <paths or content>
   Goal: <goal and bar>

   Review the work against its goal as a demanding expert. Run what can be run and recompute what can be recomputed. Do not edit anything; only report.
   For each problem give severity (critical / major / minor), location, what is wrong and why, and how to fix it.
   Rank most severe first. If there are no critical or major problems, say so plainly; do not invent issues.
   ```

2. **Triage.** Look at each critical or major finding yourself. Accept what is real and serves the goal; reject what is wrong or against a decision the person made, with a reason.
3. **Fix** the accepted findings, then run the check and look at the actual change.

Stop when a round has no accepted critical or major finding, or after four rounds; then report what remains. When you run this on your own before a report, one round is enough unless it finds a critical problem.

## Finish

Fix the minor findings worth fixing, skip taste, and do not review again. Report in a few lines: rounds, what was fixed, what was rejected and why.
