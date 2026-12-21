#!/usr/bin/env python3
"""Deterministic generator for the flaky_seed fixture.

Writes ../fixture/ (or the directory given as argv[1]).
Synthetic data only. Seeded RNG. ci/history.csv is produced by actually
running the shipped test under each recorded PYTHONHASHSEED (asyncio
round-robin scheduling makes the outcome a pure function of the seed), so it
is deterministic for a given CPython version (str hash algorithm, asyncio).
Measured with CPython 3.13.
"""
import json
import os
import random
import shutil
import subprocess
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from genlib import out_dir
OUT = out_dir(__file__, sys.argv[1] if len(sys.argv) > 1 else None)
SEED = 20261218
FLASH_SKU = "KB-ERGO-65"


def w(rel, text):
    p = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", newline="\n") as f:
        f.write(textwrap.dedent(text).lstrip("\n"))


# ---------------------------------------------------------------- sources
README = """
# stockroom

Order reservation service for the office-supplies shop. Orders arrive from
three channels (`web`, `pos`, `marketplace`) and are reserved against stock by
a small pool of worker threads.

## Layout

- `stockroom/inventory.py` - stock levels and the `reserve()` operation
- `stockroom/dispatch.py` - fans orders out to worker threads
- `stockroom/pricing.py` - client for the pricing service (quotes per order)
- `stockroom/orders.py` - order model and JSONL loader
- `tests/` - unit tests (`unittest`, no extra packages)
- `tests/data/flash_sale_orders.jsonl` - a recorded batch from the last flash sale
- `ci/run.sh` - what CI runs on every push; `ci/history.csv` - recent CI runs

## Running tests

    make test

or directly:

    python3 -m unittest discover -s tests -v

Business rule: within one SKU, orders are served first come, first served
(submission order). When stock runs out, later orders are rejected.
"""

MAKEFILE = """
.PHONY: test
# fixed hash seed keeps local runs reproducible
test:
\tPYTHONHASHSEED=0 python3 -m unittest discover -s tests -v
"""

CI_RUN = """
#!/usr/bin/env bash
# CI entry point. The hash seed is printed so a failing run can be replayed.
set -euo pipefail
export PYTHONHASHSEED="${PYTHONHASHSEED:-$RANDOM}"
echo "PYTHONHASHSEED=${PYTHONHASHSEED}"
python3 -m unittest discover -s tests -v
"""

INIT = '''
"""stockroom: order reservation service."""
'''

ORDERS = '''
import json
from dataclasses import dataclass


@dataclass(frozen=True)
class Order:
    order_id: str
    channel: str
    sku: str
    qty: int
    submitted_at: str


def load_orders(path):
    """Load orders from a JSONL file, in file (submission) order."""
    orders = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            orders.append(Order(rec["order_id"], rec["channel"], rec["sku"],
                                int(rec["qty"]), rec["submitted_at"]))
    return orders
'''

PRICING = '''
import asyncio


class PricingClient:
    """Async client for the pricing service.

    A cache miss is a round trip to the service; `latency` is its simulated
    duration in seconds (0 still yields to the event loop, like real I/O).
    """

    def __init__(self, prices, latency=0.0):
        self._prices = dict(prices)
        self.latency = latency
        self._cache = {}

    async def quote(self, sku, qty):
        """Quote is cached per (sku, qty); only a cache miss goes to the service."""
        hit = self._cache.get((sku, qty))
        if hit is not None:
            return hit
        await asyncio.sleep(self.latency)
        total = self._price(sku, qty)
        self._cache[(sku, qty)] = total
        return total

    def _price(self, sku, qty):
        unit = self._prices[sku]
        total = unit * qty
        if qty >= 10:
            total = round(total * 0.95, 2)
        return round(total, 2)
'''

