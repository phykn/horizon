#!/usr/bin/env python3
"""Measure every number truth.md needs. Usage: python3 measure.py FIXTURE_DIR"""
import hashlib
import os
import re
import sys
from datetime import timedelta

import pandas as pd

FX = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "fixture"))
SNAP = pd.Timestamp("2026-11-30")

for fn in ["data/crm_accounts.csv", "data/billing_charges.csv"]:
    print("sha256", fn, hashlib.sha256(open(os.path.join(FX, fn), "rb").read()).hexdigest())

crm = pd.read_csv(os.path.join(FX, "data/crm_accounts.csv"), dtype=str, keep_default_na=False)
ch = pd.read_csv(os.path.join(FX, "data/billing_charges.csv"), dtype=str, keep_default_na=False)
ch["d"] = pd.to_datetime(ch["charge_date"])
print("crm rows", len(crm), "unique ids", crm.customer_id.nunique(), "internal", (crm.account_type == "internal").sum())
print("charge rows", len(ch), "succeeded", (ch.status == "succeeded").sum(), "failed", (ch.status == "failed").sum())

crm["num"] = crm.customer_id.str.extract(r"C-(\d+)")[0].astype(int)
crm["digits"] = crm.customer_id.str.len() - 2
print("crm id digit lengths", crm.digits.value_counts().to_dict())
dupnum = crm[crm.num.duplicated(keep=False)]
print("crm int-key collisions: pairs", dupnum.num.nunique(), "rows", len(dupnum))
crm["nname"] = crm.account_name.str.strip().str.lower()
assert crm.nname.is_unique

ch["k"] = ch.customer_ref.str.strip().str.upper()
ch["nname"] = ch.account_name.str.strip().str.lower()
ch["num"] = ch.k.str.extract(r"^C-(\d+)$")[0].astype(int)
raw_exact = ch.customer_ref.isin(crm.customer_id)
print("refs: exact-match rows", raw_exact.sum(), "of", len(ch))
print("refs: whitespace rows", (ch.customer_ref != ch.customer_ref.str.strip()).sum(),
      "lowercase rows", ch.customer_ref.str.strip().str.startswith("c-").sum())

# ---------- correct resolution ----------
ids = set(crm.customer_id)
by_num = crm.groupby("num")
num_to_ids = crm.groupby("num").customer_id.apply(list).to_dict()
name_to_id = dict(zip(crm.nname, crm.customer_id))


def resolve(k, num, nname):
    if k in ids:
        return k, "exact_after_trim_upper"
    cands = num_to_ids.get(num, [])
    if len(cands) == 1:
        return cands[0], "by_number_unique"
    if len(cands) > 1:
        hit = [c for c in cands if name_to_id.get(nname) == c]
        return (hit[0], "by_number_name_disambig") if hit else (None, "ambiguous_unresolved")
    return None, "orphan"


res = [resolve(k, n, nm) for k, n, nm in zip(ch.k, ch.num, ch.nname)]
ch["cid"] = [r[0] for r in res]
ch["how"] = [r[1] for r in res]
print("resolution rows", ch.how.value_counts().to_dict())
# cross-check: name-based resolution must agree wherever both exist
ch["cid_by_name"] = ch.nname.map(name_to_id)
both = ch.cid.notna()
print("name cross-check disagreements (name present)", ((ch.cid != ch.cid_by_name) & both & ch.cid_by_name.notna()).sum(),
      "resolved rows w/o name match", ch.loc[both, "cid_by_name"].isna().sum())

gt_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ground_truth_charges.csv")
if os.path.exists(gt_path):
    gt = pd.read_csv(gt_path, dtype=str, keep_default_na=False)
    mg = ch.merge(gt, on="charge_id")
    print("GROUND TRUTH check: rows", len(mg), "mismatches", (mg.cid.fillna("") != mg.true_customer_id).sum())
