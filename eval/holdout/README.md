# Rerunning the held-out comparison

These scripts redo the comparison in `eval/scores.md` (no plugin, 0.7, 0.8; seven tests, five runs each, blind grading), now with the current version as well.

1. Check out the versions you want to compare, one checkout per version: `git worktree add ../horizon-0.7 503e50d` and `git worktree add ../horizon-0.8 a221e8e`, next to this checkout, which the command below calls `new`.
2. Set up the runs:

   ```sh
   python3 eval/holdout/make_runs.py /tmp/hz --runs 5 --kit none --kit 0.7=../horizon-0.7 --kit 0.8=../horizon-0.8 --kit new=.
   ```

   This copies each test's fixture into its own workspace (running `setup.sh` where a test has one), writes one prompt per run to `/tmp/hz/prompts/`, with each skill's name and description listed as an installed plugin lists them, and gives each run a random id; the key to which kit made it is `/tmp/hz/.kitkey`. This example makes 140 sessions; to try the steps first, use `--runs 1 --tests logs`. The python3 that runs the sessions needs pandas (bench, join, simpson, support).
3. Run every prompt in a fresh agent session with tools, one session per prompt, started in that run's own folder (`/tmp/hz/run/<id>`). Horizon must not be installed in these sessions or in the graders': its hook would add `core.md` to every run, the no-plugin ones included. Leave out other plugins and your personal CLAUDE.md too. With Claude Code, `claude -p --setting-sources project` skips user settings, plugins and memory; check once by asking a session in an empty folder whether it sees any horizon rules. Use top-level sessions that can start subagents, and let them run Python and git, write to `/tmp/hz/out`, and read the skills in `/tmp/hz/kits`; without that they save no reply, or work without the skills:

   ```sh
   mkdir -p /tmp/hz/log
   while read -r id test; do
     (cd "/tmp/hz/run/$id" && claude -p --setting-sources project --permission-mode acceptEdits \
       --add-dir /tmp/hz/out /tmp/hz/kits --allowedTools "Bash(python3:*)" "Bash(git:*)" \
       < "/tmp/hz/prompts/$id.txt" > "/tmp/hz/log/$id.txt")
   done < /tmp/hz/runs.txt
   ```

   The recorded scores used Claude Code subagents (`general-purpose`) told "Read PROMPT_FILE. It is your session setup and the user's message; follow it exactly." The plugin kits are given as the session-start text a real install injects, so all kits run the same way.
4. When all replies are in `/tmp/hz/out/`, relabel and shuffle the runs per test:

   ```sh
   python3 eval/holdout/anonymize.py /tmp/hz
   ```

   If it warns that a commit names a kit path, delete `ws/.git` from that graded copy; `changes.diff` already has the log and status.

5. Run each `/tmp/hz/grade/<test>.txt` in a fresh session. One grader sees all runs of a test, relabeled R1, R2, ..., so it compares them to the same standard without knowing which kit made which. With Claude Code:

   ```sh
   tests=$PWD/eval/tests
   for p in /tmp/hz/grade/*.txt; do
     (cd /tmp/hz/grade && claude -p --setting-sources project --permission-mode acceptEdits \
       --add-dir "$tests" --allowedTools "Bash(python3:*)" < "$p")
   done
   ```

6. Unblind and total:

   ```sh
   python3 eval/holdout/score.py /tmp/hz
   ```

Notes:

- The scores recorded so far came from an earlier version of these scripts that listed skills by path only, without the descriptions that trigger them, and put a per-kit letter in each workspace path. Rerun every kit, not only the new one, before comparing with them.
- From 0.9 the plugin starts independent reviewers for work that matters. Note for each run whether one was started, and record the model, effort setting, Claude Code version and grader model with the scores. Such a reply may mention its review rounds, and a build may leave `docs/horizon/PLAN.md`; both can hint at the kit to a grader. The kits hold no `agents/`, so `polish` starts `general-purpose` on Opus there, not `horizon:reviewer`.
- `bench` timings depend on the machine: run its `gen/truth.py` where you grade (see its `case.md`).
- Our runs gave the user line in the user's language (Korean). The scripts use the `English:` (or `Request:`) line from each `case.md` by default; pass `--lines lines.json` to use your own wording.
- Agent runs vary. With five runs per test, one run can move a test's total by several points, so compare totals across all tests, not one test.
- Each test's rubric and measured facts are in `eval/tests/<test>/case.md` and `truth.md`. Keep those out of the agents' workspaces; the scripts copy only `fixture/`.
