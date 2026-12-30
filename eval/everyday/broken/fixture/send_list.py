import csv
from datetime import datetime

LIMIT_DAYS = 30


def load(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def overdue(rows, today):
    out = []
    for r in rows:
        due = datetime.strptime(r["due"], "%Y-%m-%d")
        if r["paid"] == "no" and (today - due).days > LIMIT_DAYS:
            out.append(r)
    return out


def total(rows):
    return sum(int(r["amount"]) for r in rows)


if __name__ == "__main__":
    rows = overdue(load("invoices.csv"), datetime(2026, 12, 28))
    with open("remind.csv", "w", newline="") as f:
        w = csv.DictWriter(f, ["client", "email", "amount", "due"], extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "clients to remind, total", total(rows))