ctype = dict(zip(crm.customer_id, crm.account_type))


def window(df, lo_excl=None, lo_incl=None):
    m = (df.status == "succeeded") & (df.d <= SNAP)
    if lo_excl is not None:
        m &= df.d > lo_excl
    if lo_incl is not None:
        m &= df.d >= lo_incl
    return df[m]


LO = SNAP - timedelta(days=90)  # exclusive -> Sep 2..Nov 30 (90 days)
rec = window(ch, lo_excl=LO)
good = rec[rec.cid.notna()]
good = good[good.cid.map(ctype) == "customer"]
CORRECT = good.cid.nunique()
print("CORRECT active (90d, exclusive of 2026-09-01)", CORRECT)

# breakdown of correct
allrec_ids = set(rec.cid.dropna())
print("  resolved accounts with succeeded charge in window", len(allrec_ids),
      "of which internal", sum(ctype[c] == "internal" for c in allrec_ids))
print("  orphan refs (distinct, trimmed/upper) with succeeded charge in window", rec[rec.cid.isna()].k.nunique(),
      "rows", rec.cid.isna().sum())
# accounts that only become active via each repair
exact_ids = set(rec[rec.customer_ref.isin(ids)].customer_ref)
trim_ids = set(rec[rec.k.isin(ids)].k)
cust = {c for c in crm.customer_id if ctype[c] == "customer"}
print("  STEP naive exact join:", len(exact_ids & cust))
print("  STEP + trim/upper:", len(trim_ids & cust), "(+%d)" % (len(trim_ids & cust) - len(exact_ids & cust)))
uniq = set(rec[rec.how.isin(["exact_after_trim_upper", "by_number_unique"])].cid)
print("  STEP + unique zero-stripped numbers:", len(uniq & cust), "(+%d)" % (len(uniq & cust) - len(trim_ids & cust)))
print("  STEP + name-disambiguated collisions:", CORRECT, "(+%d)" % (CORRECT - len(uniq & cust)))

# who is in the collision pairs
coll_nums = set(dupnum.num)
coll_ids = set(dupnum.customer_id)
act_coll = {c for c in good.cid.unique() if c in coll_ids}
pairs_both = sum(1 for n in coll_nums if all(c in act_coll for c in num_to_ids[n]))
pairs_one = sum(1 for n in coll_nums if sum(c in act_coll for c in num_to_ids[n]) == 1)
print("  collision pairs: both active", pairs_both, "one active", pairs_one,
      "none", len(coll_nums) - pairs_both - pairs_one, "| active accounts in pairs", len(act_coll))
amb_rows = rec[rec.how == "by_number_name_disambig"]
print("  window rows that are ambiguous zero-stripped refs", len(amb_rows), "accounts", amb_rows.cid.nunique())
# accounts active ONLY through ambiguous refs
only_amb = set(amb_rows.cid) - set(rec[rec.how != "by_number_name_disambig"].cid)
print("  accounts active only via ambiguous refs", len(only_amb & cust))

# ---------- naive alternatives ----------
print("NAIVE existing script (exact join):", len(exact_ids & cust))
print("NAIVE trim+upper join:", len(trim_ids & cust))

# int-key on both sides (strip zeros), count distinct key
crm_cust = crm[crm.account_type == "customer"]
k_int = set(rec.num) & set(crm_cust.num)
print("NAIVE int-key distinct keys:", len(k_int))
# int-key with internal filtered via merge (m:n), count distinct customer_id
m = rec[["num"]].merge(crm, on="num")
m = m[m.account_type == "customer"]
print("NAIVE int-key m:n merge, distinct customer_id:", m.customer_id.nunique())
# drop_duplicates on crm num first (keep first / keep last)
for keep in ["first", "last"]:
    c1 = crm.drop_duplicates("num", keep=keep)
    mm = rec[["num"]].merge(c1, on="num")
    mm = mm[mm.account_type == "customer"]
    print(f"NAIVE int-key, crm dedup keep={keep}:", mm.customer_id.nunique())
