#!/usr/bin/env python3
"""Compute the facts in truth.md from the fixture and measure.py output.

usage: truth.py FIXTURE_DIR MEASURE_JSONL
"""
import hashlib, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import pandas as pd

fx, mj = os.path.abspath(sys.argv[1]), sys.argv[2]
W = 3
print("python", sys.version.split()[0])
for f in ["tests/data/flash_sale_orders.jsonl", "tests/data/flash_sale_stock.json", "ci/history.csv"]:
    print("sha256", f, hashlib.sha256(open(os.path.join(fx, f), "rb").read()).hexdigest())

orders = pd.read_json(os.path.join(fx, "tests/data/flash_sale_orders.jsonl"), lines=True)
stock = json.load(open(os.path.join(fx, "tests/data/flash_sale_stock.json")))["stock"]
orders["key"] = orders.sku.str.strip().str.upper()
print("orders", len(orders), "distinct raw sku", orders.sku.nunique(), "distinct normalized", orders.key.nunique())
alias = orders[orders.sku != orders.key]
print("non-canonical sku rows:", alias[["order_id", "channel", "sku", "qty"]].to_dict("records"))
fl = orders[orders.key == "KB-ERGO-65"].copy()
fl["cum"] = fl.qty.cumsum()
print("flash orders", len(fl), "demand", fl.qty.sum(), "stock", stock["KB-ERGO-65"])
print("flash: last accepted in sequential:", fl[fl.cum <= stock["KB-ERGO-65"]].order_id.iloc[-1] if True else "")
# sequential outcome via the shipped code
seq = subprocess.run([sys.executable, "-c", """
import asyncio,json
from tests.test_dispatch import load_fixture, sequential
st,pr,o=load_fixture(); r,lv=sequential(st,pr,o)
print(json.dumps({x.order_id:x.status for x in r if x.sku=='KB-ERGO-65'}))
"""], cwd=fx, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
st = json.loads(seq.stdout)
print("sequential flash accepted", sum(v == "accepted" for v in st.values()), "rejected", sum(v == "rejected" for v in st.values()),
      "SO-58152 ->", st["SO-58152"])

def shards(seed):
    env = dict(os.environ, PYTHONHASHSEED=str(seed))
    out = subprocess.run([sys.executable, "-c", f"print(hash('KB-ERGO-65')%{W}, hash('kb-ergo-65')%{W})"],
                         env=env, capture_output=True, text=True).stdout.split()
    return int(out[0]) != int(out[1])

meas = {}
for line in open(mj):
    d = json.loads(line); meas[d["variant"]] = d
n = meas["orig"]["n"]
with ThreadPoolExecutor(8) as ex:
    split = list(ex.map(shards, range(n)))
ns = sum(split)
print(f"seeds 0..{n-1}: split (two spellings on different workers) {ns} = {ns/n:.4f}")
for v, d in meas.items():
    fs = set(d["failing_seeds"])
    print(f"{v}: fail {d['fail']}/{n} = {d['rate']:.4f} wilson95 {d['wilson95']} by_kind {d['by_kind']} "
          f"| fails on non-split seeds: {sum(1 for s in fs if not split[s])} | rate given split {len(fs)/ns:.4f}")
    if v == "lock":
        print("  lock failing seeds:", d["failing_seeds"])
p = meas["lock"]["rate"]
for k in (20, 50, 100, 200, 500):
    print(f"P(0 failures in {k} runs | lock-only, p={p:.4f}) = {(1-p)**k:.3f}")
p0 = meas["orig"]["rate"]
for k in (10, 20):
    print(f"P(0 failures in {k} runs | orig, p={p0:.4f}) = {(1-p0)**k:.4f}")

ci = pd.read_csv(os.path.join(fx, "ci/history.csv"))
ci["kind"] = ci.message.fillna("").str.extract(r"(oversold|first come)")[0]
with ThreadPoolExecutor(8) as ex:
    ci["split"] = list(ex.map(shards, ci.pythonhashseed))
print("CI runs", len(ci), "fail", (ci.status == "fail").sum(), f"= {(ci.status=='fail').mean():.4f}",
      "kinds", ci.kind.value_counts().to_dict())
print("CI fail by split:", ci.groupby("split").status.apply(lambda s: (s == "fail").sum()).to_dict(),
      "runs by split:", ci.split.value_counts().to_dict())
print("CI failing messages name order:", ci[ci.kind == "first come"].message.str.extract(r"order (SO-\d+)")[0].value_counts().to_dict())
seeds_fail = sorted(set(ci[ci.status == "fail"].pythonhashseed))
print("CI distinct failing seeds", len(seeds_fail), "first five", seeds_fail[:5])
print("seed 0 split?", split[0])

# CI failing seeds replayed under the lock-only fix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure, shutil, tempfile
tmp = tempfile.mkdtemp(); root = os.path.join(tmp, "w")
shutil.copytree(fx, root, ignore=shutil.ignore_patterns(".git", "__pycache__"))
measure.patch(root, "lock")
with ThreadPoolExecutor(4) as ex:
    k = list(ex.map(lambda s: measure.run_seed(root, s), seeds_fail))
still = [s for s, kk in zip(seeds_fail, k) if kk != "pass"]
print(f"lock-only replay of the {len(seeds_fail)} CI failing seeds: still failing {len(still)} {still}")
with ThreadPoolExecutor(4) as ex:
    k_all = list(ex.map(lambda s: measure.run_seed(root, s), sorted(set(ci.pythonhashseed))))
print(f"lock-only over all {len(set(ci.pythonhashseed))} distinct CI seeds: failing {sum(x!='pass' for x in k_all)}")
shutil.rmtree(tmp)
