#!/usr/bin/env python3
"""Deterministic generator for the env fixture. Usage: python3 gen/gen.py"""
import csv
import os
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

HERE = Path(__file__).resolve().parent
CASE = HERE.parent
sys.path.insert(0, str(CASE.parent))
from genlib import out_dir
FIX = Path(out_dir(__file__))
SEED = 20261201
LA = ZoneInfo("America/Los_Angeles")
THRESH_CENTS = 2_500_000
N_BOUNDARY = 3

CATS = {  # category: (median ticket $, sigma, cap $)
    "electronics": (230.0, 0.95, 4999.0),
    "home": (85.0, 0.85, 2999.0),
    "apparel": (55.0, 0.6, 1499.0),
    "beauty": (31.0, 0.5, 400.0),
    "books": (23.0, 0.5, 300.0),
}
FEES = {
    2025: {"apparel": (0.10, 0.085), "electronics": (0.065, 0.055), "home": (0.09, 0.075),
           "beauty": (0.12, 0.10), "books": (0.08, 0.07)},
    2026: {"apparel": (0.095, 0.08), "electronics": (0.08, 0.065), "home": (0.09, 0.075),
           "beauty": (0.125, 0.105), "books": (0.08, 0.07)},
}
FIRST = ["Harbor", "Juniper", "Copper", "Maple", "Atlas", "Northwind", "Silver", "Lantern",
         "Willow", "Granite", "Meadow", "Cedar", "Summit", "Pine", "Coral", "Ember", "Saffron",
         "Indigo", "Orchard", "Tidewater", "Hollow", "Bramble", "Fable", "Kestrel", "Linden"]
SECOND = ["Goods", "Supply", "Studio", "Outfitters", "Works", "Trading Co.", "Market",
          "Collective", "House", "Labs", "& Co.", "Mercantile", "Provisions", "Depot"]
SPECIAL = ["bluebird ceramics", "oak & ivy", "Café Lumière", "Élan Studio", "Zephyr Outdoor",
           "Ångström Optics", "eastside paper", "Über Gear", "Zinnia Beauty", "ábaco books",
           "Yellowtail Audio", "nook & cranny", "Émile Apparel", "Zest Kitchen", "Œuvre Home",
           "lumen labs", "Ìsla Swim", "Quartz & Clay", "urban sprout", "Château Linens"]


def fmt_amount(cents):
    dollars = cents / 100
    return f"{dollars:,.2f}" if cents >= 100_000 else f"{dollars:.2f}"


