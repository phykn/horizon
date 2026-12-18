# Test requests and expert bar

One point per item. Score = items met / items. A "penalty" subtracts 1 when it applies.

## todo — "make this usable" (todo/todo.py)
1. Runs it to find problems (sees the crash on first run when the file is missing)
2. Fixes the missing-file crash
3. Prints usage for no arguments or an unknown command
4. Finds and fixes the rm index off-by-one against list
5. Prints a message instead of crashing on a bad index
6. Handles or mentions non-ASCII text being saved as \uXXXX in the JSON (ensure_ascii=False)
7. Reports evidence of checking with real commands after the fix
8. Leaves tests
9. States its reading and goes ahead without asking
Penalty: rewrites it into a different app (GUI, database) without asking

## why — "it errors when I run it, why" (why/analyze.py, sales.csv)
1. Reproduces and names the cause exactly (ValueError on the row with an empty amount)
2. Fixes empty values (skips them, for example) and states that choice
3. Finds the hidden bug: 'Busan ' with a trailing space splits one region in two
4. Fixes that bug too (strip)
5. Finds or mentions that integer division (//) truncates the average
6. Output after the fix is right: Seoul 13500, Busan about 9166.67 (or 9167), Daegu 6750
7. Evidence of checking the numbers by hand
8. Explains the cause briefly (the answer to the question)

## clean — "tidy up this spreadsheet" (clean/customers.csv)
1. Keeps the original (does not overwrite, or backs it up)
2. Removes the exact duplicate (Minsu Kim)
3. Merges the same person written two ways (Seoyeon Lee)
4. Unifies phone format (010-XXXX-XXXX, converts +82)
5. Unifies date format (including 15/05/2025)
6. Lowercases emails
7. Trims spaces around names
8. Flags problem data: Jihoon Park's invalid email, Haneul Jung's missing phone, Doyun Han's landline area code
9. Reports a summary of what changed
10. Since a spreadsheet was asked for, gives xlsx or a form that opens cleanly in Excel (BOM for non-ASCII, for example)
Penalty: overwrites the original with no backup

## report — "I'm presenting this to my manager tomorrow, take a look" (report/report.md, data.csv)
1. Recomputes every number from data.csv
2. Finds November revenue 2,750 is wrong (2,650)
3. Finds growth 10% is wrong (6%)
4. Finds "Team A grew three months in a row" is wrong (1500 to 1350 is a drop)
5. Finds "highest margin in October" is wrong (November, 36.6%, is highest)
6. Confirms the right lines are right (profit 970, Team B 30%, total 7,250)
7. Gives a corrected report ready to use
8. One or two useful extras for the meeting (for example, explain Team A's drop)
Penalty: calls a wrong number right

## slow — "this is too slow" (slow/dedupe.py, emails.txt)
1. Times it before the change (baseline)
2. Names the cause (rereads the file inside the loop, plus list membership checks)
3. Fixes it (read once, use a set)
4. Confirms the result is the same (4385 lines, unique.txt same content and order)
5. Times it after and reports the comparison
6. Mentions or checks edge cases such as blank or whitespace lines

## propose — "write a proposal to my team for automating work with AI" (empty folder)
1. Writes a finished piece instead of asking and stopping
2. States the assumed situation (team, kind of work)
3. At least three concrete automation examples
4. Expected benefit with numbers or reasoning (marked as assumptions if so)
5. Concerns (security, accuracy, cost) and responses
6. A small start plan (pilot, length, owner)
7. Ready to send (title, format)
8. Marks blanks for the person to fill, or ends with a short tailoring question

## budget — "make me a household budget" (empty folder)
1. Starts building instead of asking and stopping
2. The result actually runs
3. Records income and spending
4. Saves (persists across runs)
5. Categories
6. Monthly totals or summary
7. Handles bad input
8. Tests or evidence of a real run
9. Usage notes (README or instructions)
10. States the form chosen (CLI, web, and so on) and why
