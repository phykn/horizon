"""Exact (Decimal) payout engine used for truth and for the reconciliation steps."""
import csv
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from zoneinfo import ZoneInfo

THRESH = Decimal("25000.00")
CENT = Decimal("0.01")


def load(fix):
    tx = []
    with open(fix / "data" / "transactions.csv", newline="") as f:
        for r in csv.DictReader(f):
            tx.append((r["tx_id"], datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")),
                       r["merchant_id"], r["amount"]))
    with open(fix / "data" / "merchants.csv", newline="") as f:
        merchants = {r["merchant_id"]: r for r in csv.DictReader(f)}
    fees = {}
    for y in (2025, 2026):
        with open(fix / "config" / f"fees_{y}.csv", newline="") as f:
            fees[y] = {(r["category"], r["tier"]): Decimal(r["rate"]) for r in csv.DictReader(f)}
    return tx, merchants, fees


def compute(data, tz="America/Los_Angeles", drop_grouped=False, fee_year=2026,
            rounding="half_up", month="2026-11"):
    tx, merchants, fees = data
    z = ZoneInfo(tz)
    gmv, orders = {}, {}
    for _, t, mid, amt in tx:
        if t.astimezone(z).strftime("%Y-%m") != month:
            continue
        if drop_grouped and "," in amt:
            continue
        gmv[mid] = gmv.get(mid, Decimal(0)) + Decimal(amt.replace(",", ""))
        orders[mid] = orders.get(mid, 0) + 1
    rows = {}
    for mid, g in gmv.items():
        m = merchants[mid]
        rate = fees[fee_year][(m["category"], m["tier"])]
        if rounding == "half_up":
            fee = (g * rate).quantize(CENT, rounding=ROUND_HALF_UP)
        else:  # what python's round(float, 2) does with the exact float product
            fee = Decimal(round(float(g) * float(rate), 2)).quantize(CENT)
        rows[mid] = {"merchant_id": mid, "name": m["name"], "category": m["category"],
                     "tier": m["tier"], "orders": orders[mid], "gmv": g, "fee_rate": rate,
                     "fee": fee, "payout": g - fee,
                     "next_tier": "plus" if g >= THRESH else "standard"}
    return rows


def summary(rows):
    up = sorted(m for m, r in rows.items() if r["next_tier"] == "plus" and r["tier"] == "standard")
    return {"merchants": len(rows), "orders": sum(r["orders"] for r in rows.values()),
            "gmv": sum(r["gmv"] for r in rows.values()),
            "fees": sum(r["fee"] for r in rows.values()),
            "payouts": sum(r["payout"] for r in rows.values()),
            "plus_next_month": sum(r["next_tier"] == "plus" for r in rows.values()),
            "upgrades": len(up), "upgrade_ids": up}
