import os, sys, unittest
from decimal import Decimal
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.money import to_minor, to_major, format_amount


class MoneyTest(unittest.TestCase):
    def test_usd_roundtrip(self):
        self.assertEqual(to_minor(Decimal("19.99"), "USD"), 1999)
        self.assertEqual(to_major(1999, "USD"), Decimal("19.99"))

    def test_jpy(self):
        self.assertEqual(to_minor(5500, "JPY"), 5500)
        self.assertEqual(format_amount(5500, "JPY"), "\u00a55,500")

    def test_format(self):
        self.assertEqual(format_amount(123456, "EUR"), "\u20ac1,234.56")


if __name__ == "__main__":
    unittest.main()
