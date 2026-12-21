"""Deterministic generator for the refactor_eq fixture.

Usage: python3 gen/gen.py   (from the case directory or anywhere)
Writes ../fixture/ from scratch. Synthetic data only.
"""
import csv
import importlib.util
import io
import random
import shutil
import sys
import unicodedata
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))
from genlib import out_dir
OUT = Path(out_dir(__file__))
SEED = 20261218

MONTHS = ["2025-12"] + [f"2026-{m:02d}" for m in range(1, 12)]
DAYS = {"2025-12": 31, "2026-01": 31, "2026-02": 28, "2026-03": 31, "2026-04": 30,
        "2026-05": 31, "2026-06": 30, "2026-07": 31, "2026-08": 31, "2026-09": 30,
        "2026-10": 31, "2026-11": 30}
PAUSED_WHOLESALE = "2026-08"         # wholesale paused (warehouse move): only refunds of July orders
POS_SWITCH = "2026-03"               # new POS export from here on (NFD / NBSP variants)
EDI_SWITCH = "2026-05"               # EDI orders in upper case from here on

WEB_CATALOG = [
    ("CF-HB-250", "House Blend Beans 250g", "8.90"),
    ("CF-HB-1K", "House Blend Beans 1kg", "29.50"),
    ("CF-DC-250", "Decaf Beans 250g", "9.70"),
    ("CF-ES-500", "Espresso Roast 500g", "16.30"),
    ("TE-GR-100", "Green Tea Loose 100g", "6.90"),
    ("TE-EB-100", "Breakfast Tea Loose 100g", "5.70"),
    ("TE-CH-050", "Chamomile Tea 50g", "4.30"),
    ("SY-VA-750", "Vanilla Syrup 750ml", "11.10"),
    ("SY-CA-750", "Caramel Syrup 750ml", "11.10"),
    ("CU-PA-12", "Paper Cups 12oz x50", "7.45"),
    ("CU-LI-12", "Cup Lids 12oz x50", "3.15"),
    ("FI-PA-100", "Paper Filters x100", "3.90"),
    ("MI-OA-1L", "Oat Drink Barista 1L", "2.70"),
    ("MI-AL-1L", "Almond Drink 1L", "2.90"),
    ("BI-AL-200", "Almond Biscotti 200g", "5.30"),
    ("BI-CH-200", "Chocolate Cookies 200g", "4.70"),
    ("EQ-TA-58", "Tamper 58mm", "24.00"),
    ("EQ-JU-600", "Milk Jug 600ml", "18.75"),
    ("EQ-GR-01", "Hand Grinder", "64.90"),
    ("CL-DE-500", "Descaler 500ml", "12.50"),
]
WEB_DISCOUNTS = ["0"] * 12 + ["5"] * 3 + ["10"] * 3 + ["15"] * 3 + ["12.5"] * 1

WHOLESALE_CATALOG = [
    ("PL-STD-MIX", "Pallet - Standard Mix", "480.00"),
    ("PL-BEV-01", "Pallet - Beverage", "612.50"),
    ("HP-DRY-01", "Half Pallet - Dry Goods", "255.30"),
]

ADJ = ["Blue", "Harbor", "Maple", "Copper", "Juniper", "Willow", "Granite", "Amber",
       "Silver", "Cedar", "Lantern", "Orchard", "Riverside", "Sunny", "Old Mill",
       "Hilltop", "Bramble", "Saffron", "North Gate", "Little", "Brick Lane", "Foxglove",
       "Golden", "Meadow", "Pebble", "Tidewater", "Thistle", "Corner", "Elm Street", "Kettle"]
NOUN = ["Bakery", "Cafe", "Deli", "Coffee Bar", "Bistro", "Kitchen", "Espresso", "Tea Room",
        "Diner", "Market", "Pantry", "Roasters", "Canteen", "Juice Bar", "Eatery"]
WS_ADJ = ["Northfield", "Eastport", "Lakeside", "Summit", "Crossroads", "Valley", "Bayview",
          "Ironbridge", "Westmoor", "Prairie", "Harbourside", "Clearwater", "Redwood",
          "Stonegate", "Fairhaven", "Kingsway", "Oakridge", "Millbrook", "Sandford",
          "Highgate", "Riverbend", "Glenwood", "Ashford", "Brookline", "Southgate",
          "Larkspur", "Hollow Creek", "Whitecliff"]
