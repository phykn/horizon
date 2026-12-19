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
