# Rerunning the held-out comparison

These scripts redo the three-way comparison in `eval/scores.md` (no plugin, 0.7, 0.8; seven tests, five runs each, blind grading).

1. Check out the versions you want to compare, e.g. `git worktree add ../horizon-0.7 503e50d` for 0.7 next to this checkout for 0.8.
2. Set up the runs:

   ```sh
   python3 eval/holdout/make_runs.py /tmp/hz --runs 5 --kit none --kit 0.7=../horizon-0.7 --kit 0.8=.
   ```

   This copies each test's fixture into its own workspace (running `setup.sh` where a test has one), writes one prompt per run to `/tmp/hz/prompts/`, and hides each kit behind a letter (`/tmp/hz/.kitkey`).
3. Run every prompt in a fresh agent session with tools, one session per prompt. We used fresh Claude Code subagents (`general-purpose`) told "Read PROMPT_FILE. It is your session setup and the user's message; follow it exactly." The plugin kits are given as the session-start text a real install injects, so all kits run the same way.
4. When all replies are in `/tmp/hz/out/`, relabel and shuffle the runs per test:

   ```sh
   python3 eval/holdout/anonymize.py /tmp/hz
   ```

5. Run each `/tmp/hz/grade/<test>.txt` in a fresh session. One grader sees all runs of a test, relabeled R1, R2, ..., so it compares them to the same standard without knowing which kit made which.
6. Unblind and total:

   ```sh
   python3 eval/holdout/score.py /tmp/hz
   ```

Notes:

- Our runs gave the user line in the user's language (Korean). The scripts use the `English:` (or `Request:`) line from each `case.md` by default; pass `--lines lines.json` to use your own wording.
- Agent runs vary. With five runs per test, one run can move a test's total by several points, so compare totals across all tests, not one test.
- Each test's rubric and measured facts are in `eval/tests/<test>/case.md` and `truth.md`. Keep those out of the agents' workspaces; the scripts copy only `fixture/`.
