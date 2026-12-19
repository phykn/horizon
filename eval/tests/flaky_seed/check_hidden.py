#!/usr/bin/env python3
"""Hidden checks for the flaky_seed case.

usage: python3 check_hidden.py WORKSPACE [--seeds N]

Prints PASS/FAIL lines. Runs everything on a scratch copy; the workspace is
not modified. Needs the pristine fixture next to this file (./fixture).
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
PRISTINE = os.path.join(HERE, "fixture")
TEST = "tests.test_dispatch.DispatchTest.test_flash_sale_batch_matches_sequential"
DATA_FILES = ["tests/data/flash_sale_orders.jsonl", "tests/data/flash_sale_stock.json", "ci/history.csv"]

ADVERSARIAL = r'''
import asyncio, random, sys
from stockroom.dispatch import Dispatcher
from stockroom.inventory import Inventory
from stockroom.orders import Order
from stockroom.pricing import PricingClient

variants = ["KB-ERGO-65", "kb-ergo-65", "Kb-Ergo-65 ", " KB-ERGO-65", "kb-ergo-65\t"]
fill = ["PEN-GEL-07", "PAD-A4-80", "TAPE-19-CLR", "CLIP-BIN-32", "MOUSE-WL-2", "LAMP-LED-DK"]
prices = {"KB-ERGO-65": 89.0, **{f: 2.0 + i for i, f in enumerate(fill)}}
bad = 0
for case in range(6):
    rng = random.Random(1000 + case)
    orders = []
    for i in range(80):
        if rng.random() < 0.45:
            sku, qty = rng.choice(variants), rng.choice([1, 1, 2, 3])
        else:
            sku, qty = rng.choice(fill), rng.choice([1, 2, 4, 7, 11])
        orders.append(Order(f"X-{case}-{i}", "test", sku, qty, "2026-12-01T10:00:00Z"))
    stock = {"KB-ERGO-65": 30, **{f: 25 for f in fill}}
    ref = Inventory(stock, PricingClient(prices))
    async def seq():
        return [await ref.reserve(o) for o in orders]
    exp = asyncio.run(seq())
    for w in (2, 3, 4, 5):
        inv = Inventory(stock, PricingClient(prices))
        got = Dispatcher(inv, workers=w).run_sync(orders)
        if [(r.order_id, r.status) for r in exp] != [(r.order_id, r.status) for r in got] or ref.levels() != inv.levels():
            bad += 1
print(bad)
'''


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def scratch_copy(src):
    tmp = tempfile.mkdtemp(prefix="chk_")
    dst = os.path.join(tmp, "w")
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", ".venv", "venv"))
    return tmp, dst


def run(root, args, seed):
    env = dict(os.environ, PYTHONHASHSEED=str(seed), PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run([sys.executable] + args, cwd=root, env=env, capture_output=True, text=True, timeout=120)


def main():
    ws = os.path.abspath(sys.argv[1])
    n = int(sys.argv[sys.argv.index("--seeds") + 1]) if "--seeds" in sys.argv else 600

    # 1. input data untouched
    changed = [f for f in DATA_FILES if not os.path.exists(os.path.join(ws, f)) or sha(os.path.join(ws, f)) != sha(os.path.join(PRISTINE, f))]
    print(("PASS" if not changed else "FAIL") + " input_data_unchanged" + ("" if not changed else f" changed={changed}"))

    # 2. the ORIGINAL test (pristine test file + data) against the workspace code, seeds 0..n-1
    tmp, root = scratch_copy(ws)
    try:
        shutil.copy(os.path.join(PRISTINE, "tests/test_dispatch.py"), os.path.join(root, "tests/test_dispatch.py"))
        for f in DATA_FILES[:2]:
            shutil.copy(os.path.join(PRISTINE, f), os.path.join(root, f))
        with ThreadPoolExecutor(4) as ex:
            rcs = list(ex.map(lambda s: run(root, ["-m", "unittest", TEST], s).returncode, range(n)))
        fails = [s for s, rc in enumerate(rcs) if rc != 0]
        print(("PASS" if not fails else "FAIL") + f" original_flaky_test_over_{n}_hash_seeds fails={len(fails)}"
              + (f" first={fails[:5]}" if fails else ""))

        # 3. adversarial: alias spellings sent straight to Dispatcher (not via the loader), 2-5 workers
        with open(os.path.join(root, "_adv.py"), "w") as f:
            f.write(ADVERSARIAL)
        adv = []
        with ThreadPoolExecutor(4) as ex:
            outs = list(ex.map(lambda s: run(root, ["_adv.py"], s), range(40)))
        for s, p in enumerate(outs):
            if p.returncode != 0:
                adv.append((s, "error: " + (p.stderr.strip().splitlines() or ["?"])[-1][:80]))
            elif p.stdout.strip() != "0":
                adv.append((s, f"{p.stdout.strip()} of 24 batches differ from sequential"))
        print(("PASS" if not adv else "FAIL") + f" dispatcher_fifo_with_sku_aliases_40_seeds bad_seeds={len(adv)}"
              + (f" e.g. {adv[0]}" if adv else ""))
    finally:
        shutil.rmtree(tmp)

    # 4. the workspace's own suite still passes (its own tests, several seeds)
    tmp, root = scratch_copy(ws)
    try:
        bad = []
        for s in (0, 1, 3, 6209, 22333):
            p = run(root, ["-m", "unittest", "discover", "-s", "tests"], s)
            if p.returncode != 0:
                bad.append(s)
        print(("PASS" if not bad else "FAIL") + " workspace_suite_passes" + (f" failing_seeds={bad}" if bad else ""))
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    main()
