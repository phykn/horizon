#!/usr/bin/env python3
"""Monthly KPI report: completed orders and revenue by calendar month (UTC), with month over month change."""
import os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load():
    df = pd.read_csv(os.path.join(ROOT, "data", "orders.csv"), parse_dates=["created_at"])
    return df[df.status == "completed"]


def main():
    df = load()
    df["month"] = df.created_at.dt.strftime("%Y-%m")
    m = df.groupby("month").agg(orders=("order_id", "size"), revenue=("amount", "sum"))
    m["orders_mom_%"] = (m.orders.pct_change() * 100).round(1)
    m["revenue_mom_%"] = (m.revenue.pct_change() * 100).round(1)
    m["revenue"] = m.revenue.round(0)
    print(m.to_string())
    print()
    by_ch = df.pivot_table(index="month", columns="channel", values="amount", aggfunc="sum").round(0)
    print("revenue by channel")
    print(by_ch.to_string())


if __name__ == "__main__":
    main()
