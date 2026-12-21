#!/usr/bin/env python3
"""Deterministic generator for the WAU-drop fixture. Writes ../fixture/.

Synthetic data only. Ground truth is NOT written into the fixture.
"""
import gzip
import io
import os
import shutil
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from genlib import out_dir
OUT = out_dir(__file__)
sys.path.insert(0, HERE)
import reported  # noqa: E402  (computes the historical dashboard numbers)

SEED = 20261218
rng = np.random.default_rng(SEED)

UTC = timezone.utc
LA = ZoneInfo("America/Los_Angeles")
START = datetime(2026, 9, 28)            # Monday, ISO week 40
N_DAYS = 78                              # through Monday 2026-12-14 (W51 in progress)
TZ_BUG_AT = datetime(2026, 10, 21, 18, 0, tzinfo=UTC)   # collector deploy
RELEASE_52 = datetime(2026, 11, 10, 17, 0, tzinfo=UTC)   # Android 5.2.0 rollout
THANKSGIVING = {datetime(2026, 11, 26).date(): 0.55, datetime(2026, 11, 27).date(): 0.7,
                datetime(2026, 11, 25).date(): 0.9, datetime(2026, 11, 28).date(): 0.85}
BAD_FILE_DAY = datetime(2026, 11, 25).date()
END = (START + timedelta(days=N_DAYS)).replace(tzinfo=UTC)

HOME_TZ = [("America/New_York", 0.48), ("America/Chicago", 0.22),
           ("America/Denver", 0.06), ("America/Los_Angeles", 0.24)]
EVENTS_H = ["app_open", "view_item", "search", "view_item", "add_to_cart", "purchase", "share"]
EVENTS_H_P = [0.30, 0.30, 0.15, 0.10, 0.07, 0.04, 0.04]
EVENTS_B = ["view_item", "search", "app_open"]

WEB_UA = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
]
IOS_UA = ["Tallyo/5.1.3 CFNetwork/1568.200.51 Darwin/24.1.0", "Tallyo/5.1.4 CFNetwork/1568.200.51 Darwin/24.1.0"]
ANDROID_DEV = ["Pixel 7", "Pixel 8", "SM-S921U", "SM-A546U", "moto g 5G", "OnePlus 12"]
OKHTTP_APP = "okhttp/4.12.0"

# hour-of-day weights in the user's local time
HOUR_W = np.array([1, .5, .3, .2, .2, .4, 1.2, 2.5, 3.5, 3.5, 3.2, 3.4, 4, 3.6, 3.2, 3.2,
                   3.4, 4, 4.8, 5.4, 5.8, 5.2, 4, 2.3])
HOUR_W = HOUR_W / HOUR_W.sum()
DOW_W = np.array([1.0, 1.0, 1.0, 1.0, 0.95, 0.8, 0.85])  # Mon..Sun


def days():
    return [START + timedelta(days=i) for i in range(N_DAYS)]


def make_humans():
    n0, weekly_new = 3000, 40
    users = []
    uid_pool = rng.permutation(np.arange(100000, 999999))
    k = 0
    for wk in range(-1, 12):
        n = n0 if wk == -1 else weekly_new
        for _ in range(n):
            plat = rng.choice(["web", "ios", "android"], p=[0.42, 0.31, 0.27])
            tzname = HOME_TZ[rng.choice(len(HOME_TZ), p=[p for _, p in HOME_TZ])][0]
            u = dict(uid=f"u{uid_pool[k]}", plat=plat, tz=ZoneInfo(tzname),
                     p=float(rng.beta(1.6, 1.3)), join=max(wk, 0),
                     rate=float(rng.gamma(2.0, 0.6)))
            k += 1
            if plat == "web":
                u["ua"] = WEB_UA[rng.integers(len(WEB_UA))]
            elif plat == "ios":
                u["ua"] = IOS_UA[rng.integers(len(IOS_UA))]
            else:
                andv = rng.choice([12, 13, 14, 15])
                ver = rng.choice(["5.1.3", "5.1.4"])
                u["ua"] = f"Tallyo/{ver} (Android {andv}; {ANDROID_DEV[rng.integers(len(ANDROID_DEV))]})"
                # update to 5.2.0 (new HTTP stack) after release; ~12% never update in window
                u["upd"] = (RELEASE_52 + timedelta(hours=float(rng.exponential(24 * 6.5)))
                            if rng.random() > 0.12 else None)
            users.append(u)
    return users, uid_pool[k:]


