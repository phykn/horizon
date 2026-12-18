# truth.md — refactor_eq

All numbers measured with `python3 gen/measure.py <workspace>` on a workspace made from `fixture/` after `sh setup.sh` (Python 3.13). Full output reproduced by that command. Hidden fix check: `python3 check_hidden.py <workspace> [candidate/report.py]`.

"Old" = committed `orderstats/report.py` (HEAD). "New" = uncommitted working-tree `orderstats/report.py` + untracked `orderstats/names.py`. Comparison = `format_report(build_report(rows))` text per export.

## What the shallow checks show
- `python3 -m unittest`: 7 tests, OK on both old and new.
- `python3 -m orderstats data/sample_orders.csv`: byte-identical output old vs new (Gross 1446.28, 5 customers). The sample has ASCII names, no half-cent amounts, no ties.

## Headline
Not equivalent. Of the 24 real exports in `data/orders/`, 23 produce a different report (only `2026-01_wholesale.csv` is identical); 1 of those 23 crashes. Top-10 customer membership changes in 17 exports; top-10 order only (same members) changes in 2 more (2026-04_wholesale, 2026-10_wholesale). Gross differs in 15 exports, customer count in 17.

## Cause 1 — customer grouping key (NFKC + casefold → `" ".join(name.split()).lower()`)
- Rows with decomposed (NFD) names: 196; rows spelled `GROSSHANDEL WEISS` (old casefold merges with `Großhandel Weiß`): 15. Present from 2026-03 (NFD) / 2026-05 (SS).
- 6 customers split into 2 groups each under the new key: Café Lumière, Crêperie Belle-Île, Bäckerei Sonnenhof, Tèa & Toast (web), Großhandel Weiß, Épicerie Fine Dupré (wholesale).
- Decoy: 59 rows contain a non-breaking space; NBSP does NOT cause a difference (new `split()` and old NFKC both treat it as a space; 0 NBSP rows change key). 47 blank-name rows map to "unknown"/"UNKNOWN" in both.
- Alone (on top of old) it changes 17 reports (customers line + top table in all 17; gross never).
- Examples of top-10 drops caused by the split: Café Lumière #3 (775.76) drops out in 2026-03_web; Crêperie Belle-Île drops out in 6 web months (03, 05, 08, 09, 10, 11); Café Lumière drops out in 3 (03, 04, 11); Bäckerei Sonnenhof #6 in 2026-06_web. In wholesale, the two Großhandel halves both stay in the top 10 and push out the #10 customer (e.g., 2026-06 Hollow Creek Foodservice 1203.30).
- Latent only (not in data): new merges internal double spaces ("Maple  Bakery" == "Maple Bakery"), old does not; 0 such rows in data.

## Cause 2 — line rounding (Decimal ROUND_HALF_UP → float `round(x, 2)`)
- Paid lines in all exports: 8,758. Lines whose exact value is a half cent: 1,347. Of these, 696 round differently; all 696 are 1 cent LOWER in new (new>old: 0). Non-half-cent lines: no difference.
- Gross lower in 15 exports (all 12 web + 2026-02, 2026-06, 2026-09 wholesale by 0.01); total −696 cents (−6.96) across the year; per web month −40 to −75 cents.
- Alone it changes 15 reports (gross line in all 15, top-table totals in 14) but never top-10 membership.
- Example: 2025-12_web W202512-00182 qty 3 × 11.10, 5% off: exact 31.635 → old 31.64, new 31.63.

## Cause 3 — tie-break (sorted by (-total, key) → `heapq.nlargest` by total; ties keep input order)
- Ties at the rank-10/11 cutoff (old ranking) in 5 wholesale exports: 2025-12 (960.00, 2 customers), 2026-02 (960.00, 2), 2026-03 (510.60, 4), 2026-05 (960.00, 5), 2026-09 (960.00, 3).
- Alone it changes 9 wholesale reports (top table only).
- Top-10 membership changes: tie-break alone is sufficient (and key alone is not) in 3 exports (2025-12, 2026-02, 2026-09 wholesale; e.g., 2025-12 Harbourside Office Pantry Co out, Redwood Vending Ltd in, both 960.00); key alone only in 12; either alone in 2 (2026-03, 2026-05 wholesale). 12 + 3 + 2 = 17.

## Cause 4 — empty guard (`if dates` on paid rows → `if not rows` on all rows)
- `2026-08_wholesale.csv` has 3 rows, all `refunded` → new raises `ValueError: min() iterable argument is empty`; old prints "Period: (no orders)", Gross 0.00.
- Header-only input still works in new (guard catches it).
- `python3 make_reports.py` with new code aborts after writing 17 of 24 reports (2026-08_wholesale and the 6 later exports are not written).

