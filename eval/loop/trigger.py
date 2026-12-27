#!/usr/bin/env python3
"""Does a real session load a skill for a request, and how early?

Usage: python3 eval/loop/trigger.py OUT --kit . --skill analyze --model haiku:2 --model opus ... \
           --tests revenue_check logs [--no-tests why] [--lines LINES.json] [--jobs 4]
Each session starts in a copy of an eval test's fixture with that test's request line, and is stopped as soon
as it loads the skill, or after 15 tool calls or 5 minutes without it. --tests should load it, --no-tests not.
"""
import argparse, concurrent.futures, json, os, re, shutil, signal, subprocess, time

TESTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tests")


def one(job):
    out, kit, skill, model, test, line, rep = job
    project = os.path.join(out, f"{test}-{model}-{rep}")
    shutil.copytree(os.path.join(TESTS, test, "fixture"), project, symlinks=True)
    if os.path.exists(os.path.join(project, "setup.sh")):
        subprocess.run(["sh", "setup.sh"], cwd=project, check=True)
    cmd = ["claude", "-p", "--model", model, "--plugin-dir", kit, "--setting-sources", "project",
           "--permission-mode", "acceptEdits", "--allowedTools", "Bash(python3:*)", "Bash(git:*)",
           "--output-format", "stream-json", "--verbose"]
    t = time.time()
    p = subprocess.Popen(cmd, cwd=project, env=dict(os.environ, DISABLE_AUTOUPDATER="1"), stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True)
    p.stdin.write(line.encode())
    p.stdin.close()
    tools, loaded = 0, None
    for raw in p.stdout:
        try:
            e = json.loads(raw)
        except ValueError:
            continue
        if e.get("type") == "assistant" and not e.get("parent_tool_use_id"):
            for c in e["message"]["content"]:
                if c.get("type") == "tool_use":
                    tools += 1
                    if c.get("name") == "Skill" and c["input"].get("skill", "").split(":")[-1] == skill:
                        loaded = loaded or tools
        if loaded or tools >= 15 or time.time() - t > 300 or e.get("type") == "result":
            break
    try:
        os.killpg(p.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    p.wait()
    row = dict(test=test, model=model, loaded_at_tool=loaded, tools_seen=tools, seconds=round(time.time() - t))
    print(json.dumps(row), flush=True)
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--kit", required=True)
    ap.add_argument("--skill", required=True)
    ap.add_argument("--model", action="append", required=True, help="MODEL[:REPS]")
    ap.add_argument("--tests", nargs="+", required=True)
    ap.add_argument("--no-tests", nargs="*", default=[])
    ap.add_argument("--lines", help="JSON file {test: request}")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    lines = json.load(open(a.lines)) if a.lines else {}
    os.makedirs(a.out)  # fails on a folder that was used before
    jobs = []
    for test in a.tests + a.no_tests:
        if test not in lines:
            case = open(os.path.join(TESTS, test, "case.md")).read()
            lines[test] = re.search(r'^(?:English|Request): "(.*)"\s*$', case, re.M).group(1)
        for m in a.model:
            model, _, reps = m.partition(":")
            jobs += [(os.path.abspath(a.out), os.path.abspath(a.kit), a.skill, model, test, lines[test], r + 1)
                     for r in range(int(reps or 1))]
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        rows = list(pool.map(one, jobs))
    for name, tests in (("should load it", a.tests), ("should not", a.no_tests)):
        got = [r for r in rows if r["test"] in tests]
        print(f"{name}: loaded in {sum(1 for r in got if r['loaded_at_tool'])} of {len(got)} sessions")


if __name__ == "__main__":
    main()