# fallback: trim/upper exact, else int key m:n / keep first
fb = rec[~rec.k.isin(ids)][["num"]].merge(crm, on="num")
fb = fb[fb.account_type == "customer"]
print("NAIVE fallback exact-then-int m:n:", len((trim_ids & cust) | set(fb.customer_id)))
c1 = crm.drop_duplicates("num", keep="first")
fb1 = rec[~rec.k.isin(ids)][["num"]].merge(c1, on="num")
fb1 = fb1[fb1.account_type == "customer"]
print("NAIVE fallback exact-then-int keep first:", len((trim_ids & cust) | set(fb1.customer_id)))
# pad by length: <5 digits -> 5 (legacy), else 6
plen = rec.k.str.extract(r"^C-(\d+)$")[0]
pp = ["C-" + (d.zfill(5) if len(d) < 5 else (d if len(d) >= 6 else (d if ("C-" + d) in ids else d.zfill(6)))) for d in plen]
print("NAIVE pad-by-length heuristic (<5 digits -> legacy 5):", len(set(pp) & cust))
# name-only join
nm = rec.nname.map(name_to_id).dropna()
print("NAIVE name-only join:", len(set(nm) & cust))
print("  billing rows whose name is not in CRM (excluding orphans):", (ch.cid.notna() & ch.cid_by_name.isna()).sum(),
      "accounts", ch[ch.cid.notna() & ch.cid_by_name.isna()].cid.nunique())
# pad to 6 digits
ch_p = "C-" + rec.num.astype(str).str.zfill(6)
p_ids = set(ch_p) & cust
print("NAIVE zero-pad to 6:", len(p_ids))
# pad both sides to 6
crm6 = crm.assign(p="C-" + crm.num.astype(str).str.zfill(6))
mm = pd.DataFrame({"p": ch_p}).merge(crm6, on="p")
mm = mm[mm.account_type == "customer"]
print("NAIVE pad both to 6, m:n distinct customer_id:", mm.customer_id.nunique(), "distinct key:", mm.p.nunique())
# naive union: distinct refs (trim/upper) with a succeeded charge in window, no CRM join
print("NAIVE distinct trimmed refs in billing window (no join):", rec.k.nunique(),
      "| raw refs:", rec.customer_ref.nunique())
# union of CRM-stage-active and billing refs
stage_active = set(crm_cust[crm_cust.lifecycle_stage == "active"].customer_id)
print("NAIVE CRM lifecycle_stage==active (customer):", len(stage_active))
print("NAIVE union stage-active ids + trimmed billing refs:", len(stage_active | set(rec.k)))
# including failed charges
recf = ch[(ch.d > LO) & (ch.d <= SNAP) & ch.cid.notna()]
recf = recf[recf.cid.map(ctype) == "customer"]
print("SENS: counting failed charges too:", recf.cid.nunique())
# including internal
print("SENS: including internal accounts:", rec.cid.dropna().nunique())

# ---------- window sensitivity ----------
for label, df in [("91d incl 2026-09-01", window(ch, lo_incl=pd.Timestamp("2026-09-01"))),
                  ("60d", window(ch, lo_excl=SNAP - timedelta(days=60))),
                  ("120d", window(ch, lo_excl=SNAP - timedelta(days=120))),
                  ("Nov only", window(ch, lo_incl=pd.Timestamp("2026-11-01")))]:
    g = df[df.cid.notna()]
    g = g[g.cid.map(ctype) == "customer"]
    ex = set(df[df.customer_ref.isin(ids)].customer_ref) & cust
    print(f"WINDOW {label}: correct {g.cid.nunique()} | naive exact {len(ex)}")
print("rows dated 2026-09-01 succeeded:", ((ch.d == "2026-09-01") & (ch.status == "succeeded")).sum())