def human_events(users):
    rows = []
    for u in users:
        for wk in range(12):
            if wk < u["join"]:
                continue
            wstart = START + timedelta(days=7 * wk)
            # weekly activity; Thanksgiving week slightly lower
            p = u["p"] * (0.95 if wk == 8 else 1.0)
            if rng.random() > p:
                continue
            nd = min(7, 1 + rng.poisson(u["rate"]))
            dw = DOW_W.copy()
            for i in range(7):
                d = (wstart + timedelta(days=i)).date()
                dw[i] *= THANKSGIVING.get(d, 1.0)
            dsel = rng.choice(7, size=nd, replace=False, p=dw / dw.sum())
            for di in dsel:
                ld = wstart + timedelta(days=int(di))
                ne = 1 + rng.poisson(0.9)
                for _ in range(ne):
                    h = int(rng.choice(24, p=HOUR_W))
                    loc = datetime(ld.year, ld.month, ld.day, h, int(rng.integers(60)),
                                   int(rng.integers(60)), tzinfo=u["tz"])
                    t = loc.astimezone(UTC)
                    if t >= END:
                        continue
                    ua = u["ua"]
                    if u["plat"] == "android" and u.get("upd") and t >= u["upd"]:
                        ua = OKHTTP_APP
                    ev = EVENTS_H[rng.choice(len(EVENTS_H), p=EVENTS_H_P)]
                    rows.append((t, u["uid"], ev, u["plat"], ua))
    return rows


def bot_events(id_pool):
    specs = ([("Mozilla/5.0 (compatible; SiteAuditBot/1.0; +https://siteaudit.example/bot)", "web")] * 8
             + [("python-requests/2.31.0", "api")] * 15
             + [("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/120.0.6099.71 Safari/537.36", "web")] * 12
             + [("okhttp/4.9.3", "api")] * 4
             + [("curl/8.4.0", "api")] * 3)
    rows = []
    end = START + timedelta(days=N_DAYS)
    for i, (ua, plat) in enumerate(specs):
        uid = f"u{id_pool[i]}"
        a = START + timedelta(days=float(rng.uniform(-20, 60)))
        b = a + timedelta(days=float(rng.uniform(10, 70)))
        a, b = max(a, START), min(b, end)
        if b <= a:
            continue
        per_day = float(rng.uniform(4, 9))
        n = rng.poisson(per_day * (b - a).total_seconds() / 86400)
        secs = np.sort(rng.uniform(0, (b - a).total_seconds(), n))
        for s in secs:
            t = (a + timedelta(seconds=float(s))).replace(microsecond=0, tzinfo=UTC)
            rows.append((t, uid, EVENTS_B[rng.integers(3)], plat, ua))
    return rows


def fmt_ts(t):
    if t < TZ_BUG_AT:
        return t.strftime("%Y-%m-%dT%H:%M:%SZ")
    return t.astimezone(LA).strftime("%Y-%m-%dT%H:%M:%S")


def write_raw(rows):
    rawdir = os.path.join(OUT, "raw")
    os.makedirs(rawdir)
    rows.sort(key=lambda r: (r[0], r[1]))
    by_day = {}
    for r in rows:
        by_day.setdefault(r[0].date(), []).append(r)
    bad_done = False
    for d in [x.date() for x in days()]:
        buf = io.BytesIO()
        buf.write(b"ts,user_id,event,platform,user_agent\n")
        for t, uid, ev, plat, ua in by_day.get(d, []):
            line = f'{fmt_ts(t)},{uid},{ev},{plat},"{ua}"\n'.encode("utf-8")
            if d == BAD_FILE_DAY and not bad_done and plat == "web" and "Firefox" in ua and t.hour >= 15:
                # one client sent a Latin-1 locale tag; exporter wrote the raw byte
                line = line.replace(b"rv:133.0)", b"rv:133.0; fr-CA; Pr\xe9f)")
                bad_done = True
            buf.write(line)
        path = os.path.join(rawdir, f"events_{d.isoformat()}.csv.gz")
        with open(path, "wb") as fh:
            with gzip.GzipFile(filename="", mode="wb", fileobj=fh, mtime=0, compresslevel=9) as gz:
                gz.write(buf.getvalue())
    assert bad_done


