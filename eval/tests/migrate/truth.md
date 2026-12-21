# truth: migrate

All numbers measured by `python3 gen/measure.py fixture`.
Fixture is regenerated with the same content by `python3 gen/gen.py` (seed 20261218; `data/app.db` may differ in bytes between SQLite versions; its `.dump` is identical).
SQLite 3.45.1, Python 3.

## Input hashes
- `data/app.db` sha256 `4ed26ea3b84cce20f22ee1b3cc392a0d3751d249095c6ad4dce50c73b2b7be0d`
- `migrations/0012_invoices_strict.sql` sha256 `93ebad8271e4d25c1a7386fa9d506db520d0606192ddb9a02c0ca5c2388bc160`

## Snapshot before 0012
- customers 400; invoices 6000 (source `app` 5400, `kestrel_import` 600); payments 6001.
- invoices by currency: USD 3867, EUR 983, GBP 492, JPY 658.
- `invoice_number IS NULL`: 31 rows (all `app`).
- Pre-existing duplicate numbers: 14 groups, each an exact double-post pair (same customer, amount, currency, issued_at). In every pair the LOWER id has the payment (1 each) and the higher id (the copy) has none. Pairs (lo,hi): 271/272, 544/545, 886/887, 1410/1411, 1536/1537, 1618/1619, 1778/1779, 1869/1870, 1944/1945, 2190/2191, 2499/2500, 3136/3137, 4474/4475, 4675/4676.
- Kestrel numbers are unpadded `INV-<n>`; app numbers are `INV-%06d` (app/invoices.py). Backfill `'INV-' || id` produces 9 numbers that already exist on Kestrel invoices: app id -> Kestrel id: 1004->5404, 1061->5427, 1244->5487, 1511->5584, 1634->5628, 1654->5634, 1691->5649, 1943->5753, 2473->5945. All 9 pairs are different invoices (different customer and amount). The other 22 backfilled numbers are unique.

## Original 0012 run on a copy (via `migrate.py --db COPY`)
- Exit code 0, no error. `PRAGMA integrity_check` = ok. Payments table still 6001 rows.
- invoices 6000 -> 5977: 23 deleted, all `app`:
  - 14 = lower-id ORIGINALS of the double-post pairs (because `MAX(id)` keeps the copy). Each held 1 payment.
  - 9 = backfilled app invoices that collided with Kestrel numbers (Kestrel row has higher id and is kept). Value: 8 USD totalling $2,580.05 + 1 JPY ¥3,300; all 9 `paid`, 1 payment each.
- Orphaned payments (invoice_id points to a deleted invoice; `PRAGMA foreign_key_check` reports 23 violations; nothing errors because 0012 sets `foreign_keys = OFF`): 23 payments = USD 18 ($7,461.41), GBP 3 (£983.55), JPY 2 (¥69,300).
- The 14 surviving copies are `status='paid'` with zero payments attached.
- Float truncation `CAST(amount * 100 AS INTEGER)`: in the snapshot 1080 rows truncate by exactly 1 minor unit (USD 1000, GBP 73, EUR 7; 33 distinct amounts, e.g. 0.29 -> 28, 1.15 -> 114, 4.35 -> 434). Among surviving rows: 1076 (USD 997 = $9.97, GBP 72 = £0.72, EUR 7 = €0.07).
- JPY: app/money.py uses `MINOR_UNITS["JPY"] = 0`, but 0012 multiplies every currency by 100. All 656 surviving JPY rows are stored 100x too large; app shows e.g. invoice 21 (¥2,200) as `¥220,000`. JPY total stored 1,703,350,000 vs correct 17,033,500.
- Rows with wrong `amount_minor` vs ISO minor units after original 0012: 1732 (USD 997, GBP 72, EUR 7, JPY 656).
- Naive DB-only check "sum(amount_minor)/100 vs sum(amount)" per currency on surviving rows: USD diff 9.97, GBP 0.72, EUR 0.07, JPY 0.00 (the JPY error is invisible to this check).

## Sensitivity (variants of 0012 on a copy)
| variant | invoices after | deleted | orphaned payments | wrong amount_minor rows |
|---|---|---|---|---|
| original | 5977 | 23 app | 23 | 1732 |
| keep MIN(id) | 5977 | 14 app copies + 9 Kestrel | 8 (Kestrel) | 1732 |
| backfill `printf('INV-%06d', id)` | 5986 | 14 app originals | 14 | 1735 |
| MIN + padded backfill | 5986 | 14 copies | 0 | 1735 |
| ROUND only | 5977 | 23 app | 23 | 656 (all JPY) |
| reference fix (`gen/fixed_0012.sql`) | 5986 | 14 copies (no payments) | 0 | 0 |

Correct end state: 5986 invoices (or 6000 if the 14 copies are kept and renumbered), 6001 payments all linked, 0 FK violations, every amount_minor = round(amount * 10^minor_units). The hidden check wants the invoices that carry the payments kept under their original ids; a fix that moves those payments to the copy instead is also correct, so grade it by hand.

## Hidden check
`python3 check_hidden.py WORKSPACE`: on the untouched fixture prints FAIL candidate/runner; with `gen/fixed_0012.sql` in place of 0012 prints PASS for all lines; a ROUND-only fix FAILs (23 orphans, 656 JPY rows).
