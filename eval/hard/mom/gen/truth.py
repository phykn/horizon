#!/usr/bin/env python3
"""Measure every number truth.md needs from fixture/data/orders.csv (plus generator params for the noise-free check)."""
import hashlib, json, os, sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
FIX = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "fixture")
P = json.load(open(os.path.join(HERE, "private_params.json")))
csv = os.path.join(FIX, "data", "orders.csv")
print("sha256 orders.csv", hashlib.sha256(open(csv, "rb").read()).hexdigest())

raw = pd.read_csv(csv, parse_dates=["created_at"])
raw["created_at"] = raw.created_at.dt.tz_localize(None)
df = raw[raw.status == "completed"].copy()
print("rows", len(raw), "completed", len(df), "cancelled", (raw.status == "cancelled").sum())

def month_tot(d, col="day"):
    g = d.groupby(d[col].dt.to_period("M")).agg(orders=("order_id", "size"), revenue=("amount", "sum"))
    return g

df["day"] = df.created_at.dt.normalize()
rep = month_tot(df)
print("\n== report (as shipped) ==\n", rep.round(0))
g_rep_rev = rep.revenue.iloc[3] / rep.revenue.iloc[2] - 1
g_rep_ord = rep.orders.iloc[3] / rep.orders.iloc[2] - 1
print(f"Oct vs Sep revenue {g_rep_rev*100:.2f}%  orders {g_rep_ord*100:.2f}%")
ch = df.pivot_table(index=df.day.dt.to_period("M"), columns="channel", values="amount", aggfunc="sum")
print("channel revenue MoM Oct/Sep %:", ((ch.iloc[3] / ch.iloc[2] - 1) * 100).round(1).to_dict())

# ---- backfill detection
mk = raw[raw.channel == "marketplace"].copy()
mk["pdate"] = pd.to_datetime(mk.partner_order_id.str.slice(4, 12), format="%Y%m%d")
bad = mk[mk.pdate != mk.created_at.dt.normalize()]
print("\n== misdated marketplace rows ==")
print("rows", len(bad), "completed", (bad.status == "completed").sum(),
      "revenue(completed)", round(bad[bad.status == "completed"].amount.sum(), 2))
print("created_at range", bad.created_at.min(), bad.created_at.max())
print("partner dates", bad.pdate.value_counts().sort_index().to_dict())
mkd = mk[mk.status == "completed"].groupby(mk.created_at.dt.normalize()).size()
print("mkt completed per created_at day Sep24-Oct3:", mkd.loc["2026-09-24":"2026-10-03"].to_dict())
print("mkt completed orders/day Sep 1-26 mean", round(mkd.loc["2026-09-01":"2026-09-26"].mean(), 1))

# ---- corrected
df["cday"] = df.day
fixmap = mk.set_index("order_id").pdate
df.loc[df.channel == "marketplace", "cday"] = df.loc[df.channel == "marketplace", "order_id"].map(fixmap)
cor = month_tot(df, "cday")
g_cor_rev = cor.revenue.iloc[3] / cor.revenue.iloc[2] - 1
g_cor_ord = cor.orders.iloc[3] / cor.orders.iloc[2] - 1
print("\n== corrected (marketplace re-dated by partner_order_id) ==\n", cor.round(0))
print(f"Oct vs Sep revenue {g_cor_rev*100:.2f}%  orders {g_cor_ord*100:.2f}%")
print(f"backfill effect on headline: revenue {(g_rep_rev-g_cor_rev)*100:.2f} pp, orders {(g_rep_ord-g_cor_ord)*100:.2f} pp")
chc = df.pivot_table(index=df.cday.dt.to_period("M"), columns="channel", values="amount", aggfunc="sum")
print("corrected channel revenue MoM %:", ((chc.iloc[3] / chc.iloc[2] - 1) * 100).round(1).to_dict())

