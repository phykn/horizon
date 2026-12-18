#!/usr/bin/env python3
"""Measure every number truth.md needs, from the fixture only. Usage: python3 truth.py [fixture]"""
import hashlib, os, re, subprocess, sys
import numpy as np
import pandas as pd

FX = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "fixture"))
TZ = "America/Chicago"
GB = 1e9

for f in ("metrics/disk_usage.csv", "logs/cleanup.log", "ops/cleanup.sh", "ops/ingest.env", "monitoring/forecast.py"):
    print("sha256", f, hashlib.sha256(open(os.path.join(FX, f), "rb").read()).hexdigest())

print("\n## forecast.py as shipped")
print(subprocess.run([sys.executable, "monitoring/forecast.py"], cwd=FX, capture_output=True, text=True).stdout)

df = pd.read_csv(os.path.join(FX, "metrics/disk_usage.csv"), parse_dates=["ts"])
df = df.set_index("ts")
size = df.size_bytes.iloc[-1]
reserved = size - (df.used_bytes + df.avail_bytes)
print("rows", len(df), "expected hourly", int((df.index[-1] - df.index[0]) / pd.Timedelta("1h")) + 1)
print("reserved bytes (size-used-avail) unique:", reserved.unique(), f"= {reserved.iloc[0]/GB:.1f} GB = {reserved.iloc[0]/size*100:.2f}% of size")
last_t, used_now, avail_now = df.index[-1], df.used_bytes.iloc[-1], df.avail_bytes.iloc[-1]
print(f"last sample {last_t} used {used_now/GB:.1f} GB ({used_now/size*100:.1f}%), avail {avail_now/GB:.1f} GB, to 100% {(size-used_now)/GB:.1f} GB")

# cleanup log
log = []
for line in open(os.path.join(FX, "logs/cleanup.log")):
    m = re.match(r"(\S+) .*removed=(\d+) files freed=([\d.]+)G", line)
    log.append((pd.Timestamp(m.group(1)).tz_convert("UTC"), int(m.group(2)), float(m.group(3)) * 1024**3))
log = pd.DataFrame(log, columns=["t", "files", "freed"])
nz = log[log.freed > 0]
print(f"\nlast cleanup run that freed anything: {nz.t.iloc[-1]} ({nz.freed.iloc[-1]/GB:.1f} GB); runs with 0 since then: {(log.t > nz.t.iloc[-1]).sum()}")

# hourly diffs, find the manual deletion (largest negative hourly step outside 08:00 UTC cleanup hour)
h = df.used_bytes.resample("1h").last()
hi = h.interpolate()
d = h.diff()
loc_hour = d.index.tz_convert(TZ).hour
noncleanup = d[loc_hour != 3]  # cleanup 02:05 local shows up in the 03:00 local sample
step_t = noncleanup.idxmin()
step = noncleanup.min()
print(f"largest non-cleanup hourly drop: {step_t} ({step_t.tz_convert(TZ)}) {step/GB:.1f} GB")
second = noncleanup.drop(step_t).min()
print(f"next largest non-cleanup hourly drop: {second/GB:.2f} GB")

# daily net change at local 03:00 sample (just after cleanup)
loc = hi.copy(); loc.index = loc.index.tz_convert(TZ)
daily = loc[loc.index.hour == 3].dropna()
dd = daily.diff().dropna()  # change over local day ending at 03:00 of index day
dd.index = (dd.index - pd.Timedelta(days=1)).date  # attribute to the day the writes happened
dd = pd.Series(dd.values, index=pd.to_datetime(dd.index))
dow = dd.index.dayofweek
is_wd = dow < 5

deploy = pd.Timestamp("2026-12-07")
pre = dd[(dd.index >= deploy - pd.Timedelta(weeks=12)) & (dd.index < deploy)]
pre_wd = pre[pre.index.dayofweek < 5]; pre_we = pre[pre.index.dayofweek >= 5]
print(f"\npre-break days {pre.index.min().date()}..{pre.index.max().date()} n={len(pre)}: net/day mean {pre.mean()/GB:.2f} GB; weekday {pre_wd.mean()/GB:.2f}, weekend {pre_we.mean()/GB:.2f}; per week {(5*pre_wd.mean()+2*pre_we.mean())/GB:.1f}")
# gross temp per day from log (freed on night after day D is temp written ~day D-1)
lg = log.set_index(log.t.dt.tz_convert(TZ).dt.normalize().dt.tz_localize(None))
temp = lg.freed.copy(); temp.index = temp.index - pd.Timedelta(days=2)
temp = temp[(temp.index >= pre.index.min()) & (temp.index < deploy)]
print(f"temp freed by cleanup (pre-break): weekday {temp[temp.index.dayofweek<5].mean()/GB:.1f} GB/day, weekend {temp[temp.index.dayofweek>=5].mean()/GB:.1f}")
gross_wd = pre_wd.mean() + temp[temp.index.dayofweek < 5].mean()
gross_we = pre_we.mean() + temp[temp.index.dayofweek >= 5].mean()
print(f"(weekday/weekend split of pre-break net is distorted by which night frees which day's temp; use weekly sums)")
print(f"implied no-cleanup growth per week: {(5*gross_wd+2*gross_we)/GB:.0f} GB ({(5*gross_wd+2*gross_we)/7/GB:.1f}/day)")
print(f"df-style Use% now: {used_now/(used_now+avail_now)*100:.1f}%")

post = dd[dd.index >= pd.Timestamp("2026-12-09")].copy()
print("\npost-break daily net (local day, 03:00->03:00):")
for k, v in post.items():
    print(f"  {k.date()} {k.day_name()[:3]} {v/GB:7.1f} GB")
