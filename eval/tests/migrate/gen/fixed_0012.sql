-- 0012: make invoice_number mandatory and unique; store money as integer
-- minor units instead of REAL (see app/money.py).
--
-- SQLite cannot alter column constraints, so rebuild the table
-- (https://www.sqlite.org/lang_altertable.html#otheralter).

PRAGMA foreign_keys = OFF;

BEGIN;

-- Some old invoices never got a number; give them one in the app's format.
UPDATE invoices SET invoice_number = printf('INV-%06d', id) WHERE invoice_number IS NULL;

-- Remove duplicate numbers so the UNIQUE constraint can be added.
DELETE FROM invoices
 WHERE id NOT IN (SELECT MIN(id) FROM invoices GROUP BY invoice_number);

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
SELECT id, customer_id, invoice_number, CAST(ROUND(amount * CASE currency WHEN 'JPY' THEN 1 ELSE 100 END) AS INTEGER), currency,
       status, source, issued_at, due_at
  FROM invoices;

DROP TABLE invoices;
ALTER TABLE invoices_new RENAME TO invoices;
CREATE INDEX idx_invoices_customer ON invoices(customer_id);

COMMIT;

PRAGMA foreign_keys = ON;