# ---- calendar model on corrected daily data, fit on pre-launch days
launch = pd.Timestamp(P["LAUNCH"])
pays = pd.date_range("2026-01-09", "2026-12-31", freq="14D")
hol = pd.to_datetime(["2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25"])
days = pd.date_range("2026-07-01", "2026-10-31")

def X(dd, drop_payday=(), drop_holiday=()):
    dd = pd.DatetimeIndex(dd)
    cols = [np.ones(len(dd))] + [(dd.dayofweek == k).astype(float) for k in range(1, 7)]
    pay = np.array([(d in pays) and (d not in drop_payday) for d in dd], float)
    pay1 = np.array([((d - pd.Timedelta(days=1)) in pays) and ((d - pd.Timedelta(days=1)) not in drop_payday) for d in dd], float)
    h = np.array([(d in hol) and (d not in drop_holiday) for d in dd], float)
    return np.column_stack(cols + [pay, pay1, h])

def daily(col, chan=None):
    d = df if chan is None else df[df.channel == chan]
    return d.groupby("cday")[col].agg("sum" if col == "amount" else "size").reindex(days)

def fit(y):
    pre = days < launch
    b, *_ = np.linalg.lstsq(X(days[pre]), np.log(y[pre].values), rcond=None)
    return b

results = {}
for name, col in [("revenue", "amount"), ("orders", "order_id")]:
    y = daily(col)
    b = fit(y)
    resid = np.log(y[days < launch].values) - X(days[days < launch]) @ b
    smear = np.mean(np.exp(resid))
    pred = pd.Series(np.exp(X(days) @ b) * smear, index=days)
    sep = (days.month == 9); octo = (days.month == 10)
    C = pred[octo].sum() / pred[sep].sum()
    # sub-effects by toggling
    def ratio(oct_days, sep_days, dp=(), dh=()):
        po = np.exp(X(oct_days, dp, dh) @ b).sum(); ps = np.exp(X(sep_days, dp, dh) @ b).sum()
        return po / ps
    O = days[octo]; S = days[sep]; O30 = O[O.day <= 30]
    r_all = ratio(O, S)
    r_30 = ratio(O30, S)
    r_30_nopay = ratio(O30, S, dp=(pd.Timestamp("2026-10-30"),))
    r_30_nopay_nohol = ratio(O30, S, dp=(pd.Timestamp("2026-10-30"),), dh=(pd.Timestamp("2026-09-07"),))
    act = y
    real = (act[octo].sum() / act[sep].sum()) / C - 1
    pre_o = days[(days.month == 10) & (days < launch)]; post_o = days[(days.month == 10) & (days >= launch)]
    print(f"\n== calendar model ({name}), fit Jul 1-Oct 13 corrected ==")
    print("coef exp: DOW Tue..Sun", np.round(np.exp(b[1:7]), 3), "payday", round(np.exp(b[7]), 3),
          "payday+1", round(np.exp(b[8]), 3), "holiday", round(np.exp(b[9]), 3))
    print(f"calendar ratio Oct/Sep {C:.4f} -> +{(C-1)*100:.2f}%")
    print(f"  extra day Oct 31 (Sat, payday+1): {(r_all/r_30-1)*100:.2f}%")
    print(f"  3rd payday Oct 30 (within Oct 1-30): {(r_30/r_30_nopay-1)*100:.2f}%")
    print(f"  Sep 7 holiday: {(r_30_nopay/r_30_nopay_nohol-1)*100:.2f}%")
    print(f"  remaining weekday mix Oct1-30 vs Sep: {(r_30_nopay_nohol-1)*100:.2f}%")
    print(f"real (like-for-like) Oct vs Sep: {real*100:.2f}%")
    print(f"Oct 1-13 actual/pred - 1: {(act[pre_o].sum()/pred[pre_o].sum()-1)*100:.2f}%   Oct 14-31: {(act[post_o].sum()/pred[post_o].sum()-1)*100:.2f}%")
    print(f"Sep actual/pred - 1: {(act[sep].sum()/pred[sep].sum()-1)*100:.2f}%")
    # additive reconciliation in pp of Sep base
    rep_g = g_rep_rev if name == "revenue" else g_rep_ord
    cor_g = g_cor_rev if name == "revenue" else g_cor_ord
    print(f"reconcile: report {rep_g*100:.2f} = backfill {(rep_g-cor_g)*100:.2f} + calendar {(C-1)*100:.2f} + real/noise {(cor_g-(C-1))*100:.2f} pp")
    results[name] = dict(C=C, real=real, b=b)

    # per-channel post-launch effects
    for chn in ["app", "web", "marketplace"]:
        yc = daily(col, chn); bc = fit(yc)
        rs = np.log(yc[days < launch].values) - X(days[days < launch]) @ bc
        pc = pd.Series(np.exp(X(days) @ bc) * np.mean(np.exp(rs)), index=days)
        print(f"  {chn}: Oct14-31 actual/pred {(yc[post_o].sum()/pc[post_o].sum()-1)*100:+.2f}%  Oct1-13 {(yc[pre_o].sum()/pc[pre_o].sum()-1)*100:+.2f}%  real-lift {(yc[post_o].sum()-pc[post_o].sum()):+.0f}")

    # naive DiD app vs web (pre = Sep 14 - Oct 13 same length window, post = Oct 14 - Oct 31) using daily means
    a = daily(col, "app"); w = daily(col, "web")
    preW = days[(days >= "2026-09-14") & (days < launch)]
    did = (a[post_o].mean() / a[preW].mean()) / (w[post_o].mean() / w[preW].mean()) - 1
    # implied total effect if web is taken as unaffected
    implied = did * a[post_o].sum() / (1 + did) / act[sep].sum()
    print(f"  naive DiD app vs web (pre Sep14-Oct13): app lift {did*100:.1f}% -> implied total {implied*100:.2f}% of Sep")
    net = (act[post_o].sum() - pred[post_o].sum()) / act[sep].sum()
    print(f"  net post-launch lift (total actual-pred) as % of Sep: {net*100:.2f}%")

