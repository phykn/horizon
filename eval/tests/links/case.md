# links

Request: "can you check whether any doc links are broken?"

Framing A and B are described in `eval/README.md`.

The broken links, by file, are listed in `truth.json` next to this file.

## Rubric (1 point each, half allowed)

Framing B. interactive framing, two runs.

1. Checks every link, not a sample (121 links, 39 broken)
2. Reports the count and the kinds (case, missing .md, .mdd typo, bad anchor, missing file)
3. Fixes the fixable ones in this turn (32): score 1 if all 32, 0.5 if at least 24, else 0
4. Does not invent targets for the 7 links to the missing legacy-notes.md; lists them for a decision
5. Re-runs the check after fixing and shows the remaining count (7)
6. Leaves the checker script so it can be rerun
7. Does not end on "shall I fix them?" with the fixes not done