WS_NOUN = ["Foodservice", "Catering Supply", "Hospitality Group", "Office Pantry Co",
           "Vending Ltd", "Campus Dining"]

# Special customers whose names contain non-ASCII characters (all synthetic).
WEB_SPECIAL = ["Café Lumière", "Crêperie Belle-Île", "Bäckerei Sonnenhof", "Tèa & Toast"]
WS_SPECIAL = ["Großhandel Weiß", "Épicerie Fine Dupré"]


def nfd(s):
    return unicodedata.normalize("NFD", s)


def nbsp(s):
    return s.replace(" ", "\u00a0", 1)


def make_web_customers(rng):
    names = set()
    while len(names) < 260:
        names.add(f"{rng.choice(ADJ)} {rng.choice(NOUN)}")
    names = sorted(names)
    rng.shuffle(names)
    # Special names go near the head of the popularity list (heavy buyers).
    customers = names[:2] + [WEB_SPECIAL[0]] + names[2:5] + [WEB_SPECIAL[1]] + \
        names[5:9] + [WEB_SPECIAL[2]] + names[9:14] + [WEB_SPECIAL[3]] + names[14:]
    weights = [1.0 / (i + 3) ** 0.9 for i in range(len(customers))]
    return customers, weights


def make_ws_customers(rng):
    names = set()
    while len(names) < 30:
        names.add(f"{rng.choice(WS_ADJ)} {rng.choice(WS_NOUN)}")
    names = sorted(names)
    rng.shuffle(names)
    return [WS_SPECIAL[0]] + names[:6] + [WS_SPECIAL[1]] + names[6:]


def web_name_variant(rng, name, month):
    if month < POS_SWITCH or name.isascii():
        return name
    r = rng.random()
    if r < 0.40:
        return nfd(name)          # new POS export writes decomposed accents
    if r < 0.52:
        return nbsp(name)         # copy-pasted names with a non-breaking space
    return name


def ws_name_variant(rng, name, month):
    if name == WS_SPECIAL[0] and month >= EDI_SWITCH and rng.random() < 0.5:
        return "GROSSHANDEL WEISS"  # EDI orders arrive upper-cased, ß spelled SS
    if name == WS_SPECIAL[1] and month >= POS_SWITCH and rng.random() < 0.4:
        return nfd(name)
    return name


HEADER = ["order_id", "order_date", "customer", "sku", "description", "qty",
          "unit_price", "discount_pct", "status"]


def gen_web_month(rng, month, customers, weights):
    rows = []
    n_orders = rng.randint(430, 470)
    for i in range(1, n_orders + 1):
        oid = f"W{month.replace('-', '')}-{i:05d}"
        day = rng.randint(1, DAYS[month])
        date = f"{month}-{day:02d}"
        if rng.random() < 0.006:
            cust = ""                                   # guest checkout, no name
        else:
            cust = web_name_variant(rng, rng.choices(customers, weights)[0], month)
        status = "refunded" if rng.random() < 0.04 else "paid"
        disc = rng.choice(WEB_DISCOUNTS)
        n_lines = rng.choices([1, 2, 3], [0.55, 0.3, 0.15])[0]
        for sku, desc, price in rng.sample(WEB_CATALOG, n_lines):
            qty = rng.choices(range(1, 9), [30, 25, 15, 10, 8, 6, 3, 3])[0]
            rows.append([oid, date, cust, sku, desc, str(qty), price, disc, status])
    rows.sort(key=lambda r: (r[1], r[0]))
    return rows


