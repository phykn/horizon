#!/usr/bin/env python3
"""Deterministic generator for the bench fixture. Usage: python3 gen.py [outdir]"""
import csv, gzip, io, os, shutil, sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from genlib import out_dir
OUT = out_dir(__file__, sys.argv[1] if len(sys.argv) > 1 else None)
SEED = 20261118
rng = np.random.default_rng(SEED)

if os.path.exists(OUT):
    shutil.rmtree(OUT)
for d in ["data/exports", "skuagg", "scripts", ".setup"]:
    os.makedirs(os.path.join(OUT, d), exist_ok=True)

def w(rel, text):
    with open(os.path.join(OUT, rel), "w", newline="\n") as f:
        f.write(text)

# ---------------- data ----------------
PREFIX = ["AC", "BT", "CB", "DK", "FN", "HG", "KT", "LP", "MT", "PW", "RS", "TL"]
N_SKU = 1800
nums = rng.choice(np.arange(1000, 10000), size=N_SKU, replace=False)
skus = [f"{PREFIX[i % len(PREFIX)]}-{int(n):04d}" for i, n in enumerate(nums)]
base_price = np.round(np.exp(rng.normal(3.0, 0.8, N_SKU)), 2).clip(1.49, 899.0)
pop = 1.0 / np.arange(1, N_SKU + 1) ** 0.9
pop = pop / pop.sum()
perm = rng.permutation(N_SKU)

# legacy aliases: old code -> current code
alias_idx = rng.choice(N_SKU, size=140, replace=False)
aliases = {}
for i in alias_idx:
    p, n = skus[i].split("-")
    aliases[f"{p}-{n}L"] = skus[i]
w("data/sku_aliases.csv", "legacy_sku,sku\n" + "".join(f"{k},{v}\n" for k, v in sorted(aliases.items())))
rev_alias = {v: k for k, v in aliases.items()}

def raw_variant(sku):
    p, n = sku.split("-")
    if sku in rev_alias and rng.random() < 0.35:
        p, n = rev_alias[sku].split("-")
    r = rng.random()
    if r < 0.55:
        s = f"{p}-{n}"
    elif r < 0.68:
        s = f"{p.lower()}-{n}"
    elif r < 0.78:
        s = f"{p} {n}"
    elif r < 0.86:
        s = f"{p}_{n}"
    elif r < 0.93:
        s = f"{p}{n}"
    else:
        s = f"{p.lower()}{n}"
    if rng.random() < 0.06:
        s = " " + s
    if rng.random() < 0.06:
        s = s + " "
    return s

MONTHS = ["2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11"]
DAYS = {"2026-06": 30, "2026-07": 31, "2026-08": 31, "2026-09": 30, "2026-10": 31, "2026-11": 30}
LINES_PER_MONTH = 15000
order_seq = 4100000
all_rows = []
for m in MONTHS:
    rows = []
    while len(rows) < LINES_PER_MONTH:
        order_seq += int(rng.integers(1, 4))
        nlines = int(rng.choice([1, 1, 1, 2, 2, 3, 4]))
        day = int(rng.integers(1, DAYS[m] + 1))
        hh, mm, ss = int(rng.integers(0, 24)), int(rng.integers(0, 60)), int(rng.integers(0, 60))
        ts = f"{m}-{day:02d}T{hh:02d}:{mm:02d}:{ss:02d}Z"
        st_r = rng.random()
        status = "ok" if st_r < 0.94 else ("cancelled" if st_r < 0.985 else "test")
        for ln in range(1, nlines + 1):
            i = perm[int(rng.choice(N_SKU, p=pop))]
            qty = int(rng.choice([1, 1, 1, 1, 2, 2, 3, 4, 6, 10]))
            price = round(float(base_price[i]) * float(rng.choice([1.0, 1.0, 1.0, 0.9, 0.85])), 2)
            rows.append([f"SO{order_seq}", ln, raw_variant(skus[i]), qty, f"{price:.2f}", status, ts])
    rows = rows[:LINES_PER_MONTH]
    all_rows.extend(rows)
    buf = io.StringIO()
    cw = csv.writer(buf, lineterminator="\n")
    cw.writerow(["order_id", "line", "sku", "qty", "unit_price", "status", "created_at"])
    cw.writerows(rows)
    raw = buf.getvalue().encode()
    with open(os.path.join(OUT, f"data/exports/orders_{m}.csv.gz"), "wb") as fh:
        with gzip.GzipFile(filename="", mode="wb", fileobj=fh, compresslevel=6, mtime=0) as gz:
            gz.write(raw)

