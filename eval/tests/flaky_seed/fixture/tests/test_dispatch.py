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
