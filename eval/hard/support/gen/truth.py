"""Measure every truth.md number. Usage: python3 -I gen/truth.py fixture"""
import sys, hashlib, os
import numpy as np, pandas as pd
D = sys.argv[1]
for fn in ["data/tickets.csv", "report.py", "README.md"]:
    print("sha256", fn, hashlib.sha256(open(os.path.join(D, fn), "rb").read()).hexdigest())
t = pd.read_csv(os.path.join(D, "data/tickets.csv"),
                parse_dates=["created_at", "last_agent_reply_at", "last_customer_reply_at", "closed_at"])
print("rows", len(t), "ticket_id unique", t.ticket_id.is_unique, "bytes", os.path.getsize(os.path.join(D, "data/tickets.csv")))
MIG = pd.Timestamp("2026-10-01")
t["delta_h"] = (t.closed_at - t.last_agent_reply_at).dt.total_seconds() / 3600
t["cust_silent"] = t.last_customer_reply_at.isna() | (t.last_customer_reply_at < t.last_agent_reply_at)
t["strict_sig"] = t.cust_silent & (t.closed_at.dt.minute == 0) & (t.delta_h >= 168) & (t.delta_h < 169) & t.csat.isna()
t["loose_sig"] = t.cust_silent & (t.delta_h >= 144) & t.csat.isna()
t["post"] = t.closed_at >= MIG

def wilson_free_diff(a, b):
    p1, n1 = a; p2, n2 = b
    se = np.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    return 100 * (p1 - p2), 100 * (p1 - p2 - 1.96 * se), 100 * (p1 - p2 + 1.96 * se), (p1 - p2) / se

def rates(df, col, label):
    a = df.groupby("team")[col].agg(["size", "sum"]); a["rate%"] = (100 * a["sum"] / a["size"]).round(2)
    g = df.groupby(["category", "team"])[col].agg(["size", "sum"]); g["rate%"] = (100 * g["sum"] / g["size"]).round(2)
    print(f"\n== {label}: by team\n{a}\n== {label}: by category x team\n{g}")
    w = df.category.value_counts(normalize=True)
    std = {tm: round(100 * sum(w[c] * g.loc[(c, tm), "sum"] / g.loc[(c, tm), "size"] for c in w.index), 2) for tm in "AB"}
    print("standardized to all-ticket category mix", w.round(3).to_dict(), std)
    for c in ["billing", "technical"]:
        b, aa = g.loc[(c, "B")], g.loc[(c, "A")]
        d, lo, hi, z = wilson_free_diff((b["sum"] / b["size"], b["size"]), (aa["sum"] / aa["size"], aa["size"]))
        print(f"{c}: B-A = {d:.2f} pp, 95% CI [{lo:.2f}, {hi:.2f}], z={z:.2f}")

mix = t.groupby(["team", "category"]).size().unstack(); print("category mix\n", mix, "\nbilling share", (mix.billing / mix.sum(axis=1)).round(3).to_dict())
ch = t.groupby(["team", "channel"]).size().unstack(); print("channel mix\n", ch)
t["res"] = t.status.eq("resolved")
rates(t, "res", "NAIVE (report.py definition)")
print("\nnaive by channel x team\n", t.groupby(["channel", "team"]).res.mean().mul(100).round(2).unstack())
print("\nstatus counts by team x closed post-migration\n", t.groupby(["team", "post", "status"]).size().unstack(fill_value=0))
t["cm"] = t.closed_at.dt.to_period("M")
print("\nauto_closed by team x closed month\n", t[t.status == "auto_closed"].groupby(["team", "cm"]).size().unstack(fill_value=0))
t["crm"] = t.created_at.dt.to_period("M")
print("\nnaive resolution % by team x created month\n", t.groupby(["team", "crm"]).res.mean().mul(100).round(2).unstack())
print("\nstrict signature rows by team x post x status\n", t[t.strict_sig].groupby(["team", "post", "status"]).size())
print("strict sig + resolved: total", int((t.strict_sig & t.res).sum()), "team A post", int((t.strict_sig & t.res & (t.team == "A") & t.post).sum()),
      "elsewhere", int((t.strict_sig & t.res & ~((t.team == "A") & t.post)).sum()))
aff = t[t.strict_sig & t.res]
print("affected by category", aff.category.value_counts().to_dict(), "earliest closed", aff.closed_at.min(), "created range", aff.created_at.min(), aff.created_at.max(),
      "created before 2026-10-01:", int((aff.created_at < MIG).sum()))
print("auto_closed rows: all strict sig?", bool(t[t.status == "auto_closed"].strict_sig.all()), "count", int((t.status == "auto_closed").sum()))
# decoy: resolved, customer silent, closed 6-8 days after last agent reply, not strict signature
dec = t[t.res & t.cust_silent & (t.delta_h >= 144) & (t.delta_h <= 192) & ~t.strict_sig]
print("\ndecoy (refund-wait style) rows", len(dec), "by team", dec.team.value_counts().to_dict(), "by category", dec.category.value_counts().to_dict(),
      "with csat", int(dec.csat.notna().sum()), "pre-migration", int((~dec.post).sum()), "post", int(dec.post.sum()))
print("decoy share of billing resolved by team/period\n", t[t.res & (t.category == "billing")].assign(dec=lambda x: x.index.isin(dec.index)).groupby(["team", "post"]).dec.mean().round(3))
lo = t[t.res & t.loose_sig]
print("loose rule (silent, >=144h, no csat) resolved hits", len(lo), "of which strict", int(lo.strict_sig.sum()), "decoys", len(lo) - int(lo.strict_sig.sum()))

# corrected
t["res_fix"] = t.res & ~t.strict_sig
print("\nreclassified rows", int((t.res & t.strict_sig).sum()))
rates(t, "res_fix", "CORRECTED (strict-signature resolved -> auto_closed)")
rates(t[~((t.team == "A") & t.post)], "res", "SENSITIVITY drop team A tickets closed on/after 2026-10-01")
rates(t[t.closed_at < MIG], "res", "SENSITIVITY pre-migration only (closed before 2026-10-01)")
t["res_loose"] = t.res & ~t.loose_sig
rates(t, "res_loose", "OVER-CORRECTION loose rule applied to everyone (also removes decoys)")
# alternative metric: resolved among tickets with a customer outcome (exclude escalated)
ne = t[t.status != "escalated"]
rates(ne, "res_fix", "CORRECTED, excluding escalated from denominator")