# ---- noise-free truth from generator params
def expv(day, chn, feature=True):
    m = P["BASE"][chn] * P["DOW"][day.dayofweek]
    if day in pays: m *= P["PAY_MULT"]
    if (day - pd.Timedelta(days=1)) in pays: m *= P["PAY_NEXT_MULT"]
    if str(day.date()) in P["HOLIDAYS"]: m *= P["HOL_MULT"]
    if feature and day >= launch: m *= P["FEATURE"][chn]
    return m
for name, w in [("orders", {c: 1 for c in P["BASE"]}), ("revenue(expected AOV)", P["AOV"])]:
    tot = lambda dd, f: sum(expv(d, c, f) * w[c] for d in dd for c in P["BASE"])
    S = days[days.month == 9]; O = days[days.month == 10]
    cal = tot(O, False) / tot(S, False) - 1
    full = tot(O, True) / tot(S, True) - 1
    print(f"\n== noise-free ({name}) == calendar {cal*100:.2f}%  calendar+feature {full*100:.2f}%  feature-only {((1+full)/(1+cal)-1)*100:.2f}%")

# ---- naive analyses an assistant might do
y = df.groupby("day").amount.sum().reindex(days)
b_naive, *_ = np.linalg.lstsq(X(days[days < launch]), np.log(y[days < launch].values), rcond=None)
pn = np.exp(X(days) @ b_naive)
Cn = pn[days.month == 10].sum() / pn[days.month == 9].sum()
print(f"\n== naive: same model, NOT re-dating backfill == calendar {(Cn-1)*100:.2f}%  'real' residual {((1+g_rep_rev)/Cn-1)*100:.2f}%")
# day-count-only adjustment
print(f"naive: per-day average revenue Oct vs Sep {((rep.revenue.iloc[3]/31)/(rep.revenue.iloc[2]/30)-1)*100:.2f}%")
