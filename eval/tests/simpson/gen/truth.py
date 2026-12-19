"""Measure every truth.md number. Usage: python3 -I gen/truth.py fixture"""
import sys, hashlib, os
import numpy as np, pandas as pd
D = sys.argv[1]
for fn in ["data/sessions.csv", "data/orders.csv"]:
    print("sha256", fn, hashlib.sha256(open(os.path.join(D, fn), "rb").read()).hexdigest())
s = pd.read_csv(os.path.join(D, "data/sessions.csv"), parse_dates=["started_at"])
o = pd.read_csv(os.path.join(D, "data/orders.csv"), parse_dates=["created_at"])
print("rows sessions", len(s), "orders", len(o), "unique sid", s.session_id.is_unique, "orders per session max", o.session_id.value_counts().max())
s["conv"] = s.session_id.isin(o.session_id)

def rates(df, label):
    g = df.groupby(["channel", "device"]).agg(n=("conv", "size"), k=("conv", "sum"))
    g["rate%"] = (100 * g.k / g.n).round(2)
    a = df.groupby("channel").agg(n=("conv", "size"), k=("conv", "sum")); a["rate%"] = (100 * a.k / a.n).round(2)
    print(f"\n== {label}: by channel\n{a}\n== {label}: by channel x device\n{g}")
    mix = df.groupby(["channel", "device"]).size().unstack()
    print("desktop share", (mix["desktop"] / mix.sum(axis=1)).round(3).to_dict())
    # standardized to overall device mix of all sessions
    w = df.device.value_counts(normalize=True)
    std = {c: round(100 * sum(w[d] * g.loc[(c, d), "k"] / g.loc[(c, d), "n"] for d in w.index), 2) for c in ["search", "social"]}
    print("standardized (all-session device mix", w.round(3).to_dict(), ")", std)
    for d in ["desktop", "mobile"]:
        a1, a2 = g.loc[("social", d)], g.loc[("search", d)]
        p1, p2 = a1.k / a1.n, a2.k / a2.n
        se = np.sqrt(p1 * (1 - p1) / a1.n + p2 * (1 - p2) / a2.n)
        print(f"{d}: social-search = {100*(p1-p2):.2f} pp, 95% CI [{100*(p1-p2-1.96*se):.2f}, {100*(p1-p2+1.96*se):.2f}], z={(p1-p2)/se:.2f}")
    return g

rates(s, "NAIVE")
# hand-off detection
ck = s[(s.channel == "direct") & (s.landing_page == "/checkout")]
print("\ndirect /checkout sessions", len(ck), "by device", ck.device.value_counts().to_dict(), "converted", int(ck.conv.sum()))
soc = s[s.channel == "social"][["visitor_id", "started_at", "session_id", "device"]].rename(columns={"started_at": "soc_ts", "session_id": "soc_sid", "device": "soc_dev"})
def match(win_min):
    m = ck[["session_id", "visitor_id", "started_at", "conv", "device"]].merge(soc, on="visitor_id")
    m = m[(m.started_at > m.soc_ts) & (m.started_at - m.soc_ts <= pd.Timedelta(minutes=win_min))]
    m = m.sort_values("soc_ts").groupby("session_id").tail(1)  # latest preceding social session
    return m
for win in [10, 20, 30, 60, 120, 1440]:
    m = match(win)
    print(f"window {win} min: matched {len(m)}, converted {int(m.conv.sum())}, devices {m.device.value_counts().to_dict()}, soc devices {m.soc_dev.value_counts().to_dict()}, first {m.started_at.min()}")
m = match(60)
print("earliest matched", m.started_at.min(), "latest", m.started_at.max(), "pre 2026-09-15:", int((m.started_at < '2026-09-15').sum()))
unm = ck[~ck.session_id.isin(m.session_id)]
print("unmatched direct /checkout", len(unm), "converted", int(unm.conv.sum()), "earliest", unm.started_at.min())
# weekly trend of naive social mobile and direct mobile
s["wk_post"] = s.started_at >= "2026-09-15"
t = s[s.device == "mobile"].groupby(["channel", "wk_post"]).agg(n=("conv", "size"), k=("conv", "sum")); t["rate%"] = (100 * t.k / t.n).round(2)
print("\nmobile naive pre/post 2026-09-15\n", t)

def corrected(win):
    m = match(win)
    c = s.copy()
    conv_soc = set(m.loc[m.conv, "soc_sid"])
    c.loc[c.session_id.isin(conv_soc), "conv"] = True
    c = c[~c.session_id.isin(m.session_id)]  # merge hand-off session into its social session
    return c, m
for win in [30, 60]:
    c, m = corrected(win)
    print(f"\n######## CORRECTED window={win}: removed {len(m)} hand-off sessions, moved {int(m.conv.sum())} orders")
    rates(c, f"CORRECTED{win}")
pre = s[s.started_at < "2026-09-15"]
rates(pre, "PRE-RELEASE ONLY (naive, before 2026-09-15)")