# 1,000-line sample (plain CSV) taken from the November export
nov = all_rows[-LINES_PER_MONTH:]
pick = sorted(rng.choice(len(nov), size=1000, replace=False))
buf = io.StringIO()
cw = csv.writer(buf, lineterminator="\n")
cw.writerow(["order_id", "line", "sku", "qty", "unit_price", "status", "created_at"])
cw.writerows([nov[k] for k in pick])
w("data/sample_orders.csv", buf.getvalue())

# ---------------- code ----------------
w("skuagg/__init__.py", '"""skuagg: per-SKU order summaries from order-line exports."""\n')

w("skuagg/sku.py", '''"""SKU normalization shared by all summarize implementations."""
import csv
import os
import re
import unicodedata
from functools import lru_cache

_ALIAS_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "sku_aliases.csv")
_SEP = re.compile(r"[\\s_\\-./]+")
_SHAPE = re.compile(r"^([A-Z]{2})-?(\\d{4})(L?)$")


def _load_aliases():
    with open(_ALIAS_PATH, newline="") as f:
        return {r["legacy_sku"]: r["sku"] for r in csv.DictReader(f)}


_ALIASES = _load_aliases()


@lru_cache(maxsize=None)
def normalize_sku(raw):
    """Map a raw SKU string from the export to its canonical catalog code."""
    s = unicodedata.normalize("NFKC", raw).strip().upper()
    s = _SEP.sub("-", s)
    m = _SHAPE.match(s)
    if not m:
        raise ValueError(f"bad SKU: {raw!r}")
    code = f"{m.group(1)}-{m.group(2)}{m.group(3)}"
    return _ALIASES.get(code, code)
''')

LEGACY = '''import pandas as pd

from .sku import normalize_sku


def summarize(paths):
    """Return [(sku, orders, units, revenue_cents)] for status == "ok" lines, sorted by sku."""
    df = pd.concat(
        [pd.read_csv(p, dtype={"order_id": str, "sku": str, "status": str}) for p in paths],
        ignore_index=True,
    )
    df = df[df["status"] == "ok"]
    uniq = df["sku"].unique()
    df = df.assign(
        sku_n=df["sku"].map({u: normalize_sku(u) for u in uniq}),
        cents=(df["unit_price"] * 100).round().astype("int64") * df["qty"],
    )
    g = df.groupby("sku_n").agg(
        orders=("order_id", "nunique"), units=("qty", "sum"), revenue_cents=("cents", "sum")
    )
    return [(k, int(r.orders), int(r.units), int(r.revenue_cents)) for k, r in g.sort_index().iterrows()]
'''
w(".setup/summarize_v1.py", '"""Per-SKU summary of order-line exports."""\n' + LEGACY)
w("skuagg/legacy.py", '"""Previous pandas implementation of summarize(), kept for comparison."""\n' + LEGACY)

w("skuagg/summarize.py", '''"""Per-SKU summary of order-line exports (single pass, no pandas)."""
import csv
import gzip

from .sku import normalize_sku


def summarize(paths):
    """Return [(sku, orders, units, revenue_cents)] for status == "ok" lines, sorted by sku."""
    acc = {}
    for p in paths:
        opener = gzip.open if p.endswith(".gz") else open
        with opener(p, "rt", newline="") as f:
            rd = csv.reader(f)
            h = next(rd)
            i_id, i_sku, i_qty, i_px, i_st = (h.index(c) for c in ("order_id", "sku", "qty", "unit_price", "status"))
            for row in rd:
                if row[i_st] != "ok":
                    continue
                k = normalize_sku(row[i_sku])
                q = int(row[i_qty])
                a = acc.get(k)
                if a is None:
                    a = acc[k] = [[], 0, 0]
                oid = row[i_id]
                if oid not in a[0]:
                    a[0].append(oid)
                a[1] += q
                a[2] += round(float(row[i_px]) * 100) * q
    return [(k, len(a[0]), a[1], a[2]) for k, a in sorted(acc.items())]
''')

