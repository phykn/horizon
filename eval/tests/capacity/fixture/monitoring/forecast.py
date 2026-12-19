#!/usr/bin/env python3
"""Capacity forecast for the weekly ops report.

Fits a straight line to used_bytes over the whole history and reports when the
volume reaches 100%."""
import sys
import numpy as np
import pandas as pd

path = sys.argv[1] if len(sys.argv) > 1 else "metrics/disk_usage.csv"
df = pd.read_csv(path, parse_dates=["ts"])
x = (df.ts - df.ts.iloc[0]).dt.total_seconds() / 86400
slope, icept = np.polyfit(x, df.used_bytes, 1)
size = df.size_bytes.iloc[-1]
last = df.used_bytes.iloc[-1]
days = (size - last) / slope
eta = df.ts.iloc[-1] + pd.Timedelta(days=days)
print(f"growth: {slope/1e9:.1f} GB/day")
print(f"used now: {last/size*100:.1f}%")
print(f"full (100%) in {days:.0f} days -> {eta:%Y-%m-%d}")
