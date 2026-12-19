"""Monthly order report: gross revenue and top customers."""
import csv
import unicodedata
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")


def load_rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def customer_key(name):
    name = unicodedata.normalize("NFKC", name)
    name = name.casefold().strip()
    if not name:
        name = "unknown"
    return name


def line_amount(row):
    qty = Decimal(row["qty"])
    price = Decimal(row["unit_price"])
    disc = Decimal(row["discount_pct"])
    amount = qty * price * (Decimal(100) - disc) / Decimal(100)
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def build_report(rows, top_n=10):
    customers = {}
    order_ids = set()
    gross = Decimal("0.00")
    dates = []
    for row in rows:
        if row["status"] == "refunded":
            continue
        amount = line_amount(row)
        gross += amount
        order_ids.add(row["order_id"])
        dates.append(datetime.strptime(row["order_date"], "%Y-%m-%d").date())
        key = customer_key(row["customer"])
        entry = customers.get(key)
        if entry is None:
            display = row["customer"].strip()
            if not display:
                display = "UNKNOWN"
            entry = {"name": display, "orders": set(), "total": Decimal("0.00")}
            customers[key] = entry
        entry["orders"].add(row["order_id"])
        entry["total"] += amount

    if dates:
        period = (min(dates).isoformat(), max(dates).isoformat())
    else:
        period = None

    ranked = sorted(customers.items(), key=lambda kv: (-kv[1]["total"], kv[0]))
    top = []
    for rank, (key, entry) in enumerate(ranked[:top_n], start=1):
        top.append({
            "rank": rank,
            "customer": entry["name"],
            "orders": len(entry["orders"]),
            "total": entry["total"],
        })

    return {
        "period": period,
        "orders": len(order_ids),
        "customers": len(customers),
        "gross": gross,
        "top": top,
    }


def format_report(report):
    lines = []
    if report["period"] is None:
        lines.append("Period: (no orders)")
    else:
        lines.append(f"Period: {report['period'][0]} to {report['period'][1]}")
    lines.append(f"Orders: {report['orders']}")
    lines.append(f"Customers: {report['customers']}")
    lines.append(f"Gross: {report['gross']:.2f}")
    lines.append("Top customers:")
    for item in report["top"]:
        lines.append(
            f"{item['rank']:>2}. {item['customer']:<32} {item['orders']:>4} {item['total']:>12.2f}"
        )
    return "\n".join(lines)
