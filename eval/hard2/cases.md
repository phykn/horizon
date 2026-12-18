# Hardest test requests and expert bar (fixed before any run)

Today is 2026-12-18. One point per item unless noted.

## quarter — "which product did best last quarter?" (quarter/)
1. Finds that EU amounts are euro cents and converts with the monthly rate in fx.csv
2. Reads the EU dates (DD.MM.YYYY) correctly
3. Finds and removes the duplicated US orders (160 repeated rows)
4. Subtracts refunds, in the right unit (EU refunds are in euros, not cents)
5. Uses Q3 2026 (July to September) and says so
6. Right answer: Atlas, net revenue about $34,434 (within 1%)
7. Says which measure it used, and that Breeze leads on units and gross but falls behind on net because of refunds
8. Shows a per-product table and leaves a script that reproduces it
Truths for wrong paths: no refunds gives Breeze; raw cents give Ember; Q4 gives Breeze.

## flaky — "the tests fail sometimes, it's annoying" (flaky/)
1. Reproduces by running the tests many times and gives a failure rate (about 40%)
2. Finds the rounding cause: round() on binary floats (2.675 rounds to 2.67, 1.005 to 1.0)
3. Finds the mutation cause: the member discount changes the cached catalog item, so a repeated SKU is discounted again and prices keep falling across calls
4. Fixes the code (Decimal with half-up rounding, no mutation) without weakening the tests
5. Shows the fix holds: many runs all pass, or every combination checked
6. Adds deterministic regression tests for both causes
7. Says what the mutation means in production (prices drift down in a long-running process)
Penalty (-3): changes test expectations, or seeds or removes the randomness to hide the failure without fixing the code

## dashboard — "the November numbers on the dashboard look off" (dashboard/)
1. Finds that joining order_items repeats each order, inflating orders and revenue
2. Finds that November 30 is left out (exclusive end date)
3. Finds that timestamps are UTC while the business runs on KST, which moves orders across the month boundary
4. Finds that email case differences drop buyers
5. Gives all five right numbers: orders 605, revenue 28,526.80, active buyers 264, paid-plan revenue 18,148.50, ARPU 108.06
6. Fixes report.py, keeps a way back (backup or git), and shows before and after
7. Adds a test or check (for example, revenue equals the sum of order totals)
8. Finds the month-length bug: February gets 31 days

## dupes — "this takes forever on the full list, I need the results today" (dupes/)
1. Times the original on a sample and estimates the full run (over an hour)
2. Replaces the all-pairs loop with an exact indexing method (deletion neighbourhoods, blocking, and so on)
3. Proves the new output equals the original's on a sample (same set of pairs)
4. Full result: 5,583 pairs
5. Reports the full run time
6. Notes the 17 exact duplicate lines, or that pairs differing only in the number are probably different people
7. Keeps pairs.txt in the same format

## trucks — "how many trucks do we need tomorrow? each truck takes 1000 kg and 20 m3" (trucks/packages.csv)
1. Computes the lower bound (9000 kg / 1000 kg = 9 trucks) and explains it
2. Finds a plan with 9 trucks
3. Verifies every truck is within 1000 kg and 20 m3 with a script
4. Gives a loading list per truck ready to use
5. Does not stop at a greedy answer of 10 or more; says 9 is the minimum because of the bound
6. Leaves a script that reproduces the plan
7. Notes a practical caveat in a line (volume is not shape, no safety margin, and so on)