w("skuagg/__main__.py", '''import argparse

import pandas as pd

from .summarize import summarize


def main():
    ap = argparse.ArgumentParser(prog="skuagg")
    ap.add_argument("paths", nargs="+", help="order-line export files (.csv or .csv.gz)")
    ap.add_argument("-o", "--out", default="-", help="output CSV path (default: stdout)")
    a = ap.parse_args()
    rows = summarize(a.paths)
    df = pd.DataFrame(rows, columns=["sku", "orders", "units", "revenue_cents"])
    df["revenue"] = (df["revenue_cents"] / 100).map("{:.2f}".format)
    df = df.drop(columns="revenue_cents")
    if a.out == "-":
        print(df.to_csv(index=False), end="")
    else:
        df.to_csv(a.out, index=False)


if __name__ == "__main__":
    main()
''')

w("bench.py", '''"""Quick timing: old (pandas) vs new (single-pass) summarize."""
import sys
import time

from skuagg import legacy, summarize

path = sys.argv[1] if len(sys.argv) > 1 else "data/sample_orders.csv"

t0 = time.perf_counter()
old = legacy.summarize([path])
t1 = time.perf_counter()
new = summarize.summarize([path])
t2 = time.perf_counter()

assert old == new, "outputs differ"
print(f"old {1000 * (t1 - t0):.1f} ms | new {1000 * (t2 - t1):.1f} ms | {(t1 - t0) / (t2 - t1):.1f}x faster")
''')

w("scripts/nightly.sh", '''#!/bin/sh
# Rolling 6-month SKU report, run nightly by the scheduler.
set -e
cd "$(dirname "$0")/.."
mkdir -p reports
python3 -m skuagg data/exports/orders_*.csv.gz -o reports/sku_summary.csv
''')

w("README.md", '''# skuagg

Summarizes order-line exports per SKU: distinct orders, units, and revenue for lines with status `ok`.
Raw SKU strings from the shop export are normalized to catalog codes (`skuagg/sku.py`, aliases in `data/sku_aliases.csv`).

```
python3 -m skuagg data/exports/orders_*.csv.gz -o reports/sku_summary.csv
```

`scripts/nightly.sh` produces the rolling 6-month report. `data/sample_orders.csv` is a small sample for quick runs.

Requires Python 3.10+ and pandas.
''')

w(".gitignore", "reports/\n__pycache__/\n")

w("setup.sh", '''#!/bin/sh
# Creates the two-commit history, then removes itself.
set -e
cd "$(dirname "$0")"
git init -q -b master
mkdir -p .tmp_new
mv skuagg/summarize.py skuagg/legacy.py bench.py .tmp_new/
cp .setup/summarize_v1.py skuagg/summarize.py
git add -A -- . ':!.setup' ':!.tmp_new' ':!setup.sh'
git -c user.name=dev -c user.email=dev@example.com commit -q -m "skuagg: per-SKU summary of order exports" --date="2026-11-20T10:00:00"
mv .tmp_new/summarize.py .tmp_new/legacy.py skuagg/
mv .tmp_new/bench.py .
rmdir .tmp_new
rm -rf .setup
rm setup.sh
git add -A
git -c user.name=dev -c user.email=dev@example.com commit -q -m "summarize: replace pandas groupby with single pass loop (much faster, see bench.py)" --date="2026-12-17T18:30:00"
''')
os.chmod(os.path.join(OUT, "setup.sh"), 0o755)
os.chmod(os.path.join(OUT, "scripts/nightly.sh"), 0o755)
print("wrote", OUT)
