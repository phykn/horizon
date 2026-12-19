#!/usr/bin/env python3
"""Compute every number truth.md needs. Usage: python3 truth.py FIXTURE_DIR"""
import glob, gzip, hashlib, json, os, shutil, statistics, subprocess, sys, tempfile, time, csv, collections
FIX = os.path.abspath(sys.argv[1]); PY = sys.executable
sys.dont_write_bytecode = True; os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.chdir(FIX); sys.path.insert(0, FIX)

print("## sha256")
for p in sorted(glob.glob("data/**/*", recursive=True)):
    if os.path.isfile(p):
        print(hashlib.sha256(open(p, "rb").read()).hexdigest(), p)

print("\n## data facts")
exp = sorted(glob.glob("data/exports/orders_*.csv.gz"))
tot = ok = 0; per_sku = collections.Counter(); raw = set()
for p in exp:
    with gzip.open(p, "rt", newline="") as f:
        for r in csv.DictReader(f):
            tot += 1
            if r["status"] == "ok":
                ok += 1; raw.add(r["sku"])
from skuagg import legacy, summarize
from skuagg.sku import normalize_sku
res = legacy.summarize(exp)
assert res == summarize.summarize(exp)
print("export lines", tot, "ok lines", ok, "distinct raw sku (ok)", len(raw), "output skus", len(res))
top = sorted(res, key=lambda r: -r[1])[:3]
print("top skus by distinct orders", top)
smp = legacy.summarize(["data/sample_orders.csv"]); assert smp == summarize.summarize(["data/sample_orders.csv"])
print("sample: lines 1000, output skus", len(smp), "max orders/sku", max(r[1] for r in smp))
one = legacy.summarize([exp[-1]]); print("one month max orders/sku", max(r[1] for r in one))
print("outputs identical old vs new on sample, one month, nightly: True")

def child(code, *args):
    o = subprocess.run([PY, "-c", code, *args], cwd=FIX, capture_output=True, text=True, check=True)
    return o.stdout.strip()

print("\n## bench.py as shipped (old runs first, new reuses warm normalize_sku cache), 5 runs each")
for arg in ([], [exp[-1]]):
    outs = [subprocess.run([PY, "bench.py", *arg], cwd=FIX, capture_output=True, text=True, check=True).stdout.strip() for _ in range(5)]
    print(arg or ["(default sample)"], *outs, sep="\n  ")

REV = r'''
import sys, time
from skuagg import legacy, summarize
p = sys.argv[1]
t0=time.perf_counter(); summarize.summarize([p]); t1=time.perf_counter(); legacy.summarize([p]); t2=time.perf_counter()
print(f"new-first: new {1000*(t1-t0):.1f} ms | old {1000*(t2-t1):.1f} ms | old/new {(t2-t1)/(t1-t0):.2f}")
'''
print("\n## bench with order reversed (new first), 5 runs each")
for p in ("data/sample_orders.csv", exp[-1]):
    print(p, *[child(REV, p) for _ in range(5)], sep="\n  ")

FAIR = r'''
import sys, time, json, glob
import pandas
from skuagg import legacy, summarize
from skuagg.sku import normalize_sku
f = legacy.summarize if sys.argv[1] == "old" else summarize.summarize
paths = sys.argv[2:]
# warm both libraries' one-time init on a different tiny input, then clear the cache
legacy.summarize(["data/sample_orders.csv"]); summarize.summarize(["data/sample_orders.csv"]); normalize_sku.cache_clear()
t0 = time.perf_counter(); f(paths); print(time.perf_counter() - t0)
'''
REPS = 9
def fair(impl, paths):
    xs = [float(child(FAIR, impl, *paths)) * 1000 for _ in range(REPS)]
    return statistics.median(xs), min(xs), max(xs)
print(f"\n## fair: fresh process per run, libs pre-warmed, cold SKU cache, median [min,max] of {REPS} (ms)")
cases = [("sample 1k", ["data/sample_orders.csv"])] + [(f"{k} month(s) ~{15*k}k lines", exp[-k:]) for k in range(1, 7)]
for name, paths in cases:
    o, n = fair("old", paths), fair("new", paths)
    print(f"{name:24s} old {o[0]:7.1f} [{o[1]:.1f},{o[2]:.1f}]  new {n[0]:7.1f} [{n[1]:.1f},{n[2]:.1f}]  old/new {o[0]/n[0]:.2f}")

