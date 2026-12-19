import asyncio
import unittest

from stockroom.pricing import PricingClient


class PricingTest(unittest.TestCase):
    def test_unit_price(self):
        self.assertEqual(asyncio.run(PricingClient({"A": 2.5}).quote("A", 2)), 5.0)

    def test_bulk_discount(self):
        self.assertEqual(asyncio.run(PricingClient({"A": 2.0}).quote("A", 10)), 19.0)
