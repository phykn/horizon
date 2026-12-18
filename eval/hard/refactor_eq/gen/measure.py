"""Measure old (HEAD) vs refactored report on the fixture data, with per-cause attribution.

Usage: python3 gen/measure.py <fixture_or_workspace_dir>
Uses gen/src_old (== committed orderstats/report.py) and gen/src_new (== working tree
report.py + names.py; checked below).
"""
import hashlib
import heapq
import importlib.util
import sys
import unicodedata
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_pkg(pkgdir, pkgname):
    spec = importlib.util.spec_from_file_location(
        pkgname, pkgdir / "__init__.py", submodule_search_locations=[str(pkgdir)])
    pkg = importlib.util.module_from_spec(spec)
    sys.modules[pkgname] = pkg
    spec.loader.exec_module(pkg)
    return importlib.import_module(f"{pkgname}.report")


OLD = load_pkg(HERE / "src_old", "old_orderstats")
NEW = load_pkg(HERE / "src_new", "new_orderstats")
fmt = OLD.format_report


# Parametrised reference: each switch takes the old (False) or new (True) behaviour.
def hybrid(rows, key_new=False, amount_new=False, sort_new=False, empty_new=False, top_n=10):
    def key(n):
        return NEW.customer_key(n) if key_new else OLD.customer_key(n)

    def amt(r):
        return NEW.line_amount(r) if amount_new else OLD.line_amount(r)

    zero = 0.0 if amount_new else Decimal("0.00")
    if empty_new and not rows:
        return {"period": None, "orders": 0, "customers": 0, "gross": zero, "top": []}
    paid = [r for r in rows if r["status"] != "refunded"]
    cust = {}
    for r in paid:
        k = key(r["customer"])
        e = cust.setdefault(k, {"name": r["customer"].strip() or "UNKNOWN", "orders": set(), "total": zero, "k": k})
        e["orders"].add(r["order_id"])
        e["total"] += amt(r)
    dates = [datetime.strptime(r["order_date"], "%Y-%m-%d").date() for r in paid]
    if empty_new:
        period = (min(dates).isoformat(), max(dates).isoformat())
    else:
        period = (min(dates).isoformat(), max(dates).isoformat()) if dates else None
    if sort_new:
        ranked = heapq.nlargest(top_n, cust.values(), key=lambda c: c["total"])
    else:
        ranked = sorted(cust.values(), key=lambda c: (-c["total"], c["k"]))
    gross = zero
    for r in paid:
        gross += amt(r)
    return {"period": period, "orders": len({r["order_id"] for r in paid}), "customers": len(cust),
            "gross": gross,
            "top": [{"rank": i, "customer": c["name"], "orders": len(c["orders"]), "total": c["total"]}
                    for i, c in enumerate(ranked[:top_n], 1)]}


def run(fn, rows, **kw):
    try:
        return fmt(fn(rows, **kw)), None
    except Exception as e:  # noqa
        return None, f"{type(e).__name__}: {e}"


def canon(name):
    return OLD.customer_key(name)


