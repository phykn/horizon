# billing-svc

Internal invoicing service. Stores customers, invoices and payments in SQLite.

- `data/app.db` - snapshot of the production database (taken 2024-11-04).
- `migrations/` - schema migrations, applied in filename order.
- `migrate.py` - migration runner: `python3 migrate.py --db PATH` applies every
  migration not yet recorded in `schema_migrations`. `--dry-run` lists them.
- `app/` - application code (money formatting, invoice numbering, imports).
- `tests/` - unit tests: `python3 -m unittest discover -s tests`.

Production runs `python3 migrate.py --db /srv/billing/app.db` on deploy.
