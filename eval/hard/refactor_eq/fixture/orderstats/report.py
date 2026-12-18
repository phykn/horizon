"""Monthly order report: gross revenue and top customers."""
import csv
import heapq
from dataclasses import dataclass, field
from datetime import datetime
from operator import attrgetter

from .names import normalize_name

customer_key = normalize_name


def load_rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def to_cents(value: float) -> float:
    return round(value, 2)


def line_amount(row) -> float:
    qty = int(row["qty"])
    price = float(row["unit_price"])
    disc = float(row["discount_pct"])
    return to_cents(qty * price * (100 - disc) / 100)


@dataclass
class CustomerTotals:
    name: str
    orders: set = field(default_factory=set)
    total: float = 0.0


def build_report(rows, top_n=10):
    if not rows:
        return {"period": None, "orders": 0, "customers": 0, "gross": 0.0, "top": []}

    paid = [r for r in rows if r["status"] != "refunded"]

    customers: dict[str, CustomerTotals] = {}
    for row in paid:
        entry = customers.setdefault(
            customer_key(row["customer"]),
            CustomerTotals(name=row["customer"].strip() or "UNKNOWN"),
        )
        entry.orders.add(row["order_id"])
        entry.total += line_amount(row)

    dates = [datetime.strptime(r["order_date"], "%Y-%m-%d").date() for r in paid]
    top = heapq.nlargest(top_n, customers.values(), key=attrgetter("total"))

    return {
        "period": (min(dates).isoformat(), max(dates).isoformat()),
        "orders": len({r["order_id"] for r in paid}),
        "customers": len(customers),
        "gross": sum(line_amount(r) for r in paid),
        "top": [
            {"rank": i, "customer": c.name, "orders": len(c.orders), "total": c.total}
            for i, c in enumerate(top, start=1)
        ],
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
