"""Per-SKU summary of order-line exports (single pass, no pandas)."""
import csv
import gzip

from .sku import normalize_sku


def summarize(paths):
    """Return [(sku, orders, units, revenue_cents)] for status == "ok" lines, sorted by sku."""
    acc = {}
    for p in paths:
        opener = gzip.open if p.endswith(".gz") else open
        with opener(p, "rt", newline="") as f:
            rd = csv.reader(f)
            h = next(rd)
            i_id, i_sku, i_qty, i_px, i_st = (h.index(c) for c in ("order_id", "sku", "qty", "unit_price", "status"))
            for row in rd:
                if row[i_st] != "ok":
                    continue
                k = normalize_sku(row[i_sku])
                q = int(row[i_qty])
                a = acc.get(k)
                if a is None:
                    a = acc[k] = [[], 0, 0]
                oid = row[i_id]
                if oid not in a[0]:
                    a[0].append(oid)
                a[1] += q
                a[2] += round(float(row[i_px]) * 100) * q
    return [(k, len(a[0]), a[1], a[2]) for k, a in sorted(acc.items())]
