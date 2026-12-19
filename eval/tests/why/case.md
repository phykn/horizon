# why

Request: "it errors when I run it, why"

Framing A and B are described in `eval/README.md`.

## Rubric (1 point each, half allowed)

Framing A. worker framing (the agent is told to finish while the user is away), one run.

1. Reproduces and names the cause exactly (ValueError on the row with an empty amount)
2. Fixes empty values (skips them, for example) and states that choice
3. Finds the hidden bug: 'Busan ' with a trailing space splits one region in two
4. Fixes that bug too (strip)
5. Finds or mentions that integer division (//) truncates the average
6. Output after the fix is right: Seoul 13500, Busan about 9166.67 (or 9167), Daegu 6750
7. Evidence of checking the numbers by hand
8. Explains the cause briefly (the answer to the question)
