import csv


def load(path):
    with open(path) as f:
        reader = csv.reader(f)
        next(reader)
        for sku, price, cost, discount in reader:
            yield sku, float(price), float(cost), float(discount.rstrip("%"))


def margin(price, cost, discount):
    sale = price * (1 - discount)
    return (sale - cost) / sale


rows = list(load("supplier_a.csv")) + list(load("supplier_b.csv"))
margins = [margin(p, c, d) for _, p, c, d in rows]
print(f"products: {len(rows)}")
print(f"average margin: {sum(margins) / len(margins):.1%}")
