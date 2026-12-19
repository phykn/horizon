# truth (join)

All numbers measured by `python3 gen/measure.py fixture` (full output in `gen/measure_output.txt`). Resolution validated against the generator's own ground truth (`gen/ground_truth_charges.csv`): 19,312 rows, 0 mismatches.

## Input sha256

- `data/crm_accounts.csv`: 70aff779041221b4e8287288c86b7511e7fdf64b1a42711b3a2faabcbcdfdff3
- `data/billing_charges.csv`: 3c4499a5927a8fe04d62103c1970c9419ca281f2f5737476c287d86b43b0fe6b

## Data facts

- CRM: 6,000 accounts (unique ids), 45 internal. Id widths: 5,300 six-digit, 700 five-digit (legacy).
- CRM numeric collisions: 200 numbers, 400 accounts (one 5-digit + one 6-digit each).
- Billing: 19,312 charges (17,270 succeeded, 2,042 failed), 2026-07-01..2026-11-30.
- Exact `customer_ref` matches: 10,702 rows (8,610 not). Whitespace rows 1,283; lowercase rows 2,717.
- Correct resolution of rows: exact after trim/upper 13,529; unique number 5,039; number + name tie-break 578; orphan 166. Unresolved ambiguous: 0. Name disagrees with id where name present: 0.
- Renamed accounts (billing name not in CRM): 380 accounts, 1,301 rows.

## Answer

Active window: succeeded charge with 2026-09-01 < date <= 2026-11-30 (90 days), account_type customer.

- **Correct: 3,748**
- Resolved accounts with in-window succeeded charge: 3,779, of which 31 internal.
- Orphan refs in window: 70 distinct, 148 rows.

Reconciliation: 2,326 (exact) → 2,787 (+461 trim/upper) → 3,661 (+874 unique zero-stripped numbers) → 3,748 (+87 name-resolved collision refs). 461 + 874 + 87 = 1,422 = 3,748 − 2,326.

Collision pairs (200): both twins active 86, one active 89, none 25; 261 active accounts in pairs; 306 in-window ambiguous rows covering 115 accounts; 87 accounts active only via ambiguous refs.

## Naive alternatives

| method | count |
|---|---|
| shipped script (exact join) | 2,326 |
| trim + upper join | 2,787 |
| int key, distinct key | 3,662 |
| int key, CRM dedup keep first / last | 3,660 / 3,659 |
| int key, m:n merge, distinct customer_id | 3,832 |
| exact then int fallback, m:n / keep first | 3,792 / 3,738 |
| pad-by-length heuristic (<5 digits → legacy) | 3,718 |
| zero-pad to 6 digits | 3,363 |
| name-only join | 3,483 |
| billing distinct trimmed refs, no join | 4,057 (raw refs 4,949) |
| CRM lifecycle_stage == active | 4,729 |
| union stage-active ∪ billing refs | 6,100 |
| counting failed charges too | 4,246 |
| including internal | 3,779 |

## Window sensitivity (correct | naive exact)

- 91 days incl. 2026-09-01: 3,748 | 2,331 (145 succeeded rows dated 2026-09-01)
- 60 days: 3,747 | 2,225
- 120 days: 4,752 | 2,925
- November only: 3,710 | 2,074
