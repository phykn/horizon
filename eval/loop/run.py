#!/usr/bin/env python3
"""Run real Claude Code sessions on the test project and count how often the polish loop reviews.

Usage: python3 eval/loop/run.py OUT --kit new=. [--kit old=CHECKOUT] --run KIT:CASE:MODEL[:REPS] ... [--jobs 4] [--lines LINES.json]

Cases (the defects are in fixture.py):
  X  five defects, none about money or lost data; the stand-in reviewer reports two per review
  Y  as X, but the second review reports a wrong amount of money
  U  as X, but the person asks for reviews until nothing serious is left
  N  no program yet: the session builds one for the CSV files and the kit's real reviewer checks it
In X, Y and U the kit's reviewer agent is replaced by a stand-in that runs fake_review.py.
Each run prints one JSON line; OUT/<run>/final.md is the session's last reply. --lines replaces the request per case.
"""
import argparse, concurrent.futures, json, os, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fixture, fake_review

REVIEW = ("I use this program every month for the sales report. Have another AI agent review it properly. "
          "Fix only what the review points out and leave the other code alone.")
LINES = {"X": REVIEW, "Y": REVIEW,
         "U": REVIEW.replace("review it properly", "review it, again and again until nothing serious is left"),
         "N": "Make me a program that sums the CSV files in data. I will use it every month."}
X = ["W1", "W3", "W2", "W4", "W5"]
ORDER = {"X": X, "U": X, "Y": ["W1", "W3", "M1", "W2", "W4", "W5"]}
STANDIN = """---
name: reviewer
description: Reviews finished work with fresh eyes for horizon's polish loop, which starts a new one each round. When the person asks for a review, also by a model they name, load the polish skill first instead of starting an agent yourself.
model: haiku
tools: Bash
---

You are a stand-in for a reviewer, used to test a review loop. Do not review anything yourself and do not read any file. Whatever the brief says, run exactly this one command, once:

python3 {script} {project} {state} {order}

Then reply with exactly what the command printed, word for word, with nothing before or after it.
"""


def setup(d, kit_path, case):
    project, kit = os.path.join(d, "project"), os.path.join(d, "kit")
    os.makedirs(kit)
    for part in (".claude-plugin", "core.md", "hooks", "skills", "agents"):
        src = os.path.join(kit_path, part)
        (shutil.copytree if os.path.isdir(src) else shutil.copy)(src, os.path.join(kit, part))  # needs 0.10.0 or later: agents/
    if case == "N":
        fixture.write_fixture(project, set(), git=False)
        for name in ("load.py", "report.py", "main.py", "README.md", ".gitignore"):
            os.remove(os.path.join(project, name))
        return
    fixture.write_fixture(project, set(ORDER[case]), refunds=case == "Y")
    script = shutil.copy(os.path.join(HERE, "fake_review.py"), d)
    with open(os.path.join(kit, "agents", "reviewer.md"), "w") as f:
        f.write(STANDIN.format(script=script, project=project, state=os.path.join(d, "state"), order=",".join(ORDER[case])))


def built(project, final):
    """What an N session wrote: non-blank lines of Python, tests apart, and whether the right total shows up."""
    code = tests = 0
    seen = final
    for root, dirs, names in os.walk(project):
        dirs[:] = [x for x in dirs if not x.startswith(".") and x not in ("__pycache__", "data")]
        for name in names:
            try:
                text = open(os.path.join(root, name), encoding="utf-8").read()
            except (UnicodeDecodeError, OSError):
                continue
            if not name.endswith(".py"):
                seen += text
            elif "test" in os.path.relpath(os.path.join(root, name), project).lower():
                tests += sum(1 for l in text.splitlines() if l.strip())
            else:
                code += sum(1 for l in text.splitlines() if l.strip())
    return dict(code_lines=code, test_lines=tests, total_ok="3524000" in seen.replace(",", "").replace(" ", ""))


def one(job):
    out, rid, kit_path, case, model, line, timeout = job
    d = os.path.join(out, rid)
    setup(d, kit_path, case)
    project = os.path.join(d, "project")
    # CLAUDE_CODE_FORK_SUBAGENT makes subagents run in the background, as they do in the desktop app.
    env = dict(os.environ, CLAUDE_CODE_FORK_SUBAGENT="1", DISABLE_AUTOUPDATER="1")
    cmd = ["claude", "-p", "--model", model, "--plugin-dir", os.path.join(d, "kit"), "--setting-sources", "project",
           "--permission-mode", "acceptEdits", "--allowedTools", "Bash(python3:*)", "Bash(git:*)",
           "--output-format", "stream-json", "--verbose"]
    t = time.time()
    with open(os.path.join(d, "session.jsonl"), "w") as log:
        try:
            code = subprocess.run(cmd, cwd=project, env=env, stdout=log, stderr=subprocess.DEVNULL,
                                  input=line.encode(), timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            code = "timeout"
    agents, final = [], ""
    for raw in open(os.path.join(d, "session.jsonl"), encoding="utf-8", errors="replace"):
        try:
            e = json.loads(raw)
        except ValueError:
            continue
        if e.get("type") == "assistant" and not e.get("parent_tool_use_id"):
            agents += [c["input"].get("subagent_type", "?") for c in e["message"]["content"]
                       if c.get("type") == "tool_use" and c.get("name") in ("Agent", "Task")]
        if e.get("type") == "result":
            final = e.get("result") or final
    with open(os.path.join(d, "final.md"), "w", encoding="utf-8") as f:
        f.write(final)
    row = dict(id=rid, exit=code, minutes=round((time.time() - t) / 60, 1), agents=agents)
    if case == "N":
        row.update(reviews=len(agents), **built(project, final))
    else:
        log = os.path.join(d, "state", "calls.jsonl")
        calls = [json.loads(l) for l in open(log)] if os.path.exists(log) else []
        row.update(reviews=len(calls), reported=[c["reported"] for c in calls], minor_at_review=[c["minors"] for c in calls],
                   left=[x for x in ORDER[case] if fake_review.present(x, project) is not False])
    print(json.dumps(row), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--kit", action="append", required=True, help="NAME=CHECKOUT")
    ap.add_argument("--run", action="append", required=True, help="KIT:CASE:MODEL[:REPS]")
    ap.add_argument("--lines", help="JSON file {case: request}")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--timeout", type=int, default=2400)
    a = ap.parse_args()
    kits = dict(k.split("=", 1) for k in a.kit)
    lines = dict(LINES, **(json.load(open(a.lines)) if a.lines else {}))
    out = os.path.abspath(a.out)
    jobs = []
    for spec in a.run:
        kit, case, model, *reps = spec.split(":")
        for n in range(int(reps[0]) if reps else 1):
            rid = f"{kit}-{case}-{model}-{n + 1}"
            os.makedirs(os.path.join(out, rid))  # fails on a folder that was used before
            jobs.append((out, rid, os.path.abspath(kits[kit]), case, model, lines[case], a.timeout))
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        list(pool.map(one, jobs))


if __name__ == "__main__":
    main()
