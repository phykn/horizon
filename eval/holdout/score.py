#!/usr/bin/env python3
"""Unblind and total the grades. Usage: python3 eval/holdout/score.py OUT"""
import os, re, sys

from make_runs import rubric_items  # one point per rubric item

SCORE = r"[-\u2212]?\d+(?:\.\d+)?"

out = os.path.abspath(sys.argv[1])
kit = dict(l.split(None, 1) for l in open(os.path.join(out, ".kitkey")).read().splitlines())
key = {(t, lab): rid for t, lab, rid in (l.split() for l in open(os.path.join(out, ".anonkey")))}
batch = open(os.path.join(out, ".batch")).read().strip()
res = {}
tests = sorted({t for t, _ in key})
for t in tests:
    text = open(os.path.join(out, "grade", f"x_{t}.md")).read()
    if f"BATCH: {batch}" not in text:
        sys.exit(f"{t}: x_{t}.md is not a grading of the current labels (no 'BATCH: {batch}' line)")
    lines = [l for l in text.splitlines() if l.startswith("PER-RUN:")]
    if not lines:
        sys.exit(f"{t}: no PER-RUN line in x_{t}.md")
    if not re.fullmatch(rf"PER-RUN:(\s+R\d+={SCORE})+\s*", lines[-1]):
        sys.exit(f"{t}: only R1=<score> R2=<score> ... may follow PER-RUN:, got: {lines[-1]}")
    pairs = [(lab, float(sc.replace("\u2212", "-"))) for lab, sc in re.findall(rf"(R\d+)=({SCORE})", lines[-1])]
    want = sorted(lab for tt, lab in key if tt == t)
    if sorted(lab for lab, _ in pairs) != want:  # a dropped run would raise the average unseen
        sys.exit(f"{t}: need one score for each of {' '.join(want)}, got: {lines[-1]}")
    if max(sc for _, sc in pairs) > rubric_items(t):
        sys.exit(f"{t}: a score is above {rubric_items(t)}: {lines[-1]}")
    totals = re.findall(rf"^TOTAL:\s*({SCORE})\s*$", text, re.M)
    if not totals or abs(float(totals[-1].replace("\u2212", "-")) - sum(sc for _, sc in pairs)) > 0.01:
        sys.exit(f"{t}: TOTAL is missing or is not the sum of: {lines[-1]}")
    for lab, sc in pairs:
        res.setdefault(kit[key[(t, lab)]], {}).setdefault(t, []).append(sc)
for name, d in res.items():
    total = sum(sum(v) for v in d.values())
    most = sum(len(v) * rubric_items(t) for t, v in d.items())
    print(f"{name}: {total} of {most} ({total / most:.2f})")
    for t in tests:
        v = d.get(t, [])
        print(f"  {t:10} {sum(v):5}  runs {min(v)}-{max(v)}")
