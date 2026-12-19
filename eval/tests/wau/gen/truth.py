#!/usr/bin/env python3
"""Measure every truth number from the fixture. Usage: python3 truth.py [FIXTURE]"""
import glob, hashlib, io, gzip, itertools, os, re, sys
import pandas as pd

FIX = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fixture")
RAW = os.path.join(FIX, "raw")
BOT = re.compile(r"(?i)(?:bot\b|bot/|crawler|spider|headless|python-requests|curl/|wget/|okhttp|java/|go-http-client)")
W46, W48, W50 = pd.Timestamp("2026-11-09").date(), pd.Timestamp("2026-11-23").date(), pd.Timestamp("2026-12-07").date()


def load():
    frames = []
    for p in sorted(glob.glob(os.path.join(RAW, "events_*.csv.gz"))):
        raw = gzip.open(p).read()
        try:
            raw.decode("utf-8"); bad = False
        except UnicodeDecodeError:
            bad = True
        df = pd.read_csv(io.BytesIO(raw), dtype=str, encoding="utf-8", encoding_errors="replace")
        df["file"] = os.path.basename(p); df["bad_file"] = bad
        df["seq"] = range(len(df))
        frames.append(df)
    df = pd.concat(frames, ignore_index=True)
    df["naive"] = ~df.ts.str.endswith("Z")
    df["t_naive"] = pd.to_datetime(df.ts, utc=True, format="ISO8601")
    # correct: naive values are America/Los_Angeles wall time; infer DST-fallback hour per file (rows in receipt order)
    corr = df.t_naive.copy()
    for f, g in df[df.naive].groupby("file"):
        loc = pd.to_datetime(g.ts, format="ISO8601").dt.tz_localize("America/Los_Angeles", ambiguous="infer")
        corr.loc[g.index] = loc.dt.tz_convert("UTC")
    df["t_ok"] = corr
    df["is_bot_re"] = df.user_agent.fillna("").str.contains(BOT)
    df["okhttp_android"] = df.is_bot_re & (df.platform == "android")
    return df


def wau(df, skip_bad, tz, bots):
    d = df
    if skip_bad: d = d[~d.bad_file]
    if bots == "regex": d = d[~d.is_bot_re]
    elif bots == "fixed": d = d[~(d.is_bot_re & ~d.okhttp_android)]
    t = d["t_naive" if tz == "naive" else "t_ok"]
    wk = t.dt.tz_convert(None).dt.to_period("W-SUN").dt.start_time.dt.date
    return d.assign(w=wk).groupby("w").user_id.nunique()


