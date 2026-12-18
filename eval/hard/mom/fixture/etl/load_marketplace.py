#!/usr/bin/env python3
"""Load the partner marketplace order feed and append it to data/orders.csv.

The partner drops one JSON-lines file per day. Each record looks like
{"ref": "MKP-20260712-041377", "order_ts": "2026-07-12T18:03:11Z", "basket_usd": 38.5, "state": "ok"}.
Runs every 15 minutes in production; not needed for the report.
"""
import csv
import json
import os
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORDERS = os.path.join(ROOT, "data", "orders.csv")


def to_row(rec, order_id, loaded_at):
    ts = rec.get("order_ts") or loaded_at
    return {
        "order_id": order_id,
        "created_at": ts,
        "channel": "marketplace",
        "amount": round(float(rec["basket_usd"]), 2),
        "status": "completed" if rec.get("state") == "ok" else "cancelled",
        "partner_order_id": rec["ref"],
    }


def load_file(path, next_id):
    loaded_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = []
    with open(path) as f:
        for line in f:
            rec = json.loads(line)
            rows.append(to_row(rec, next_id, loaded_at))
            next_id += 1
    return rows


def main(paths):
    with open(ORDERS) as f:
        next_id = max(int(r["order_id"]) for r in csv.DictReader(f)) + 1
    for p in paths:
        rows = load_file(p, next_id)
        next_id += len(rows)
        with open(ORDERS, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writerows(rows)
        print(f"{p}: {len(rows)} rows")


if __name__ == "__main__":
    main(sys.argv[1:])
