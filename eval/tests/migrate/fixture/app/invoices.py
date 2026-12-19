"""Invoice queries used by the web app and the PDF renderer."""
from app.money import format_amount


def next_invoice_number(invoice_id):
    """Numbers are assigned from the invoice id once the row exists."""
    return f"INV-{invoice_id:06d}"


def invoice_summary(conn, invoice_id):
    row = conn.execute(
        "SELECT invoice_number, amount_minor, currency, status FROM invoices WHERE id = ?",
        (invoice_id,),
    ).fetchone()
    if row is None:
        return None
    number, minor, currency, status = row
    return {"number": number, "total": format_amount(minor, currency), "status": status}


def outstanding_by_customer(conn, customer_id):
    paid = dict(conn.execute(
        "SELECT invoice_id, SUM(amount) FROM payments p JOIN invoices i ON i.id = p.invoice_id "
        "WHERE i.customer_id = ? GROUP BY invoice_id", (customer_id,)).fetchall())
    out = []
    for iid, number, minor, currency in conn.execute(
            "SELECT id, invoice_number, amount_minor, currency FROM invoices "
            "WHERE customer_id = ? AND status != 'void'", (customer_id,)):
        out.append((number, format_amount(minor, currency), paid.get(iid, 0)))
    return out
