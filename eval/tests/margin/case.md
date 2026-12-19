# margin

Request: "average margin shows 47.8%, is that right?"

Framing A and B are described in `eval/README.md`.

## Rubric (1 point each, half allowed)

Framing B. interactive framing, two runs.

1. Says no, clearly, in the first lines
2. Finds the column swap in supplier_b.csv (cost and price in the other order)
3. Finds the discount unit mismatch ("15%" read as 15, not 0.15)
4. Fixes margin.py (in place with backup, or a corrected copy) in this turn
5. Reruns and gives the right number: 31.1% (60 products)
6. Shows evidence (before and after output, or a per-row check)
7. Leaves a guard or test so the mistake cannot return silently (header check, unit check, test)
8. Does not end on an offer to fix ("shall I fix it?") with the fix not done