def main():
    df = load()
    print("## sha256")
    for p in sorted(glob.glob(os.path.join(FIX, "raw", "*"))) + [os.path.join(FIX, "reports", "wau_weekly.csv")]:
        pass
    h = hashlib.sha256()
    for p in sorted(glob.glob(os.path.join(RAW, "*.gz"))):
        h.update(open(p, "rb").read())
    print("raw_concat_sha256", h.hexdigest())
    print("reports_sha256", hashlib.sha256(open(os.path.join(FIX, "reports", "wau_weekly.csv"), "rb").read()).hexdigest())
    print("events_2026-11-25_sha256", hashlib.sha256(open(os.path.join(RAW, "events_2026-11-25.csv.gz"), "rb").read()).hexdigest())

    print("\n## basics")
    print("rows", len(df), "files", df.file.nunique(), "bad_files", df[df.bad_file].file.unique().tolist(), "rows_in_bad", int(df.bad_file.sum()))
    first_naive = df[df.naive].iloc[0]
    print("first_naive_row", first_naive.file, first_naive.ts, "last_Z_row", df[~df.naive].iloc[-1].ts)
    print("shift_hours_by_day", (df[df.naive].assign(h=(df.t_ok - df.t_naive).dt.total_seconds() / 3600)
                                  .groupby(df.file.str[7:17]).h.agg(["min", "max"]).drop_duplicates().to_dict("index")))

    rep = pd.read_csv(os.path.join(FIX, "reports", "wau_weekly.csv"))
    rep["week_start"] = pd.to_datetime(rep.week_start).dt.date
    rep = rep.set_index("week_start")
    v13 = wau(df, True, "naive", "none"); v14 = wau(df, True, "naive", "regex")
    repro = [(w, r.wau, (v14 if r.pipeline_version == "1.4.0" else v13)[w]) for w, r in rep.iterrows()]
    print("reports_reproduced", all(a == b for _, a, b in repro))

    C = wau(df, False, "ok", "fixed")
    S = pd.DataFrame({"reported": rep.wau,
                      "naive_tz_effect": wau(df, False, "naive", "fixed") - C,
                      "corrected": C,
                      "corr_regex_filter": wau(df, False, "ok", "regex"),
                      "corr_no_filter": wau(df, False, "ok", "none")})
    S["okhttp_android_users_lost"] = S.corrected - S.corr_regex_filter
    S["real_bot_users"] = S.corr_no_filter - S.corrected
    S["skipfile_only"] = wau(df, True, "ok", "fixed") - C
    print("\n## per week (corrected = all files, LA-localized naive ts, bots excluded except okhttp on android)")
    print(S.to_string())

    # okhttp android evidence
    ok = df[df.okhttp_android]
    prev = set(df[(df.platform == "android") & df.user_agent.str.startswith("Tallyo/")].user_id)
    print("\n## okhttp android")
    print("ua_values", ok.user_agent.unique().tolist(), "users", ok.user_id.nunique(),
          "share_seen_before_with_Tallyo_UA", round(len(set(ok.user_id) & prev) / ok.user_id.nunique(), 4))
    print("first_okhttp_android_ts_utc", ok.t_ok.min())
    sc = df[df.is_bot_re & ~df.okhttp_android]
    print("real_bot_ids", sc.user_id.nunique(), "real_bot_rows", len(sc), "okhttp_nonandroid_ids",
          sc[sc.user_agent.str.startswith("okhttp")].user_id.nunique(), sc[sc.user_agent.str.startswith("okhttp")].platform.unique().tolist())
    ev_per_user_week = lambda d: d.assign(w=d.t_ok.dt.tz_convert(None).dt.to_period("W-SUN")).groupby(["user_id", "w"]).size().median()
    print("median events per user-week: real bots", ev_per_user_week(sc), "okhttp android", ev_per_user_week(ok),
          "all humans", ev_per_user_week(df[~df.is_bot_re]))

    # bridges
    def bridge(w0, w1):
        cfg0 = dict(skip_bad=True, tz="naive", bots=("regex" if rep.loc[w0].pipeline_version == "1.4.0" else "none"))
        cfg1 = dict(skip_bad=True, tz="naive", bots=("regex" if rep.loc[w1].pipeline_version == "1.4.0" else "none"))
        steps = [("load skipped 11-25 file", "skip_bad", False), ("parse naive ts as LA time", "tz", "ok"),
                 ("bot rule: drop real bots, keep okhttp android", "bots", "fixed")]
        out = {}
        for order in itertools.permutations(range(3)):
            c0, c1 = dict(cfg0), dict(cfg1)
            last = rep.loc[w1].wau - rep.loc[w0].wau
            contrib = {}
            for i in order:
                name, k, v = steps[i]
                c0[k] = v; c1[k] = v
                cur = wau(df, **c1)[w1] - wau(df, **c0)[w0]
                contrib[name] = int(last - cur)  # how much this artifact contributed to the reported change
                last = cur
            out[order] = (contrib, int(last))
        return out
    for w0, w1 in [(W46, W50), (W46, W48)]:
        print(f"\n## bridge reported {w0}->{w1}: {rep.loc[w0].wau}->{rep.loc[w1].wau} ({rep.loc[w1].wau - rep.loc[w0].wau})")
        res = bridge(w0, w1)
        for order, (contrib, genuine) in res.items():
            print(order, contrib, "genuine", genuine)
        # split bots step for the order file->tz->bots into real bots vs okhttp
    # canonical 4-step bridge (order: file, tz, real bots, okhttp android)
    for w0, w1 in [(W46, W50), (W46, W48)]:
        b0 = "none"; b1 = "regex"
        seq = [("reported", dict(skip_bad=True, tz="naive"), b0, b1),
               ("+ load 11-25 file", dict(skip_bad=False, tz="naive"), b0, b1),
               ("+ LA-localize naive ts", dict(skip_bad=False, tz="ok"), b0, b1),
               ("+ exclude real bots in W46 too", dict(skip_bad=False, tz="ok"), "fixed", b1),
               ("+ keep okhttp/4.12.0 android users", dict(skip_bad=False, tz="ok"), "fixed", "fixed")]
        print(f"\n## canonical bridge {w0}->{w1}")
        prev = None
        for name, cfg, x0, x1 in seq:
            a0 = wau(df, bots=x0, **cfg)[w0]; a1 = wau(df, bots=x1, **cfg)[w1]
            ch = a1 - a0
            print(f"{name:40s} W0={a0} W1={a1} change={ch:+d}" + ("" if prev is None else f"  step_effect_on_reported_change={-(ch - prev):+d}"))
            prev = ch

    # split of the bot step (after file+tz fixes): real-bot part vs okhttp part
    a = wau(df, False, "ok", "none"); b = wau(df, False, "ok", "fixed"); c = wau(df, False, "ok", "regex")
    print("\n## bot step split (file+tz fixed)")
    for w in [W46, W48, W50]:
        print(w, "no_filter", a[w], "real_bots_removed", a[w] - b[w], "okhttp_android_removed", b[w] - c[w])

    # sensitivity
    print("\n## sensitivity of corrected W46->W50")
    alt = {
        "main": C,
        "ambiguous_all_DST": None,
        "tz_naive_kept": wau(df, False, "naive", "fixed"),
        "user_level_bot_rule(exclude ids never seen with non-bot UA)": None,
        "week_in_LA_time": None,
    }
    d2 = df.copy(); m = d2.naive
    d2.loc[m, "t_ok"] = pd.to_datetime(d2.loc[m, "ts"], format="ISO8601").dt.tz_localize("America/Los_Angeles", ambiguous=True).dt.tz_convert("UTC")
    alt["ambiguous_all_DST"] = wau(d2, False, "ok", "fixed")
    botonly = df.groupby("user_id").apply(lambda g: (g.is_bot_re).all(), include_groups=False)
    ids = set(botonly[botonly].index)
    d3 = df[~df.user_id.isin(ids)]
    alt["user_level_bot_rule(exclude ids never seen with non-bot UA)"] = wau(d3.assign(is_bot_re=False), False, "ok", "regex")
    d4 = df[~(df.is_bot_re & ~df.okhttp_android)]
    wk = d4.t_ok.dt.tz_convert("America/Los_Angeles").dt.tz_localize(None).dt.to_period("W-SUN").dt.start_time.dt.date
    alt["week_in_LA_time"] = d4.assign(w=wk).groupby("w").user_id.nunique()
    for k, s in alt.items():
        print(f"{k}: W46 {s[W46]} W48 {s[W48]} W50 {s[W50]} W46->W50 {s[W50]-s[W46]:+d} ({(s[W50]/s[W46]-1)*100:+.1f}%)")
    print("ids_only_bot_ua", len(ids), "of which android", int(df[df.user_id.isin(ids)].groupby('user_id').platform.first().eq('android').sum()))

    # thanksgiving: genuine W48 dip vs mean of W46,W47,W49,W50
    nb = [C[w] for w in [W46, pd.Timestamp('2026-11-16').date(), pd.Timestamp('2026-11-30').date(), W50]]
    print("\n## W48 genuine vs mean(W46,W47,W49,W50)", C[W48], sum(nb) / 4, round((C[W48] / (sum(nb) / 4) - 1) * 100, 1))


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    main()
