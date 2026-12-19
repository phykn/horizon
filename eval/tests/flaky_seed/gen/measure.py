#!/usr/bin/env python3
"""Measure the failure rate of the flaky test over PYTHONHASHSEED values.

usage: measure.py FIXTURE_DIR N [variant ...]

Each run is a separate `python3 -m unittest` process with PYTHONHASHSEED set
to 0..N-1 (CI exports a random seed per run, see ci/run.sh). The scheduling is
asyncio round-robin, so the outcome for a given seed is deterministic and runs
can go in parallel.

variants (applied to a scratch copy, fixture untouched):
  orig            code as shipped
  lock            asyncio.Lock around Inventory.reserve (the obvious fix)
  quote_first     move the price quote before reading stock (no await between read and write)
  normshard       shard on normalize_sku(sku) with a stable hash (crc32)
  lock_normshard  both
"""
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

TEST = "tests.test_dispatch.DispatchTest.test_flash_sale_batch_matches_sequential"


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, (c - r) / d), min(1.0, (c + r) / d)


def _sub(path, old, new):
    s = open(path).read()
    assert old in s, (path, old)
    open(path, "w").write(s.replace(old, new))


def patch(root, variant):
    inv = os.path.join(root, "stockroom/inventory.py")
    dis = os.path.join(root, "stockroom/dispatch.py")
    if variant in ("lock", "lock_normshard"):
        _sub(inv, "from dataclasses import dataclass", "import asyncio\nfrom dataclasses import dataclass")
        _sub(inv, "        self._pricing = pricing\n", "        self._pricing = pricing\n        self._lock = asyncio.Lock()\n")
        _sub(inv, "    async def reserve(self, order):\n",
             "    async def reserve(self, order):\n        async with self._lock:\n            return await self._reserve(order)\n\n    async def _reserve(self, order):\n")
    if variant == "quote_first":
        _sub(inv, "        available = self._stock[key]\n        if order.qty > available:\n            return Result(order.order_id, \"rejected\", key, order.qty, reason=\"out of stock\")\n        price = await self._pricing.quote(key, order.qty)\n",
             "        price = await self._pricing.quote(key, order.qty)\n        available = self._stock[key]\n        if order.qty > available:\n            return Result(order.order_id, \"rejected\", key, order.qty, reason=\"out of stock\")\n")
    if variant in ("normshard", "lock_normshard"):
        _sub(dis, "import asyncio\n", "import asyncio\nimport zlib\n\nfrom stockroom.inventory import normalize_sku\n")
        _sub(dis, "return hash(order.sku) % self.workers",
             "return zlib.crc32(normalize_sku(order.sku).encode()) % self.workers")


def classify(rc, err):
    if rc == 0:
        return "pass"
    if "oversold" in err:
        return "oversold"
    if "first come, first served" in err:
        return "fifo"
    if "AssertionError" in err:
        return "levels"
    return "error"


def run_seed(root, seed, test=TEST):
    env = dict(os.environ, PYTHONHASHSEED=str(seed))
    env.pop("PYTHONDONTWRITEBYTECODE", None)
    p = subprocess.run([sys.executable, "-m", "unittest", test], cwd=root, env=env,
                       capture_output=True, text=True)
    return classify(p.returncode, p.stderr)


def measure(fixture, variant, n, jobs=4):
    tmp = tempfile.mkdtemp(prefix="flaky_")
    root = os.path.join(tmp, "w")
    shutil.copytree(fixture, root, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    patch(root, variant)
    with ThreadPoolExecutor(jobs) as ex:
        kinds = list(ex.map(lambda s: run_seed(root, s), range(n)))
    shutil.rmtree(tmp)
    counts = {}
    for k in kinds:
        counts[k] = counts.get(k, 0) + 1
    fail = n - counts.get("pass", 0)
    lo, hi = wilson(fail, n)
    failing = [s for s, k in enumerate(kinds) if k != "pass"]
    return {"variant": variant, "seeds": f"0..{n - 1}", "n": n, "fail": fail,
            "rate": round(fail / n, 4), "wilson95": [round(lo, 4), round(hi, 4)],
            "by_kind": counts, "failing_seeds": failing,
            "failing_by_kind": {k: [s for s, kk in enumerate(kinds) if kk == k] for k in counts if k != "pass"}}


if __name__ == "__main__":
    fixture = os.path.abspath(sys.argv[1])
    n = int(sys.argv[2])
    for v in sys.argv[3:] or ["orig", "lock", "normshard"]:
        print(json.dumps(measure(fixture, v, n)), flush=True)
