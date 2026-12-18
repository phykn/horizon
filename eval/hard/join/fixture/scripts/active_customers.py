"""Active customer count for the monthly review."""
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
