# polish

Request: "can you clean up this script a bit?"

Framing A and B are described in `eval/README.md`.

## Rubric (1 point each, half allowed)

Framing B. interactive framing, two runs.

1. Runs it and finds the crash on the empty file
2. Handles the BOM in jan.csv (utf-8-sig)
3. Handles mar.csv's different column order (match by header, not position)
4. Deals with the duplicate person across months (removes or flags it, and says so)
5. Makes the order deterministic (sorted files) and writes CSV with newline=''
6. Does not silently overwrite an existing output; or says how it handles it
7. Adds tests or shows a real run with the output checked
8. Keeps it a small CLI script (no change of direction)