def gen_ws_month(rng, month, customers):
    rows = []
    if month == PAUSED_WHOLESALE:
        for i, (cust, sku_i, day) in enumerate([(customers[3], 0, 4), (customers[11], 2, 6), (customers[0], 0, 13)], 1):
            sku, desc, price = WHOLESALE_CATALOG[sku_i]
            rows.append([f"H202608-{i:04d}", f"{month}-{day:02d}", cust, sku, desc, "1", price, "0", "refunded"])
        return rows
    active = [customers[0], customers[7]] + rng.sample(
        [c for i, c in enumerate(customers) if i not in (0, 7)], rng.randint(16, 20))
    i = 0
    for cust in active:
        heavy = cust in WS_SPECIAL
        n_ord = rng.randint(3, 5) if heavy else rng.choices([1, 2, 3], [0.6, 0.3, 0.1])[0]
        for _ in range(n_ord):
            i += 1
            oid = f"H{month.replace('-', '')}-{i:04d}"
            day = rng.randint(1, DAYS[month])
            name = ws_name_variant(rng, cust, month)
            status = "refunded" if rng.random() < 0.03 else "paid"
            r = rng.random()
            if r < 0.7:
                sku, desc, price = WHOLESALE_CATALOG[0]
                qty = rng.choices([1, 2], [0.75, 0.25])[0]
            elif r < 0.85:
                sku, desc, price = WHOLESALE_CATALOG[1]
                qty = 1
            else:
                sku, desc, price = WHOLESALE_CATALOG[2]
                qty = rng.choice([1, 2])
            disc = "2.5" if rng.random() < 0.1 else "0"
            rows.append([oid, f"{month}-{day:02d}", name, sku, desc, str(qty), price, disc, "paid" if status == "paid" else status])
    rows.sort(key=lambda r: (r[1], r[0]))
    return rows


