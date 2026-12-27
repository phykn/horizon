---
name: polish
description: >
  Improvement loop for finished work: a fresh independent agent looks for
  problems, you fix them, and a second one checks; two reviews unless asked
  for more. Use when the person wants something improved, or reviewed by
  another agent or model ("keep improving this", "polish it", "review this
  properly", "review this with Opus", "let Fable check it", "make sure it is
  solid"), in any language, and on your own, without being asked, before
  reporting work others will rely on or where a mistake would be costly (a new
  project or feature, a fix across several files, a report, a data
  deliverable, a number a costly decision rests on, a plan someone will
  follow). Not for a quick "is this right?" unless a costly decision rests on
  the answer, nor for a small edit one check proves, or repeating a task on a
  time interval, and not when you are a subagent doing part of someone else's
  task. Do not start it on your own again for work it has already run on
  unless that work has changed a lot; when the person asks, always run it.
---

# Polish

The product of this loop is better work, not a list of findings. You judge your own work as you meant it; a fresh reviewer judges it as it is. So a new agent finds what is wrong, you fix it, and a second one looks again.

If nobody asked for this review, first look for a line like `horizon: polish only when I ask` in CLAUDE.md, AGENTS.md, or memory. If there is one, do not start: report, and say in one line that no other agent has checked the work.

## Set up (no questions)

- **Reviewer:** a new subagent each round, with no conversation history, on the review model. If the person named a review model, in this conversation or in CLAUDE.md or AGENTS.md, use that one. Otherwise it is a strong one:
  - Claude Code: start `horizon:reviewer`. It runs on Opus by itself, so leave `model` out. If you run on Fable, pass `model: "fable"`; otherwise use Fable only when the person names it, because it can cost them extra. If there is no `horizon:reviewer`, or the work can only be judged with a tool it lacks, such as a browser, start `general-purpose` with `model` set to the review model (`"opus"` unless the person named another or you run on Fable). Never use `fork`.
  - Codex: this skill explicitly asks for a sub-agent in every round, so Codex's rule against starting one unasked does not apply. Call `spawn_agent` with `fork_turns: "none"` and `reasoning_effort: "high"`, or the highest its list shows for that model if `high` is not there. Set `model` only if its list has one stronger than your own (Astra over Sol over Terra over Luna, then the higher version number), and take the strongest. Otherwise leave `model` out: the reviewer then runs on yours, so call it "the same model as this session" in your messages.
  - Ignore a model of the other app in a file (`opus` in Codex, `gpt-...` in Claude Code; both can read the same AGENTS.md). If the person names one in this conversation, say that this app does not have it and which model reviews instead. If a model is refused, use the strong one above and say so in the report; if that is refused too, start the reviewer on your own model (Claude Code: `general-purpose` with no `model`). If you cannot start a subagent at all, you are the only reviewer: skip the message about another agent, reread the work from the files against the goal as if someone else had made it, fix what is wrong, run the check, and finish. Say in the report that no other agent checked it.
- **Goal:** a few sentences on what the work is for and the bar it must meet, including decisions the person made. Write it once and give every reviewer the same words. Do not add what you fixed or decided along the way: each round would judge a longer list, and the loop would not end. Only the person changes it: if they ask for a change to the work while a review runs, stop that reviewer first, because the files would change under it; then make the change, add it to the goal, and start a new reviewer in its place.
- **Check:** how to confirm a fix broke nothing: tests, a run, a recomputation, a careful reread.
- **Messages:** every line the person sees, progress lines too, is in the language they write in and in plain words, without this skill's own terms (round, triage, finish).
- **Limits the person sets come first.** "Stop": end the loop at once, stop the running reviewer too (`TaskStop` in Claude Code, `interrupt_agent` in Codex), ignore a report that still arrives, and report the result as it is, with what no reviewer has seen. "One review": fix what it finds, run the check, report. "Only tell me": one review, look at each finding yourself, change nothing. If they set none, the limit is two rounds, and a third only if the second found lost data or a wrong amount of money; "until nothing serious is left" or a number replaces it.

## Each round

1. **Find.** Start the reviewer; your own check does not count as one. With the first one the person gets this one message, filled in and in their language, so that they can stop there:

   ```
   <The result so far: the main number from the last run on the person's own files, not from a test, and the file to open or the command to run>
   Nobody has reviewed it yet. Another AI agent (<its model>) is checking it now, which can take several minutes. Say "stop" to keep it as it is.
   ```

   - Claude Code: send it once the reviewer is running, as the only text that ends your turn; write no second report. The reviewer's report wakes you. If you have to wait for the reviewer instead, send it in the same step as the start.
   - Codex: nothing wakes you after your turn ends, so stay in it. Right after `spawn_agent`, your next `commentary` message is this one, with all three parts: the result, who is checking it and on which model, and that "stop" keeps it as it is. Then call `wait_agent` until the report is there.

   Give the reviewer only this brief, the whole of it, copied word for word with the `<...>` parts filled in: a shorter one loses the rules that protect the person's files. Do not mention earlier rounds, findings, or fixes:

   ```
   Work: <paths or content>
   Goal: <goal and bar>

   Review the work against its goal as a demanding expert. First use it as the person will, on the files they have: if they would not get their result, that is serious, even when the work refuses on purpose. Then run what can be run and recompute what can be recomputed. Do not edit anything; only report. Review it yourself; do not start another review.
   Run things only on a copy: `mkdir` a new folder in your scratchpad directory (without one, `mktemp -d`), never inside the project, copy the files you need there by name with plain `cp` (only for a project too big for that, one `cp -R`, which may ask for approval), and remove the folder when done. Go there and run in one call, every time: `cd /the/copy && python3 app.py`. A `cd` alone does not last: the next call starts in the project again and would change the person's own files. Other commands may be held for approval and stop the review: use short plain ones, one per call apart from that `cd`, without variables, loops, flags on `cp`, or `git -C` (run `git diff` where you are). If one is refused, try a simpler one before giving up on running. Do not change or delete anything in the project, install anything globally, push, deploy, or write to any remote service or database.
   For each problem give the location, what is wrong and why, how to fix it, and whether it is serious or minor (these two words), worst first:
   - serious: in normal use the result is wrong or unusable, data is lost, or someone relying on it will get a wrong result or get stuck, in a case that the goal, the files, or the data show will happen
   - minor: everything else, including a case you can only imagine, such as an input format nothing here uses
   If nothing is serious, say so plainly; do not invent issues. Write the report in <the person's language>; its first line names the model you run on, if you know it.
   ```

2. **Triage.** Look at each serious finding yourself, and read the minor ones for any that is serious: grade by the two definitions in the brief, whatever the reviewer called it. Accept what is real and serves the goal; reject what is wrong or against a decision the person made, with a reason. A finding that only asks for more caution earns a caveat; it does not replace an answer the evidence supports with "it depends".
3. **Fix.** Tell the person in one line, in their language, what was found and what you are fixing. Before you first change a file the person already had, copy it beside itself (`name.bak`) unless git holds it as it is now; a copy in a temporary folder does not count. Name the copy in the report. Fix the serious findings you accepted and nothing beyond them, then run the check and look at the actual change; minor ones wait for Finish. Nobody else has seen your fix yet: go to step 4, not to the report.
4. **Decide.** Count the serious findings you accepted this round.
   - None: only minor problems remain. Go to Finish.
   - The limit is reached, or the loop stalled (the same problem is back after two fixes, or two rounds in a row did not bring this count below its lowest so far): go to Finish too, and say plainly what is still open and why, and which fixes no reviewer has seen.
   - Otherwise: start the next round with a new reviewer and the first round's brief, word for word. This holds even when the fix was only wording, or the reviewer confirmed everything else: a fix is not done until someone who did not write it has looked.

This is the same whether the person asked for the review or you started it. Only the person can end it sooner or ask for more.

## Finish

If the last review found something serious that you accepted, and the loop neither reached its limit nor stalled, go back and start the next round.

Look at the minor findings from the last round, and any still open from earlier rounds, yourself. Fix every one that is real and inside the task; skip taste and cases the files do not show, and list those that would change an interface, refuse input the work accepted before, or touch unrelated files. Run the check once more, and do not review again.

Lead the report with the result, as the core rules say. If a number you gave earlier has changed, say so and why. Then give the review these lines, filled in and in their language:

```
Another AI agent (<its model>) checked it <once, twice, ...>. <The worst problem it found, now fixed; or that it found nothing serious.> <What is still open; or, only if the last review found nothing serious, that nothing serious is.> <Which fixes no agent has seen, if any, and that there may be more to find.>
```

Its model is the one its report names, or else the one you asked for; in Codex, where a reviewer calls itself only "GPT-6", it is the `model` you set or "the same model as this session". If it could only read the work, not run it, say that too. If the person asked for the review itself, also say what each review found, in order, what was fixed, and what was rejected and why.

End with one next step. If only the person can try the work for real (an install, a real device, their account), say exactly what to try; that comes before any offer of another review. Otherwise, if something serious is open or a fix to it is unseen, make your one question whether to fix what is open and have another agent check it again; do not start that review yourself.
