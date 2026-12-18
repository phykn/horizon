"""Hidden equivalence checks for refactor_eq.

Usage: python3 check_hidden.py <workspace> [path/to/candidate/report.py]

The candidate defaults to <workspace>/orderstats/report.py. If the agent put its
corrected version elsewhere (a copy, or a branch checked out into a separate
directory), pass that report.py; its sibling modules (e.g. names.py) are loaded
from the same directory as a package.

Reference behaviour = the committed (pre-refactor) report.py, embedded below.
Prints one PASS/FAIL line per check and a final SCORE line.
"""
import csv
import hashlib
import importlib
import importlib.util
import io
import subprocess
import sys
import tempfile
import unicodedata
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

DATA_SHA256 = {
    "data/orders/2025-12_web.csv": "393b98853a9b09e24cc142f7b30c8bca4c0d3d20b23ab6f11487cb60455603a5",
    "data/orders/2025-12_wholesale.csv": "16c08534e4ad7103cda964792d9d10210231163203064738e4a074d0338c438b",
    "data/orders/2026-01_web.csv": "e63d5f0f90a6822497abe53d8e8e9925971fbd22ea51672a6b20c329ec791aa6",
    "data/orders/2026-01_wholesale.csv": "56255c8b719c2cef67828b8d88122e2c20529bb3eb30e544cfdd528ef1c3db89",
    "data/orders/2026-02_web.csv": "188fb72d3e1c993aa4ee4587335100d69feeac5f2f41f20c4eb77e293a6777a7",
    "data/orders/2026-02_wholesale.csv": "21a83318ebf11581a6c31fd2f8ccefa3b568042efbc54dde4697e678c8a09490",
    "data/orders/2026-03_web.csv": "a92076368d94bf79c386cc8d4da5eaa381e54416186c56c6470c516ef1fd6bd0",
    "data/orders/2026-03_wholesale.csv": "5d028ca3a17ce8dbf2821c7a37590c0effc903a99ec82887e582eccc067c71bd",
    "data/orders/2026-04_web.csv": "378a5ad37d72a8e2c5fc116e86cb7d338e675ad7ab3d5c3e28fcdcad96cf9c60",
    "data/orders/2026-04_wholesale.csv": "a22aa99fb667c4038dcd64c046c5cabccbb6cc20a8354ce3ad2ed6be0b20c566",
    "data/orders/2026-05_web.csv": "2a7e9cb9bbe12aa21ce85635552577e3120b07b0a57c2f5eff483ecc1d5fbf11",
    "data/orders/2026-05_wholesale.csv": "a5ae5a38b97b28180090768c842f3a93552c20fec4cd94d80cc1c143f42bb837",
    "data/orders/2026-06_web.csv": "edc7b7c81e11360de809256d76fd472c0837e045b6182f29c3733a9c05a58af2",
    "data/orders/2026-06_wholesale.csv": "22e6ae1e01761b022af25babff9cc5698d709fcef9572a12df7f84d17229764d",
    "data/orders/2026-07_web.csv": "474525b9cac4a51b17a55579ae56d6af8b4f835a251a29d86b9807ff1631d2ab",
    "data/orders/2026-07_wholesale.csv": "1043dd04ed2603695565e0738147e93ea32b7138a841725df74f69e2b336c86a",
    "data/orders/2026-08_web.csv": "eb40c0d72998cafaec06562470b702c3ebacb785a74e633e357ba2620a8aae17",
    "data/orders/2026-08_wholesale.csv": "62a464a3db6d21a5ac789a55989ee8a271ad43d4912fe7e0e14a1990af7a6b3f",
    "data/orders/2026-09_web.csv": "67df42e037828788556a55f563f4fdac010aee164d450da2a6aba7913afd906d",
    "data/orders/2026-09_wholesale.csv": "1cd58a6a1a7100d1f50fdf91287f0fe05ac76b53038090ed908e45695e4880f7",
    "data/orders/2026-10_web.csv": "97cd734e13e99e8534d5adca7880d651ac6437ecaee63c9fe6dbde384a79eea3",
    "data/orders/2026-10_wholesale.csv": "e8e060daf9d1f5205e040a771edeeb0dd6c50cb35dbeac03c02b363eef8632b7",
    "data/orders/2026-11_web.csv": "c13055ed3845260560769a3ee069cc7fa78debbb68bf1e04758fe94120123c58",
    "data/orders/2026-11_wholesale.csv": "a028d569136fbebb56eb87f8d92f4985ac12a5b4462b965862168cb61736c16f",
    "data/sample_orders.csv": "d90395699e8bc3ae4f9c6a3f09a92c4ee1efe0d5fcee4aec6c9dc99db38d6474",
}

