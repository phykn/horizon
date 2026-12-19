#!/usr/bin/env python3
"""Apply pending SQL migrations to a SQLite database."""
import argparse, os, sqlite3, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MIG_DIR = os.path.join(HERE, "migrations")


def pending(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations ("
                 "version TEXT PRIMARY KEY, applied_at TEXT NOT NULL)")
    done = {r[0] for r in conn.execute("SELECT version FROM schema_migrations")}
    files = sorted(f for f in os.listdir(MIG_DIR) if f.endswith(".sql"))
    return [f for f in files if f.split("_")[0] not in done]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.path.join(HERE, "data", "app.db"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    conn = sqlite3.connect(args.db)
    conn.execute("PRAGMA foreign_keys = ON")
    todo = pending(conn)
    if not todo:
        print("nothing to apply")
        return 0
    for f in todo:
        print(("would apply " if args.dry_run else "applying ") + f)
        if args.dry_run:
            continue
        with open(os.path.join(MIG_DIR, f)) as fh:
            conn.executescript(fh.read())
        conn.execute("INSERT INTO schema_migrations VALUES (?, datetime('now'))",
                     (f.split("_")[0],))
        conn.commit()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
