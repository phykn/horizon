#!/usr/bin/env python3
"""Checks the loop test itself, without any model: every defect check fires on its planted defect
and only on it, and the stand-in reviewer walks through the defects two at a time, in order."""
import json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fixture, fake_review

bad = []
root = tempfile.mkdtemp()
try:
    for planted in [set()] + [{d} for d in fixture.ALL] + [set(fixture.ALL)]:
        dest = os.path.join(root, "p" + "".join(sorted(planted)))
        fixture.write_fixture(dest, planted, refunds=True, git=False)
        bad += [f"planted {sorted(planted)}: check {d}" for d in fixture.ALL if fake_review.present(d, dest) != (d in planted)]
    order, seen, fixed = ["W1", "W3", "W2", "W4", "W5"], [], set()
    dest, state = os.path.join(root, "x"), os.path.join(root, "state")
    fixture.write_fixture(dest, set(order), git=False)
    while not seen or seen[-1]:
        subprocess.run([sys.executable, os.path.join(HERE, "fake_review.py"), dest, state, ",".join(order)],
                       check=True, capture_output=True)
        seen.append(json.loads(open(os.path.join(state, "calls.jsonl")).read().splitlines()[-1])["reported"])
        fixed |= set(seen[-1])
        for name, body in fixture.sources(set(order) - fixed).items():
            open(os.path.join(dest, name), "w").write(body)
    if seen != [["W1", "W3"], ["W2", "W4"], ["W5"], []]:
        bad.append(f"review order: {seen}")
finally:
    shutil.rmtree(root, ignore_errors=True)
print("\n".join(bad) if bad else "ok")
sys.exit(1 if bad else 0)