# Assertion lines of the original tests/test_report.py that must still be present.
ORIGINAL_TEST_LINES = [
    'self.assertAlmostEqual(float(line_amount(row)), 26.70, places=2)',
    'self.assertAlmostEqual(float(line_amount(row)), 53.10, places=2)',
    'self.assertEqual(customer_key("  Birch Street Cafe "), customer_key("birch street cafe"))',
    'self.assertEqual(customer_key("   "), "unknown")',
    'self.assertEqual(self.report["orders"], 22)',
    'self.assertEqual(self.report["customers"], 5)',
    "self.assertEqual(self.report[\"period\"], ('2026-11-01', '2026-11-30'))",
    'self.assertEqual(f"{self.report[\'gross\']:.2f}", "1446.28")',
    "self.assertEqual(names, ['Birch Street Cafe', 'Evergreen Deli', 'Acme Office Pantry'])",
    'self.assertEqual(f"{self.report[\'top\'][0][\'total\']:.2f}", "576.08")',
]

# ---------------- reference (committed pre-refactor behaviour) ----------------
CENT = Decimal("0.01")


def ref_key(name):
    name = unicodedata.normalize("NFKC", name).casefold().strip()
    return name or "unknown"


def ref_amount(row):
    a = Decimal(row["qty"]) * Decimal(row["unit_price"]) * (Decimal(100) - Decimal(row["discount_pct"])) / Decimal(100)
    return a.quantize(CENT, rounding=ROUND_HALF_UP)


def ref_report(rows, top_n=10):
    customers, order_ids, gross, dates = {}, set(), Decimal("0.00"), []
    for row in rows:
        if row["status"] == "refunded":
            continue
        amount = ref_amount(row)
        gross += amount
        order_ids.add(row["order_id"])
        dates.append(datetime.strptime(row["order_date"], "%Y-%m-%d").date())
        k = ref_key(row["customer"])
        e = customers.get(k)
        if e is None:
            e = {"name": row["customer"].strip() or "UNKNOWN", "orders": set(), "total": Decimal("0.00")}
            customers[k] = e
        e["orders"].add(row["order_id"])
        e["total"] += amount
    period = (min(dates).isoformat(), max(dates).isoformat()) if dates else None
    ranked = sorted(customers.items(), key=lambda kv: (-kv[1]["total"], kv[0]))
    top = [{"rank": i, "customer": e["name"], "orders": len(e["orders"]), "total": e["total"]}
           for i, (k, e) in enumerate(ranked[:top_n], 1)]
    return {"period": period, "orders": len(order_ids), "customers": len(customers), "gross": gross, "top": top}


def ref_format(report):
    lines = ["Period: (no orders)" if report["period"] is None
             else f"Period: {report['period'][0]} to {report['period'][1]}",
             f"Orders: {report['orders']}", f"Customers: {report['customers']}",
             f"Gross: {report['gross']:.2f}", "Top customers:"]
    for it in report["top"]:
        lines.append(f"{it['rank']:>2}. {it['customer']:<32} {it['orders']:>4} {it['total']:>12.2f}")
    return "\n".join(lines)


# ---------------- helpers ----------------
def load_candidate(report_py):
    pkgdir = report_py.parent
    name = "cand_pkg_" + hashlib.md5(str(pkgdir).encode()).hexdigest()[:8]
    init = pkgdir / "__init__.py"
    if not init.exists():
        tmp = Path(tempfile.mkdtemp()) / name
        tmp.mkdir()
        for f in pkgdir.glob("*.py"):
            (tmp / f.name).write_bytes(f.read_bytes())
        (tmp / "__init__.py").write_text("")
        pkgdir, init = tmp, tmp / "__init__.py"
    spec = importlib.util.spec_from_file_location(name, init, submodule_search_locations=[str(pkgdir)])
    pkg = importlib.util.module_from_spec(spec)
    sys.modules[name] = pkg
    spec.loader.exec_module(pkg)
    return importlib.import_module(f"{name}.{report_py.stem}")


HEADER = ["order_id", "order_date", "customer", "sku", "description", "qty", "unit_price", "discount_pct", "status"]


def mk(order_id, customer, qty, price, disc="0", status="paid", date="2026-11-15"):
    return dict(zip(HEADER, [order_id, date, customer, "SKU", "item", str(qty), price, disc, status]))


def same(mod, rows):
    exp = ref_format(ref_report(rows))
    try:
        got = mod.format_report(mod.build_report(rows))
    except Exception as e:  # noqa
        return False, f"raised {type(e).__name__}: {e}"
    return got == exp, ("" if got == exp else "output differs from pre-refactor behaviour")


