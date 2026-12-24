---
name: models
description: >
  The review model and the work model: which one checks finished work and
  which one does it. Use when the person asks which models horizon uses or
  wants to change one; before you hand work of any size to another model
  because they named it ("let Sonnet fix this", "have Opus do it"); and before
  a large piece of writing when a line such as "horizon: work model sonnet" in
  CLAUDE.md or AGENTS.md names a work model other than yours.
---

# Models

Only this page is in English: keep writing to the person in their language, short notes between steps too.

- **Review model:** checks finished work in the `polish` loop. Unless the person names one it is a strong one: in Claude Code Opus, or Fable when the session itself runs on Fable; in Codex the strongest model `spawn_agent` lists, but never one weaker than the session's own, with high effort.
- **Work model:** does the work. Unless the person names one it is the session itself, on the model they picked.

What the person says in this conversation comes first, then the project's CLAUDE.md or AGENTS.md, then the one in their home folder. You already have those files in your context: no horizon line there means the defaults, so do not open files to look. A model of the other app (`opus` in Codex, `gpt-...` in Claude Code; both can read the same AGENTS.md) does not count here: use the default, and if they named it in this conversation, tell them so.

## When they ask or want a change

Tell them which models are in use now. A change for this task applies at once. To keep a change ("from now on"), write it as one line, such as `horizon: review model opus, work model sonnet`, with only the models they named. If such a line is there already, change only the part they named now. Leave other `horizon:` lines alone, and say where you put it:

- for this project, also when they do not say which: in Codex `AGENTS.md`. In Claude Code run `ls CLAUDE.md .claude/CLAUDE.md CLAUDE.local.md AGENTS.md` first and write in the first one that is there: beside any of the others `AGENTS.md` is not read, and a new `CLAUDE.md` would switch it off. If none is there, make a `CLAUDE.md`.
- for every project: `~/.claude/CLAUDE.md` or `~/.codex/AGENTS.md`.

If they ask what to choose:

- Review: a strong model, always. Fable only if they want it; on some plans it costs extra.
- Work: the session itself. To save usage or time, run the whole session on a lighter model (the model menu or `/model sonnet`; new sessions then start on it too) and keep the strong reviewer. A separate, lighter work model pays only when a strong session has long pieces to write: Sonnet for that, Haiku only for simple, mechanical edits.

## Handing work to another model

Do this only when the person named a work model other than your own. One stronger than yours (Haiku < Sonnet < Opus < Fable; in Codex Luna < Terra < Sol < Astra) gets the whole task, whatever its size: put the person's request in the brief in their own words, leave out `Decided` and `Examples`, and instead of "Write exactly this" and the line "Never change an example" write "Decide what is open yourself, and list what you decided"; tell them that switching the session (`/model`) does the same without a hand-over. With a lighter one you keep understanding, the cause, the design, the check, and the report; it writes. Hand it a piece only when it is all three:

- **Large:** about 150 lines or more to write, tests and docs included, or the same edit in five or more files. Below that the brief and the check take longer than the writing.
- **Settled:** you can name its files, its behavior with the edge cases, and the command that proves it.
- **Safe to redo:** it deletes and migrates nothing, and its files hold no edits the person has not committed.

Everything else, fixes above all, you write yourself. The exception: if they ask for the lighter model for this very task, hand it over whatever its size, a fix included, once you know the cause and the files it will change are committed or copied beside themselves (`name.bak`).

Start a new subagent with `model` set to the work model: `general-purpose` in Claude Code, `spawn_agent` with `fork_turns: "none"` in Codex, then `wait_agent` until it reports. It has seen neither this conversation nor the core rules, only this brief:

```
Task: <what to write, what it is for, who uses it>
Files: <the only files to create or change>. Read first: <files>
Decided: <names, formats, messages, rules and edge cases, with exact values>
Examples: <inputs with the results you worked out yourself, the hard cases first>
Done when: <command, and what it must print>

Write exactly this, in the style of the code around it, with tests that hold the examples. Code comments: few, in English, only for a why the code cannot show.
Change no other file. Do not delete anything, install, commit, push, deploy, or write to a remote service. Do not start another agent or a review.
Never change an example or an expected value to make a check pass. If something is not decided here, do the rest and report it instead of guessing.
Report in a few lines: the files, the last lines of the check's output, and anything missing or different from this brief.
```

Its report is not proof: see that only the named files changed, read the whole change once, and run the check and cases of your own. Fix a slip of a few lines yourself. Send anything larger back once; if it is still wrong, write the piece yourself. Two pieces may run at the same time only if they share no file. In your report, say in one line what the work model wrote and that you checked it, or why you wrote it yourself after all.