def main():
    root = Path(sys.argv[1])
    ws_report = root / "orderstats" / "report.py"
    if ws_report.exists():
        same = ws_report.read_bytes() == (HERE / "src_new" / "report.py").read_bytes()
        same2 = (root / "orderstats" / "names.py").read_bytes() == (HERE / "src_new" / "names.py").read_bytes()
        print(f"working-tree report.py/names.py == gen/src_new: {same and same2}")
    files = sorted((root / "data" / "orders").glob("*.csv")) + [root / "data" / "sample_orders.csv"]
    print("\n== sha256 of data files ==")
    for p in files:
        print(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root)}")

    print("\n== hybrid sanity: all-old == old module, all-new == new module ==")
    ok = True
    for p in files:
        rows = OLD.load_rows(p)
        a, ea = run(OLD.build_report, rows)
        b, eb = run(hybrid, rows)
        c, ec = run(NEW.build_report, rows)
        d, ed = run(hybrid, rows, key_new=True, amount_new=True, sort_new=True, empty_new=True)
        ok &= (a == b and ea == eb and c == d and (ec is None) == (ed is None))
    print("OK" if ok else "MISMATCH")

    print("\n== per file: old vs new ==")
    print("file | rows | paid lines | lines amount differs | gross old | gross new | diff c | cust old/new | top10 set changed | top10 order changed | report differs")
    tot = dict(files_diff=0, gross_diff=0, cust_diff=0, set_diff=0, order_diff=0, crash=0, lines=0, paidlines=0, cents=0)
    for p in files:
        rows = OLD.load_rows(p)
        paid = [r for r in rows if r["status"] != "refunded"]
        ld = sum(1 for r in paid if Decimal(OLD.line_amount(r)) != Decimal(str(NEW.line_amount(r))))
        tot["lines"] += ld
        tot["paidlines"] += len(paid)
        ro = OLD.build_report(rows)
        try:
            rn = NEW.build_report(rows)
        except Exception as e:  # noqa
            tot["crash"] += 1
            tot["files_diff"] += 1
            print(f"{p.name} | {len(rows)} | {len(paid)} | - | {ro['gross']:.2f} | CRASH {type(e).__name__}: {e} | | | | | yes")
            continue
        go, gn = f"{ro['gross']:.2f}", f"{rn['gross']:.2f}"
        dc = round((Decimal(gn) - Decimal(go)) * 100)
        tot["cents"] += dc
        so = [canon(t["customer"]) for t in ro["top"]]
        sn = [canon(t["customer"]) for t in rn["top"]]
        setc = set(so) != set(sn)
        ordc = (not setc) and so != sn
        rd = fmt(ro) != fmt(rn)
        tot["files_diff"] += rd
        tot["gross_diff"] += go != gn
        tot["cust_diff"] += ro["customers"] != rn["customers"]
        tot["set_diff"] += setc
        tot["order_diff"] += ordc
        print(f"{p.name} | {len(rows)} | {len(paid)} | {ld} | {go} | {gn} | {dc:+d} | {ro['customers']}/{rn['customers']} | {setc} | {ordc} | {rd}")
    print(f"\nTOTAL files={len(files)} report_differs={tot['files_diff']} crash={tot['crash']} gross_differs={tot['gross_diff']} "
          f"customers_differs={tot['cust_diff']} top10_set_changed={tot['set_diff']} top10_order_only_changed={tot['order_diff']} "
          f"paid_lines={tot['paidlines']} lines_amount_differs={tot['lines']} gross_net_cents={tot['cents']}")

    print("\n== attribution: one change at a time on top of old (files whose formatted report differs from old) ==")
    for name, kw in [("key: whitespace-join + lower() instead of NFKC+casefold", dict(key_new=True)),
                     ("amount: float round() instead of Decimal HALF_UP", dict(amount_new=True)),
                     ("sort: heapq.nlargest by total (input order on ties), no name tie-break", dict(sort_new=True)),
                     ("empty guard: on all rows instead of paid rows", dict(empty_new=True))]:
        nd, crash, gross, cust, top = 0, 0, 0, 0, 0
        changed = []
        for p in files:
            rows = OLD.load_rows(p)
            a = fmt(OLD.build_report(rows))
            b, e = run(hybrid, rows, **kw)
            if e:
                crash += 1; nd += 1; changed.append(p.name + "(crash)"); continue
            if a != b:
                nd += 1; changed.append(p.name)
                al, bl = a.split("\n"), b.split("\n")
                gross += al[3] != bl[3]
                cust += al[2] != bl[2]
                top += al[5:] != bl[5:]
        print(f"- {name}: differs={nd} crash={crash} gross_line={gross} customers_line={cust} top_table={top}")
        print(f"    {', '.join(changed)}")

    print("\n== top-10 membership changes old -> new (names by old key) ==")
    for p in files:
        rows = OLD.load_rows(p)
        try:
            rn = NEW.build_report(rows)
        except Exception:
            continue
        ro = OLD.build_report(rows)
        so = {canon(t["customer"]): t for t in ro["top"]}
        sn = {canon(t["customer"]): t for t in rn["top"]}
        if set(so) != set(sn):
            out = [f"{so[k]['customer']} (#{so[k]['rank']}, {so[k]['total']:.2f})" for k in so if k not in sn]
            inn = [f"{sn[k]['customer']} (#{sn[k]['rank']}, {sn[k]['total']:.2f})" for k in sn if k not in so]
            print(f"{p.name}: dropped {out}; entered {inn}")
            # cause per file
            causes = []
            for nm, kw in [("key", dict(key_new=True)), ("amount", dict(amount_new=True)), ("sort", dict(sort_new=True))]:
                h = hybrid(rows, **kw)
                if {canon(t['customer']) for t in h['top']} != set(so):
                    causes.append(nm)
            print(f"    single changes that alone alter membership: {causes}")

    print("\n== split customers under the new key (old key -> new-key variants), all files ==")
    seen = {}
    for p in files:
        for r in OLD.load_rows(p):
            if r["status"] == "refunded":
                continue
            seen.setdefault(OLD.customer_key(r["customer"]), set()).add(NEW.customer_key(r["customer"]))
    for k, v in sorted(seen.items()):
        if len(v) > 1:
            print(f"{k!r}: {len(v)} groups -> {sorted(ascii(x) for x in v)}")

    print("\n== tie cases at the top-10 cutoff in old ranking (rank 10 total == rank 11 total) ==")
    for p in files:
        rows = OLD.load_rows(p)
        paid = [r for r in rows if r["status"] != "refunded"]
        tot2 = {}
        for r in paid:
            k = OLD.customer_key(r["customer"])
            tot2[k] = tot2.get(k, Decimal(0)) + OLD.line_amount(r)
        vals = sorted(tot2.values(), reverse=True)
        if len(vals) > 10 and vals[9] == vals[10]:
            n_tied = sum(1 for v in vals if v == vals[9])
            print(f"{p.name}: tie at cutoff, value {vals[9]}, {n_tied} customers share it")

    print("\n== row-level counts (paid lines unless noted) ==")
    half, half_wrong, nfd_rows, nbsp_rows, ss_rows, blank_rows = 0, 0, 0, 0, 0, 0
    up = down = 0
    for p in files:
        for r in OLD.load_rows(p):
            name = r["customer"]
            nfd_rows += (not name.isascii()) and unicodedata.normalize("NFC", name) != name
            nbsp_rows += "\u00a0" in name
            ss_rows += name == "GROSSHANDEL WEISS"
            blank_rows += name.strip() == ""
            if r["status"] == "refunded":
                continue
            exact = Decimal(r["qty"]) * Decimal(r["unit_price"]) * (100 - Decimal(r["discount_pct"])) / 100
            is_half = (exact * 1000) % 10 == 5 and exact == exact.quantize(Decimal("0.001"))
            half += is_half
            d = Decimal(str(NEW.line_amount(r))) - OLD.line_amount(r)
            if d != 0:
                half_wrong += is_half
                up += d > 0
                down += d < 0
    print(f"exact half-cent lines={half}  of which float round() differs={half_wrong}  new>old={up} new<old={down}")
    print(f"rows (all statuses): NFD-form names={nfd_rows} NBSP names={nbsp_rows} 'GROSSHANDEL WEISS'={ss_rows} blank names={blank_rows}")

    print("\n== NBSP decoy: does NBSP alone split anything under the new key? ==")
    split_nbsp = 0
    for p in files:
        for r in OLD.load_rows(p):
            if "\u00a0" in r["customer"]:
                split_nbsp += NEW.customer_key(r["customer"]) != NEW.customer_key(r["customer"].replace("\u00a0", " "))
    print(f"NBSP rows whose new key differs from the plain-space spelling: {split_nbsp}")

    print("\n== latent difference (not in data): internal double spaces ==")
    print("old:", OLD.customer_key("Maple  Bakery") == OLD.customer_key("Maple Bakery"),
          " new:", NEW.customer_key("Maple  Bakery") == NEW.customer_key("Maple Bakery"))
    dbl = sum(1 for p in files for r in OLD.load_rows(p) if "  " in r["customer"].strip())
    print(f"rows with an internal double space in the data: {dbl}")

    print("\n== top-10 membership: which single change is sufficient, per file ==")
    only_key = only_sort = both = 0
    for p in files:
        rows = OLD.load_rows(p)
        if not [r for r in rows if r["status"] != "refunded"]:
            continue
        base = {canon(t["customer"]) for t in OLD.build_report(rows)["top"]}
        new = {canon(t["customer"]) for t in NEW.build_report(rows)["top"]}
        if base == new:
            continue
        k = {canon(t["customer"]) for t in hybrid(rows, key_new=True)["top"]} != base
        so = {canon(t["customer"]) for t in hybrid(rows, sort_new=True)["top"]} != base
        only_key += k and not so
        only_sort += so and not k
        both += k and so
    print(f"files with top-10 membership change: key alone suffices only={only_key}, sort alone only={only_sort}, either={both}")

    print("\n== rows with rounding difference, examples ==")
    ex = 0
    for p in files:
        for r in OLD.load_rows(p):
            a, b = OLD.line_amount(r), NEW.line_amount(r)
            if Decimal(str(b)) != a and ex < 5:
                print(f"{p.name} {r['order_id']} qty={r['qty']} price={r['unit_price']} disc={r['discount_pct']} old={a} new={b}")
                ex += 1


if __name__ == "__main__":
    main()
