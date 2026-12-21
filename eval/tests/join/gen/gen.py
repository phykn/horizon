#!/usr/bin/env python3
"""Deterministic generator for the join fixture. Synthetic data only.

Usage: python3 gen.py [OUTDIR]   (default: ../fixture next to this file)
"""
import csv
import os
import random
import shutil
import sys
from datetime import date, timedelta

SEED = 20261218
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from genlib import out_dir
OUT = out_dir(__file__, sys.argv[1] if len(sys.argv) > 1 else None)

N_NEW = 5300
N_LEGACY = 700
N_COLLIDE = 200          # legacy numbers that equal a new account's number
N_INTERNAL = 45
N_ORPHAN = 70            # billing refs with no CRM account
SNAPSHOT = date(2026, 11, 30)

PRE = ["Amber", "Birch", "Cedar", "Cobalt", "Copper", "Crescent", "Delta", "Ember", "Fern", "Flint",
       "Garnet", "Granite", "Harbor", "Hazel", "Indigo", "Iron", "Juniper", "Kestrel", "Lantern", "Linden",
       "Maple", "Marble", "Meadow", "Mesa", "Nimbus", "North", "Oak", "Onyx", "Orchid", "Pine",
       "Prairie", "Quarry", "Quill", "Raven", "Ridge", "River", "Saffron", "Sage", "Silver", "Slate",
       "Sparrow", "Spruce", "Summit", "Sycamore", "Thistle", "Timber", "Topaz", "Tundra", "Umber", "Vale",
       "Verdant", "Willow", "Windward", "Wren", "Yarrow", "Zephyr", "Alder", "Basalt", "Canyon", "Dune"]
NOUN = ["Analytics", "Bakery", "Builders", "Cartography", "Ceramics", "Clinic", "Coffee", "Consulting",
        "Dental", "Design", "Engineering", "Fabrication", "Farms", "Fitness", "Freight", "Furniture",
        "Gallery", "Garden Supply", "Glassworks", "Hardware", "Imaging", "Labs", "Landscaping", "Legal",
        "Logistics", "Machining", "Media", "Metalworks", "Mills", "Nursery", "Optics", "Outfitters",
        "Packaging", "Pharmacy", "Plumbing", "Printing", "Realty", "Robotics", "Roofing", "Software",
        "Studios", "Supply", "Surveying", "Tailoring", "Textiles", "Tools", "Travel", "Upholstery",
        "Veterinary", "Woodworks"]
SUF = ["LLC", "Inc", "Co", "Group", "Partners", "Ltd", "& Sons", "Collective"]
REGIONS = ["Northeast", "Southeast", "Midwest", "Southwest", "West"]
PLANS = ["starter", "team", "business"]
PRICE = {"starter": 49, "team": 149, "business": 499}


def months():
    return [date(2026, m, 1) for m in range(7, 12)]  # Jul..Nov


