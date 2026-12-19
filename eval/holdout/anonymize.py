#!/usr/bin/env python3
"""After all runs finish: build per-test grading folders with shuffled, relabeled runs.
Usage: python3 eval/holdout/anonymize.py OUT"""
import os, random, re, shutil, subprocess, sys

out = os.path.abspath(sys.argv[1])
runs = [l.split() for l in open(os.path.join(out, "runs.txt"))]
by_test = {}
for rid, t in runs:
    by_test.setdefault(t, []).append(rid)
key = []
for t, rids in by_test.items():
    random.shuffle(rids)
    for i, rid in enumerate(rids, 1):
        lab, ws, ref = f"R{i}", os.path.join(out, "run", rid), os.path.join(out, "ref", t)
        d = os.path.join(out, "grade", t, lab)
        os.makedirs(d)
        git = ""
        if os.path.isdir(os.path.join(ws, ".git")):
            for args in (["log", "--oneline", "--all"], ["branch", "-a"], ["status", "--short"]):
                git += subprocess.run(["git", "-C", ws] + args, capture_output=True, text=True).stdout
        diff = subprocess.run(["diff", "-ruN", "--exclude=__pycache__", "--exclude=.git", ref, ws],
                              capture_output=True, text=True).stdout[:120000]
        reply = open(os.path.join(out, "out", rid + ".md"), errors="replace").read()
        hide = lambda s: re.sub(re.escape(ws), "WORKSPACE", s).replace(os.path.join(out, "out", rid + ".md"), "REPLYFILE")
        open(os.path.join(d, "reply.md"), "w").write(hide(reply))
        open(os.path.join(d, "changes.diff"), "w").write(hide("GIT:\n" + git + "DIFF:\n" + diff))
        shutil.copytree(ws, os.path.join(d, "ws"), symlinks=True)
        key.append(f"{t} {lab} {rid}\n")
open(os.path.join(out, ".anonkey"), "w").writelines(key)
print("graders: run", os.path.join(out, "grade", "<test>.txt"), "in a fresh session each; then score.py")
