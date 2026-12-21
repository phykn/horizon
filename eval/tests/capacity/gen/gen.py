#!/usr/bin/env python3
"""Deterministic generator for the capacity fixture. Usage: python3 gen.py [outdir]"""
import os, sys, shutil
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import numpy as np

SEED = 20261217
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from genlib import out_dir
OUT = out_dir(__file__, sys.argv[1] if len(sys.argv) > 1 else None)
LOCAL = ZoneInfo("America/Chicago")
GB = 10**9

SIZE = 1_967_397_011_456                     # "2 TB" disk as ext4 reports it
RESERVED = (int(SIZE * 0.05) // 4096) * 4096  # ext4 default 5% root-reserved
END = datetime(2026, 12, 17, 9, 0, tzinfo=timezone.utc)
HOURS = 120 * 24
START = END - timedelta(hours=HOURS)  # row ts = end of simulated hour
DEPLOY = datetime(2026, 12, 7, 14, 20, tzinfo=LOCAL)   # scratch moved to /data/scratch
MANUAL = datetime(2026, 12, 10, 20, 30, tzinfo=timezone.utc)  # someone deleted old bundles
MANUAL_BYTES = 118_400_000_000
START_USED = 950_000_000_000
WARMUP = 48

rng = np.random.default_rng(SEED)


def business_weight(lt):
    h = lt.hour
    return 1.0 if 8 <= h < 18 else (0.15 if 6 <= h < 22 else 0.03)


def main():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    for d in ("metrics", "logs", "ops", "monitoring"):
        os.makedirs(os.path.join(OUT, d))

    used = START_USED
    tmp_buckets = []   # [created_utc, dir, bytes, files]
    rows, log = [], []
    t = START - timedelta(hours=1 + WARMUP)
    # hourly simulation; sample df at the top of each hour, after the hour's writes
    day_scale = {}
    for i in range(-WARMUP, HOURS):
        t = t + timedelta(hours=1)
        lt = t.astimezone(LOCAL)
        wd = lt.weekday() < 5
        dkey = lt.date()
        if dkey not in day_scale:
            day_scale[dkey] = float(rng.lognormal(0, 0.18))
        s = day_scale[dkey]
        w = business_weight(lt)
        wsum = 10 * 1.0 + 6 * 0.15 + 8 * 0.03  # weights over a day
        pers_day = (5.2 if wd else 1.1) * GB * s
        temp_day = (30.0 if wd else 6.0) * GB * s
        pers = pers_day * w / wsum + rng.normal(0, 0.02) * GB + 0.04 * GB  # + log trickle
        temp = temp_day * w / wsum * float(rng.uniform(0.8, 1.2))
        used += int(pers)
        if temp > 0:
            tdir = "/data/scratch" if lt >= DEPLOY else "/data/tmp"
            nfiles = max(1, int(temp / (24e6)))
            tmp_buckets.append([t, tdir, int(temp), nfiles])
            used += int(temp)
        # nightly cleanup at 02:05 local (between the 02:00 and 03:00 samples)
        if lt.hour == 2:
            run_at = lt.replace(minute=5, second=int(rng.integers(0, 50)))
            cutoff = run_at - timedelta(hours=24)
            keep, freed, nf = [], 0, 0
            for b in tmp_buckets:
                if b[1] == "/data/tmp" and b[0] < cutoff:
                    freed += b[2]; nf += b[3]
                else:
                    keep.append(b)
            tmp_buckets = keep
            used -= freed
            dur = 3 + nf // 400
            if i < 0:
                continue
            log.append(f"{run_at.isoformat()} cleanup[{int(rng.integers(20000, 60000))}]: "
                       f"dir=/data/tmp age>24h removed={nf} files freed={freed/1024**3:.1f}G "
                       f"took={dur}s exit=0")
        if t + timedelta(minutes=30) == MANUAL:
            used -= MANUAL_BYTES
        avail = SIZE - RESERVED - used
        if i < 0:
            continue
        rows.append(((t + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"), "/data", SIZE, used, avail))

    # sample hours where the exporter failed (realistic gaps)
    drop = set(rng.choice(np.arange(50, HOURS - 50), size=23, replace=False).tolist())
    with open(os.path.join(OUT, "metrics", "disk_usage.csv"), "w") as f:
        f.write("ts,mount,size_bytes,used_bytes,avail_bytes\n")
        for i, r in enumerate(rows):
            if i in drop:
                continue
            f.write(",".join(str(x) for x in r) + "\n")
    with open(os.path.join(OUT, "logs", "cleanup.log"), "w") as f:
        f.write("\n".join(log) + "\n")

    W = lambda p, s, mode=None: (open(os.path.join(OUT, p), "w").write(s),
                                 mode and os.chmod(os.path.join(OUT, p), mode))
    W("README.md", """# ingest-01 storage

Host `ingest-01` runs the ingest service (as user `ingest`) and writes everything to the
`/data` volume (2 TB, ext4). Hourly `df` samples for `/data` are exported to
`metrics/disk_usage.csv` (UTC timestamps, bytes). A few hourly samples are missing
when the exporter restarted.

- `ops/` - service environment file and the nightly cleanup script (cron, 02:05 local, America/Chicago)
- `logs/cleanup.log` - output of the cleanup cron job
- `monitoring/forecast.py` - capacity forecast used by the weekly ops report
- `CHANGELOG.md` - ops changes on this host

Ops wants to know how long `/data` has before it is full.
""")
    W("CHANGELOG.md", """# Changelog (ingest-01)

## 2026-12-07
- Ingest 4.12 deployed. Intermediate chunk files now go to `SCRATCH_DIR` (`/data/scratch`)
  so scratch usage can be tracked separately from the old shared tmp area.

## 2026-11-02
- Raised exporter interval back to 1 h after the October test.

## 2026-10-14
- Rotated service logs to 14 days.

## 2026-09-03
- Ingest 4.9 deployed (no storage changes).
""")
    W("ops/ingest.env", """# environment for ingest.service (systemd EnvironmentFile)
INGEST_USER=ingest
DATA_ROOT=/data
SCRATCH_DIR=/data/scratch
ARCHIVE_DIR=/data/archive
LOG_DIR=/data/log
MAX_WORKERS=12
""")
    W("ops/cleanup.sh", """#!/bin/sh
# Nightly scratch cleanup. Installed in /etc/cron.d/ingest-cleanup:
#   5 2 * * * root /opt/ingest/ops/cleanup.sh >> /var/log/ingest-cleanup.log 2>&1
set -u
TMP_DIR="${TMP_DIR:-/data/tmp}"
before=$(du -sb "$TMP_DIR" 2>/dev/null | cut -f1)
start=$(date +%s)
n=$(find "$TMP_DIR" -type f -mmin +1440 -print -delete 2>/dev/null | wc -l)
after=$(du -sb "$TMP_DIR" 2>/dev/null | cut -f1)
freed=$(( ${before:-0} - ${after:-0} ))
echo "$(date -Iseconds) cleanup[$$]: dir=$TMP_DIR age>24h removed=$n files" \\
     "freed=$(numfmt --to=iec --format=%.1f $freed) took=$(( $(date +%s) - start ))s exit=0"
exit 0
""", 0o755)
    W("monitoring/forecast.py", """#!/usr/bin/env python3
\"\"\"Capacity forecast for the weekly ops report.

Fits a straight line to used_bytes over the whole history and reports when the
volume reaches 100%.\"\"\"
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
""", 0o755)


if __name__ == "__main__":
    main()