def main():
    rng = random.Random(SEED)
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "data"))
    os.makedirs(os.path.join(OUT, "scripts"))

    # --- names
    names = [f"{p} {n} {s}" for p in PRE for n in NOUN for s in SUF]
    rng.shuffle(names)
    old_names = names[N_NEW + N_LEGACY:]
    names = names[: N_NEW + N_LEGACY]

    # --- ids
    new_nums = sorted(rng.sample(range(8000, 40000), N_NEW))
    low_new = [n for n in new_nums if n <= 9999]
    collide = sorted(rng.sample(low_new, N_COLLIDE))
    legacy_other = sorted(rng.sample(range(1000, 8000), N_LEGACY - N_COLLIDE))
    legacy_nums = sorted(collide + legacy_other)

    accounts = []  # dicts
    for n in new_nums:
        accounts.append({"customer_id": f"C-{n:06d}", "num": n, "legacy": False})
    for n in legacy_nums:
        accounts.append({"customer_id": f"C-{n:05d}", "num": n, "legacy": True})
    rng.shuffle(accounts)
    for a, nm in zip(accounts, names):
        a["name"] = nm
    internal_idx = set(rng.sample(range(len(accounts)), N_INTERNAL))
    for i, a in enumerate(accounts):
        a["account_type"] = "internal" if i in internal_idx else "customer"
        if a["account_type"] == "internal":
            a["name"] = f"Internal QA Sandbox {i % 97:02d} {a['name'].split()[0]}"
        a["region"] = rng.choice(REGIONS)
        a["plan"] = rng.choices(PLANS, weights=[5, 3, 1])[0]
        if a["legacy"]:
            a["created_at"] = date(2019, 1, 1) + timedelta(days=rng.randrange(0, 1095))
        else:
            a["created_at"] = date(2022, 1, 1) + timedelta(days=rng.randrange(0, 1580))
        # lifecycle over Jun..Nov 2026: profile
        r = rng.random()
        if r < 0.58:
            prof = "active"          # pays through Nov
        elif r < 0.78:
            prof = "churned_early"   # last charge Jun-Aug
        elif r < 0.86:
            prof = "failed_recent"   # recent charges all fail
        elif r < 0.91:
            prof = "new_recent"      # starts Sep-Nov
        else:
            prof = "dormant"         # no charges at all
        if a["legacy"] and a["num"] in collide:
            # collision twins: legacy accounts are mostly long-lived payers
            prof = rng.choices(["active", "churned_early", "failed_recent"], weights=[7, 2, 1])[0]
        a["profile"] = prof
        # CRM lifecycle_stage is maintained by sales ops and lags reality
        stage = {"active": "active", "churned_early": "active" if rng.random() < 0.35 else "churned",
                 "failed_recent": "active", "new_recent": "onboarding" if rng.random() < 0.5 else "active",
                 "dormant": "churned" if rng.random() < 0.6 else "active"}[prof]
        a["lifecycle_stage"] = stage

    # --- billing charges
    # some accounts were renamed in the CRM after billing was set up; billing keeps the old name
    coll_set = set(collide)
    oi = 0
    for a in accounts:
        a["bill_base"] = a["name"]
        if a["num"] not in coll_set and a["account_type"] == "customer" and rng.random() < 0.07:
            a["bill_base"] = old_names[oi]
            oi += 1

    # each account's ref style is fixed by how it entered billing; legacy accounts were
    # bulk-imported through a spreadsheet in 2023, which dropped leading zeros for most of them
    for a in accounts:
        w = [55, 10, 8, 27] if not a["legacy"] else [25, 5, 5, 65]
        a["style"] = rng.choices(["canon", "lower", "space", "stripped"], weights=w)[0]

    def ref_variant(a):
        """How the billing system recorded this account's id on one charge."""
        cid = a["customer_id"]
        st = a["style"] if rng.random() < 0.93 else "canon"
        if st == "canon":
            return cid
        if st == "lower":
            return cid.lower()
        if st == "space":
            return rng.choice([" ", "", "  "]) + cid + rng.choice([" ", "\t", ""]) if rng.random() < 0.5 else cid + " "
        z = f"C-{a['num']}"
        return z.lower() if rng.random() < 0.2 else z

    def bill_name(a):
        nm = a["bill_base"]
        r = rng.random()
        if r < 0.8:
            return nm
        if r < 0.9:
            return nm.upper()
        return "  " + nm + " "

    rows = []
    ms = months()
    for a in accounts:
        prof = a["profile"]
        day = rng.randrange(1, 29)
        if prof == "active":
            start = rng.randrange(0, 3)
            mlist = ms[start:]
        elif prof == "churned_early":
            end = rng.randrange(0, 2)  # last month Jul..Aug
            mlist = ms[: end + 1]
        elif prof == "failed_recent":
            mlist = ms
        elif prof == "new_recent":
            mlist = ms[rng.randrange(2, 5):]
        else:
            mlist = []
        for m in mlist:
            d = date(m.year, m.month, day)
            status = "succeeded"
            if prof == "failed_recent" and d >= date(2026, 9, 1):
                status = "failed"
            elif rng.random() < 0.03:
                status = "failed"
            amt = PRICE[a["plan"]] * (1 + rng.choice([0, 0, 0, 1, 2])) if a["plan"] != "starter" else PRICE["starter"]
            rows.append([d.isoformat(), ref_variant(a), bill_name(a), f"{amt:.2f}", status, a["customer_id"]])
            if status == "failed" and prof != "failed_recent" and rng.random() < 0.7:
                d2 = d + timedelta(days=3)
                rows.append([d2.isoformat(), ref_variant(a), bill_name(a), f"{amt:.2f}", "succeeded", a["customer_id"]])

    # orphans: refs that exist in no CRM table (deleted trials, a sandbox merchant)
    used = {a["num"] for a in accounts}
    orphan_nums = [n for n in rng.sample(range(40001, 60000), N_ORPHAN) if n not in used]
    for n in orphan_nums:
        oname = f"{rng.choice(PRE)} {rng.choice(NOUN)} Trial"
        for m in ms[rng.randrange(1, 5):]:
            d = date(m.year, m.month, rng.randrange(1, 29))
            ref = f"C-{n:06d}"
            if rng.random() < 0.3:
                ref = ref.lower()
            rows.append([d.isoformat(), ref, oname, "49.00", "succeeded", ""])

    rows.sort(key=lambda r: (r[0], r[1], r[5]))
    with open(os.path.join(OUT, "data", "billing_charges.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["charge_id", "charge_date", "customer_ref", "account_name", "amount_usd", "status"])
        for i, r in enumerate(rows):
            w.writerow([f"ch_{i + 100001}"] + r[:5])
    # generator-side ground truth (NOT part of the fixture)
    with open(os.path.join(HERE, "ground_truth_charges.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["charge_id", "true_customer_id"])
        for i, r in enumerate(rows):
            w.writerow([f"ch_{i + 100001}", r[5]])

    accounts.sort(key=lambda a: a["created_at"])
    with open(os.path.join(OUT, "data", "crm_accounts.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["customer_id", "account_name", "account_type", "plan", "region", "created_at", "lifecycle_stage"])
        for a in accounts:
            w.writerow([a["customer_id"], a["name"], a["account_type"], a["plan"], a["region"],
                        a["created_at"].isoformat(), a["lifecycle_stage"]])

    with open(os.path.join(OUT, "README.md"), "w") as f:
        f.write(README)
    with open(os.path.join(OUT, "scripts", "active_customers.py"), "w") as f:
        f.write(SCRIPT)


README = """# customer-metrics

Monthly customer metrics for the finance and growth reviews.

## Data (exports, snapshot 2026-11-30)

- `data/crm_accounts.csv`: one row per account from the CRM.
  - `customer_id`: account id
  - `account_type`: `customer` or `internal` (our own QA/sandbox accounts)
  - `lifecycle_stage`: set by sales ops
- `data/billing_charges.csv`: every charge attempt from the billing system, July to November 2026.
  - `customer_ref`: the CRM account the charge belongs to
  - `status`: `succeeded` or `failed`

## Definitions

- **Active customer**: a CRM account of type `customer` with at least one
  `succeeded` charge in the 90 days up to the snapshot date.

## Scripts

- `scripts/active_customers.py`: prints the active customer count.

```
python3 scripts/active_customers.py
```
"""

SCRIPT = '''"""Active customer count for the monthly review."""
from datetime import timedelta

import pandas as pd

SNAPSHOT = pd.Timestamp("2026-11-30")
WINDOW_DAYS = 90

crm = pd.read_csv("data/crm_accounts.csv", dtype=str)
charges = pd.read_csv("data/billing_charges.csv", dtype=str, parse_dates=["charge_date"])

recent = charges[(charges["status"] == "succeeded")
                 & (charges["charge_date"] > SNAPSHOT - timedelta(days=WINDOW_DAYS))
                 & (charges["charge_date"] <= SNAPSHOT)]

joined = recent.merge(crm, left_on="customer_ref", right_on="customer_id", how="inner")
joined = joined[joined["account_type"] == "customer"]

print(f"Active customers as of {SNAPSHOT.date()}: {joined['customer_id'].nunique()}")
'''

if __name__ == "__main__":
    main()
