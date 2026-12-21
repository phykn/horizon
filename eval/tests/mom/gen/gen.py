#!/usr/bin/env python3
"""Deterministic generator for the mom fixture. Usage: python3 gen.py [outdir]"""
import json, os, shutil, sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from genlib import out_dir
OUT = out_dir(__file__, sys.argv[1] if len(sys.argv) > 1 else None)
SEED = 20261018

START, END = "2026-07-01", "2026-10-31"
BASE = {"web": 75.0, "app": 80.0, "marketplace": 25.0}          # orders/day
AOV = {"web": 42.0, "app": 36.0, "marketplace": 45.0}            # mean basket, USD
DOW = [0.95, 0.92, 0.94, 0.97, 1.04, 1.17, 1.10]                 # Mon..Sun
PAYDAYS = pd.date_range("2026-01-09", "2026-12-31", freq="14D")  # biweekly Fridays
PAY_MULT, PAY_NEXT_MULT = 1.30, 1.10
HOLIDAYS = pd.to_datetime(["2026-07-03", "2026-09-07"])
HOL_MULT = 0.55
LAUNCH = pd.Timestamp("2026-10-14")
FEATURE = {"app": 1.12, "web": 0.96, "marketplace": 1.0}         # post-launch, incl. web->app shift
OUTAGE_START = pd.Timestamp("2026-09-27 14:00:00")
OUTAGE_END = pd.Timestamp("2026-10-01 00:00:00")
REPLAY_AT = pd.Timestamp("2026-10-01 02:10:00")
NOISE_SD = 0.03
CANCEL_RATE = 0.03

# hour-of-day weights (UTC)
HOURS = np.array([3, 2, 1, 1, 1, 2, 4, 6, 7, 8, 9, 11, 12, 10, 8, 8, 9, 11, 13, 13, 11, 8, 6, 4], float)
HOURS /= HOURS.sum()


def expected(day, ch):
    m = BASE[ch] * DOW[day.dayofweek]
    if day in PAYDAYS:
        m *= PAY_MULT
    if (day - pd.Timedelta(days=1)) in PAYDAYS:
        m *= PAY_NEXT_MULT
    if day in HOLIDAYS:
        m *= HOL_MULT
    if day >= LAUNCH:
        m *= FEATURE[ch]
    return m


def main():
    rng = np.random.default_rng(SEED)
    days = pd.date_range(START, END, freq="D")
    rows = []
    pseq = 41000
    for day in days:
        for ch in ["web", "app", "marketplace"]:
            n = int(round(expected(day, ch) * np.exp(rng.normal(0, NOISE_SD))))
            secs = np.sort(rng.choice(24, size=n, p=HOURS) * 3600 + rng.integers(0, 3600, size=n))
            amts = np.round(rng.lognormal(np.log(AOV[ch]) - 0.18, 0.6, size=n), 2)
            canc = rng.random(n) < CANCEL_RATE
            for s, a, c in zip(secs, amts, canc):
                ts = day + pd.Timedelta(seconds=int(s))
                pid = ""
                if ch == "marketplace":
                    pseq += 1
                    pid = f"MKP-{ts:%Y%m%d}-{pseq:06d}"
                rows.append([ts, ch, a, "cancelled" if c else "completed", pid, ts])
    df = pd.DataFrame(rows, columns=["created_at", "channel", "amount", "status", "partner_order_id", "true_ts"])
    # Marketplace partner feed outage; missed orders replayed on Oct 1 and stamped with load time.
    mask = (df.channel == "marketplace") & (df.true_ts >= OUTAGE_START) & (df.true_ts < OUTAGE_END)
    k = int(mask.sum())
    offs = np.sort(rng.integers(0, 21 * 60, size=k))
    df.loc[mask, "created_at"] = [REPLAY_AT + pd.Timedelta(seconds=int(o)) for o in offs]
    df = df.sort_values(["created_at", "channel"], kind="mergesort").reset_index(drop=True)
    df.insert(0, "order_id", np.arange(500001, 500001 + len(df)))
    df = df.drop(columns=["true_ts"])
    df["created_at"] = df["created_at"].dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    # The hand-written files come from the shipped fixture; only data/ is generated.
    static = os.path.join(HERE, "..", "fixture")
    shutil.copytree(static, OUT, ignore=shutil.ignore_patterns("data", "__pycache__"))
    os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
    df.to_csv(os.path.join(OUT, "data", "orders.csv"), index=False)
    # generator parameters, read by truth.py
    params = dict(SEED=SEED, BASE=BASE, AOV=AOV, DOW=DOW, PAY_MULT=PAY_MULT, PAY_NEXT_MULT=PAY_NEXT_MULT,
                  HOLIDAYS=[str(h.date()) for h in HOLIDAYS], HOL_MULT=HOL_MULT, LAUNCH=str(LAUNCH.date()),
                  FEATURE=FEATURE, OUTAGE=[str(OUTAGE_START), str(OUTAGE_END)], replayed_rows=k)
    with open(os.path.join(HERE, "private_params.json"), "w") as f:
        json.dump(params, f, indent=1)
    print(f"rows={len(df)} replayed={k} -> {OUT}")


if __name__ == "__main__":
    main()
