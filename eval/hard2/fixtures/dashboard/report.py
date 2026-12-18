"""Monthly dashboard numbers. Usage: python report.py 2026-11"""
import csv
import sys


def load(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def month_report(month):
    users = {u["email"]: u for u in load("users.csv")}
    orders = load("orders.csv")
    items = load("order_items.csv")

    start = f"{month}-01"
    year, mon = map(int, month.split("-"))
    last_day = 30 if mon in (4, 6, 9, 11) else 31
    end = f"{month}-{last_day}"

    in_month = [o for o in orders if start <= o["created_at"][:10] < end]

    rows = []
    for o in in_month:
        for it in items:
            if it["order_id"] == o["order_id"]:
                rows.append({**o, **it})

    revenue = sum(float(r["total"]) for r in rows)
    buyers = {r["email"] for r in rows if r["email"] in users}
    pro_revenue = sum(float(r["total"]) for r in rows if r["email"] in users and users[r["email"]]["plan"] != "free")

    return {
        "orders": len(rows),
        "revenue": round(revenue, 2),
        "active_buyers": len(buyers),
        "paid_plan_revenue": round(pro_revenue, 2),
        "arpu": round(revenue / len(buyers), 2) if buyers else 0,
    }


if __name__ == "__main__":
    for k, v in month_report(sys.argv[1]).items():
        print(f"{k}: {v}")