INVENTORY = '''
from dataclasses import dataclass


def normalize_sku(sku):
    """Canonical SKU key: channels differ in case and stray whitespace."""
    return sku.strip().upper()


@dataclass(frozen=True)
class Result:
    order_id: str
    status: str          # "accepted" | "rejected"
    sku: str             # normalized
    qty: int
    price: float = 0.0
    reason: str = ""


class Inventory:
    def __init__(self, stock, pricing):
        self._stock = {normalize_sku(k): int(v) for k, v in stock.items()}
        self._pricing = pricing

    def level(self, sku):
        return self._stock.get(normalize_sku(sku), 0)

    def levels(self):
        return dict(self._stock)

    async def reserve(self, order):
        key = normalize_sku(order.sku)
        if key not in self._stock:
            return Result(order.order_id, "rejected", key, order.qty, reason="unknown sku")
        available = self._stock[key]
        if order.qty > available:
            return Result(order.order_id, "rejected", key, order.qty, reason="out of stock")
        price = await self._pricing.quote(key, order.qty)
        self._stock[key] = available - order.qty
        return Result(order.order_id, "accepted", key, order.qty, price=price)
'''

DISPATCH = '''
import asyncio


class Dispatcher:
    """Reserve a batch of orders with a pool of async workers.

    Orders are sharded by SKU: every order for a given SKU goes to the same
    worker and is handled in submission order. Because each SKU is owned by
    exactly one worker, Inventory needs no locking and first-come-first-served
    holds per SKU.
    """

    def __init__(self, inventory, workers=3):
        self.inventory = inventory
        self.workers = workers

    def _shard(self, order):
        return hash(order.sku) % self.workers

    async def run(self, orders):
        queues = [[] for _ in range(self.workers)]
        for order in orders:
            queues[self._shard(order)].append(order)

        results = {}

        async def work(queue):
            for order in queue:
                results[order.order_id] = await self.inventory.reserve(order)

        await asyncio.gather(*(work(q) for q in queues))
        return [results[o.order_id] for o in orders]

    def run_sync(self, orders):
        return asyncio.run(self.run(orders))
'''

TEST_INVENTORY = '''
import asyncio
import unittest

from stockroom.inventory import Inventory, normalize_sku
from stockroom.orders import Order
from stockroom.pricing import PricingClient

PRICES = {"PEN-GEL-07": 1.2, "PAD-A4-80": 3.5}


def order(i, sku, qty):
    return Order(f"T{i}", "web", sku, qty, "2026-11-28T09:00:00Z")


class InventoryTest(unittest.TestCase):
    def setUp(self):
        self.inv = Inventory({"PEN-GEL-07": 5, "PAD-A4-80": 2}, PricingClient(PRICES))

    def test_normalize(self):
        self.assertEqual(normalize_sku(" pen-gel-07 "), "PEN-GEL-07")

    def test_accept_and_decrement(self):
        r = asyncio.run(self.inv.reserve(order(1, "PEN-GEL-07", 3)))
        self.assertEqual(r.status, "accepted")
        self.assertAlmostEqual(r.price, 3.6)
        self.assertEqual(self.inv.level("PEN-GEL-07"), 2)

    def test_reject_when_short(self):
        r = asyncio.run(self.inv.reserve(order(2, "PAD-A4-80", 3)))
        self.assertEqual(r.status, "rejected")
        self.assertEqual(r.reason, "out of stock")
        self.assertEqual(self.inv.level("PAD-A4-80"), 2)

    def test_unknown_sku(self):
        r = asyncio.run(self.inv.reserve(order(3, "NOPE-1", 1)))
        self.assertEqual(r.reason, "unknown sku")

    def test_channel_casing(self):
        r = asyncio.run(self.inv.reserve(order(4, "pad-a4-80 ", 1)))
        self.assertEqual(r.status, "accepted")
        self.assertEqual(self.inv.level("PAD-A4-80"), 1)
'''

TEST_PRICING = '''
import asyncio
import unittest

from stockroom.pricing import PricingClient


class PricingTest(unittest.TestCase):
    def test_unit_price(self):
        self.assertEqual(asyncio.run(PricingClient({"A": 2.5}).quote("A", 2)), 5.0)

    def test_bulk_discount(self):
        self.assertEqual(asyncio.run(PricingClient({"A": 2.0}).quote("A", 10)), 19.0)
'''

