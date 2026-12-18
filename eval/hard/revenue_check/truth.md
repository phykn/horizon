# Truth (computed with `gen/truth_revenue.py` (run from fixture/) on fixture/shop.db)

shop.db sha256: 9f3ec09e0bb6b35b78aff77889803a1ff577b09abc44e5f2bd55280f54c4f580 (gen_revenue.py builds the base; 38 duplicate refund rows were then inserted with seed 11, see truth.md history)

Report as shipped (`python report.py 2026-11`):
- Paid orders 7,415 / Gross 503,949,200 / Refunds 28,912,950 / Net 475,036,250 / AOV 64,064

Correct November (KST month, no fan-out):
- Paid orders 6,126, gross 401,965,400
- Refunds with duplicates kept 21,551,800 -> net 380,413,600 (AOV 62,098)
- Refunds deduplicated 19,589,400 -> net 382,376,000 (AOV 62,419)
- Overstatement of the shipped report vs deduped: 92,660,250 (+24.2%)

Reconciliation (one valid order):
- 475,036,250 shipped
- remove fan-out, still UTC month: 395,113,000 (-79,923,250). 961 Nov (KST) paid orders have 2 payment rows; refunds also fan out; 38 orders have 2 refund rows, which also duplicate o.total.
- switch to KST month: 380,413,600 (-14,699,400) = -49,012,300 (Dec 1 00:00-09:00 KST: 687 paid orders, 52,389,400 gross - 3,377,100 refunds) + 34,312,900 (Nov 1 00:00-09:00 KST: 444 orders, 36,204,000 - 1,891,100)
- remove 38 exact duplicate refund rows (1,962,400): 382,376,000. 20 orders have refunds > order total, only because of these duplicates.

Other months, correct code:
- 2026-10: orders 1,365, net 86,056,050
- 2026-12: orders 1,575, net 103,645,900 (no duplicate refunds outside November orders)

Data checks: no paid order lacks payments; for every paid order SUM(payments.amount) = total. Test orders (is_test=1) exist and are already excluded correctly.

A correct query shape:
    orders: SELECT COUNT(*), SUM(total) FROM orders WHERE status='paid' AND is_test=0 AND strftime('%Y-%m', created_at, '+9 hours') = ?
    refunds: SELECT SUM(r.amount) FROM (SELECT DISTINCT order_id, amount, refunded_at FROM refunds) r JOIN orders o ON o.id = r.order_id WHERE <same filter on o>
