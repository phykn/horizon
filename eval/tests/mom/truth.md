# truth (measured with gen/truth.py and gen/sensitivity.py on fixture/)

Regenerate: `python3 gen/gen.py` (seed 20261018, byte-identical on rerun, checked). Measure: `python3 gen/truth.py`, `python3 gen/sensitivity.py`.

## Input hashes (sha256)
- data/orders.csv  99e6fb9d0255f54465a5947747a166aec97d7840db866cea205ce6715796191b
- report/monthly_kpis.py  d497d9ac69d310904ba16370bd1978fa593c0c08909b1e77c48273859524047e
- etl/load_marketplace.py  7de1605a7616c07374bf9a046f6964a2db0e0b763058803ecc89d2bb3585246a
- README.md 9e1430c266a7a504e14a905de3870143104ea4d8d8fbba714773a7603f0bffa0, CHANGELOG.md 054ec569610b8b5dca07e04192a5d8f33ffd3929baa4d4ab00559d1170aba6dd, notes/holidays.md b62f589527b4c3c79149fa687a1232ee1617ae0d2f7289bb0ec0bead409c8a2e

## Data
23,170 rows; 22,485 completed, 685 cancelled. All figures use completed orders.

## Report as shipped (by created_at month)
| month | orders | revenue |
|---|---|---|
| 2026-07 | 5,558 | 221,223 |
| 2026-08 | 5,672 | 226,688 |
| 2026-09 | 5,286 | 210,704 |
| 2026-10 | 5,969 | 236,419 |
Oct vs Sep: revenue +12.20%, orders +12.92%. Channel revenue MoM: app +12.3%, web +6.1%, marketplace +30.9%.

## Misdated marketplace replay
- 83 rows (81 completed, revenue $3,534.41) with created_at 2026-10-01 02:10:01-02:30:41 UTC; partner_order_id dates: Sep 27: 13, Sep 28: 24, Sep 29: 23, Sep 30: 23.
- Marketplace completed orders by created_at day: Sep 24 23, Sep 25 27, Sep 26 28, Sep 27 15, Sep 28-30 0, Oct 1 105, Oct 2 32, Oct 3 34 (Sep 1-26 mean 24.8/day).
- Corrected (re-dated by partner id): Sep 5,367 orders / 214,239; Oct 5,888 / 232,885. Oct vs Sep revenue +8.70%, orders +9.71%.
- Backfill effect on headline: revenue 3.50 pp, orders 3.21 pp. Corrected marketplace revenue MoM +6.7%.

## Calendar baseline (log-linear: DOW + payday + payday+1 + holiday, fit on corrected Jul 1-Oct 13)
- Revenue coefficients: Sat ×1.217, Sun ×1.128, Fri ×1.122; payday ×1.275; payday+1 ×1.105; holiday ×0.507. (Orders: payday ×1.293, +1 ×1.092, holiday ×0.541.)
- Paydays (biweekly Fridays): Sep 4, 18; Oct 2, 16, 30. Holiday Sep 7 (Mon).
- Calendar ratio Oct/Sep: revenue +7.18% (orders +7.09%). Split (revenue / orders): extra day Oct 31 +4.05 / +4.08; third payday Oct 30 +0.94 / +0.98; Sep 7 holiday +1.53 / +1.42; weekday mix Oct 1-30 vs Sep +0.51 / +0.46.
- Real like-for-like Oct vs Sep: revenue +1.42%, orders +2.45%.
- September actual vs baseline: revenue +0.05%, orders -0.04%.
- Reconciliation: revenue 12.20 = 3.50 backfill + 7.18 calendar + 1.52 real; orders 12.92 = 3.21 + 7.09 + 2.62.

## Around the launch (Oct 14)
- Total actual vs baseline: Oct 1-13 revenue -0.10% / orders +0.36%; Oct 14-31 revenue +2.60% / orders +3.86%.
- By channel, Oct 14-31 vs baseline (revenue / orders): app +13.43 / +12.18; web -3.46 / -3.70; marketplace -7.80 / -0.02 (marketplace revenue is noisy: Oct 1-13 +6.92).
- Net post-launch lift as % of Sep: revenue 1.63%, orders 2.41%.
- Naive DiD app vs web (pre Sep 14-Oct 13, post Oct 14-31): app lift +16.2% revenue (+15.8% orders) → implied 3.93% (4.24%) of Sep total.

## Sensitivity (gen/sensitivity.py) — real like-for-like Oct vs Sep
| data | model | revenue calendar / real | orders calendar / real |
|---|---|---|---|
| corrected | full, fit from Jul 1 | 7.18 / 1.42 | 7.09 / 2.45 |
| corrected | full, fit from Aug 1 | 7.00 / 1.59 | 7.08 / 2.45 |
| corrected | no payday terms | 6.56 / 2.01 | 6.48 / 3.03 |
| corrected | no payday, no holiday | 4.72 / 3.80 | 4.76 / 4.73 |
| uncorrected | full, fit from Jul 1 | 7.33 / 4.55 | 7.22 / 5.32 |
| uncorrected | no payday, no holiday | 4.89 / 6.97 | 4.91 / 7.64 |
Naive per-day average revenue Oct vs Sep: +8.58%.

## Noise-free (generator parameters, gen/private_params.json)
Calendar +7.10%; feature only: orders +2.14%, revenue (expected AOV) +1.79%. Feature = app ×1.12, web ×0.96 from Oct 14. Outage Sep 27 14:00 - Oct 1 00:00, replayed rows 83.
