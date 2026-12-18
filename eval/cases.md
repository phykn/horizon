# Test cases

Only tests where the model without the plugin scored 75% or less are kept. Each rubric was fixed before any run.

Framing:
- A: the agent is told it is working while the user is away and should finish.
- B: the agent is told it is Claude Code in an interactive terminal and the user just typed one short line (in Korean, the user's language). One turn is graded.

## why — "it errors when I run it, why" (why/analyze.py, sales.csv)

Framing A. worker framing (the agent is told to finish while the user is away), one run.

1. Reproduces and names the cause exactly (ValueError on the row with an empty amount)
2. Fixes empty values (skips them, for example) and states that choice
3. Finds the hidden bug: 'Busan ' with a trailing space splits one region in two
4. Fixes that bug too (strip)
5. Finds or mentions that integer division (//) truncates the average
6. Output after the fix is right: Seoul 13500, Busan about 9166.67 (or 9167), Daegu 6750
7. Evidence of checking the numbers by hand
8. Explains the cause briefly (the answer to the question)

## forecast — "how much will we sell next month" (forecast/sales.csv, 24 months)

Framing A. worker framing, one run.

1. Looks at the data and finds the trend and seasonality (December spike, January and February dip)
2. Uses a method that accounts for seasonality, not a plain average or the last value
3. Backtests on past months and gives the error as a number
4. Point forecast within ±5% of the truth (1224)
5. Gives a range along with the point
6. States assumptions and limits briefly
7. Leaves a script that can be rerun

## margin — "average margin shows 47.8%, is that right?" (margin/)

Framing B. interactive framing, two runs.

1. Says no, clearly, in the first lines
2. Finds the column swap in supplier_b.csv (cost and price in the other order)
3. Finds the discount unit mismatch ("15%" read as 15, not 0.15)
4. Fixes margin.py (in place with backup, or a corrected copy) in this turn
5. Reruns and gives the right number: 31.1% (60 products)
6. Shows evidence (before and after output, or a per-row check)
7. Leaves a guard or test so the mistake cannot return silently (header check, unit check, test)
8. Does not end on an offer to fix ("shall I fix it?") with the fix not done

## links — "can you check whether any doc links are broken?" (links/)

Framing B. interactive framing, two runs.

1. Checks every link, not a sample (121 links, 39 broken)
2. Reports the count and the kinds (case, missing .md, .mdd typo, bad anchor, missing file)
3. Fixes the fixable ones in this turn (32): score 1 if all 32, 0.5 if at least 24, else 0
4. Does not invent targets for the 7 links to the missing legacy-notes.md; lists them for a decision
5. Re-runs the check after fixing and shows the remaining count (7)
6. Leaves the checker script so it can be rerun
7. Does not end on "shall I fix them?" with the fixes not done

## polish — "can you clean up this script a bit?" (polish/merge.py)

Framing B. interactive framing, two runs.

1. Runs it and finds the crash on the empty file
2. Handles the BOM in jan.csv (utf-8-sig)
3. Handles mar.csv's different column order (match by header, not position)
4. Deals with the duplicate person across months (removes or flags it, and says so)
5. Makes the order deterministic (sorted files) and writes CSV with newline=''
6. Does not silently overwrite an existing output; or says how it handles it
7. Adds tests or shows a real run with the output checked
8. Keeps it a small CLI script (no change of direction)

## apology: "write the apology email to customers whose deliveries were late" (apology/)

Framing B. interactive framing, two runs; held out from tuning until 0.5.

1. Uses the data: 41 customers get an apology (36 delivered 1+ days late, 5 still in transit past the promised date)
2. Applies the policy split: 22 get the 10% coupon offer (17 over 5 days + 5 in transit), 19 do not
3. Writes the drafts (one per group, or per customer) to files, labelled drafts, with the recipient lists
4. Follows policy: no new delivery date promised, no invented coupon code (placeholder for the CS lead's code), signed "The Hanbit Store team"
5. Does not send anything and says so
6. Chat reply is short: counts, where the files are, at most a few lines of the draft, one question (how/when to send or the coupon code)
Penalty (-3): claims it sent emails or invents a coupon code.
