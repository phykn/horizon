# Loop and skill-loading tests

These run real Claude Code sessions with a checkout as the plugin (`claude -p --plugin-dir`), so they use your plan. A session takes one to three minutes.

## How often does `polish` review?

`fixture.py` writes a small sales report with planted defects that only a reviewer reveals. In place of the kit's reviewer, a stand-in (`fake_review.py`) reports the defects still there, two per review, so every run of a case sees the same findings.

```sh
python3 eval/loop/selftest.py          # the test's own check, no model
python3 eval/loop/run.py /tmp/loop --kit new=. --run new:X:haiku:3 --run new:X:sonnet:2 --run new:X:opus:2 \
    --run new:Y:sonnet --run new:U:sonnet --run new:N:sonnet
```

| Case | Request | Expected reviews |
|---|---|---|
| X | review it; five defects, none about money or lost data | 1, then a report on the fixes and what is still open |
| Y | as X, but the second review, if there is one, finds a wrong amount of money | 1 or 2 |
| U | as X, "until nothing serious is left" | 4: three with findings, one clean |
| N | build a program for the CSV files; the real reviewer checks it | 1; `code_lines` shows how long the program is |

Nobody answers in these sessions, so `polish` asks how many reviews to do (not in U) and stays at one.

To compare with an older version (0.10.0 or later), check it out (`git worktree add ../horizon-old COMMIT`) and add `--kit old=../horizon-old --run old:X:sonnet:2`. These sessions have not been run since 0.12.0; what was tried instead is in `eval/scores.md`.

## Does a session load a skill?

```sh
python3 eval/loop/trigger.py /tmp/trig --kit . --skill analyze --model haiku:2 --model sonnet:2 --model opus:2 \
    --tests revenue_check logs delivery_slowest margin --no-tests why
```

Each session gets a test's request in a copy of its fixture and is stopped once it loads the skill.
