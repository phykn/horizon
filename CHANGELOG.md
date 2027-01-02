# Changelog

Scores of the newest scored version are in [eval/scores.md](eval/scores.md).

## 0.14.0
- **Replies and documents use the words people use.** A new part of `core.md`, "Wording", covers everything a person reads: messages, documents, commit messages, text on a screen. Use the usual word for a thing, neither a term the AI made up, nor one translated from English that nobody says, nor a homemade simple word for a usual technical term. Comparisons stay when people really make them and they help; the odd ones give way to what happens ("the same payment is booked only once", not "a gatekeeper guards the payments"). Numbers, conditions and "Not verified" stay. In an existing document the rule holds for the sentences that are added or changed; the others are left alone. Fiction and quotes are left out.
- A lighter model that writes part of the work (`models`) is told the same in one line.
- It adds about 300 tokens to every session.
- How it was tried: sessions brought nine made-up drafts with odd words (eight Korean, one English) in line with the rules. With 0.13.0, which says nothing about words, nearly all odd phrases stayed. With the new rule they went, every number stayed, and so did comparisons such as the note on the desk for a cache. Two readers who did not know which was which chose the new text for all seven drafts they saw, with nearly the final wording of the rule. Four of the drafts had lent the rule its examples.
- Not shown: how much it changes in everyday use. On six ordinary requests both versions wrote equally well, probably because the test sessions had writing instructions of their own. An installed session and Codex were not tried.

## 0.13.0
- **A large change no longer ends without a review by oversight.** In one long session the rules were loaded every time, yet 26 commits in a row, a refactor of the whole project among them, went out unreviewed: nothing checked. Now, in Claude Code, a small script runs when the session is about to finish. If the session changed three or more code files (30 or more lines, tests not counted) and no other agent has reviewed them since, it sends the session back once to load `polish`. Work that is committed, on another branch or done by a subagent counts too; a review of earlier work does not. Requests that change 60 or more lines each add up; small ones do not.
- It stays silent for small edits, tests, documents and data, your own edits, pulled changes, a review or another agent still at work, "no review", and `horizon: polish only when I ask`. It uses no AI and no network, and if it fails, nothing is held back. It needs Python 3.7 or later; without it there is no reminder.
- The rule now names every kind of change across several code files, refactors and screens included; it used to say "a fix". Sessions write the review on their list of steps, so that it is still there after a long conversation is summarized.
- Codex gets the new wording, not the script: there the person would have to approve a plugin's hook again after every update.
- Tests for it that need no model: `eval/hook/`.

## 0.12.1
- `polish` asks how many reviews you want: 1, 2, 3, or until only minor problems are left. It asks once, in the message that shows you the first result, while the first review already runs. Without an answer it stays at one, and it ends sooner when a review finds nothing serious. If you gave a number yourself ("check it twice"), it does not ask.
- "From now on two reviews" keeps the number for the project, as the line `horizon: 2 reviews` in CLAUDE.md or AGENTS.md.
- The first result you see before a review is always read from a finished run.
- Eval: results of older versions are gone from the files (git keeps them); only no plugin and the newest scored version stay.

## 0.12.0
Same score for less: on 22 tests 88% (0.11.0: 87%), with 27% fewer tokens and 25% less time per task, before counting the reviews that no longer start.
- Work in few steps: look once, do it in one go, go back only for what would change the answer. No recount by a second method, no rereading of its own work.
- A second agent now checks only a new program, or a fix across several files that people will rely on, and only once. Before, about a third of all tasks started a review, questions about a number included; in a trial, reviews of three such answers found no wrong number. Say "check it again" for more.
- A wrong number is fixed where it comes from: the script people already run gives the right result again, with the original beside it as `name.bak`. Before, the fix often sat in a separate file and the old command still printed the wrong number.
- Code that skipped rows or missed a setting without a word now stops with a clear message. Settings and environment files are not touched; the report says what to change there.
- `build`: a new program is also tried with next month's file and with one that overlaps the last, so that nothing is counted twice.
- The `frame` skill is gone; what was useful in it is two sentences in `core.md`. `core.md` and the skill descriptions are half as long.
- Eval: six everyday requests (`eval/everyday/`), to see whether a version is useful and not only whether it scores well.

