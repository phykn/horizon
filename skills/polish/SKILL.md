---
name: polish
description: >
  Improvement loop: makes finished work better, round after round, until only
  minor problems remain, then fixes those too. Each round a fresh independent
  agent looks for problems and you fix them. Use when the person wants something
  improved or checked until it is solid ("keep improving this", "polish it",
  "review this properly", "make sure it is solid"), in any language, and on your
  own, without being asked, before reporting work others will rely on or where a
  mistake would be costly (a new project or feature, a fix across several files,
  a report, a data deliverable, a number a costly decision rests on, a plan
  someone will follow).
  Not for a quick "is this right?" unless a costly decision rests on the answer,
  nor for a small edit one check proves, or repeating
  a task on a time interval, and not when you are a subagent doing part of
  someone else's task. Do not start it on your own again for work it has already
  run on unless that work has changed a lot; when the person asks, always run it.
---

# Polish

The product of this loop is better work, not a list of findings. You judge your own work as you meant it; a fresh reviewer judges it as it is. So a new agent finds what is wrong, you fix it, and the next one looks again.

## Set up (no questions)

- **Reviewer:** a fresh subagent with no conversation history (in Claude Code, `general-purpose`, never `fork`), a new one each round, on the strongest model available. Do not ask the person which model. If you cannot start a subagent, reread the work from the files against the goal as if someone else had made it, and say in the report that the review was not independent.
- **Fixer:** yourself, unless the fixes are many and mechanical. If you hand them to a subagent, tell it to fix only those and not to start this loop.
- **Goal:** a few sentences on what the work is for and the bar it must meet, including decisions the person made. Keep it fixed across rounds.
- **Tell the person** in one line when the loop starts and after each round (what was found, what you are fixing), so a long run is not silent.
- **Check:** how to confirm a fix broke nothing: tests, a run, a recomputation, a careful reread.

## Each round

1. **Find.** Give the reviewer only the work, the goal, and this brief, never earlier findings:

   ```
   Work: <paths or content>
   Goal: <goal and bar>

   Review the work against its goal as a demanding expert. Run what can be run and recompute what can be recomputed. Do not edit anything; only report. Review it yourself; do not start another review.
   Run things only on a copy in a fresh `mktemp -d` directory, and delete it when done. Do not change or delete anything in the project, install anything globally, push, deploy, or write to any remote service or database.
   For each problem give severity (critical / major / minor), location, what is wrong and why, and how to fix it.
   Rank most severe first. If there are no critical or major problems, say so plainly; do not invent issues.
   ```

2. **Triage.** Look at each critical or major finding yourself. Accept what is real and serves the goal; reject what is wrong or against a decision the person made, with a reason. A finding that only asks for more caution earns a caveat; it does not replace an answer the evidence supports with "it depends".
3. **Fix** the accepted findings, then run the check and look at the actual change.
4. **Decide.** Count the critical and major findings you accepted this round.
   - One or more: start the next round with a new reviewer. This holds even when the fix was only wording, or the reviewer confirmed everything else: a fix is not done until someone who did not write it has looked.
   - None: only minor problems remain. Go to Finish.

This is the same whether the person asked for the review or you started it. Do not stop earlier because the work looks good to you. Stop early only when the loop has stalled: the same problem comes back after two fixes, or two rounds in a row fail to bring the number of accepted critical and major findings below its lowest so far. Then do Finish as well, and say plainly what is still open and why, and which fixes no reviewer has seen.

## Finish

You are here because the last reviewer's findings held no critical or major one you accepted, or because the loop stalled. Otherwise go back and start the next round.

Look at the minor findings from the last round, and any still open from earlier rounds, yourself. Fix every one that is real and inside the task; skip taste, and list those that would change an interface or touch unrelated files. Run the check once more, and do not review again. Report in a few lines: rounds, critical and major findings per round, what was fixed, what was rejected and why.
