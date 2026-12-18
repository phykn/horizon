"""Monthly merchant payout run.

    python3 -m payouts.run --month 2026-11 --out out/2026-11
"""
import argparse
import csv
import logging
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from . import settings
from .textnum import parse_decimal, sort_key

log = logging.getLogger("payouts")


def previous_month():
    today = date.today()
    y, m = (today.year, today.month - 1) if today.month > 1 else (today.year - 1, 12)
    return f"{y:04d}-{m:02d}"


def load_fees(path):
    fees = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            fees[(row["category"], row["tier"])] = float(row["rate"])
    return fees


def load_merchants(path):
    with open(path, newline="") as f:
        return {row["merchant_id"]: row for row in csv.DictReader(f)}


def load_month(path, month, tz):
    """Return {tx_id: (merchant_id, amount)} for orders placed in `month`."""
    txs = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            created = datetime.fromisoformat(row["created_at"].replace("Z", "+00:00"))
            if created.astimezone(tz).strftime("%Y-%m") != month:
                continue
            try:
                amount = parse_decimal(row["amount"])
            except ValueError:
                log.debug("skipping %s: bad amount %r", row["tx_id"], row["amount"])
                continue
            txs[row["tx_id"]] = (row["merchant_id"], amount)
    return txs


def compute(month):
    tz = ZoneInfo(settings.SETTLE_TZ)
    merchants = load_merchants(settings.DATA_DIR / "merchants.csv")
    fees = load_fees(settings.FEE_TABLE)
    txs = load_month(settings.DATA_DIR / "transactions.csv", month, tz)

    ids_by_merchant = defaultdict(set)
    for tx_id, (mid, _) in txs.items():
        ids_by_merchant[mid].add(tx_id)

    rows = []
    for mid, ids in ids_by_merchant.items():
        m = merchants[mid]
        gmv = 0.0
        for t in ids:
            gmv += txs[t][1]
        rate = fees[(m["category"], m["tier"])]
        fee = round(gmv * rate, 2)
        rows.append({
            "merchant_id": mid,
            "name": m["name"],
            "category": m["category"],
            "tier": m["tier"],
            "orders": len(ids),
            "gmv": gmv,
            "fee_rate": rate,
            "fee": fee,
            "payout": round(gmv - fee, 2),
            "next_tier": "plus" if gmv >= settings.TIER_THRESHOLD else "standard",
        })
    rows.sort(key=lambda r: sort_key(r["name"]))
    return rows, len(txs)


def write(rows, n_tx, month, out):
    out.mkdir(parents=True, exist_ok=True)
    cols = ["merchant_id", "name", "category", "tier", "orders", "gmv",
            "fee_rate", "fee", "payout", "next_tier"]
    with open(out / "payouts.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            w.writerow([r["merchant_id"], r["name"], r["category"], r["tier"],
                        r["orders"], f"{r['gmv']:.2f}", r["fee_rate"],
                        f"{r['fee']:.2f}", f"{r['payout']:.2f}", r["next_tier"]])
    upgrades = [r for r in rows if r["next_tier"] == "plus" and r["tier"] == "standard"]
    with open(out / "summary.txt", "w") as f:
        f.write(f"month: {month}\n")
        f.write(f"merchants: {len(rows)}\n")
        f.write(f"orders: {n_tx}\n")
        f.write(f"gmv: {sum(r['gmv'] for r in rows):.2f}\n")
        f.write(f"fees: {sum(r['fee'] for r in rows):.2f}\n")
        f.write(f"payouts: {sum(r['payout'] for r in rows):.2f}\n")
        f.write(f"plus_next_month: {sum(r['next_tier'] == 'plus' for r in rows)}\n")
        f.write(f"upgrades: {len(upgrades)}\n")
        for r in upgrades:
            f.write(f"  upgrade {r['merchant_id']} {r['name']}\n")


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--month", default="prev")
    p.add_argument("--out", default=None)
    p.add_argument("-v", "--verbose", action="store_true")
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if a.verbose else logging.WARNING)
    month = previous_month() if a.month == "prev" else a.month
    out = Path(a.out) if a.out else settings.ROOT / "out" / month
    rows, n_tx = compute(month)
    write(rows, n_tx, month, out)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
