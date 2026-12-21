#!/usr/bin/env python3
"""Deterministic generator for the migrate fixture. Usage: python3 gen.py [OUT_DIR]"""
import os, random, shutil, sqlite3, sys, textwrap
from datetime import date, timedelta

SEED = 20261218
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from genlib import out_dir
OUT = out_dir(__file__, sys.argv[1] if len(sys.argv) > 1 else None)

N_CUSTOMERS = 400
N_APP_ORIGINAL = 5386          # distinct app invoices (dup copies added on top)
N_DUP_COPIES = 14              # retry double-posts
N_LEGACY = 600                 # imported Kestrel invoices
N_NULL = 31                    # app invoices with no number (API bug)
N_NULL_COLLIDE = 9             # of those, id == a legacy unpadded number

FILES = {}

FILES["README.md"] = """\
# billing-svc

Internal invoicing service. Stores customers, invoices and payments in SQLite.

- `data/app.db` - snapshot of the production database (taken 2024-11-04).
- `migrations/` - schema migrations, applied in filename order.
- `migrate.py` - migration runner: `python3 migrate.py --db PATH` applies every
  migration not yet recorded in `schema_migrations`. `--dry-run` lists them.
- `app/` - application code (money formatting, invoice numbering, imports).
- `tests/` - unit tests: `python3 -m unittest discover -s tests`.

Production runs `python3 migrate.py --db /srv/billing/app.db` on deploy.
"""

FILES["migrate.py"] = '''\
#!/usr/bin/env python3
"""Apply pending SQL migrations to a SQLite database."""
import argparse, os, sqlite3, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MIG_DIR = os.path.join(HERE, "migrations")


def pending(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations ("
                 "version TEXT PRIMARY KEY, applied_at TEXT NOT NULL)")
    done = {r[0] for r in conn.execute("SELECT version FROM schema_migrations")}
    files = sorted(f for f in os.listdir(MIG_DIR) if f.endswith(".sql"))
    return [f for f in files if f.split("_")[0] not in done]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.path.join(HERE, "data", "app.db"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    conn = sqlite3.connect(args.db)
    conn.execute("PRAGMA foreign_keys = ON")
    todo = pending(conn)
    if not todo:
        print("nothing to apply")
        return 0
    for f in todo:
        print(("would apply " if args.dry_run else "applying ") + f)
        if args.dry_run:
            continue
        with open(os.path.join(MIG_DIR, f)) as fh:
            conn.executescript(fh.read())
        conn.execute("INSERT INTO schema_migrations VALUES (?, datetime('now'))",
                     (f.split("_")[0],))
        conn.commit()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''

MIGRATIONS = {
"0001_init.sql": """\
CREATE TABLE customers (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  country TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE TABLE invoices (
  id INTEGER PRIMARY KEY,
  customer_id INTEGER NOT NULL REFERENCES customers(id),
  amount REAL NOT NULL,
  currency TEXT NOT NULL,
  issued_at TEXT NOT NULL
);

CREATE TABLE payments (
  id INTEGER PRIMARY KEY,
  invoice_id INTEGER NOT NULL REFERENCES invoices(id),
  amount REAL NOT NULL,
  paid_at TEXT NOT NULL
);
""",
"0002_invoice_status.sql": """\
ALTER TABLE invoices ADD COLUMN status TEXT NOT NULL DEFAULT 'open';
""",
"0003_customer_email.sql": """\
ALTER TABLE customers ADD COLUMN billing_email TEXT;
""",
"0004_invoice_number.sql": """\
ALTER TABLE invoices ADD COLUMN invoice_number TEXT;
CREATE INDEX idx_invoices_number ON invoices(invoice_number);
""",
"0005_payments_method.sql": """\
ALTER TABLE payments ADD COLUMN method TEXT NOT NULL DEFAULT 'card';
""",
"0006_invoices_customer_idx.sql": """\
CREATE INDEX idx_invoices_customer ON invoices(customer_id);
""",
"0007_invoice_source.sql": """\
ALTER TABLE invoices ADD COLUMN source TEXT NOT NULL DEFAULT 'app';
""",
"0008_due_date.sql": """\
ALTER TABLE invoices ADD COLUMN due_at TEXT;
""",
"0009_backfill_due_date.sql": """\
UPDATE invoices SET due_at = date(issued_at, '+30 days') WHERE due_at IS NULL;
""",
"0010_customers_country_idx.sql": """\
CREATE INDEX idx_customers_country ON customers(country);
""",
"0011_payments_invoice_idx.sql": """\
CREATE INDEX idx_payments_invoice ON payments(invoice_id);
""",
}

MIG_0012 = """\
-- 0012: make invoice_number mandatory and unique; store money as integer
-- minor units instead of REAL (see app/money.py).
--
-- SQLite cannot alter column constraints, so rebuild the table
-- (https://www.sqlite.org/lang_altertable.html#otheralter).

PRAGMA foreign_keys = OFF;

BEGIN;

-- Some old invoices never got a number; give them one.
UPDATE invoices SET invoice_number = 'INV-' || id WHERE invoice_number IS NULL;

-- Remove duplicate numbers so the UNIQUE constraint can be added.
DELETE FROM invoices
 WHERE id NOT IN (SELECT MAX(id) FROM invoices GROUP BY invoice_number);

CREATE TABLE invoices_new (
  id INTEGER PRIMARY KEY,
  customer_id INTEGER NOT NULL REFERENCES customers(id),
  invoice_number TEXT NOT NULL UNIQUE,
  amount_minor INTEGER NOT NULL,
  currency TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'open',
  source TEXT NOT NULL DEFAULT 'app',
  issued_at TEXT NOT NULL,
  due_at TEXT
);

INSERT INTO invoices_new
  (id, customer_id, invoice_number, amount_minor, currency, status, source, issued_at, due_at)
SELECT id, customer_id, invoice_number, CAST(amount * 100 AS INTEGER), currency,
       status, source, issued_at, due_at
  FROM invoices;

DROP TABLE invoices;
ALTER TABLE invoices_new RENAME TO invoices;
CREATE INDEX idx_invoices_customer ON invoices(customer_id);

COMMIT;

PRAGMA foreign_keys = ON;
"""

FILES["app/__init__.py"] = ""
FILES["app/money.py"] = '''\
"""Money helpers. Amounts are stored as integer minor units (ISO 4217)."""
from decimal import Decimal

