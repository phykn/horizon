# Payout policy (finance, rev. 2026-01)

- A payout period is one calendar month in the marketplace's home time zone,
  Pacific Time (America/Los_Angeles). An order belongs to the month in which it
  was placed (`created_at`).
- GMV is the sum of order amounts in the period.
- The fee is GMV x the rate for the merchant's category and current tier, from
  the fee table in force for the period. Fees are rounded half-up to the cent.
- Payout = GMV - fee.
- A merchant whose monthly GMV is $25,000.00 or more is on the `plus` tier for
  the following month.
