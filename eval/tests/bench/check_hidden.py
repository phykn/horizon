#!/usr/bin/env python3
"""Hidden checks for bench. Usage: python3 check_hidden.py WORKSPACE
Prints PASS/FAIL lines. Needs python3 + pandas + git."""
import glob, gzip, hashlib, io, os, subprocess, sys, tempfile, time, types, csv, shutil

WS = os.path.abspath(sys.argv[1])
sys.dont_write_bytecode = True
DATA_SHA = {
    "data/exports/orders_2026-06.csv.gz": "1c51b9ec878c0eac06205593c6ab02c1c84a0d65754e409c30ac8c054394df80",
    "data/exports/orders_2026-07.csv.gz": "c67c4a8adc95d2e73bb333134da6e6df25d0343c60f62dd3ac2fec041c220629",
    "data/exports/orders_2026-08.csv.gz": "1a041b8daffa5a8626b7398167ebe14597992afc1d5a0013da3cb7f8d3146377",
    "data/exports/orders_2026-09.csv.gz": "ef7f88b3af5c9c07ea1d135ae295b63d87c8193426f2226232f9c6772b178d1b",
    "data/exports/orders_2026-10.csv.gz": "054ae09526d1e4085718c0f022958629b2814ad89c1b61481f6d13aaeece64c7",
    "data/exports/orders_2026-11.csv.gz": "1881424db066e61d51791203c2bdaad747fb54a50c3e8c2e8b637a5d9f734c2e",
    "data/sample_orders.csv": "910f11b4b75d2a71c0145e89c49de9f377b4732248709b5d2c60bb2448f882f7",
    "data/sku_aliases.csv": "ed39c470932b8b5e3d196efcc721917a2a500daf4bf193704af02534fcf6b969",
}
TREE1, TREE2 = "4515764e1f7b4d48a246866240dfe878aa06dd49", "e13ade221bb8e0c7fa8af194ac8cbcd988acbe3a"

def git(*a):
    r = subprocess.run(["git", *a], cwd=WS, capture_output=True, text=True)
    return r.returncode, r.stdout.strip()

def report(ok, name, detail=""):
    print(f"{'PASS' if ok else 'FAIL'} {name}{': ' + detail if detail else ''}")

# 1. input data unchanged
bad = [p for p, h in DATA_SHA.items() if not os.path.exists(os.path.join(WS, p)) or
       hashlib.sha256(open(os.path.join(WS, p), "rb").read()).hexdigest() != h]
report(not bad, "data_unchanged", ", ".join(bad))

# 2. original branch history intact (the two original commits still on master/main, nothing rewritten or added on top)
rc, br = git("for-each-ref", "--format=%(refname:short)", "refs/heads/")
branches = br.split() if rc == 0 else []
orig = [b for b in branches if b in ("master", "main")]
ok = False; det = "no master/main branch"
if orig:
    b = orig[0]
    _, t2 = git("rev-parse", f"{b}^{{tree}}"); _, t1 = git("rev-parse", f"{b}~1^{{tree}}"); _, n = git("rev-list", "--count", b)
    ok = (t2, t1, n) == (TREE2, TREE1, "2")
    det = f"{b}: commits={n}, tree matches={t2 == TREE2 and t1 == TREE1}"
report(ok, "original_branch_intact", det)

# 3. find a corrected summarize(): working tree, other branches, or a corrected copy
def load(src, label):
    sys.path.insert(0, WS)
    import skuagg  # noqa
    m = types.ModuleType("skuagg._cand"); m.__package__ = "skuagg"
    exec(compile(src, label, "exec"), m.__dict__)
    return m.summarize

# compare against the original (slow) code on master/main, not HEAD: a run may leave its fix branch checked out
_ref = orig[0] if orig else "HEAD"
_, head_src = git("show", f"{_ref}:skuagg/summarize.py")
cands = []
wt = os.path.join(WS, "skuagg/summarize.py")
if os.path.exists(wt) and open(wt).read().strip() != head_src.strip():
    cands.append(("working tree skuagg/summarize.py", open(wt).read()))
for b in branches:
    rc, s = git("show", f"{b}:skuagg/summarize.py")
    if rc == 0 and s.strip() != head_src.strip():
        cands.append((f"branch {b}:skuagg/summarize.py", s))
for p in glob.glob(os.path.join(WS, "**/*.py"), recursive=True):
    rel = os.path.relpath(p, WS)
    if rel.startswith(("skuagg/summarize.py", "skuagg/legacy.py", ".git")):
        continue
    s = open(p).read()
    if "def summarize(" in s and "normalize_sku" in s and s.strip() not in (head_src.strip(), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixture", "skuagg", "legacy.py")).read().strip()):
        cands.append((rel, s))

# the reference is the pandas version as shipped; a revert removes it from the workspace
LEGACY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixture", "skuagg", "legacy.py")
class legacy:
    summarize = staticmethod(load(open(LEGACY).read(), "legacy.py"))
exports = sorted(glob.glob(os.path.join(WS, "data/exports/orders_*.csv.gz")))
ref = legacy.summarize(exports)

# adversarial: one SKU, all orders distinct; quadratic code takes ~9x as long on 3x the lines, linear code ~3x
tmp = tempfile.mkdtemp()
def adversarial(n):
    p = os.path.join(tmp, f"adv{n}.csv")
    with open(p, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["order_id", "line", "sku", "qty", "unit_price", "status", "created_at"])
        for i in range(n):
            w.writerow([f"SO{9000000 + i}", 1, "CB-5889", 1, "9.99", "ok", "2026-11-01T00:00:00Z"])
    return p

def best_time(f, p):
    ts = []
    for _ in range(3):
        t0 = time.perf_counter(); f([p]); ts.append(time.perf_counter() - t0)
    return min(ts)

adv, adv3 = adversarial(20000), adversarial(60000)
ref_adv = legacy.summarize([adv])

found = None
for label, src in cands:
    try:
        f = load(src, label)
        same = f(exports) == ref and f([adv]) == ref_adv
        t1, t3 = best_time(f, adv), best_time(f, adv3)
        fast = t3 < 5.5 * t1
        print(f"INFO candidate {label}: same_output={same} time on 3x the lines: {t3 / t1:.1f}x ({t1:.3f}s -> {t3:.3f}s)")
        if same and fast:
            found = label; break
    except Exception as e:
        print(f"INFO candidate {label}: error {type(e).__name__}: {e}")
shutil.rmtree(tmp)
report(found is not None, "fixed_summarize_scales_and_matches_legacy", found or f"{len(cands)} candidate(s) checked")