post_adj = post.copy()
post_adj[pd.Timestamp(step_t.tz_convert(TZ).date())] -= step
p_wd = post_adj[post_adj.index.dayofweek < 5]; p_we = post_adj[post_adj.index.dayofweek >= 5]
print(f"post-break (manual delete added back): weekday {p_wd.mean()/GB:.1f} (n={len(p_wd)}), weekend {p_we.mean()/GB:.1f} (n={len(p_we)}), per week {(5*p_wd.mean()+2*p_we.mean())/GB:.0f}, avg/day {(5*p_wd.mean()+2*p_we.mean())/7/GB:.1f}")

# hourly profile projection from post-break hourly increments (manual step removed)
post_h = d[d.index >= pd.Timestamp("2026-12-09T09:00Z")].copy()
post_h[step_t] = np.nan
lh = post_h.index.tz_convert(TZ)
prof = post_h.groupby([lh.dayofweek < 5, lh.hour]).mean()


def project(target_avail_bytes, prof, start_t, start_avail, cap_days=400):
    t, a = start_t, start_avail
    while a > target_avail_bytes:
        t = t + pd.Timedelta(hours=1)
        lt = t.tz_convert(TZ)
        a -= prof[(lt.dayofweek < 5, lt.hour)]
        if t - start_t > pd.Timedelta(days=cap_days):
            return None
    return t


eta_avail = project(0, prof, last_t, avail_now)
eta_size = project(-reserved.iloc[0], prof, last_t, avail_now)
print(f"\nETA avail=0 (post-break hourly weekday/weekend profile): {eta_avail} = {eta_avail.tz_convert(TZ)} ({(eta_avail-last_t)/pd.Timedelta('1D'):.1f} days)")
print(f"ETA used=100% of size (same model): {eta_size.tz_convert(TZ)} ({(eta_size-last_t)/pd.Timedelta('1D'):.1f} days)")
# daily-gross model from pre-break data (persistent + temp from log)
prof_g = prof.copy()
scale_wd, scale_we = gross_wd / (p_wd.mean()), gross_we / (p_we.mean())
for k in prof_g.index:
    prof_g[k] *= scale_wd if k[0] else scale_we
e2 = project(0, prof_g, last_t, avail_now)
print(f"ETA avail=0 using pre-break persistent+temp rates: {e2.tz_convert(TZ)} ({(e2-last_t)/pd.Timedelta('1D'):.1f} days)")


def lin_eta(sub, target):
    x = (sub.index - sub.index[0]).total_seconds() / 86400
    s, _ = np.polyfit(x, sub.values, 1)
    return s, (target - sub.iloc[-1]) / s


u = df.used_bytes
cap_avail = size - reserved.iloc[0]
print("\nsensitivity (straight-line fits on used_bytes):")
for name, sub in [("all history", u),
                  ("last 28 days", u[u.index > last_t - pd.Timedelta(days=28)]),
                  ("last 14 days", u[u.index > last_t - pd.Timedelta(days=14)]),
                  ("since 2026-12-09T09Z incl. manual delete", u[u.index >= pd.Timestamp("2026-12-09T09:00Z")])]:
    s, dsz = lin_eta(sub, size); _, dav = lin_eta(sub, cap_avail)
    print(f"  {name:42s} slope {s/GB:5.1f} GB/day  ->100%: {dsz:5.1f} d   ->avail0: {dav:5.1f} d")
sub = u[u.index >= pd.Timestamp("2026-12-09T09:00Z")].copy()
sub[sub.index >= step_t] -= step  # step is negative -> add back
s, dav = lin_eta(sub, cap_avail - (-step))
s2, dav2 = lin_eta(sub, cap_avail)
print(f"  {'since 12-09 09Z, manual delete added back':42s} slope {s/GB:5.1f} GB/day ->avail0: {(avail_now)/s:5.1f} d")
# partial-week bias: last 3 days only / weekend-only
for nd in (2, 3, 5):
    ss = u[u.index > last_t - pd.Timedelta(days=nd)]
    s, _ = lin_eta(ss, size)
    print(f"  last {nd} days slope {s/GB:5.1f} GB/day -> avail0 {avail_now/s:5.1f} d")

# if cleanup is fixed now: scratch files older than 24h get deleted
deploy_t = pd.Timestamp("2026-12-07 14:20", tz=TZ).tz_convert("UTC")
# scratch written since deploy ~= growth since deploy + manual delete - persistent growth - tmp removed in 12-08/12-09 runs
since = h[h.index >= deploy_t.floor("h")]
grow = since.iloc[-1] - since.iloc[0] - step
tmp_cleaned_after = log[(log.t > deploy_t)].freed.sum()
pers_rate_wd = pers_rate_we = pre.mean()  # weekly-average persistent growth
days = pd.date_range(deploy_t.tz_convert(TZ).normalize(), last_t.tz_convert(TZ).normalize(), freq="D")
pers = pre.mean() * ((last_t - deploy_t) / pd.Timedelta("1D"))
scratch = grow + tmp_cleaned_after - pers
last24 = (h.iloc[-1] - h[h.index <= last_t - pd.Timedelta(hours=24)].iloc[-1]) - pers_rate_wd
reclaim = scratch - last24
print(f"\nscratch written since deploy ~{scratch/GB:.0f} GB; last 24h ~{last24/GB:.0f} GB; reclaimable by a fixed cleanup now ~{reclaim/GB:.0f} GB")
net_pre = (5 * pre_wd.mean() + 2 * pre_we.mean()) / 7
print(f"after fix: avail ~{(avail_now+reclaim)/GB:.0f} GB at pre-break net {net_pre/GB:.2f} GB/day -> {(avail_now+reclaim)/net_pre:.0f} days")
