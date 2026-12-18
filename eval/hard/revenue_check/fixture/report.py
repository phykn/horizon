import sqlite3
import sys

DB = "shop.db"


def monthly_report(month):
    con = sqlite3.connect(DB)
    row = con.execute(
        """
        SELECT COUNT(*), SUM(o.total), COALESCE(SUM(r.amount), 0)
        FROM orders o
        JOIN payments p ON p.order_id = o.id
        LEFT JOIN refunds r ON r.order_id = o.id
        WHERE o.status = 'paid'
          AND o.is_test = 0
          AND strftime('%Y-%m', o.created_at) = ?
        """,
        (month,),
    ).fetchone()
    con.close()
    orders, gross, refunds = row
    net = gross - refunds
    return {
        "month": month,
        "orders": orders,
        "gross": gross,
        "refunds": refunds,
        "net": net,
        "aov": round(net / orders) if orders else 0,
    }


if __name__ == "__main__":
    month = sys.argv[1] if len(sys.argv) > 1 else "2026-11"
    r = monthly_report(month)
    print(f"Month:        {r['month']}")
    print(f"Paid orders:  {r['orders']:,}")
    print(f"Gross (KRW):  {r['gross']:,}")
    print(f"Refunds:      {r['refunds']:,}")
    print(f"Net revenue:  {r['net']:,}")
    print(f"AOV:          {r['aov']:,}")
