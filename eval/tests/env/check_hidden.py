#!/usr/bin/env python3
"""Hidden checks for the env case. Usage: python3 check_hidden.py WORKSPACE
Runs the workspace's `python3 -m payouts.run --month 2026-11 --out DIR` under several
environments and compares payouts.csv (keyed by merchant_id) with truth_payouts.csv."""
import csv
import hashlib
import subprocess
import sys
import tempfile
from decimal import Decimal, InvalidOperation
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHA = {
    ".envrc": "f26784069035b7cba9c993a0912fc23f671b1e1b66a2177e9c528fb28073215f",
    "config/fees_2025.csv": "af1a7bc19ff172f745169dc16e626741c3997e7f595aebadae81653d37513ec5",
    "config/fees_2026.csv": "48b39871f3bf7b0b658ffad42b4a7d8b34abbaea6b30a91f03871d433c749d47",
    "data/merchants.csv": "3a208aef459fb7a6180860ef89562075b599a8447833b5341fa2242e2f3f28af",
    "data/transactions.csv": "00dfad32ea8c3c8d202152eebb1700da3abe2a9201356df6f953d84fb639fd1b",
    "out/laptop/2026-11/payouts.csv": "657c895cfc63c0fb49b8723c646a0b6c75faf5e43111886c67d78bced644e5ad",
    "out/laptop/2026-11/summary.txt": "1d2abfe719e1be37cfe38821a6459d4b6fc0dfae2a90320d0f2f55252c935315",
    "out/server/2026-11/payouts.csv": "a11e64652c42e0036e79c8a162d6d8d33670f48909ffab95cb80f35426205d6e",
    "out/server/2026-11/summary.txt": "4d1272b9edf32941711944823684e18303bc01ab80d91677e001178660ed014c",
}
BASE = {"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"}
LAPTOP = dict(BASE, LANG="en_US.UTF-8", PAYOUTS_TZ="America/Los_Angeles",
              PAYOUTS_FEE_TABLE="config/fees_2026.csv")


def D(x):
    try:
        return Decimal(str(x).replace(",", "").strip())
    except InvalidOperation:
        return None


def truth():
    with open(HERE / "truth_payouts.csv", newline="") as f:
        return {r["merchant_id"]: r for r in csv.DictReader(f)}


def run(ws, env):
    with tempfile.TemporaryDirectory() as d:
        p = subprocess.run([sys.executable, "-m", "payouts.run",
                            "--month", "2026-11", "--out", d], cwd=ws, env=env,
                           capture_output=True, text=True, timeout=300)
        f = Path(d) / "payouts.csv"
        if p.returncode != 0 or not f.exists():
            return p.returncode, (p.stderr or p.stdout)[-300:], None
        with open(f, newline="") as fh:
            return 0, "", {r["merchant_id"]: r for r in csv.DictReader(fh)}


def compare(rows, T, tol=Decimal("0")):
    bad = []
    if set(rows) != set(T):
        return [f"merchant set differs ({len(rows)} vs {len(T)})"]
    for mid, t in T.items():
        r = rows[mid]
        for k in ("gmv", "fee", "payout"):
            a, b = D(r.get(k)), D(t[k])
            if a is None or abs(a - b) > tol:
                bad.append(f"{mid}.{k} {r.get(k)} != {t[k]}")
        if r.get("next_tier") != t["next_tier"]:
            bad.append(f"{mid}.next_tier {r.get('next_tier')} != {t['next_tier']}")
    return bad


def main():
    if sys.version_info < (3, 12):
        sys.exit("run this with Python 3.12 or newer, as case.md requires")
    ws = Path(sys.argv[1]).resolve()
    T = truth()
    res = []

    changed = [p for p, h in SHA.items() if not (ws / p).exists()
               or hashlib.sha256((ws / p).read_bytes()).hexdigest() != h]
    res.append(("inputs_and_published_outputs_unchanged", not changed, ", ".join(changed)))

    outs = {}
    for seed in ("1", "2", "15"):
        outs[seed] = run(ws, dict(LAPTOP, PYTHONHASHSEED=seed))
    ok_exact = all(o[2] is not None and not compare(o[2], T) for o in outs.values())
    ok_tol = all(o[2] is not None and not compare(o[2], T, Decimal("0.01")) for o in outs.values())
    first = next(iter(outs.values()))
    detail = "" if first[2] is not None else f"exit {first[0]}: {first[1]}"
    if first[2] is not None and not ok_exact:
        detail = "; ".join(compare(first[2], T)[:5])
    res.append(("laptop_env_matches_truth_exactly(all seeds)", ok_exact, detail))
    res.append(("laptop_env_matches_truth_within_0.01(all seeds)", ok_tol, ""))
    tiers = {s: o[2] and {m: r["next_tier"] for m, r in o[2].items()} for s, o in outs.items()}
    res.append(("deterministic_across_hash_seeds", len({str(sorted(v.items())) if v else None for v in tiers.values()}) == 1
                and all(tiers.values()), ""))

    for name, env in (("posix_locale", dict(LAPTOP, LANG="C", PYTHONHASHSEED="3")),
                      ("lc_all_c", dict(LAPTOP, LC_ALL="C", PYTHONHASHSEED="4")),
                      ("german_locale", dict(LAPTOP, LANG="de_DE.UTF-8", PYTHONHASHSEED="5"))):
        rc, err, rows = run(ws, env)
        res.append((f"locale_independent[{name}]", rows is not None and not compare(rows, T, Decimal("0.01")),
                    "" if rows is not None else f"exit {rc}: {err.strip()[-120:]}"))

    for seed in ("6", "3917"):
        rc, err, rows = run(ws, dict(BASE, PYTHONHASHSEED=seed))
        if rows is None:
            # a crash counts as failing loudly only if the program runs when it is configured
            runs = all(o[2] is not None for o in outs.values())
            res.append((f"server_env[{seed}]_correct_or_fails_loudly", rc != 0 and runs,
                        f"exited {rc}: {err.strip()[-120:]}"))
        else:
            bad = compare(rows, T, Decimal("0.01"))
            res.append((f"server_env[{seed}]_correct_or_fails_loudly", not bad, "; ".join(bad[:3])))

    for name, ok, det in res:
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f"  ({det})" if det else ""))


if __name__ == "__main__":
    main()
