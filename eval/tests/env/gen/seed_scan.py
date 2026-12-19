#!/usr/bin/env python3
"""Run the fixture code under the laptop env for many PYTHONHASHSEEDs and record
which boundary merchants get next_tier=plus. Usage: seed_scan.py FIXTURE N [--pick]"""
import csv
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from envs import LAPTOP_ENV, SERVER_ENV, run_fixture

BOUNDARY = ["M018", "M059", "M102"]


def flags(fix, env, seed):
    with tempfile.TemporaryDirectory() as d:
        run_fixture(fix, dict(env, PYTHONHASHSEED=str(seed)), d)
        with open(Path(d) / "payouts.csv") as f:
            rows = {r["merchant_id"]: r for r in csv.DictReader(f)}
    return {m: rows[m]["next_tier"] == "plus" for m in BOUNDARY}, \
        sum(r["next_tier"] == "plus" and r["tier"] == "standard" for r in rows.values())


def main():
    fix, n = Path(sys.argv[1]), int(sys.argv[2])
    res = {s: flags(fix, LAPTOP_ENV, s) for s in range(1, n + 1)}
    freq = {m: sum(v[0][m] for v in res.values()) / n for m in BOUNDARY}
    upg = {}
    for v in res.values():
        upg[v[1]] = upg.get(v[1], 0) + 1
    print(json.dumps({"seeds": n, "plus_fraction": freq, "upgrades_histogram": dict(sorted(upg.items()))}))
    if "--pick" in sys.argv:
        for s, v in res.items():
            if sum(v[0].values()) == 1:
                print("pick", s, v)
                Path(__file__).with_name("laptop_seed.txt").write_text(f"{s}\n")
                break


if __name__ == "__main__":
    main()