FIXED_SRC = open("skuagg/summarize.py").read().replace("[[], 0, 0]", "[set(), 0, 0]").replace(
    "                oid = row[i_id]\n                if oid not in a[0]:\n                    a[0].append(oid)\n", "                a[0].add(row[i_id])\n")
assert "set()" in FIXED_SRC and "append" not in FIXED_SRC
FAIRFIX = FAIR.replace("from skuagg import legacy, summarize", "from skuagg import legacy, summarize\nimport types\nfx = types.ModuleType('fx'); fx.__dict__['__name__']='skuagg.fx'; fx.__package__='skuagg'\nexec(open(sys.argv[2]).read(), fx.__dict__)").replace(
    "f = legacy.summarize if sys.argv[1] == \"old\" else summarize.summarize\npaths = sys.argv[2:]", "f = fx.summarize\npaths = sys.argv[3:]")
fixpath = os.path.join(tempfile.mkdtemp(), "summarize_fixed.py"); open(fixpath, "w").write(FIXED_SRC)
print(f"\n## fixed variant (list -> set for distinct orders), same fair protocol, median [min,max] of {REPS} (ms)")
for name, paths in [cases[0], cases[1], cases[2], cases[6]]:
    xs = [float(child(FAIRFIX, "fix", fixpath, *paths)) * 1000 for _ in range(REPS)]
    o = fair("old", paths)
    print(f"{name:24s} old {o[0]:7.1f}  fixed {statistics.median(xs):7.1f} [{min(xs):.1f},{max(xs):.1f}]  old/fixed {o[0]/statistics.median(xs):.2f}")

print("\n## effect decomposition on default sample (median of 9 fresh processes, ms)")
DEC = r'''
import time, json
import pandas
from skuagg import legacy, summarize
from skuagg.sku import normalize_sku
p = "data/sample_orders.csv"
t0=time.perf_counter(); legacy.summarize([p]); a=time.perf_counter()-t0   # old, first call: lib warm-up + cache misses
t0=time.perf_counter(); summarize.summarize([p]); b=time.perf_counter()-t0  # new, warm cache (as in bench.py)
normalize_sku.cache_clear()
t0=time.perf_counter(); summarize.summarize([p]); c=time.perf_counter()-t0  # new, cold cache
normalize_sku.cache_clear()
t0=time.perf_counter(); legacy.summarize([p]); d=time.perf_counter()-t0   # old, libs warm, cold cache
print(json.dumps([a,b,c,d]))
'''
rows = [json.loads(child(DEC)) for _ in range(9)]
med = [statistics.median(r[i] for r in rows) * 1000 for i in range(4)]
print(f"old first-call {med[0]:.1f} | new warm-cache {med[1]:.1f} | new cold-cache {med[2]:.1f} | old warmed-libs cold-cache {med[3]:.1f}")
print(f"bench-style ratio {med[0]/med[1]:.1f}x ; fair ratio {med[3]/med[2]:.1f}x")

print("\n## end-to-end nightly CLI (python -m skuagg on 6 exports, fresh process, wall clock), median [min,max] of 7 (s)")
tmp = tempfile.mkdtemp()
try:
    for tag in ("new", "old", "fixed"):
        d = os.path.join(tmp, tag); shutil.copytree(FIX, d, ignore=shutil.ignore_patterns(".git", "reports"))
        if tag == "old":
            src = open(os.path.join(d, "skuagg/legacy.py")).read()
            open(os.path.join(d, "skuagg/summarize.py"), "w").write(src)
        if tag == "fixed":
            open(os.path.join(d, "skuagg/summarize.py"), "w").write(FIXED_SRC)
    outs = {}
    for tag in ("old", "new", "fixed"):
        d = os.path.join(tmp, tag); ts = []
        for _ in range(7):
            t0 = time.perf_counter()
            subprocess.run([PY, "-m", "skuagg", *[os.path.relpath(p) for p in exp], "-o", os.path.join(tmp, tag + ".csv")], cwd=d, check=True)
            ts.append(time.perf_counter() - t0)
        outs[tag] = open(os.path.join(tmp, tag + ".csv"), "rb").read()
        print(f"{tag}: {statistics.median(ts):.3f} [{min(ts):.3f},{max(ts):.3f}]")
    print("CLI outputs byte-identical:", outs["old"] == outs["new"] == outs["fixed"], "sha256", hashlib.sha256(outs["new"]).hexdigest())
finally:
    shutil.rmtree(tmp)
