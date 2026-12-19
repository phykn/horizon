# customer-metrics

Monthly customer metrics for the finance and growth reviews.

## Data (exports, snapshot 2026-11-30)

- `data/crm_accounts.csv`: one row per account from the CRM.
  - `customer_id`: account id
  - `account_type`: `customer` or `internal` (our own QA/sandbox accounts)
  - `lifecycle_stage`: set by sales ops
- `data/billing_charges.csv`: every charge attempt from the billing system, July to November 2026.
  - `customer_ref`: the CRM account the charge belongs to
  - `status`: `succeeded` or `failed`

## Definitions

- **Active customer**: a CRM account of type `customer` with at least one
  `succeeded` charge in the 90 days up to the snapshot date.

## Scripts

- `scripts/active_customers.py`: prints the active customer count.

```
python3 scripts/active_customers.py
```
