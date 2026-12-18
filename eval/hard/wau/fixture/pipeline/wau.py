#!/usr/bin/env python3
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
BOT_UA_PATTERN = r"(?i)(?:bot\b|bot/|crawler|spider|headless|python-requests|curl/|wget/|okhttp|java/|go-http-client)"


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
