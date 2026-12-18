"""Recreate the dashboard history: each Tuesday 12:00 UTC the deployed pipeline
version computed the week that ended on Sunday. 1.3.0 = no bot filter,
1.4.0 (deployed 2026-11-18) = bot filter. Uses the fixture's own code."""
import importlib.util
import os
from datetime import date, timedelta

import pandas as pd


def load_wau_module(fixture):
    spec = importlib.util.spec_from_file_location("wau_fixture", os.path.join(fixture, "pipeline", "wau.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def write_reports(fixture):
    m = load_wau_module(fixture)
    import logging
    logging.disable(logging.WARNING)
    df = m.load_events(os.path.join(fixture, "raw"))
    logging.disable(logging.NOTSET)
    v13 = m.weekly_active_users(df).set_index("week_start")["wau"]
    v14 = m.weekly_active_users(m.exclude_bots(df)).set_index("week_start")["wau"]
    rows = []
    for k in range(11):
        ws = date(2026, 9, 28) + timedelta(days=7 * k)
        run = ws + timedelta(days=8)
        ver = "1.4.0" if run > date(2026, 11, 18) else "1.3.0"
        val = int((v14 if ver == "1.4.0" else v13)[ws])
        rows.append((ws.isoformat(), val, ver, f"{run.isoformat()}T12:00:00Z"))
    pd.DataFrame(rows, columns=["week_start", "wau", "pipeline_version", "run_at"]).to_csv(
        os.path.join(fixture, "reports", "wau_weekly.csv"), index=False)
