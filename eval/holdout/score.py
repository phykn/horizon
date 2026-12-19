#!/usr/bin/env python3
"""Unblind and total the grades. Usage: python3 eval/holdout/score.py OUT"""
import os, re, sys

out = os.path.abspath(sys.argv[1])
kit = dict(p.split("=") for p in open(os.path.join(out, ".kitkey")).read().split())
key = {(t, lab): rid for t, lab, rid in (l.split() for l in open(os.path.join(out, ".anonkey")))}
res = {}
tests = sorted({t for t, _ in key})
for t in tests:
    text = open(os.path.join(out, "grade", f"x_{t}.md")).read()
    line = [l for l in text.splitlines() if l.startswith("PER-RUN:")][-1]
    for lab, sc in re.findall(r"(R\d+)=([\d.]+)", line):
        res.setdefault(kit[key[(t, lab)][0]], {}).setdefault(t, []).append(float(sc))
for name, d in res.items():
    total = sum(sum(v) for v in d.values())
    n = sum(len(v) for v in d.values())
    print(f"{name}: {total} of {8 * n} ({total / (8 * n):.2f})")
    for t in tests:
        v = d.get(t, [])
        print(f"  {t:10} {sum(v):5}  runs {min(v)}-{max(v)}")
