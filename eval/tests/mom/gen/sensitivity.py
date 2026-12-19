#!/usr/bin/env python3
"""Sensitivity of the 'real' (like-for-like) Oct vs Sep change to model choices, on corrected data."""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
FIX = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "fixture")
raw = pd.read_csv(os.path.join(FIX, "data", "orders.csv"), parse_dates=["created_at"])
raw["created_at"] = raw.created_at.dt.tz_localize(None)
df = raw[raw.status == "completed"].copy()
df["day"] = df.created_at.dt.normalize()
pdate = pd.to_datetime(df.partner_order_id.str.slice(4, 12), format="%Y%m%d", errors="coerce")
df["cday"] = pdate.where(df.channel == "marketplace", df.day)
days = pd.date_range("2026-07-01", "2026-10-31"); launch = pd.Timestamp("2026-10-14")
pays = pd.date_range("2026-01-09", "2026-12-31", freq="14D"); hol = pd.to_datetime(["2026-07-03", "2026-09-07"])
def X(dd, pay=True, holi=True):
    c = [np.ones(len(dd))] + [(dd.dayofweek == k).astype(float) for k in range(1, 7)]
    if pay:
        c += [np.isin(dd, pays).astype(float), np.isin(dd - pd.Timedelta(days=1), pays).astype(float)]
    if holi: c += [np.isin(dd, hol).astype(float)]
    return np.column_stack(c)
for metric in ["amount", "order_id"]:
    for dcol, lab in [("cday", "corrected"), ("day", "uncorrected")]:
        y = df.groupby(dcol)[metric].agg("sum" if metric == "amount" else "size").reindex(days)
        for fit_start, pay, holi in [("2026-07-01", 1, 1), ("2026-08-01", 1, 1), ("2026-07-01", 0, 1), ("2026-07-01", 0, 0)]:
            m = (days >= fit_start) & (days < launch)
            Xa = X(days, pay, holi)
            b, *_ = np.linalg.lstsq(Xa[m], np.log(y[m].values), rcond=None)
            p = np.exp(Xa @ b)
            C = p[days.month == 10].sum() / p[days.month == 9].sum()
            g = y[days.month == 10].sum() / y[days.month == 9].sum()
            print(f"{'revenue' if metric=='amount' else 'orders':8s} {lab:11s} fit>={fit_start} payday={pay} holiday={holi}: calendar {(C-1)*100:5.2f}%  real {(g/C-1)*100:5.2f}%")
