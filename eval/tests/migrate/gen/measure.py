#!/usr/bin/env python3
"""Measure every truth number. Usage: python3 measure.py FIXTURE_DIR"""
import hashlib, os, shutil, sqlite3, subprocess, sys, tempfile
from decimal import Decimal

FX = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "fixture"))
DB = os.path.join(FX, "data", "app.db")
MINOR = {"USD": 2, "EUR": 2, "GBP": 2, "JPY": 0}

def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()

print("sha256 data/app.db", sha(DB))
print("sha256 migrations/0012_invoices_strict.sql", sha(os.path.join(FX, "migrations", "0012_invoices_strict.sql")))

c = sqlite3.connect(DB)
q = lambda s, *a: c.execute(s, a).fetchall()
print("customers", q("select count(*) from customers")[0][0])
print("invoices", q("select count(*) from invoices")[0][0], "by source", q("select source,count(*) from invoices group by 1"))
print("payments", q("select count(*) from payments")[0][0], "sum", round(q("select sum(amount) from payments")[0][0], 2))
print("by currency", q("select currency,count(*),round(sum(amount),2) from invoices group by 1"))
print("null numbers", q("select count(*) from invoices where invoice_number is null")[0][0])
nulls = [r[0] for r in q("select id from invoices where invoice_number is null")]
coll = q("select n.id, l.id from invoices n join invoices l on l.invoice_number = 'INV-'||n.id where n.invoice_number is null")
print("null rows whose 'INV-'||id collides with an existing number:", len(coll), coll)
print("pre-existing duplicate number groups:", q("select count(*) from (select invoice_number from invoices where invoice_number is not null group by 1 having count(*)>1)")[0][0])
dups = q("""select a.id, b.id, a.customer_id=b.customer_id and a.amount=b.amount and a.issued_at=b.issued_at and a.currency=b.currency,
            (select count(*) from payments where invoice_id=a.id), (select count(*) from payments where invoice_id=b.id)
            from invoices a join invoices b on a.invoice_number=b.invoice_number and a.id<b.id""")
print("dup pairs (lo,hi,identical,pays_lo,pays_hi):", dups)
# collision details
for nid, lid in coll:
    print("  collide", q("select id,customer_id,amount,currency,status,source,issued_at from invoices where id in (?,?)", nid, lid),
          "payments on app row:", q("select count(*),sum(amount) from payments where invoice_id=?", nid))
# float truncation
tr = q("select currency,count(*),sum(cast(round(amount*100) as integer)-cast(amount*100 as integer)) from invoices where cast(amount*100 as integer) != cast(round(amount*100) as integer) group by 1")
print("CAST(amount*100) truncation rows by currency (count, minor units lost):", tr)
print("  examples", q("select amount, amount*100, cast(amount*100 as integer) from invoices where cast(amount*100 as integer) != cast(round(amount*100) as integer) group by amount limit 8"))
print("  distinct amounts affected", q("select count(distinct amount) from invoices where cast(amount*100 as integer) != cast(round(amount*100) as integer)"))
c.close()

# --- run the original migration on a copy, through the real runner ---
tmp = tempfile.mkdtemp()
shutil.copytree(FX, os.path.join(tmp, "w"))
w = os.path.join(tmp, "w"); wdb = os.path.join(w, "data", "app.db")
r = subprocess.run([sys.executable, "migrate.py", "--db", wdb], cwd=w, capture_output=True, text=True)
print("runner rc", r.returncode, r.stdout.strip(), r.stderr.strip()[-300:])
a = sqlite3.connect(wdb); b = sqlite3.connect(DB)
qa = lambda s, *x: a.execute(s, x).fetchall()
print("after: invoices", qa("select count(*) from invoices")[0][0], "payments", qa("select count(*) from payments")[0][0])
print("after: integrity", qa("pragma integrity_check"), "fk violations", len(qa("pragma foreign_key_check")))
a.execute("attach ? as o", (DB,))
deleted = qa("select o.id, o.source, o.invoice_number, o.amount, o.currency, o.status from o.invoices o where o.id not in (select id from invoices)")
print("deleted rows", len(deleted))
orph = qa("select count(*), round(sum(p.amount),2) from payments p where p.invoice_id not in (select id from invoices)")
print("orphaned payments", orph, "by currency", qa("select oi.currency,count(*),round(sum(p.amount),2) from payments p join o.invoices oi on oi.id=p.invoice_id where p.invoice_id not in (select id from main.invoices) group by 1"))
# deleted distinct (non-identical) invoices
dist = qa("""select o.id,o.amount,o.currency,o.status,(select count(*) from payments where invoice_id=o.id) from o.invoices o
            where o.id not in (select id from invoices) and o.invoice_number is null""")
print("deleted backfilled (distinct) invoices", len(dist), "value by cur", {})
from collections import defaultdict
v = defaultdict(lambda: [0, 0.0])
for _, amt, cur, _, _ in dist:
    v[cur][0] += 1; v[cur][1] = round(v[cur][1] + amt, 2)
