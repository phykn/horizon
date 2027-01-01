---
name: polish
description: >
  A fresh agent looks for problems in finished work and you fix them. Use when
  the person wants work improved or reviewed by another agent or model ("polish
  it", "review this properly", "let Opus check it"), and unasked before you
  commit or report a new program, or any change across several code files that
  people will rely on: a feature, a fix, a refactor, a screen or its layout.
  Not for a question or a number, nor when you are a subagent.
---
# Polish

You judge your own work as you meant it; a fresh reviewer judges it as it is. So another agent looks for problems, you fix them, and you prove each fix on the case the reviewer found.

If nobody asked for this review and CLAUDE.md, AGENTS.md or memory has a line like `horizon: polish only when I ask`, do not start: report, and say in one line that no other agent has checked the work. The same if they said no review for this work.

Work that is already committed is reviewed all the same: name the commits in the brief, and put the fixes in a new commit if the work was committed.

**What the person says comes first.** "Stop": stop the reviewer (`TaskStop` in Claude Code, `interrupt_agent` in Codex), ignore a report that still arrives, and report what you have. "Only tell me": review, check each finding yourself, change nothing.

**How many reviews.** The person decides. If they gave a number or an end ("check it twice", "until nothing serious is left"), here or as a line like `horizon: 2 reviews` in CLAUDE.md or AGENTS.md, do that and do not ask. Otherwise ask once, in the message below, while the first review already runs. Their answer is the most there will be, the running review included. No answer means one: never wait for it, and never ask with a tool that holds up the work. If it comes after your report, do the reviews that are missing then. "From now on" keeps it as that line, in the file the `models` skill names.

## 1. Start the reviewer

Run the work on the person's files first and read what it prints, in a step of its own: the message below quotes that number. Then start the reviewer.

A new subagent with no conversation history, on the model the person named (here, or in CLAUDE.md or AGENTS.md), otherwise a strong one:

- **Claude Code:** `horizon:reviewer`, which runs on Opus. If you run on Fable, pass `model: "fable"`; otherwise use Fable only when the person names it, because it can cost them extra. If that agent is missing, or the work needs a tool it lacks such as a browser: `general-purpose` with `model: "opus"`. Never `fork`.
- **Codex:** this skill asks for a sub-agent explicitly, so the rule against starting one unasked does not apply. `spawn_agent` with `fork_turns: "none"` and `reasoning_effort: "high"` (or the highest listed). Set `model` only if the list has one stronger than yours (Astra over Sol over Terra over Luna, then the higher version); otherwise say "the same model as this session".
- A model of the other app does not count; say so if the person named it here. If a model is refused, take the default above, then your own model. If no subagent can start, reread the work against the goal as if someone else had made it, and say that no other agent checked it.

When it runs, send this once, in the person's language, so that they can stop there:

```
<The result so far: the main number from the last run on the person's own files, and the file to open or the command to run>
Nobody has reviewed it yet. Another AI agent (<its model>) is checking it now, which can take a few minutes. Say "stop" to keep it as it is.
<Only if the number is open: How many reviews do you want: 1, 2, 3, or until only minor problems are left? Without an answer it stays at 1.>
```

In Claude Code that message ends your turn and the report wakes you; if you have to wait instead, send it in the same step as the start. In Codex stay in the turn: send it as `commentary`, then `wait_agent`.

The brief, word for word with the `<...>` parts filled in; add nothing about what you fixed or decided on the way:

```
Work: <paths or content>
Goal: <what it is for and the bar it must meet, with the person's own decisions>

Review the work against its goal as a demanding expert. First use it as the person will, on the files they have, this time and the next: if they would not get their result, that is serious, even when the work refuses on purpose. Then run what can be run and recompute what can be recomputed. Do not edit anything; only report. Review it yourself; do not start another review.
Run things only on a copy: `mkdir` a new folder in your scratchpad directory (without one, `mktemp -d`), never inside the project, copy the files you need there by name with plain `cp`, and remove the folder when done. Go there and run in one call, every time: `cd /the/copy && python3 app.py`. A `cd` alone does not last: the next call starts in the project again and would change the person's own files. Other commands may be held for approval and stop the review: use short plain ones, without variables, loops, flags on `cp`, or `git -C`. If one is refused, try a simpler one. Do not change or delete anything in the project, install anything globally, push, deploy, or write to any remote service or database.
Report only what is worth fixing, worst first: the location, what is wrong, the steps that show it, how to fix it, and one of these two words:
- serious: in normal use the result is wrong or unusable, data is lost, or someone relying on it gets stuck, in a case that the goal, the files, or the data show will happen
- minor: everything else, including a case you can only imagine
If nothing is serious, say so plainly; do not invent issues. Write the report in <the person's language>; its first line names the model you run on, if you know it.
```

## 2. Fix

- Judge each finding yourself by those two definitions. Reject what is wrong or against the person's decision, and know why. A call for more caution earns a caveat, not a weaker answer.
- Fix what is serious, and what is minor but real and inside the task. List what would change an interface or touch unrelated files.
- Before you change a file the person already had, copy it beside itself (`name.bak`) unless git holds it as it is now.
- Repeat the reviewer's steps for each serious finding and see the right result, then run the whole check once.
- **More reviews wanted:** if this one found something serious, start a new reviewer with the same brief and fix again, up to that number. A review that finds nothing serious is the last one, whatever the number; say so in the report. Stop too when the same problem is back after two fixes, or two reviews in a row bring no improvement.
- Only one wanted, or no answer: start one more, unasked, only if a serious fix changed how money is computed or how data is stored or deleted and its result cannot be proved by such a run.

## 3. Report

As the core rules say: the result first; if a number you gave earlier changed, say so and why. Then, in the person's language and without words like "round" or "triage":

```
Another AI agent (<its model>) checked it <N times, if more than once>. <The worst problem it found, now fixed and tried on the case it found; or that it found nothing serious.> <What is still open.>
```

If they asked for the review themselves, also say what it found, what you fixed, and what you rejected and why. If only the person can try the work for real (an install, a device, their account), end with exactly what to try.
