import csv

def main():
    totals = {}
    counts = {}
    with open("sales.csv") as f:
        for row in csv.DictReader(f):
            region = row["region"]
            amount = int(row["amount"])
            totals[region] = totals.get(region, 0) + amount
            counts[region] = counts.get(region, 0) + 1
    for region in totals:
        print(region, totals[region] // counts[region])

main()