# ISO 4217 minor units for the currencies we bill in.
MINOR_UNITS = {"USD": 2, "EUR": 2, "GBP": 2, "JPY": 0}

SYMBOLS = {"USD": "$", "EUR": "\\u20ac", "GBP": "\\u00a3", "JPY": "\\u00a5"}


def to_minor(major, currency):
    """Major units (e.g. Decimal('19.99') USD) -> integer minor units (1999)."""
    exp = MINOR_UNITS[currency]
    return int((Decimal(str(major)) * (10 ** exp)).to_integral_value())


def to_major(minor, currency):
    """Integer minor units -> Decimal major units."""
    exp = MINOR_UNITS[currency]
    return Decimal(int(minor)) / (10 ** exp)


def format_amount(minor, currency):
    exp = MINOR_UNITS[currency]
    major = to_major(minor, currency)
    return f"{SYMBOLS[currency]}{major:,.{exp}f}"
'''

FILES["app/invoices.py"] = '''\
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
'''

FILES["app/kestrel_import.py"] = '''\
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
'''

FILES["tests/test_money.py"] = '''\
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
        self.assertEqual(format_amount(5500, "JPY"), "\\u00a55,500")

    def test_format(self):
        self.assertEqual(format_amount(123456, "EUR"), "\\u20ac1,234.56")


if __name__ == "__main__":
    unittest.main()