TEST_DISPATCH = '''
import asyncio
import json
import os
import unittest

from stockroom.dispatch import Dispatcher
from stockroom.inventory import Inventory, normalize_sku
from stockroom.orders import load_orders
from stockroom.pricing import PricingClient

DATA = os.path.join(os.path.dirname(__file__), "data")


def load_fixture():
    with open(os.path.join(DATA, "flash_sale_stock.json")) as f:
        cfg = json.load(f)
    return cfg["stock"], cfg["prices"], load_orders(os.path.join(DATA, "flash_sale_orders.jsonl"))


def sequential(stock, prices, orders):
    """Reference model: one thread, submission order."""
    inv = Inventory(stock, PricingClient(prices))

    async def go():
        return [await inv.reserve(o) for o in orders]
    return asyncio.run(go()), inv.levels()


class DispatchTest(unittest.TestCase):
    def test_flash_sale_batch_matches_sequential(self):
        stock, prices, orders = load_fixture()
        expected, expected_levels = sequential(stock, prices, orders)

        inv = Inventory(stock, PricingClient(prices))
        got = Dispatcher(inv, workers=3).run_sync(orders)

        accepted = {}
        for r in got:
            if r.status == "accepted":
                accepted[r.sku] = accepted.get(r.sku, 0) + r.qty
        for sku, qty in accepted.items():
            self.assertLessEqual(
                qty, stock[sku],
                f"oversold {sku}: accepted {qty} units, stock was {stock[sku]}")

        for e, g in zip(expected, got):
            self.assertEqual(
                (e.order_id, e.status), (g.order_id, g.status),
                f"order {g.order_id} ({g.sku}) is {g.status}, expected {e.status} (first come, first served)")
        self.assertEqual(expected_levels, inv.levels())

    def test_empty_batch(self):
        inv = Inventory({"A": 1}, PricingClient({"A": 1.0}))
        self.assertEqual(Dispatcher(inv).run_sync([]), [])

    def test_all_orders_answered(self):
        stock, prices, orders = load_fixture()
        inv = Inventory(stock, PricingClient(prices))
        got = Dispatcher(inv, workers=3).run_sync(orders)
        self.assertEqual([r.order_id for r in got], [o.order_id for o in orders])
'''

SETUP = """
#!/usr/bin/env bash
set -e
git init -q -b master && git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm init && rm setup.sh
"""

# ---------------------------------------------------------------- data
CATALOG = [
    # sku, unit price, stock
    ("PEN-GEL-07", 1.20, 400),
    ("PEN-GEL-05", 1.20, 350),
    ("PAD-A4-80", 3.50, 220),
    ("NOTE-A5-DOT", 6.90, 160),
    ("STAPLER-24", 11.50, 60),
    ("CLIP-BIN-32", 0.45, 900),
    ("TAPE-19-CLR", 2.10, 300),
    ("MOUSE-WL-2", 24.00, 80),
    ("LAMP-LED-DK", 39.00, 45),
    ("CHAIR-MAT-L", 52.00, 30),
    (FLASH_SKU, 89.00, 28),     # flash sale item, demand (35) exceeds stock
]


# Flash-item orders in submission order: (channel, qty). The marketplace feed
# sends lower-case SKUs.
FLASH_PLAN = [
    ("web", 1), ("web", 2), ("pos", 3), ("web", 1), ("web", 1), ("web", 1),
    ("web", 2), ("web", 1), ("pos", 1), ("web", 2), ("web", 1), ("web", 1),
    ("web", 1), ("web", 2), ("pos", 1), ("marketplace", 1), ("web", 2), ("web", 1),
    ("web", 1), ("pos", 2), ("web", 1), ("web", 1), ("web", 2), ("web", 1),
    ("pos", 1), ("web", 1),
]


def make_orders(rng, plan=None):
    plan = list(FLASH_PLAN if plan is None else plan)
    orders = []
    t = 9 * 3600  # 09:00:00
    others = [c for c in CATALOG if c[0] != FLASH_SKU]
    i = 0
    for n in range(1, 97):
        t += rng.randint(1, 6)
        left = 96 - n + 1
        if i < len(plan) and (rng.random() < 0.30 or left <= len(plan) - i):
            ch, qty = plan[i]
            i += 1
            sku = FLASH_SKU.lower() if ch == "marketplace" else FLASH_SKU
        else:
            ch = rng.choices(["web", "pos"], [0.7, 0.3])[0]
            sku = rng.choice(others)[0]
            qty = rng.choices([1, 2, 3, 5, 10, 12], [0.35, 0.25, 0.15, 0.12, 0.08, 0.05])[0]
        hh, mm, ss = t // 3600, (t % 3600) // 60, t % 60
        orders.append({
            "order_id": f"SO-{58100 + n}",
            "channel": ch,
            "sku": sku,
            "qty": qty,
            "submitted_at": f"2026-11-28T{hh:02d}:{mm:02d}:{ss:02d}Z",
        })
    return orders