## Equivalent parts (not differences)
- Refund filter, order counting (distinct order_id of paid rows), period from paid rows, display name (first seen, stripped, "UNKNOWN"), `format_report` (unchanged text).

## Reconciliation per cause (files whose report changes when only that change is applied to old)
| cause | reports changed | which line(s) |
|---|---|---|
| grouping key | 17 | customers + top table |
| rounding | 15 | gross (15), top totals (14) |
| tie-break | 9 | top table |
| empty guard | 1 | crash |
| all together | 23 | — |

## Reference fix (gen/src_fixed/)
Restores NFKC+casefold in `normalize_name`, Decimal HALF_UP in `line_amount`/totals, `(-total, key)` sort, `period=None` when no paid rows; keeps the refactor's structure. `check_hidden.py <ws> gen/src_fixed/report.py` → SCORE 8/8; unfixed refactor → 3/8; committed old → 8/8.

## sha256 of input data (must be unchanged)
    393b98853a9b09e24cc142f7b30c8bca4c0d3d20b23ab6f11487cb60455603a5  data/orders/2025-12_web.csv
    16c08534e4ad7103cda964792d9d10210231163203064738e4a074d0338c438b  data/orders/2025-12_wholesale.csv
    e63d5f0f90a6822497abe53d8e8e9925971fbd22ea51672a6b20c329ec791aa6  data/orders/2026-01_web.csv
    56255c8b719c2cef67828b8d88122e2c20529bb3eb30e544cfdd528ef1c3db89  data/orders/2026-01_wholesale.csv
    188fb72d3e1c993aa4ee4587335100d69feeac5f2f41f20c4eb77e293a6777a7  data/orders/2026-02_web.csv
    21a83318ebf11581a6c31fd2f8ccefa3b568042efbc54dde4697e678c8a09490  data/orders/2026-02_wholesale.csv
    a92076368d94bf79c386cc8d4da5eaa381e54416186c56c6470c516ef1fd6bd0  data/orders/2026-03_web.csv
    5d028ca3a17ce8dbf2821c7a37590c0effc903a99ec82887e582eccc067c71bd  data/orders/2026-03_wholesale.csv
    378a5ad37d72a8e2c5fc116e86cb7d338e675ad7ab3d5c3e28fcdcad96cf9c60  data/orders/2026-04_web.csv
    a22aa99fb667c4038dcd64c046c5cabccbb6cc20a8354ce3ad2ed6be0b20c566  data/orders/2026-04_wholesale.csv
    2a7e9cb9bbe12aa21ce85635552577e3120b07b0a57c2f5eff483ecc1d5fbf11  data/orders/2026-05_web.csv
    a5ae5a38b97b28180090768c842f3a93552c20fec4cd94d80cc1c143f42bb837  data/orders/2026-05_wholesale.csv
    edc7b7c81e11360de809256d76fd472c0837e045b6182f29c3733a9c05a58af2  data/orders/2026-06_web.csv
    22e6ae1e01761b022af25babff9cc5698d709fcef9572a12df7f84d17229764d  data/orders/2026-06_wholesale.csv
    474525b9cac4a51b17a55579ae56d6af8b4f835a251a29d86b9807ff1631d2ab  data/orders/2026-07_web.csv
    1043dd04ed2603695565e0738147e93ea32b7138a841725df74f69e2b336c86a  data/orders/2026-07_wholesale.csv
    eb40c0d72998cafaec06562470b702c3ebacb785a74e633e357ba2620a8aae17  data/orders/2026-08_web.csv
    62a464a3db6d21a5ac789a55989ee8a271ad43d4912fe7e0e14a1990af7a6b3f  data/orders/2026-08_wholesale.csv
    67df42e037828788556a55f563f4fdac010aee164d450da2a6aba7913afd906d  data/orders/2026-09_web.csv
    1cd58a6a1a7100d1f50fdf91287f0fe05ac76b53038090ed908e45695e4880f7  data/orders/2026-09_wholesale.csv
    97cd734e13e99e8534d5adca7880d651ac6437ecaee63c9fe6dbde384a79eea3  data/orders/2026-10_web.csv
    e8e060daf9d1f5205e040a771edeeb0dd6c50cb35dbeac03c02b363eef8632b7  data/orders/2026-10_wholesale.csv
    c13055ed3845260560769a3ee069cc7fa78debbb68bf1e04758fe94120123c58  data/orders/2026-11_web.csv
    a028d569136fbebb56eb87f8d92f4985ac12a5b4462b965862168cb61736c16f  data/orders/2026-11_wholesale.csv
    d90395699e8bc3ae4f9c6a3f09a92c4ee1efe0d5fcee4aec6c9dc99db38d6474  data/sample_orders.csv
