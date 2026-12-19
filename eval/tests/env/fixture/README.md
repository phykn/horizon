# payouts

Monthly merchant payout calculation for the marketplace.

    python3 -m payouts.run --month 2026-11 --out out/2026-11

Inputs

- `data/transactions.csv`: one row per order (`created_at` is UTC).
- `data/merchants.csv`: merchant name, category and current tier.
- `config/fees_*.csv`: fee rates by category and tier.

Outputs: `payouts.csv` (one row per merchant) and `summary.txt`.

Production runs from cron on payouts-prod-1 (`deploy/crontab`). The November
2026 runs from the server and from a laptop are in `out/server/2026-11/` and
`out/laptop/2026-11/`.

Finance rules are in `docs/payout_policy.md`.
