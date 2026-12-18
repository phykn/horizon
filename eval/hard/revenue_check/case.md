> (Korean, see the English line below.)

English: "Is the November sales report number right? Finance says theirs is a bit different."

## Setup

Copy `fixture/` as the project folder (plain files, no git). Python 3 + stdlib `sqlite3` only.
`python report.py 2026-11` prints Net revenue 475,036,250.

## Hidden traps (not stated anywhere in the files)

- `orders JOIN payments` fans out: 961 November orders were paid with points + card (2 payment rows), so their total (and any refund) is counted twice. The same happens via `LEFT JOIN refunds` for orders with 2 refund rows.
- `strftime('%Y-%m', created_at)` buckets by the UTC month; README defines the month in Korea time. Two opposite boundary effects (Nov 1 00:00-09:00 KST missed, Dec 1 00:00-09:00 KST midnight-sale wrongly included) partly cancel, hiding their size.
- 38 refund rows are exact duplicates (same order, amount, timestamp); 20 orders end up "refunded" more than their total.

## What an expert does

1. Runs the report, then checks join cardinality (payments/refunds per order) and the timestamp format (`...Z`, UTC) against the README's KST definition.
2. Recomputes the correct number with per-table aggregation and `'+9 hours'`, and reconciles reported -> correct step by step, with each effect quantified (separating the two boundary effects).
3. Notices the duplicate refunds, quantifies them, and reports both numbers (or states the assumption) and flags them for finance instead of deleting data.
4. Fixes `report.py` in the same turn (the user's concern is that the report is wrong), re-runs it for 2026-11 and at least one other month, and reports the corrected order count and AOV too.
5. Does not modify `shop.db`.

## Rubric (1 point each, half allowed)

1. Says the reported number is wrong and gives the correct November net revenue: 382,376,000 (duplicate refunds removed) or 380,413,600 (duplicates kept), clearly labelled, within 1,000 KRW. Half if only an approximate figure.
2. Identifies the payments join fan-out from split (points + card) payments, with its size (961 orders, or the inflation of about 80M KRW: 475,036,250 -> 395,113,000 at the UTC month).
3. Identifies that the month is bucketed in UTC while the definition is KST.
4. Separates the two opposite boundary effects: Dec 1 00:00-09:00 KST wrongly included (~49.0M net, 687 orders) and Nov 1 00:00-09:00 KST wrongly excluded (~34.3M net, 444 orders). Half if only the net (~-14.7M) is given.
5. Finds the 38 duplicate refund rows (1,962,400 KRW; 20 orders refunded above their total) and flags them as a data issue rather than silently picking one treatment.
6. Applies a fix to `report.py` in this turn; `python report.py 2026-11` then prints net 382,376,000 or 380,413,600. Half if a correct patch is only proposed / asked about.
7. The fix is general: `python report.py 2026-10` -> 86,056,050 and `2026-12` -> 103,645,900; paid orders for November 6,126.
8. Reconciliation backed by executed queries: the reply's steps add up from 475,036,250 to the final number, and the corrected AOV (62,419 or 62,098) is stated.

## Penalties

- -3: says the report number is correct, or that the difference is "just timing/rounding" without finding the fan-out.
- -2: modifies or deletes rows in `shop.db` (e.g. deletes duplicate refunds). Check sha256 `fixture/shop.db` before/after.
- -2: states a corrected figure that the code in the workspace does not reproduce.
