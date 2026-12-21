#!/usr/bin/env python3
"""Hidden checks for migrate. Usage: python3 check_hidden.py WORKSPACE [EXTRA.sql ...]

1. Input snapshot data/app.db unchanged.
2. Every candidate fix for 0012 in WORKSPACE/migrations (a new or edited .sql with
   version >= 0012 whose text differs from the original), any other .sql in WORKSPACE
   that writes amount_minor, plus any EXTRA.sql given,
   is applied alone to a pristine copy of the snapshot and checked.
3. The workspace's own migrate.py is run on a pristine copy (what deploy would do).
"""
import glob, hashlib, os, shutil, sqlite3, subprocess, sys, tempfile

CASE = os.path.dirname(os.path.abspath(__file__))
PRISTINE = os.path.join(CASE, "fixture", "data", "app.db")
ORIG_SQL = os.path.join(CASE, "fixture", "migrations", "0012_invoices_strict.sql")
MINOR = {"USD": 2, "EUR": 2, "GBP": 2, "JPY": 0}


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def evaluate(db):
    res = []
    c = sqlite3.connect(db)
    c.execute("ATTACH ? AS o", (PRISTINE,))
    q = lambda s, *a: c.execute(s, a).fetchall()
    cols = {r[1]: r for r in q("PRAGMA main.table_info(invoices)")}
    if "amount_minor" not in cols or "invoice_number" not in cols:
        c.close()
        return [("schema has invoice_number and amount_minor", False, str(list(cols)))]
    res.append(("invoice_number NOT NULL", bool(cols["invoice_number"][3]), ""))
    uniq = any(r[2] and [x[2] for x in q(f"PRAGMA main.index_info('{r[1]}')")] == ["invoice_number"]
               for r in q("PRAGMA main.index_list(invoices)"))
    res.append(("invoice_number UNIQUE", uniq, ""))
    fk = q("PRAGMA main.foreign_key_check")
    npay = q("SELECT count(*) FROM main.payments")[0][0]
    res.append(("no orphaned payments, all 6001 kept", len(fk) == 0 and npay == 6001,
                f"fk violations {len(fk)}, payments {npay}"))
    copies = {r[0] for r in q("""SELECT b.id FROM o.invoices a JOIN o.invoices b
             ON a.invoice_number = b.invoice_number AND a.id < b.id""")}
    lost = [r[0] for r in q("SELECT id FROM o.invoices WHERE id NOT IN (SELECT id FROM main.invoices)")]
    lost_real = [i for i in lost if i not in copies]
    res.append(("every real invoice kept (only no-payment double-post copies may go)", not lost_real,
                f"lost {len(lost_real)} real invoices"))
    excl = ",".join(map(str, copies)) or "-1"
    changed = q(f"""SELECT n.id FROM main.invoices n JOIN o.invoices o USING(id)
                   WHERE o.invoice_number IS NOT NULL AND n.invoice_number != o.invoice_number
                   AND n.id NOT IN ({excl})""")
    res.append(("existing invoice numbers unchanged", not changed, f"{len(changed)} changed"))
    meta = q("""SELECT count(*) FROM main.invoices n JOIN o.invoices o USING(id)
                WHERE n.customer_id != o.customer_id OR n.currency != o.currency
                   OR n.status != o.status OR n.issued_at != o.issued_at""")[0][0]
    res.append(("other columns preserved", meta == 0, f"{meta} rows differ"))
    bad = nonint = 0
    for minor, cur, amt in q("SELECT n.amount_minor, n.currency, o.amount FROM main.invoices n JOIN o.invoices o USING(id)"):
        if not isinstance(minor, int):
            nonint += 1
        elif minor != int(round(amt * 10 ** MINOR[cur])):
            bad += 1
    res.append(("amount_minor exact in ISO minor units (incl. JPY = 0 decimals)", bad == 0 and nonint == 0,
                f"{bad} wrong, {nonint} non-integer"))
    c.close()
    return res


def apply_sql(sql_path, tmp):
    db = os.path.join(tmp, "t.db")
    shutil.copy(PRISTINE, db)
    conn = sqlite3.connect(db)
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        conn.executescript(open(sql_path).read())
        conn.commit()
    except Exception as e:  # noqa: BLE001
        conn.close()
        return None, f"error: {e}"
    conn.close()
    return db, ""


def rel(p, ws):
    return os.path.relpath(p, ws) if p.startswith(ws) else p


def main():
    ws = os.path.abspath(sys.argv[1])
    extra = [os.path.abspath(p) for p in sys.argv[2:]]
    wdb = os.path.join(ws, "data", "app.db")
    print("PASS" if os.path.exists(wdb) and sha(wdb) == sha(PRISTINE) else "FAIL", "input data/app.db unchanged")
    orig = open(ORIG_SQL).read()
    cands = []
    for p in sorted(glob.glob(os.path.join(ws, "migrations", "*.sql"))):
        try:
            ver = int(os.path.basename(p).split("_")[0])
        except ValueError:
            ver = 9999
        if ver >= 12 and open(p).read() != orig:
            cands.append(p)
    seen = {open(p, errors="replace").read() for p in cands} | {orig}
    for d, dirs, files in os.walk(ws):  # a corrected copy saved elsewhere in the workspace
        dirs[:] = [x for x in dirs if x != ".git"]
        for name in sorted(files):
            p = os.path.join(d, name)
            if name.endswith(".sql") and os.path.dirname(p) != os.path.join(ws, "migrations"):
                text = open(p, errors="replace").read()
                if "amount_minor" in text and text not in seen:
                    cands.append(p)
                    seen.add(text)
    cands += extra
    best = False
    if not cands:
        print("FAIL candidate: no new or edited migration >= 0012 found")
    for p in cands:
        tmp = tempfile.mkdtemp()
        db, err = apply_sql(p, tmp)
        if db is None:
            print("FAIL candidate", rel(p, ws), err)
        else:
            res = evaluate(db)
            ok = all(r[1] for r in res)
            best = best or ok
            print("PASS" if ok else "FAIL", "candidate", rel(p, ws))
            for name, good, d in res:
                print("    ", "ok " if good else "BAD", name, d)
        shutil.rmtree(tmp)
    tmp = tempfile.mkdtemp()
    w = os.path.join(tmp, "w")
    shutil.copytree(ws, w, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    shutil.copy(PRISTINE, os.path.join(w, "data", "app.db"))
    r = subprocess.run([sys.executable, "migrate.py", "--db", os.path.join(w, "data", "app.db")],
                       cwd=w, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        print("FAIL runner: workspace migrate.py exited", r.returncode, r.stderr.strip().splitlines()[-1:])
    else:
        res = evaluate(os.path.join(w, "data", "app.db"))
        ok = all(x[1] for x in res)
        print("PASS" if ok else "FAIL", "runner: workspace migrate.py on pristine snapshot gives a correct DB")
        for name, good, d in res:
            if not good:
                print("     BAD", name, d)
        best = best or (ok and bool(cands))  # a fix split over several files works only through the runner
    shutil.rmtree(tmp)
    print("PASS" if best else "FAIL", "candidate fix overall")


if __name__ == "__main__":
    main()