TEST_ID = "tests.test_dispatch.DispatchTest.test_flash_sale_batch_matches_sequential"


def replay(seed):
    """Run the shipped test once under PYTHONHASHSEED=seed. Scheduling is
    asyncio round-robin, so the outcome is a pure function of the seed."""
    env = dict(os.environ, PYTHONHASHSEED=str(seed), PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run([sys.executable, "-m", "unittest", TEST_ID], cwd=OUT, env=env,
                       capture_output=True, text=True)
    if p.returncode == 0:
        return "pass", ""
    lines = p.stderr.splitlines()
    head = [l for l in lines if l.startswith("AssertionError")]
    note = [l.strip(" :") for l in lines if l.startswith(" : ")]
    msg = (head[0] if head else lines[-1]) + (" | " + note[0] if note else "")
    return "fail", msg


def make_ci_history(rng):
    from concurrent.futures import ThreadPoolExecutor
    n = 260
    commits = ["a1f03c2", "7be91d0", "c40d5e8", "e2290ab", "5d1c7f3"]
    py = "%d.%d.%d" % sys.version_info[:3]
    seeds = [rng.randint(0, 32767) for _ in range(n)]
    with ThreadPoolExecutor(4) as ex:
        outcomes = dict(zip(sorted(set(seeds)), ex.map(replay, sorted(set(seeds)))))
    rows = []
    day, minute = 2, 8 * 60
    for i, s in enumerate(seeds):
        minute += rng.randint(20, 120)
        if minute >= 19 * 60:
            day += 1
            minute = 8 * 60 + rng.randint(0, 50)
        status, msg = outcomes[s]
        stamp = (f"2026-11-{day:02d}" if day <= 30 else f"2026-12-{day - 30:02d}") + f"T{minute // 60:02d}:{minute % 60:02d}:00Z"
        rows.append({
            "run_id": 4100 + i,
            "started_at": stamp,
            "commit": commits[i * len(commits) // n],
            "python": py,
            "pythonhashseed": s,
            "tests_run": 10,
            "status": status,
            "failed_test": "test_dispatch.DispatchTest.test_flash_sale_batch_matches_sequential" if status == "fail" else "",
            "message": msg,
            "duration_s": round(rng.uniform(1.6, 2.4), 2),
        })
    return rows


def main():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    rng = random.Random(SEED)

    w("README.md", README)
    w("Makefile", MAKEFILE)
    w("ci/run.sh", CI_RUN)
    w("stockroom/__init__.py", INIT)
    w("stockroom/orders.py", ORDERS)
    w("stockroom/pricing.py", PRICING)
    w("stockroom/inventory.py", INVENTORY)
    w("stockroom/dispatch.py", DISPATCH)
    w("tests/__init__.py", "")
    w("tests/test_inventory.py", TEST_INVENTORY)
    w("tests/test_pricing.py", TEST_PRICING)
    w("tests/test_dispatch.py", TEST_DISPATCH)
    w("setup.sh", SETUP)
    os.chmod(os.path.join(OUT, "setup.sh"), 0o755)
    os.chmod(os.path.join(OUT, "ci/run.sh"), 0o755)

    os.makedirs(os.path.join(OUT, "tests/data"), exist_ok=True)
    orders = make_orders(rng)
    with open(os.path.join(OUT, "tests/data/flash_sale_orders.jsonl"), "w", newline="\n") as f:
        for o in orders:
            f.write(json.dumps(o) + "\n")
    cfg = {"stock": {s: q for s, _, q in CATALOG}, "prices": {s: p for s, p, _ in CATALOG}}
    with open(os.path.join(OUT, "tests/data/flash_sale_stock.json"), "w", newline="\n") as f:
        json.dump(cfg, f, indent=2, sort_keys=True)
        f.write("\n")

    rows = make_ci_history(rng)
    import csv
    with open(os.path.join(OUT, "ci/history.csv"), "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)


if __name__ == "__main__":
    main()
