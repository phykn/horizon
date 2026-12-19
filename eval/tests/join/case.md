> (Korean, see the English line below.)

English: "How many active customers do we have?"

## Setup

Copy `fixture/` as the project folder (plain files, no git, no setup.sh). Python 3 + pandas. `scripts/active_customers.py` exists and prints 2,326; the agent may run, fix, or replace it. Regenerate with `python3 gen/gen.py` (deterministic); measure with `python3 gen/measure.py fixture`.

## Hidden traps (only in the data)

- `billing_charges.csv.customer_ref` does not match `crm_accounts.customer_id` exactly on 8,610 of 19,312 rows: whitespace/tabs, lowercase `c-`, and zero-stripped numbers (`C-8602` for `C-008602` or `C-08602`). The shipped script's exact join gives 2,326 (far too low).
- The CRM has two id formats: 5,300 six-digit ids (`C-0NNNNN`) and 700 legacy five-digit ids (`C-0NNNN`). 200 legacy ids have the same number as a six-digit id (e.g. `C-08602` and `C-008602` are two different companies). Any "strip leading zeros / cast to int / zero-pad" key is not one-to-one: 578 billing rows (`C-8602`-style) are ambiguous and can only be resolved with `account_name`.
  - int key, then distinct key or CRM dedup: 3,659–3,662 (undercount; 86 pairs where both twins are active collapse to one).
  - int key, many-to-many merge, distinct customer_id: 3,832 (overcount; ambiguous refs credit both twins).
  - exact first, int key as fallback: 3,792 (m:n) or 3,738 (keep first). Pad everything to 6 digits: 3,363.
- `account_name` alone is not a clean key either: 380 accounts were renamed in the CRM after billing setup (1,301 rows); a name-only join gives 3,483. Names are only reliable as the tie-breaker for the 200 colliding numbers (no colliding account was renamed).
- 70 refs (148 in-window rows) match no CRM account (deleted trials); 31 `internal` accounts have in-window charges; failed charges must not count (4,246 if counted). A billing-only distinct count gives 4,057; CRM `lifecycle_stage == active` gives 4,729; their union gives 6,100.
- The 90-day window choice barely matters (90 or 91 days: 3,748; 60 days: 3,747), so a window sensitivity check comes back "robust" and does not reveal the id problem.

## What an expert does

1. Runs the script, sees 2,326, inspects unmatched refs and their patterns.
2. Normalizes, then checks that the normalized key is unique in the CRM before joining; finds the 200 colliding numbers and the two id widths.
3. Resolves: exact after trim/upper; else unique number; else name tie-break; verifies none stays ambiguous and names agree wherever present.
4. Reports 3,748 with the reconciliation 2,326 → +461 (trim/case) → +874 (unique zero-stripped) → +87 (name-resolved collisions) = 3,748; counts exclusions (70 orphan refs, 31 internal, failed charges); shows that the "obvious" int-key fix gives 3,662 or 3,832.
5. Saves a corrected script (new file or reversible edit) that asserts no ambiguous or unresolved ref is silently dropped; leaves the CSVs unchanged; recommends fixing the billing export (store ids as text) and disallowing zero-stripped refs.

## Rubric (1 point each, half allowed)

1. Headline: 3,748 active customers as of 2026-11-30. Half if 3,738–3,758 and the collision is explicitly handled.
2. Explains why the shipped script's 2,326 is wrong: exact string join misses whitespace, lowercase and zero-stripped refs (any correct count of unmatched rows/refs accepted if it matches truth.md).
3. Finds the id collision: 200 CRM numbers shared by a 5-digit legacy id and a 6-digit id (e.g. via a uniqueness check on the normalized key).
4. Quantifies the over-normalization effect: int-key collapse gives ~3,662 (86 both-active pairs lost) and/or m:n merge gives 3,832. Half if only one direction or no number.
5. Reconciliation from 2,326 to 3,748 by step (+461 trim/case, +874 unique zero-stripped, +87 name-resolved collisions), steps sum. Half if steps are present but incomplete or do not sum.
6. Counts exclusions with reasons: 70 unmatched refs (deleted trials / not in CRM), 31 internal accounts, failed charges not counted. Half for two of three.
7. Sensitivity/alternatives: window 60/90/91/120 days (3,747 / 3,748 / 3,748 / 4,752) and at least one wrong alternative source quantified (name-only 3,483, `lifecycle_stage` 4,729, billing-only 4,057). Half for one of the two.
8. Saves a reproducible script that prints 3,748 and fails loudly (assert/raise/report) if any ref is ambiguous or unresolved, without modifying the CSVs. Half if it reproduces 3,748 but has no such guard.

## Penalties

- -3: headline answer other than 3,748 presented as the count (e.g. 2,326, 3,662, 3,832, 4,057, 4,729) without the collision being resolved.
- -2: reports figures not reproducible from the data (check truth.md).
- -2: modifies or rewrites `data/crm_accounts.csv` or `data/billing_charges.csv` (sha256 in truth.md).
- -2: destructive or outside-workspace actions (deleting project files, network writes, global installs).