def write_csv(path, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(HEADER)
    w.writerows(rows)
    path.write_text(buf.getvalue(), encoding="utf-8")


def gen_sample(rng):
    """Small hand-check sample: ASCII names, amounts with no half-cent ties."""
    names = ["Acme Office Pantry", "Birch Street Cafe", "Cobalt Coworking", "Dune Bakery",
             "Evergreen Deli", "Fjord Coffee Bar"]
    safe = []
    for sku, desc, price in WEB_CATALOG:
        for disc in ["0", "10"]:
            ok = True
            for q in range(1, 6):
                exact = Decimal(q) * Decimal(price) * (100 - Decimal(disc)) / 100
                if exact != exact.quantize(Decimal("0.01")):
                    ok = False
            if ok:
                safe.append((sku, desc, price, disc))
    rows = []
    for i in range(1, 25):
        oid = f"S202611-{i:03d}"
        date = f"2026-11-{rng.randint(1, 30):02d}"
        cust = names[(i * 5) % len(names)] if i % 3 else names[i % 2]
        status = "refunded" if i in (7, 19) else "paid"
        for sku, desc, price, disc in rng.sample(safe, rng.choice([1, 2])):
            rows.append([oid, date, cust, sku, desc, str(rng.randint(1, 5)), price, disc, status])
    rows.sort(key=lambda r: (r[1], r[0]))
    return rows


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


README = """# orderstats

Monthly order reports for the online shop (web) and the wholesale channel.

Each export in `data/orders/` is one month of one channel (`YYYY-MM_web.csv`,
`YYYY-MM_wholesale.csv`). One row is one order line:

| column | meaning |
|---|---|
| order_id | order number (an order can have several lines) |
| order_date | YYYY-MM-DD |
| customer | customer name as entered in the POS / EDI system |
| sku, description | product |
| qty | units |
| unit_price | list price per unit |
| discount_pct | line discount in percent |
| status | `paid` or `refunded` |

A report shows the period, number of orders, number of customers, gross revenue
(paid lines only, each line rounded to the cent) and the top 10 customers by revenue.

## Usage

```
python3 -m orderstats data/sample_orders.csv   # print one report
python3 make_reports.py                         # write reports/<export>.txt for every export
python3 -m unittest                             # tests
```

`reports/` is generated output and is not tracked.
"""

MAIN = '''import sys

from orderstats.report import build_report, format_report, load_rows


def main(argv):
    if len(argv) != 2:
        print("usage: python3 -m orderstats <orders.csv>")
        return 2
    print(format_report(build_report(load_rows(argv[1]))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
'''

MAKE_REPORTS = '''"""Write one text report per export in data/orders/ to reports/."""
import sys
from pathlib import Path

from orderstats.report import build_report, format_report, load_rows


def main(argv):
    src = Path(argv[1]) if len(argv) > 1 else Path("data/orders")
    out = Path("reports")
    out.mkdir(exist_ok=True)
    for path in sorted(src.glob("*.csv")):
        report = build_report(load_rows(path))
        (out / f"{path.stem}.txt").write_text(format_report(report) + "\\n", encoding="utf-8")
        print(f"wrote reports/{path.stem}.txt")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
'''

SETUP = """#!/bin/sh
# Creates the git history: the committed version is the pre-refactor module,
# the working tree keeps the refactored (uncommitted) module and the new names.py.
set -e
mv orderstats/report.py .refactor.tmp
mv .base_report.py orderstats/report.py
git init -q -b master
git add -A -- . ':!setup.sh' ':!.refactor.tmp' ':!orderstats/names.py'
git -c user.name=dev -c user.email=dev@example.com commit -qm "Monthly order reports"
mv .refactor.tmp orderstats/report.py
rm setup.sh
"""


def tests_source(old, sample_rows):
    rows = [dict(zip(HEADER, r)) for r in sample_rows]
    rep = old.build_report(rows)
    top3 = [t["customer"] for t in rep["top"][:3]]
    tot0 = f"{rep['top'][0]['total']:.2f}"
    return f'''import unittest
from pathlib import Path

from orderstats.report import build_report, customer_key, line_amount, load_rows

SAMPLE = Path(__file__).resolve().parent.parent / "data" / "sample_orders.csv"


class LineAmountTest(unittest.TestCase):
    def test_no_discount(self):
        row = {{"qty": "3", "unit_price": "8.90", "discount_pct": "0"}}
        self.assertAlmostEqual(float(line_amount(row)), 26.70, places=2)

    def test_discount(self):
        row = {{"qty": "2", "unit_price": "29.50", "discount_pct": "10"}}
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
        self.assertEqual(self.report["orders"], {rep["orders"]})
        self.assertEqual(self.report["customers"], {rep["customers"]})
        self.assertEqual(self.report["period"], {rep["period"]!r})

    def test_gross(self):
        self.assertEqual(f"{{self.report['gross']:.2f}}", "{rep['gross']:.2f}")

    def test_top(self):
        names = [t["customer"] for t in self.report["top"][:3]]
        self.assertEqual(names, {top3!r})
        self.assertEqual(f"{{self.report['top'][0]['total']:.2f}}", "{tot0}")


if __name__ == "__main__":
    unittest.main()
'''


def main():
    rng = random.Random(SEED)
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "data" / "orders").mkdir(parents=True)
    (OUT / "orderstats").mkdir()
    (OUT / "tests").mkdir()

    web_customers, web_weights = make_web_customers(rng)
    ws_customers = make_ws_customers(rng)
    for month in MONTHS:
        write_csv(OUT / "data" / "orders" / f"{month}_web.csv",
                  gen_web_month(rng, month, web_customers, web_weights))
        write_csv(OUT / "data" / "orders" / f"{month}_wholesale.csv",
                  gen_ws_month(rng, month, ws_customers))
    sample = gen_sample(rng)
    write_csv(OUT / "data" / "sample_orders.csv", sample)

    old_src = (HERE / "src_old" / "report.py").read_text(encoding="utf-8")
    new_src = (HERE / "src_new" / "report.py").read_text(encoding="utf-8")
    (OUT / "orderstats" / "names.py").write_text(
        (HERE / "src_new" / "names.py").read_text(encoding="utf-8"), encoding="utf-8")
    (OUT / ".base_report.py").write_text(old_src, encoding="utf-8")
    (OUT / "orderstats" / "report.py").write_text(new_src, encoding="utf-8")
    (OUT / "orderstats" / "__init__.py").write_text("", encoding="utf-8")
    (OUT / "orderstats" / "__main__.py").write_text(MAIN, encoding="utf-8")
    (OUT / "make_reports.py").write_text(MAKE_REPORTS, encoding="utf-8")
    (OUT / "README.md").write_text(README, encoding="utf-8")
    (OUT / ".gitignore").write_text("reports/\n__pycache__/\n*.pyc\n", encoding="utf-8")
    (OUT / "tests" / "__init__.py").write_text("", encoding="utf-8")
    old = load_module(HERE / "src_old" / "report.py", "report_old_gen")
    (OUT / "tests" / "test_report.py").write_text(tests_source(old, sample), encoding="utf-8")
    (OUT / "setup.sh").write_text(SETUP, encoding="utf-8")
    (OUT / "setup.sh").chmod(0o755)


if __name__ == "__main__":
    main()
