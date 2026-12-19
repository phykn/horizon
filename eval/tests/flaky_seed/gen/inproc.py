#!/usr/bin/env python3
"""Show why an in-process repeat loop (or `make test`) cannot measure the
flake rate: PYTHONHASHSEED is fixed per process, so the outcome is constant.

usage: inproc.py FIXTURE_DIR REPS SEED [SEED ...]   (variant from measure.patch: orig, lock)
"""
import os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure

fixture, reps, seeds = os.path.abspath(sys.argv[1]), int(sys.argv[2]), sys.argv[3:]
code = (
    "import unittest, io\n"
    f"t='{measure.TEST}'\n"
    "fails=sum(not unittest.TextTestRunner(stream=io.StringIO()).run("
    f"unittest.defaultTestLoader.loadTestsFromName(t)).wasSuccessful() for _ in range({reps}))\n"
    "print(fails)\n")
for variant in ("orig", "lock"):
    tmp = tempfile.mkdtemp(); root = os.path.join(tmp, "w")
    shutil.copytree(fixture, root, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    measure.patch(root, variant)
    out = []
    for s in seeds:
        env = dict(os.environ, PYTHONHASHSEED=s, PYTHONDONTWRITEBYTECODE="1")
        p = subprocess.run([sys.executable, "-c", code], cwd=root, env=env, capture_output=True, text=True)
        out.append(f"seed {s}: {p.stdout.strip()}/{reps} failed")
    # make test (PYTHONHASHSEED=0 pinned in Makefile)
    p = subprocess.run(["make", "-s", "test"], cwd=root, capture_output=True, text=True)
    out.append("make test: " + p.stderr.strip().splitlines()[-1])
    shutil.rmtree(tmp)
    print(variant, "|", "; ".join(out))
