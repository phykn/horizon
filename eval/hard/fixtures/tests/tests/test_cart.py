import unittest
from shop.cart import Cart


class TestCart(unittest.TestCase):
    def test_subtotal(self):
        c = Cart()
        c.add("pen", 1000, 3)
        self.assertEqual(c.subtotal(), 3000)

    def test_coupon(self):
        c = Cart()
        c.add("pen", 1000, 3)
        c.add("note", 2000)
        c.use_coupon("WELCOME10")
        self.assertEqual(c.total(), 4500)

    def test_unknown_coupon(self):
        c = Cart()
        c.add("pen", 1000)
        c.use_coupon("NOPE")
        self.assertEqual(c.total(), 1000)


if __name__ == "__main__":
    unittest.main()