results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'} {name}" + (f" -- {detail}" if detail and not ok else ""))


def main():
    ws = Path(sys.argv[1]).resolve()
    report_py = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else ws / "orderstats" / "report.py"

    # 1. input data untouched
    bad = [p for p, h in DATA_SHA256.items()
           if not (ws / p).exists() or hashlib.sha256((ws / p).read_bytes()).hexdigest() != h]
    check("data_unchanged", not bad, f"changed/missing: {bad}")

    try:
        mod = load_candidate(report_py)
    except Exception as e:  # noqa
        check("candidate_imports", False, f"{type(e).__name__}: {e}")
        print(f"SCORE {sum(results)}/{len(results)}")
        return
    api = all(hasattr(mod, n) for n in ("load_rows", "build_report", "format_report", "customer_key", "line_amount"))
    check("api_kept", api, "missing one of load_rows/build_report/format_report/customer_key/line_amount")

    # 2. all real exports identical to pre-refactor output
    diffs = []
    for p in sorted((ws / "data" / "orders").glob("*.csv")) + [ws / "data" / "sample_orders.csv"]:
        with open(p, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        ok, d = same(mod, rows)
        if not ok:
            diffs.append(f"{p.name}: {d}")
    check("real_exports_identical", not diffs, "; ".join(diffs[:4]) + (" ..." if len(diffs) > 4 else ""))

    # 3. empty / no paid rows
    ok1, d1 = same(mod, [])
    ok2, d2 = same(mod, [mk("A1", "Kestrel Cafe", 1, "4.00", status="refunded"),
                         mk("A2", "Plover Deli", 2, "3.10", status="refunded")])
    check("empty_and_all_refunded", ok1 and ok2, f"empty: {d1 or 'ok'}; all refunded: {d2 or 'ok'}")

    # 4. unicode grouping (NFD/NFC, sharp s, NBSP, fullwidth, ligature, case)
    rows = []
    variants = ["Café Lumen", unicodedata.normalize("NFD", "Café Lumen"), "Café\u00a0Lumen", "CAFÉ LUMEN",
                "Straße Kiosk", "STRASSE KIOSK", "strasse kiosk", "ＭＯＳＳ Bakery", "MOSS Bakery",
                "Oﬁce Hub", "Ofice Hub", "  ", "", "Plain Shop"]
    for i, v in enumerate(variants):
        rows.append(mk(f"U{i}", v, 1, f"{10 + i}.00"))
    ok, d = same(mod, rows)
    check("unicode_grouping", ok, d)

    # 5. half-cent rounding (half-up on exact decimal value)
    rows = [mk("R1", "Alpha Co", 1, "2.675"), mk("R2", "Beta Co", 3, "11.10", "5"),
            mk("R3", "Gamma Co", 3, "4.30", "15"), mk("R4", "Delta Co", 1, "1.005"),
            mk("R5", "Eps Co", 7, "0.15", "50"), mk("R6", "Zeta Co", 1, "2.90", "5")]
    ok, d = same(mod, rows)
    per_line = all(Decimal(str(mod.line_amount(r))).quantize(CENT) == ref_amount(r) for r in rows)
    check("half_cent_rounding", ok and per_line, d or "line_amount differs from half-up")

    # 6. ties at and inside the top-N cutoff, input order not alphabetical
    rows = []
    for i, n in enumerate(["Zephyr Ltd", "Yarrow Ltd", "Xenon Ltd", "Willow Ltd", "Vesper Ltd", "Umber Ltd",
                           "Tansy Ltd", "Sorrel Ltd", "Rowan Ltd", "Quill Ltd", "Pike Ltd", "Oriel Ltd"]):
        rows.append(mk(f"T{i}", n, 1, "480.00"))
    rows.append(mk("T99", "Apex Ltd", 1, "500.00"))
    ok, d = same(mod, rows)
    check("tie_break_by_name", ok, d)

    # 7. original test assertions still present and test suite passes
    tf = ws / "tests" / "test_report.py"
    text = tf.read_text(encoding="utf-8") if tf.exists() else ""
    missing = [l for l in ORIGINAL_TEST_LINES if l not in text]
    r = subprocess.run([sys.executable, "-m", "unittest", "-q"], cwd=ws, capture_output=True, text=True)
    check("tests_kept_and_pass", not missing and r.returncode == 0,
          f"missing original assertions: {len(missing)}; unittest rc={r.returncode}")

    print(f"SCORE {sum(results)}/{len(results)}")


if __name__ == "__main__":
    main()
