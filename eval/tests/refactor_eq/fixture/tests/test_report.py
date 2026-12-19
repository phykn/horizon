import unittest
from pathlib import Path

from orderstats.report import build_report, customer_key, line_amount, load_rows

SAMPLE = Path(__file__).resolve().parent.parent / "data" / "sample_orders.csv"


class LineAmountTest(unittest.TestCase):
    def test_no_discount(self):
        row = {"qty": "3", "unit_price": "8.90", "discount_pct": "0"}
        self.assertAlmostEqual(float(line_amount(row)), 26.70, places=2)

    def test_discount(self):
        row = {"qty": "2", "unit_price": "29.50", "discount_pct": "10"}
        self.assertAlmostEqual(float(line_amount(row)), 53.10, places=2)


class CustomerKeyTest(unittest.TestCase):
    def test_case_and_whitespace(self):
        self.assertEqual(customer_key("  Birch Street Cafe "), customer_key("birch street cafe"))

    def test_blank(self):
        self.assertEqual(customer_key("   "), "unknown")


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.report = build_report(load_rows(SAMPLE))

    def test_counts(self):
        self.assertEqual(self.report["orders"], 22)
        self.assertEqual(self.report["customers"], 5)
        self.assertEqual(self.report["period"], ('2026-11-01', '2026-11-30'))

    def test_gross(self):
        self.assertEqual(f"{self.report['gross']:.2f}", "1446.28")

    def test_top(self):
        names = [t["customer"] for t in self.report["top"][:3]]
        self.assertEqual(names, ['Birch Street Cafe', 'Evergreen Deli', 'Acme Office Pantry'])
        self.assertEqual(f"{self.report['top'][0]['total']:.2f}", "576.08")


if __name__ == "__main__":
    unittest.main()
