import random
import unittest
from decimal import Decimal, ROUND_HALF_UP

from catalog import CATALOG
import cart


def expected(lines, member):
    total = Decimal("0")
    for sku, qty in lines:
        price = Decimal(str(CATALOG_ORIG[sku])) * qty
        if member:
            price = price * Decimal("0.9")
        total += price.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return float(total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


CATALOG_ORIG = {k: v["price"] for k, v in CATALOG.items()}


class CartTest(unittest.TestCase):
    def test_plain_cart(self):
        self.assertEqual(cart.cart_total([("A300", 2), ("A600", 1)]), 29.10)

    def test_random_carts(self):
        for _ in range(1):
            lines = [(random.choice(list(CATALOG)), random.randint(1, 2)) for _ in range(2)]
            member = random.random() < 0.3
            self.assertEqual(cart.cart_total(lines, member), expected(lines, member), (lines, member))


if __name__ == "__main__":
    unittest.main()
