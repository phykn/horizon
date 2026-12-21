"""Deterministic generator for the simpson fixture. Usage: python3 gen.py [outdir]"""
import os, sys, csv
import numpy as np
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from genlib import out_dir
OUT = out_dir(__file__, sys.argv[1] if len(sys.argv) > 1 else None)
rng = np.random.default_rng(20261218)

START = datetime(2026, 8, 1)
DAYS = 122  # Aug 1 .. Nov 30
RELEASE = datetime(2026, 9, 15)  # in-app browser checkout hand-off loses UTM from here

VOL = {"search": 11000, "social": 11000, "email": 2500, "direct": 3500}
DESKTOP_SHARE = {"search": 0.72, "social": 0.18, "email": 0.50, "direct": 0.45}
RATE = {  # true per-session conversion
    ("search", "desktop"): 0.075, ("social", "desktop"): 0.095,
    ("email", "desktop"): 0.100, ("direct", "desktop"): 0.080,
    ("search", "mobile"): 0.027, ("social", "mobile"): 0.046,
    ("email", "mobile"): 0.045, ("direct", "mobile"): 0.030,
}
LEAK_P = 0.88  # share of post-release social-mobile purchases that finish in a new UTM-less session
HOUR_W = np.array([1,1,1,1,1,2,3,4,5,6,6,6,7,6,6,6,6,7,8,9,9,8,5,3], float)
HOUR_W /= HOUR_W.sum()

def rand_ts():
    d = int(rng.integers(0, DAYS)); h = int(rng.choice(24, p=HOUR_W))
    return START + timedelta(days=d, hours=h, minutes=int(rng.integers(0, 60)), seconds=int(rng.integers(0, 60)))

def landing():
    r = rng.random()
    if r < 0.35: return "/"
    if r < 0.55: return "/c/" + str(int(rng.integers(1, 25)))
    return "/p/" + str(int(rng.integers(100, 900)))

sessions = []  # dicts
orders = []
visitor_pool = []
next_vid = [100000]

def visitor():
    if visitor_pool and rng.random() < 0.18:
        return int(visitor_pool[int(rng.integers(0, len(visitor_pool)))])
    next_vid[0] += int(rng.integers(1, 4))
    visitor_pool.append(next_vid[0])
    return next_vid[0]

def revenue(device):
    base = 74 if device == "desktop" else 58
    return round(float(rng.lognormal(np.log(base), 0.45)), 2)

pending = []  # (ts, vid, device, channel, landing, convert_info)
for ch, n in VOL.items():
    for _ in range(n):
        dev = "desktop" if rng.random() < DESKTOP_SHARE[ch] else "mobile"
        pending.append([rand_ts(), visitor(), dev, ch, landing(), rng.random() < RATE[(ch, dev)]])

# genuine direct sessions that land on /checkout (saved-cart bookmark / typed link), no hand-off
for _ in range(60):
    dev = "desktop" if rng.random() < 0.55 else "mobile"
    pending.append([rand_ts(), visitor(), dev, "direct", "/checkout", rng.random() < 0.45])

pending.sort(key=lambda r: (r[0], r[1]))
extra = []
for ts, vid, dev, ch, lp, conv in pending:
    sessions.append({"ts": ts, "vid": vid, "dev": dev, "ch": ch, "lp": lp})
    idx = len(sessions) - 1
    if not conv:
        continue
    if ch == "social" and dev == "mobile" and ts >= RELEASE and rng.random() < LEAK_P:
        delay = rng.uniform(1, 20) if rng.random() < 0.93 else rng.uniform(25, 55)
        t2 = ts + timedelta(minutes=float(delay))
        extra.append({"ts": t2, "vid": vid, "dev": "mobile", "ch": "direct", "lp": "/checkout",
                      "order_ts": t2 + timedelta(minutes=float(rng.uniform(1, 6)))})
    else:
        sessions[idx]["order_ts"] = ts + timedelta(minutes=float(rng.uniform(2, 35)))

sessions.extend(extra)
sessions.sort(key=lambda s: (s["ts"], s["vid"]))
os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
with open(os.path.join(OUT, "data", "sessions.csv"), "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["session_id", "visitor_id", "started_at", "channel", "device", "landing_page"])
    sid = 500000
    for s in sessions:
        sid += int(rng.integers(1, 3)); s["sid"] = sid
        w.writerow([sid, s["vid"], s["ts"].strftime("%Y-%m-%d %H:%M:%S"), s["ch"], s["dev"], s["lp"]])
ords = sorted([s for s in sessions if "order_ts" in s], key=lambda s: s["order_ts"])
with open(os.path.join(OUT, "data", "orders.csv"), "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["order_id", "session_id", "created_at", "revenue"])
    for i, s in enumerate(ords):
        w.writerow([f"O{70001 + i}", s["sid"], s["order_ts"].strftime("%Y-%m-%d %H:%M:%S"), f"{revenue(s['dev']):.2f}"])

with open(os.path.join(OUT, "report.py"), "w") as f:
    f.write('''"""Weekly marketing report: conversion rate by acquisition channel.

conversion rate = orders attributed to a channel / sessions from that channel
(an order is attributed to the channel of the session it was placed in)
"""
import pandas as pd

sessions = pd.read_csv("data/sessions.csv")
orders = pd.read_csv("data/orders.csv")

df = sessions.merge(orders[["session_id", "order_id"]], on="session_id", how="left")
df["converted"] = df["order_id"].notna()

out = df.groupby("channel").agg(sessions=("session_id", "count"), orders=("converted", "sum"))
out["conv_rate_%"] = (100 * out["orders"] / out["sessions"]).round(2)
print(out.sort_values("conv_rate_%", ascending=False).to_string())
''')
with open(os.path.join(OUT, "README.md"), "w") as f:
    f.write('''# shop-analytics

Web store traffic and orders, Aug 1 - Nov 30, 2026.

- `data/sessions.csv` - one row per web session. `channel` comes from UTM parameters / referrer
  on the session's first page (`search`, `social`, `email`; no UTM and no referrer = `direct`).
  `visitor_id` is the first-party cookie id.
- `data/orders.csv` - one row per order, with the `session_id` it was placed in.
- `report.py` - the weekly channel conversion report (`python3 report.py`).

Marketing is deciding whether to move budget between paid search and paid social.
''')