'''

ADJ = ["Bright", "Harbor", "Granite", "Maple", "Copper", "Silver", "Blue", "Quiet",
       "North", "Summit", "Cedar", "Lumen", "Pine", "River", "Atlas", "Orbit",
       "Willow", "Falcon", "Prairie", "Coral"]
NOUN = ["Analytics", "Design", "Foods", "Logistics", "Studio", "Health", "Robotics",
        "Media", "Supply", "Software", "Labs", "Partners", "Outfitters", "Systems",
        "Ventures", "Works", "Clinic", "Bakery", "Records", "Freight"]
SUFFIX = ["Inc", "LLC", "Ltd", "GmbH", "Co", "KK", "BV", "SAS"]
COUNTRY_CUR = [("US", "USD", 55), ("CA", "USD", 5), ("DE", "EUR", 9), ("FR", "EUR", 6),
               ("NL", "EUR", 4), ("GB", "GBP", 11), ("JP", "JPY", 10)]

USD_PRICES = [19.99, 29.0, 49.0, 49.99, 99.0, 129.95, 149.0, 199.0, 249.5, 299.0,
              399.0, 4.35, 0.29, 1.15, 2.3, 8.2, 16.4, 32.85, 57.1, 64.15]
JPY_PRICES = [1100, 2200, 3300, 5500, 8800, 11000, 16500, 22000, 33000, 55000]


def rdate(rng, start, end):
    return start + timedelta(days=rng.randrange((end - start).days + 1))


def build_db(path):
    rng = random.Random(SEED)
    if os.path.exists(path):
        os.remove(path)
    conn = sqlite3.connect(path)
    for name in sorted(MIGRATIONS):
        conn.executescript(MIGRATIONS[name])
    conn.execute("CREATE TABLE schema_migrations (version TEXT PRIMARY KEY, applied_at TEXT NOT NULL)")
    d0 = date(2021, 3, 1)
    for i, name in enumerate(sorted(MIGRATIONS)):
        conn.execute("INSERT INTO schema_migrations VALUES (?,?)",
                     (name.split("_")[0], (d0 + timedelta(days=97 * i)).isoformat() + " 02:14:07"))

    # customers
    weights = [w for _, _, w in COUNTRY_CUR]
    cust = []
    used = set()
    for cid in range(1, N_CUSTOMERS + 1):
        country, cur, _ = rng.choices(COUNTRY_CUR, weights)[0]
        while True:
            nm = f"{rng.choice(ADJ)} {rng.choice(NOUN)} {rng.choice(SUFFIX)}"
            if nm not in used:
                used.add(nm); break
        created = rdate(rng, date(2020, 1, 1), date(2022, 6, 30))
        slug = nm.split()[0].lower() + nm.split()[1].lower()
        conn.execute("INSERT INTO customers (id,name,country,created_at,billing_email) VALUES (?,?,?,?,?)",
                     (cid, nm, country, created.isoformat(), f"billing@{slug}.example"))
        cust.append((cid, cur))
    usd_customers = [c for c, cur in cust if cur == "USD"]

    # legacy kestrel numbers (unpadded), drawn from 1001..2600
    legacy_nums = sorted(rng.sample(range(1001, 2601), N_LEGACY))
    legacy_set = set(legacy_nums)

    # choose which original app invoices (by eventual id) get dup copies / NULL numbers.
    # first lay out ids: originals interleaved with dup copies.
    dup_after = set(rng.sample(range(200, N_APP_ORIGINAL - 10), N_DUP_COPIES))
    layout = []  # list of ('orig', k) or ('dup', k)
    for k in range(N_APP_ORIGINAL):
        layout.append(("orig", k))
        if k in dup_after:
            layout.append(("dup", k))
    ids = {}
    for idx, (kind, k) in enumerate(layout, start=1):
        ids[(kind, k)] = idx
    orig_ids = [ids[("orig", k)] for k in range(N_APP_ORIGINAL)]
    dup_orig_ids = {ids[("orig", k)] for k in dup_after}
    cand = [i for i in orig_ids if 1001 <= i <= 2600 and i not in dup_orig_ids]
    collide = sorted(rng.sample([i for i in cand if i in legacy_set], N_NULL_COLLIDE))
    nocollide = sorted(rng.sample([i for i in cand if i not in legacy_set], N_NULL - N_NULL_COLLIDE))
    null_ids = set(collide) | set(nocollide)

    start, end = date(2022, 1, 3), date(2024, 10, 31)
    span = (end - start).days
    pay_id = 1
    rows = {}
    for kind, k in layout:
        iid = ids[(kind, k)]
        if kind == "dup":
            r = dict(rows[ids[("orig", k)]])
            r["id"] = iid
            conn.execute("INSERT INTO invoices (id,customer_id,amount,currency,issued_at,status,invoice_number,source,due_at) "
                         "VALUES (:id,:customer_id,:amount,:currency,:issued_at,:status,:invoice_number,'app',:due_at)", r)
            continue
        cid, cur = cust[rng.randrange(N_CUSTOMERS)]
        issued = start + timedelta(days=int(span * k / N_APP_ORIGINAL) + rng.randrange(3))
        if cur == "JPY":
            amount = float(rng.choice(JPY_PRICES) * rng.choice([1, 1, 1, 2, 3]))
        else:
            qty = rng.choice([1, 1, 1, 1, 2, 3, 5, 10])
            amount = round(rng.choice(USD_PRICES) * qty, 2)
            if cur == "EUR":
                amount = round(amount * 0.93, 2)
            elif cur == "GBP":
                amount = round(amount * 0.79, 2)
        age = (end - issued).days
        u = rng.random()
        status = "void" if u < 0.02 else ("paid" if (age > 45 and u < 0.97) or u < 0.6 else "open")
        number = None if iid in null_ids else f"INV-{iid:06d}"
        r = dict(id=iid, customer_id=cid, amount=amount, currency=cur, issued_at=issued.isoformat(),
                 status=status, invoice_number=number, due_at=(issued + timedelta(days=30)).isoformat())
        rows[iid] = r
        conn.execute("INSERT INTO invoices (id,customer_id,amount,currency,issued_at,status,invoice_number,source,due_at) "
                     "VALUES (:id,:customer_id,:amount,:currency,:issued_at,:status,:invoice_number,'app',:due_at)", r)
        if status == "paid":
            parts = [amount] if rng.random() > 0.08 else None
            if parts is None:
                if cur == "JPY":
                    a1 = float(int(amount // 2))
                else:
                    a1 = round(amount / 2, 2)
                parts = [a1, round(amount - a1, 2)]
            for j, a in enumerate(parts):
                pd = issued + timedelta(days=rng.randrange(3, 40) + 7 * j)
                conn.execute("INSERT INTO payments (id,invoice_id,amount,paid_at,method) VALUES (?,?,?,?,?)",
                             (pay_id, iid, a, pd.isoformat(), rng.choice(["card", "card", "card", "ach", "wire"])))
                pay_id += 1

    # legacy Kestrel import, appended after the app invoices
    next_id = len(layout) + 1
    for n in legacy_nums:
        iid = next_id; next_id += 1
        cid = rng.choice(usd_customers)
        issued = rdate(rng, date(2021, 1, 4), date(2024, 5, 31))
        amount = round(rng.choice(USD_PRICES) * rng.choice([1, 1, 2, 4, 6]), 2)
        status = "paid" if rng.random() < 0.95 else "open"
        conn.execute("INSERT INTO invoices (id,customer_id,amount,currency,issued_at,status,invoice_number,source,due_at) "
                     "VALUES (?,?,?,?,?,?,?,'kestrel_import',?)",
                     (iid, cid, amount, "USD", issued.isoformat(), status, f"INV-{n}",
                      (issued + timedelta(days=30)).isoformat()))
        if status == "paid":
            pd = issued + timedelta(days=rng.randrange(3, 40))
            conn.execute("INSERT INTO payments (id,invoice_id,amount,paid_at,method) VALUES (?,?,?,?,?)",
                         (pay_id, iid, amount, pd.isoformat(), "ach"))
            pay_id += 1
    conn.commit()
    conn.execute("VACUUM")
    conn.close()


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    for rel, content in FILES.items():
        p = os.path.join(OUT, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as fh:
            fh.write(content)
    os.makedirs(os.path.join(OUT, "migrations"))
    for name, sql in MIGRATIONS.items():
        with open(os.path.join(OUT, "migrations", name), "w") as fh:
            fh.write(sql)
    with open(os.path.join(OUT, "migrations", "0012_invoices_strict.sql"), "w") as fh:
        fh.write(MIG_0012)
    os.makedirs(os.path.join(OUT, "data"))
    build_db(os.path.join(OUT, "data", "app.db"))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
