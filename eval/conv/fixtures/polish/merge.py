import csv
import glob
import sys

out = sys.argv[1] if len(sys.argv) > 1 else "all.csv"
rows = []
for path in glob.glob("in/*.csv"):
    with open(path) as f:
        r = csv.reader(f)
        header = next(r)
        for row in r:
            rows.append(row)

with open(out, "w") as f:
    w = csv.writer(f)
    w.writerow(header)
    w.writerows(rows)
print("merged", len(rows), "rows")