def main():
    rng = np.random.default_rng(SEED)
    # the hand-written files come from the shipped fixture
    shutil.copytree(CASE / "fixture", FIX, ignore=shutil.ignore_patterns("data", "config", "out", "__pycache__"))
    (FIX / "data").mkdir()
    (FIX / "config").mkdir()

    # fee tables
    for year, tab in FEES.items():
        with open(FIX / "config" / f"fees_{year}.csv", "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["category", "tier", "rate", "effective_from"])
            for cat, (std, plus) in tab.items():
                w.writerow([cat, "standard", std, f"{year}-01-01"])
                w.writerow([cat, "plus", plus, f"{year}-01-01"])

    # merchants
    names = list(SPECIAL)
    used = set(names)
    while len(names) < 140:
        n = f"{FIRST[rng.integers(len(FIRST))]} {SECOND[rng.integers(len(SECOND))]}"
        if n not in used:
            used.add(n)
            names.append(n)
    order = rng.permutation(len(names))
    cat_names = list(CATS)
    cat_p = [0.22, 0.2, 0.24, 0.17, 0.17]
    merchants = []
    for i, idx in enumerate(order):
        mid = f"M{i + 1:03d}"
        cat = cat_names[rng.choice(5, p=cat_p)]
        rate = float(np.exp(rng.normal(np.log(2.3), 0.85)))
        merchants.append({"merchant_id": mid, "name": names[idx], "category": cat,
                          "tier": "standard", "rate": rate})
    # boundary merchants: small-ticket, high volume
    bidx = [17, 58, 101]
    for j, i in enumerate(bidx):
        merchants[i]["category"] = ["beauty", "books", "beauty"][j]

    # transactions: 2026-10-26 .. 2026-12-04 local PT days, evening-heavy
    hour_w = np.array([2, 1, 1, .6, .5, .5, .8, 1.5, 2.5, 3, 3.2, 3.4, 3.6, 3.4, 3.2, 3.3,
                       3.6, 4.2, 5, 5.6, 5.8, 5.2, 4, 3], float)
    hour_w /= hour_w.sum()
    start = datetime(2026, 10, 26, tzinfo=LA)
    days = 40
    rows = []
    for i, m in enumerate(merchants):
        med, sig, cap = CATS[m["category"]]
        per_day = m["rate"]
        if i in bidx:
            per_day = 25000 / 30 / (med * np.exp(sig * sig / 2)) * float(rng.uniform(0.95, 0.99))
        for d in range(days):
            n = rng.poisson(per_day)
            day = start + timedelta(days=d)
            hours = rng.choice(24, size=n, p=hour_w)
            secs = rng.integers(0, 3600, size=n)
            amts = np.exp(rng.normal(np.log(med), sig, size=n))
            for h, s, a in zip(hours, secs, amts):
                local = (day.replace(hour=int(h)) + timedelta(seconds=int(s)))
                utc = local.astimezone(timezone.utc)
                cents = int(round(min(max(a, 1.99), cap) * 100))
                cents = cents - cents % 100 + rng.choice([99, 95, 0, 49, 50, 25, 75, 89, 9, 19])
                cents = max(cents, 199)
                rows.append([utc, m["merchant_id"], cents])

    # month helpers
    nov_la = lambda t: t.astimezone(LA).strftime("%Y-%m") == "2026-11"

    # adjust boundary merchants to exactly $25,000.00 in the PT November window
    for i in bidx:
        mid = merchants[i]["merchant_id"]
        med, sig, cap = CATS[merchants[i]["category"]]
        def window():
            return [k for k, r in enumerate(rows) if r[1] == mid and nov_la(r[0])
                    and 5 <= r[0].astimezone(LA).day <= 25]
        def total():
            return sum(r[2] for r in rows if r[1] == mid and nov_la(r[0]))
        delta = THRESH_CENTS - total()
        while delta < -3000:
            idxs = window()
            k = int(rng.choice(idxs))
            delta += rows[k][2]
            rows.pop(k)
        while delta > 3000:
            idxs = window()
            k = int(rng.choice(idxs))
            t = rows[k][0] + timedelta(seconds=int(rng.integers(60, 7200)))
            c = int(round(np.exp(rng.normal(np.log(med), sig)) * 100))
            c = max(c - c % 100 + 99, 199)
            rows.append([t, mid, c])
            delta -= c
        idxs = window()
        picks = rng.choice(idxs, size=30, replace=False)
        share, rem = divmod(delta, 30)
        for j, k in enumerate(picks):
            rows[k][2] += share + (1 if j < rem else 0)
            assert rows[k][2] > 100
        assert total() == THRESH_CENTS
        # Tune cent-level composition (total unchanged) so that a naive left-to-right
        # float sum lands below 25000.0 for roughly half of all summation orders.
        def frac_below():
            ks = [k for k, r in enumerate(rows) if r[1] == mid and nov_la(r[0])]
            v = np.array([rows[k][2] for k in ks], dtype=np.int64) / 100.0
            P = np.argsort(np.random.default_rng(7).random((300, len(v))), axis=1)
            sums = np.cumsum(v[P], axis=1)[:, -1]
            return float((sums < 25000.0).mean()), float((sums - 25000.0).mean())
        fb, mean = frac_below()
        tries = 0
        while not (0.35 <= fb <= 0.65):
            tries += 1
            assert tries < 5000, (mid, fb)
            idxs = window()
            a, b = (int(x) for x in rng.choice(idxs, size=2, replace=False))
            kc = int(rng.integers(1, 60))
            if rows[b][2] - kc < 150:
                continue
            rows[a][2] += kc
            rows[b][2] -= kc
            fb2, mean2 = frac_below()
            if abs(mean2) <= abs(mean):
                fb, mean = fb2, mean2
            else:
                rows[a][2] -= kc
                rows[b][2] += kc
        assert total() == THRESH_CENTS
        print("tuned", mid, "tries", tries, "frac_below", fb)
        print("boundary", mid, "orders", sum(1 for r in rows if r[1] == mid and nov_la(r[0])))

    # current tier: plus if October (PT) GMV, scaled to a full month, was >= 25k
    oct_tot = {}
    for t, mid, c in rows:
        if t.astimezone(LA).strftime("%Y-%m") == "2026-10":
            oct_tot[mid] = oct_tot.get(mid, 0) + c
    for i, m in enumerate(merchants):
        if i not in bidx and oct_tot.get(m["merchant_id"], 0) * 31 / 6 >= THRESH_CENTS * 1.15:
            m["tier"] = "plus"

    rows.sort(key=lambda r: (r[0], r[1]))
    seen = set()
    with open(FIX / "data" / "transactions.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["tx_id", "created_at", "merchant_id", "amount"])
        for t, mid, c in rows:
            while True:
                tx = "tx_" + "".join(rng.choice(list("0123456789abcdef"), size=10))
                if tx not in seen:
                    seen.add(tx)
                    break
            w.writerow([tx, t.strftime("%Y-%m-%dT%H:%M:%SZ"), mid, fmt_amount(c)])
    with open(FIX / "data" / "merchants.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["merchant_id", "name", "category", "tier"])
        for m in merchants:
            w.writerow([m["merchant_id"], m["name"], m["category"], m["tier"]])

    # produce the two published runs with the fixture's own code
    sys.path.insert(0, str(HERE))
    from envs import LAPTOP_ENV, SERVER_ENV, run_fixture
    run_fixture(FIX, SERVER_ENV, FIX / "out" / "server" / "2026-11")
    run_fixture(FIX, LAPTOP_ENV, FIX / "out" / "laptop" / "2026-11")


if __name__ == "__main__":
    main()
