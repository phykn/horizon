"""One-off import of invoices from the Kestrel Labs acquisition (ran 2024-06).

Kestrel invoices keep their original invoice numbers so customers can still
match them against PDFs they already received.
"""
import csv, sqlite3, sys


def run(db_path, csv_path):
    conn = sqlite3.connect(db_path)
    with open(csv_path) as fh:
        for r in csv.DictReader(fh):
            conn.execute(
                "INSERT INTO invoices (customer_id, invoice_number, amount, currency, "
                "status, source, issued_at, due_at) VALUES (?,?,?,?,?,'kestrel_import',?,?)",
                (r["customer_id"], r["number"], float(r["total"]), "USD",
                 r["status"], r["issued"], r["due"]))
            # payments were imported separately by finance
    conn.commit()


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
