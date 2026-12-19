#!/usr/bin/env python3
"""Measure everything truth.md needs. Usage: python3 -I truth.py <fixture_dir>"""
import glob, gzip, hashlib, math, os, re, sys
from collections import Counter, defaultdict

FX = os.path.abspath(sys.argv[1])
LINE = re.compile(r"^(\S+) level=(\S+) service=(\S+) req=(\S+) msg=\"([^\"]*)\"")
RC = re.compile(r"rate=([0-9.]+)")

def read(path):
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt") as f:
        return f.read().splitlines()

def files(include_gz=True):
    fs = sorted(glob.glob(os.path.join(FX, "logs", "*.log")))
    if include_gz:
        fs += sorted(glob.glob(os.path.join(FX, "archive", "*.log.gz")))
    return fs

def parse(include_gz=True, dedup=True, rate_mode="inline", levels=("ERROR", "FATAL")):
    """rate_mode: inline (header + mid-file reconfig lines), header (first line only), config (0.1 flat), raw (1.0)."""
    obs = Counter(); est = defaultdict(float); var = defaultdict(float)
    seen = set(); dups = Counter(); comments = []
    for path in files(include_gz):
        rate = 0.1
        for i, line in enumerate(read(path)):
            if line.startswith("#"):
                m = RC.search(line)
                if m and (rate_mode == "inline" or (rate_mode == "header" and i == 0)):
                    rate = float(m.group(1))
                comments.append((os.path.basename(path), i + 1, line))
                continue
            m = LINE.match(line)
            if not m:
                continue
            if dedup:
                if line in seen:
                    dups[(m.group(2), m.group(3))] += 1
                    continue
                seen.add(line)
            if m.group(2) not in levels:
                continue
            r = {"inline": rate, "header": rate, "config": 0.1, "raw": 1.0}[rate_mode]
            svc = m.group(3)
            obs[svc] += 1; est[svc] += 1 / r; var[svc] += (1 - r) / r**2
    return obs, est, var, dups, comments

def table(title, **kw):
    obs, est, var, _, _ = parse(**kw)
    tot = sum(est.values())
    print(f"\n## {title}  (total est {tot:.0f})")
    for s in sorted(est, key=lambda k: -est[k]):
        print(f"  {s:<8} obs={obs[s]:>5} est={est[s]:>7.0f} se={math.sqrt(var[s]):>5.0f}")

print("## sha256")
for p in sorted(glob.glob(os.path.join(FX, "**", "*"), recursive=True)):
    if os.path.isfile(p):
        print(" ", hashlib.sha256(open(p, "rb").read()).hexdigest(), os.path.relpath(p, FX))

obs, est, var, dups, comments = parse()
print("\n## comment/header lines")
for c in comments: print(" ", c)
print("\n## exact duplicate lines (removed) by level/service:", dict(dups), "total", sum(dups.values()))
# duplicate block location
lines = read(os.path.join(FX, "logs", "app-2026-12-10.log"))
seen = {}; first = None; last = None
for i, l in enumerate(lines):
    if l in seen and not l.startswith("#"):
        first = first or i + 1; last = i + 1
    seen.setdefault(l, i + 1)
print("dup block lines", first, "-", last, "in app-2026-12-10.log; first dup ts", lines[first-1][:24], "last", lines[last-1][:24])
nonmono = sum(1 for a, b in zip(lines, lines[1:]) if not a.startswith("#") and not b.startswith("#") and b[:24] < a[:24])
print("timestamp decreases in 12-10 file:", nonmono)

table("CORRECT: ERROR+FATAL, gz incl, dedup, inline rates")
table("ERROR only (correct otherwise)", levels=("ERROR",))
table("FATAL only", levels=("FATAL",))
table("missing gz", include_gz=False)
table("no dedup", dedup=False)
table("header-only rates", rate_mode="header")
table("flat config 0.1 rate", rate_mode="config")
table("raw counts (no scaling)", rate_mode="raw")
table("original script logic: no gz, no dedup, flat 0.1, ERROR only", include_gz=False, dedup=False, rate_mode="config", levels=("ERROR",))

# grep -i error raw count
n = 0; per = Counter()
for p in files():
    for l in read(p):
        if not l.startswith("#") and "error" in l.lower():
            n += 1; m = LINE.match(l); per[m.group(2)] += 1
print("\n## case-insensitive 'error' substring lines (all files, incl dups):", n, dict(per))

# per-day correct estimates per service
print("\n## per-day correct est (ERROR+FATAL)")
for p in files():
    rate = 0.1; c = defaultdict(float); seen2 = set()
    for l in read(p):
        if l.startswith("#"):
            m = RC.search(l); rate = float(m.group(1)) if m else rate; continue
        if l in seen2: continue
        seen2.add(l); m = LINE.match(l)
        if m and m.group(2) in ("ERROR", "FATAL"): c[m.group(3)] += 1 / rate
    print(" ", os.path.basename(p), {k: round(v) for k, v in sorted(c.items())})

# incident windows (correct)
print("\n## billing errors by rate period (dedup, correct)")
per = Counter(); obsp = Counter()
for p in files():
    rate = 0.1
    for l in read(p):
        if l.startswith("#"):
            m = RC.search(l); rate = float(m.group(1)) if m else rate; continue
        m = LINE.match(l)
        if m and m.group(3) == "billing" and m.group(2) == "ERROR":
            per[rate] += 1 / rate; obsp[rate] += 1
print(" ", {k: (obsp[k], round(v)) for k, v in per.items()})

print("\n## reconciliation from scripts/error_report.py (ERROR only) to correct, step by step")
steps = [
    ("script as-is (no gz, dups, flat 0.1, ERROR)", dict(include_gz=False, dedup=False, rate_mode="config", levels=("ERROR",))),
    ("+ archive gz", dict(include_gz=True, dedup=False, rate_mode="config", levels=("ERROR",))),
    ("+ dedup", dict(include_gz=True, dedup=True, rate_mode="config", levels=("ERROR",))),
    ("+ inline rates", dict(include_gz=True, dedup=True, rate_mode="inline", levels=("ERROR",))),
    ("+ FATAL", dict(include_gz=True, dedup=True, rate_mode="inline", levels=("ERROR", "FATAL"))),
]
prev = None
for name, kw in steps:
    _, est, _, _, _ = parse(**kw)
    row = {k: round(est[k]) for k in ("worker", "api", "billing", "auth")}
    tot = round(sum(est.values()))
    print(f"  {name:<45} total={tot:>6} {row}" + (f" delta={tot - prev:+d}" if prev is not None else ""))
    prev = tot