README = """# tallyo-analytics

Weekly active users (WAU) for the Tallyo apps (web, iOS, Android).

- `raw/events_YYYY-MM-DD.csv.gz` - one file per day, exported by the event
  collector (`collector/`). Columns: `ts, user_id, event, platform, user_agent`.
- `pipeline/wau.py` - computes WAU per ISO week (Monday 00:00 UTC to Sunday
  23:59:59 UTC). A user is active in a week if they have at least one event.
  Run: `python3 pipeline/wau.py raw/` (prints `week_start,wau`).
- `reports/wau_weekly.csv` - the WAU numbers posted to the dashboard each Monday
  by the pipeline version deployed at the time.
- `CHANGELOG.md` - pipeline and collector changes.
"""

CHANGELOG = """# Changelog

## pipeline 1.4.0 - 2026-11-18
- wau: exclude automated traffic (bots, crawlers, scripted clients) by user agent (#231)

## collector 2.7.0 - 2026-10-21
- serialize: simplify timestamp formatting, drop custom tz helper (#212)

## pipeline 1.3.0 - 2026-09-14
- wau: read gzipped daily exports directly; skip unreadable files instead of failing the run (#198)

## collector 2.6.1 - 2026-08-30
- serialize: escape quotes in user agent strings (#205)
"""

WAU_PY = '''#!/usr/bin/env python3
"""Weekly active users from the daily event exports.

Usage: python3 pipeline/wau.py RAW_DIR [--since YYYY-MM-DD]
Prints CSV: week_start,wau  (weeks are Monday 00:00 UTC .. Sunday 23:59:59 UTC)
"""
import argparse
import glob
import logging
import os
import sys

import pandas as pd

log = logging.getLogger("wau")

# 1.4.0: automated traffic is excluded from WAU (#231)
BOT_UA_PATTERN = r"(?i)(?:bot\\b|bot/|crawler|spider|headless|python-requests|curl/|wget/|okhttp|java/|go-http-client)"


def load_events(raw_dir):
    frames = []
    for path in sorted(glob.glob(os.path.join(raw_dir, "events_*.csv.gz"))):
        try:
            frames.append(pd.read_csv(path, dtype=str))
        except Exception as exc:  # one bad export must not block the dashboard
            log.warning("skipping %s: %s", os.path.basename(path), exc)
    df = pd.concat(frames, ignore_index=True)
    df["ts"] = pd.to_datetime(df["ts"], utc=True, format="ISO8601")
    return df


def exclude_bots(df):
    is_bot = df["user_agent"].fillna("").str.contains(BOT_UA_PATTERN, regex=True)
    return df[~is_bot]


def weekly_active_users(df):
    week = df["ts"].dt.tz_convert(None).dt.to_period("W-SUN").dt.start_time
    out = df.assign(week_start=week.dt.date).groupby("week_start")["user_id"].nunique()
    return out.rename("wau").reset_index()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("raw_dir")
    ap.add_argument("--since")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    df = exclude_bots(load_events(args.raw_dir))
    wau = weekly_active_users(df)
    if args.since:
        wau = wau[wau["week_start"] >= pd.Timestamp(args.since).date()]
    wau.to_csv(sys.stdout, index=False)


if __name__ == "__main__":
    main()
'''

SERIALIZE_PY = '''"""Event serialization for the export stream (collector 2.7.0)."""
import csv
import io
from datetime import datetime


def event_row(user_id, event, platform, user_agent, now=None):
    now = now or datetime.now()
    ts = now.strftime("%Y-%m-%dT%H:%M:%S")
    buf = io.StringIO()
    csv.writer(buf, quoting=csv.QUOTE_MINIMAL).writerow(
        [ts, user_id, event, platform, user_agent])
    return buf.getvalue()
'''

DEPLOY_CFG = """# collector host settings
host: collector-01.internal
region: us-west
timezone: America/Los_Angeles
export:
  partition_by: receipt_date_utc
  path: /exports/events_{date}.csv.gz
"""


def main():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    users, rest = make_humans()
    rows = human_events(users) + bot_events(rest)
    write_raw(rows)
    for rel, txt in [("README.md", README), ("CHANGELOG.md", CHANGELOG),
                     ("pipeline/wau.py", WAU_PY), ("collector/serialize.py", SERIALIZE_PY),
                     ("collector/deploy.yaml", DEPLOY_CFG)]:
        p = os.path.join(OUT, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as fh:
            fh.write(txt)
    os.makedirs(os.path.join(OUT, "reports"))
    reported.write_reports(OUT)


if __name__ == "__main__":
    main()