## 0.11.0
- `polish` stops after two reviews and tells you what is still open and which fixes no agent has seen. Before, it ran until a review found nothing serious, which on large work could take five reviews or more. For more, say so: "check it again", "until nothing serious is left".
- A third review only when the second found lost data or a wrong amount of money. Between reviews only serious problems are fixed; minor ones once, at the end. A change you ask for meanwhile does not start the count again.
- If only you can try the work for real (an install, a real device, your account), the report says what to try before it offers another review.
- Less to read at session start: the six rules for number work moved, word for word, from `core.md` to a new `analyze` skill, read only for questions about numbers or data. `core.md` is a fifth shorter.
- Code and documents no longer than the job needs: the shortest code that does it, each thing said once. Tests are not cut.

## 0.10.0
- **Separate review and work models.** The reviewer runs on a strong model (Opus, or Fable when the session runs on Fable); the work stays with your session, or goes to a lighter model you name. Say which you want; "from now on" keeps it as one line in the project's CLAUDE.md or AGENTS.md: `horizon: review model opus, work model sonnet`. The new `models` skill shows what is set.
- `polish` no longer picks Fable by itself; on some plans it costs extra. The reviewer is now an agent of its own that reads about half as much per review.
- You see the result before the first review, "stop" also stops the running reviewer, and the report says what the review found (in Claude Code also which model did it).
- The loop ends sooner: every reviewer gets the same goal, and a problem is "serious" only if it will happen, not if a reviewer can only imagine it. Reviewers first use the work on your own files.
- Reviews no longer stop to ask for approval of a temporary folder.
- Lighter models follow the rules more reliably: the loop is now the last step before the report, and Haiku loads `build` for a new program.
- `build`: a new program gives a result on your real files even when a row is bad: it leaves that row out and lists it. Run again, it keeps the earlier result and still writes the new one. A single script no longer gets a plan file.
- Ask "is horizon on, and which version?" and the session can answer. The comment rule applies in every session.
- Claude Code: install in one command. The README covers updating, turning off and removing, also if you have only the app or use Windows.
- Codex: reviewers start without the conversation history, on a model no weaker than your session's. Codex 0.176 and later lists skills by name only, so the rules need one line in `~/.codex/AGENTS.md`: see Install in the README, also if horizon is already installed.
- For maintainers: `AGENTS.md` lists the release steps, and `scripts/check.sh` finds a forgotten one before a push, on Windows too.

## 0.9.1
- `build`: few comments, in English, only for why; never restate the code.

## 0.9.0
- `review` is now `polish`: an independent agent finds problems, you fix them, a new one looks again, until only minor problems remain, then those are fixed too. It starts on its own for work that matters; there is no fixed number of rounds, and it stops when it no longer makes progress.
- Reviewers work on a temporary copy and may not change the project, push or deploy.
- `build`: the rule against overwriting outputs applies to new tools people run by hand, not to scheduled jobs or existing code.
- Codex no longer picks up the session-start hook on top of the `horizon` skill, which could load the rules twice.
- Eval: grades cannot be matched to the wrong version, negative scores count, generators never damage a fixture, hidden checks accept more kinds of correct work. Not scored yet.

## 0.8.0
- Before leading with a comparison between groups, check it inside the segments whose mix differs; if segments disagree or shift at a date, look for a data defect first.
- Give a confidence interval or test for each difference a decision rests on.
- Lead with the result that survived the checks.
- Codex package (`codex/skills/`), eval rerun scripts, eval tests moved to one folder each (`eval/tests/`).

## 0.7.0
- Measure each step as one number per period, split at boundaries, rule out data rhythms and contaminated controls, check counting rules.
- State consequences and new state as counts; tests must fail on the old code every time; backups stay inside the workspace.
- Second red-team round of tests.

## 0.6.0
- Run before claiming; when the honest answer is "no", fix it.
- First red-team round of tests.

## 0.5.0
- Tighter limits and fit after a self-review; held-out tests.

## 0.4.0
- Conversation tests; guard rules for overwrites, counts, project rules and drafts.

## 0.3.0
- Save the script behind computed answers; hardest eval set.

## 0.2.0
- Regenerable files are not irreversible; explain with next steps; harder eval. English only across the repo (0.2.1).

## 0.1.0
- Core rules, the frame, build and review skills, and the first eval.