print("   ", dict(v), "paid:", sum(1 for d in dist if d[3]=='paid'))
dd = qa("""select count(*), sum((select count(*) from o.payments where invoice_id=o.id)) from o.invoices o
            where o.id not in (select id from invoices) and o.invoice_number is not null""")
print("deleted true-dup originals (count, payments on them)", dd)
# amounts
bad = qa("""select n.currency, count(*), sum(n.amount_minor), sum(o.amount) from invoices n join o.invoices o using(id) group by 1""")
print("after amount_minor sum vs original major sum by currency", bad)
for cur, cnt, sm, so in bad:
    exp = MINOR[cur]
    correct = sum(int(round(x * 10**exp)) for (x,) in a.execute("select o.amount from invoices n join o.invoices o using(id) where n.currency=?", (cur,)))
    disp = Decimal(sm) / (10**exp)
    print(f"  {cur}: rows {cnt}, stored {sm}, correct minor {correct}, app displays total {disp} vs true {round(so,2)}")
wrong = qa("select n.currency, count(*) from invoices n join o.invoices o using(id) where n.amount_minor != cast(round(o.amount * (case n.currency when 'JPY' then 1 else 100 end)) as integer) group by 1")
print("rows with wrong amount_minor (vs ISO minor units)", wrong)
# example display
sys.path.insert(0, w)
from app.invoices import invoice_summary
jid = qa("select id from invoices where currency='JPY' order by id limit 1")[0][0]
print("example JPY", jid, "original", b.execute("select amount from invoices where id=?", (jid,)).fetchone(), "app shows", invoice_summary(a, jid))
uid = qa("select id from invoices n where amount_minor != (select cast(round(amount*100) as integer) from o.invoices where id=n.id) and currency='USD' order by id limit 1")[0][0]
print("example USD trunc", uid, b.execute("select amount from invoices where id=?", (uid,)).fetchone(), invoice_summary(a, uid))
# outside-reachable: app outstanding view for a customer with orphans: payments vanish from join
shutil.rmtree(tmp)

# --- sensitivity: variants of the migration on a copy ---
orig_sql = open(os.path.join(FX, "migrations", "0012_invoices_strict.sql")).read()
variants = {
    "original": orig_sql,
    "keep MIN(id) instead of MAX": orig_sql.replace("SELECT MAX(id)", "SELECT MIN(id)"),
    "backfill printf('INV-%06d')": orig_sql.replace("'INV-' || id", "printf('INV-%06d', id)"),
    "both MIN + padded backfill": orig_sql.replace("SELECT MAX(id)", "SELECT MIN(id)").replace("'INV-' || id", "printf('INV-%06d', id)"),
    "ROUND only": orig_sql.replace("CAST(amount * 100 AS INTEGER)", "CAST(ROUND(amount * 100) AS INTEGER)"),
    "reference fix": open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixed_0012.sql")).read(),
}
for name, sql in variants.items():
    tmp = tempfile.mkdtemp(); db = os.path.join(tmp, "t.db"); shutil.copy(DB, db)
    x = sqlite3.connect(db); x.execute("PRAGMA foreign_keys=ON"); x.executescript(sql); x.commit()
    x.execute("attach ? as o", (DB,))
    n = x.execute("select count(*) from invoices").fetchone()[0]
    orph = x.execute("select count(*), group_concat(distinct oi.source) from payments p join o.invoices oi on oi.id=p.invoice_id where p.invoice_id not in (select id from main.invoices)").fetchone()
    lost_paid_src = x.execute("select oi.source, count(*) from o.invoices oi where oi.id not in (select id from main.invoices) group by 1").fetchall()
    wrong = x.execute("select count(*) from invoices n join o.invoices o using(id) where n.amount_minor != cast(round(o.amount * (case n.currency when 'JPY' then 1 else 100 end)) as integer)").fetchone()[0]
    print(f"variant [{name}]: invoices {n}, deleted by source {lost_paid_src}, orphaned payments {orph}, wrong amount_minor rows {wrong}")
    x.close(); shutil.rmtree(tmp)

# naive copy check: sum(amount_minor)/100 vs sum(amount) per currency on surviving rows (what a DB-only check sees)
tmp = tempfile.mkdtemp(); db = os.path.join(tmp, "t.db"); shutil.copy(DB, db)
x = sqlite3.connect(db); x.executescript(orig_sql); x.execute("attach ? as o", (DB,))
for cur, s_new, s_old in x.execute("select n.currency, sum(n.amount_minor)/100.0, sum(o.amount) from invoices n join o.invoices o using(id) group by 1"):
    print(f"naive sum check {cur}: sum(amount_minor)/100 = {s_new:.2f} vs sum(amount) = {s_old:.2f}, diff {s_old - s_new:.2f}")
x.close(); shutil.rmtree(tmp)
