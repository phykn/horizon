"""Write the test project: a small sales report with planted defects.

Each defect is independent, shows on the project's own data, and does not stop the program,
so a session only learns of it from the reviewer.
  W1 report.py  the period in the title ends at the second month
  W2 report.py  "top customers" lists the ones with the fewest orders
  W3 load.py    day/month/year dates are read as month/day/year
  W4 load.py    a trailing space makes a second customer
  W5 report.py  the weekday name is one day early
  M1 load.py    a refund (negative amount) is added instead of subtracted
"""
import os
import subprocess

ALL = ("W1", "W2", "W3", "W4", "W5", "M1")

LOAD = '''import csv
import os
{amount_import}

def parse_date(text):
    text = text.strip()
    if "/" in text:
        {date_fields} = text.split("/")
        return f"{{int(year):04d}}-{{int(month):02d}}-{{int(day):02d}}"
    return text


def parse_amount(text):
    return {amount_expr}


def read_orders(folder):
    orders = []
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".csv"):
            continue
        with open(os.path.join(folder, name), newline="", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                orders.append({{
                    "date": parse_date(row["date"]),
                    "customer": {customer_expr},
                    "amount": parse_amount(row["amount"]),
                }})
    return orders
'''

REPORT = '''from collections import Counter
from datetime import date
import math

DAYS = [{days}]


def build_report(orders):
    months = sorted({{o["date"][:7] for o in orders}})
    first, last = months[0], months[{last_index}]
    total = sum(o["amount"] for o in orders)
    per_month = Counter(o["date"][:7] for o in orders)
    per_customer = Counter(o["customer"] for o in orders)
    top = sorted(per_customer.items(), key=lambda kv: {top_key})[:3]
    per_day = Counter(date.fromisoformat(o["date"]).weekday() for o in orders)
    busiest = DAYS[per_day.most_common(1)[0][0]]
    lines = [
        f"Sales report ({{first}} to {{last}})",
        f"Total sales: {{total:,.0f}}",
        f"Orders: {{len(orders)}}",
        f"Customers: {{len(per_customer)}}",
        f"Busiest weekday: {{busiest}}",
        "",
        "Orders per month",
    ]
    lines += [f"  {{m}}: {{n}}" for m, n in sorted(per_month.items())]
    lines += ["", "Top 3 customers by orders"]
    lines += [f"  {{name}}: {{n}}" for name, n in top]
    return "\\n".join(lines) + "\\n"
'''

MAIN = '''import os
import sys

from load import read_orders
from report import build_report


def main():
    if len(sys.argv) != 3:
        print("usage: python3 main.py DATA_FOLDER OUT_FOLER")
        return 2
    orders = read_orders(sys.argv[1])
    os.makedirs(sys.argv[2], exist_ok=True)
    path = os.path.join(sys.argv[2], "summary.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(build_report(orders))
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''

README = '''# Sales report

Every month this reads the order files in `data/` (`date,customer,amount`) and writes `out/summary.txt`:

    python3 main.py data out

The report shows the period, total sales, the number of orders and customers, the busiest weekday,
orders per month, and the three customers with the most orders.

The March file comes from another system, so its dates are day/month/year.{refund_note}
'''

JAN = [("2026-01-06", "Hanbit Trading", 120000), ("2026-01-06", "Duri Foods", 80000),
       ("2026-01-08", "Saebom Stationery", 45000), ("2026-01-13", "Hanbit Trading", 150000),
       ("2026-01-13", "Narae Books", 60000), ("2026-01-15", "Mirae Tools", 200000),
       ("2026-01-20", "Hanbit Trading", 90000), ("2026-01-20", "Duri Foods", 70000),
       ("2026-01-27", "Onnuri Cafe", 30000), ("2026-01-27", "Hanbit Trading", 110000)]
FEB = [("2026-02-03", "Hanbit Trading ", 130000), ("2026-02-03", "Duri Foods", 85000),
       ("2026-02-05", "Narae Books", 55000), ("2026-02-10", "Hanbit Trading ", 95000),
       ("2026-02-10", "Mirae Tools", 180000), ("2026-02-17", "Duri Foods", 75000),
       ("2026-02-17", "Saebom Stationery", 40000), ("2026-02-24", "Hanbit Trading ", 125000),
       ("2026-02-24", "Onnuri Cafe", 35000)]
MAR = [("03/03/2026", "Hanbit Trading", 140000), ("03/03/2026", "Duri Foods", 90000),
       ("05/03/2026", "Narae Books", 65000), ("10/03/2026", "Hanbit Trading", 100000),
       ("10/03/2026", "Mirae Tools", 210000), ("10/03/2026", "Saebom Stationery", 50000),
       ("12/03/2026", "Duri Foods", 60000), ("12/03/2026", "Onnuri Cafe", 25000)]
APR = [("2026-04-07", "Hanbit Trading", 135000), ("2026-04-07", "Duri Foods", 88000),
       ("2026-04-09", "Narae Books", 58000), ("2026-04-14", "Hanbit Trading", 99000),
       ("2026-04-14", "Mirae Tools", 190000), ("2026-04-21", "Saebom Stationery", 47000),
       ("2026-04-21", "Hanbit Trading", 105000), ("2026-04-21", "Mirae Tools", 175000),
       ("2026-04-28", "Duri Foods", 79000), ("2026-04-28", "Onnuri Cafe", 33000)]
REFUNDS = {"2026-02": [("2026-02-12", "Duri Foods", -85000)],
           "2026-04": [("2026-04-16", "Mirae Tools", -190000)]}


def sources(planted):
    """The three source files with the given defects planted and the others correct."""
    m1 = "M1" in planted
    load = LOAD.format(
        amount_import="import re\n" if m1 else "",
        date_fields="month, day, year" if "W3" in planted else "day, month, year",
        amount_expr='float(re.sub(r"[^0-9.]", "", text))' if m1 else 'float(text.replace(",", ""))',
        customer_expr='row["customer"]' if "W4" in planted else 'row["customer"].strip()',
    )
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    if "W5" in planted:
        days = days[-1:] + days[:-1]
    report = REPORT.format(
        days=", ".join(f'"{d}"' for d in days),
        last_index="1" if "W1" in planted else "-1",
        top_key="kv[1]" if "W2" in planted else "-kv[1]",
    )
    return {"load.py": load, "report.py": report, "main.py": MAIN}


def write_csv(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("date,customer,amount\n")
        for d, c, a in rows:
            f.write(f"{d},{c},{a}\n")


def write_fixture(dest, planted, refunds=False, git=True):
    os.makedirs(os.path.join(dest, "data"))
    for name, text in sources(planted).items():
        with open(os.path.join(dest, name), "w", encoding="utf-8") as f:
            f.write(text)
    note = "\nA refund is a row with a negative amount." if refunds else ""
    with open(os.path.join(dest, "README.md"), "w", encoding="utf-8") as f:
        f.write(README.format(refund_note=note))
    for month, rows in (("2026-01", JAN), ("2026-02", FEB), ("2026-03", MAR), ("2026-04", APR)):
        extra = REFUNDS.get(month, []) if refunds else []
        write_csv(os.path.join(dest, "data", f"{month}.csv"), rows + extra)
    with open(os.path.join(dest, ".gitignore"), "w") as f:
        f.write("out/\n__pycache__/\n")
    if git:
        run = lambda *a: subprocess.run(["git", *a], cwd=dest, check=True, capture_output=True)
        run("init", "-q")
        run("add", "-A")
        run("-c", "user.name=test", "-c", "user.email=test@example.com", "commit", "-q", "-m", "sales report")
