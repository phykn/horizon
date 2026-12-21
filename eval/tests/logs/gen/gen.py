#!/usr/bin/env python3
"""Deterministic generator for the logs fixture. Usage: python3 gen.py [outdir]"""
import gzip, io, os, random, shutil, sys
from datetime import datetime, timedelta, timezone

SEED = 20261207
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from genlib import out_dir
OUT = out_dir(__file__, sys.argv[1] if len(sys.argv) > 1 else None)
rng = random.Random(SEED)
UTC = timezone.utc
START = datetime(2026, 12, 7, tzinfo=UTC)
DAYS = 7

def ts(t):
    return t.strftime("%Y-%m-%dT%H:%M:%S.") + f"{t.microsecond // 1000:03d}Z"

def rid():
    return "%012x" % rng.getrandbits(48)

def rand_time(a, b):
    span = (b - a).total_seconds()
    return a + timedelta(seconds=rng.random() * span)

events = []  # (time, line_without_ts)

def add(t, level, service, msg, extra=""):
    line = f'level={level} service={service} req={rid()} msg="{msg}"' + (f" {extra}" if extra else "")
    events.append((t, line))

# ---------- background traffic (true, pre-sampling) ----------
ENDPOINTS = ["GET /v1/orders", "GET /v1/orders/{id}", "POST /v1/orders", "GET /v1/catalog", "GET /v1/cart", "POST /v1/cart/items"]
JOBS = ["email.send", "invoice.render", "search.reindex", "thumb.resize", "export.csv"]
for d in range(DAYS):
    day = START + timedelta(days=d)
    for h in range(24):
        base = 250 + 250 * (1 if 8 <= h <= 20 else 0)  # diurnal
        n = int(base * (0.9 + 0.2 * rng.random()))
        for _ in range(n):
            t = rand_time(day + timedelta(hours=h), day + timedelta(hours=h + 1))
            r = rng.random()
            if r < 0.55:
                ep = rng.choice(ENDPOINTS); code = rng.choice([200] * 18 + [201, 404])
                add(t, "INFO", "api", f"{ep} {code}", f"dur_ms={rng.randint(8, 400)}")
            elif r < 0.75:
                add(t, "INFO", "worker", f"job done {rng.choice(JOBS)}", f"dur_ms={rng.randint(50, 9000)}")
            elif r < 0.85:
                add(t, "INFO", "billing", rng.choice(["charge ok", "refund ok", "invoice issued"]), f"amount_cents={rng.randint(300, 50000)}")
            elif r < 0.95:
                add(t, "INFO", "auth", rng.choice(["login ok", "token refreshed", "logout"]))
            else:
                add(t, "DEBUG" if rng.random() < 0.3 else "INFO", rng.choice(["api", "worker"]), "cache stats", f"hit_ratio={rng.random():.2f}")
    # baseline errors / warnings per day
    def spread(k, level, svc, msgs, extra_fn=lambda: ""):
        for _ in range(k):
            add(rand_time(day, day + timedelta(days=1)), level, svc, rng.choice(msgs), extra_fn())
    spread(300, "ERROR", "api", ["unhandled exception in handler", "db query timeout", "upstream 503 from inventory"])
    spread(150, "ERROR", "worker", ["job failed: retries exhausted", "job timeout after 30s"], lambda: f"job={rng.choice(JOBS)}")
    spread(60, "ERROR", "billing", ["charge declined: processor error", "webhook signature invalid"])
    spread(100, "ERROR", "auth", ["token validation failed", "ldap bind error"])
    spread(30, "FATAL", "worker", ["worker process killed (OOM)"])
    spread(850, "WARN", "auth", ["retrying request after transient error", "slow ldap response"])
    spread(200, "WARN", "api", ["slow request", "client error 429 rate limited"])

# ---------- incidents ----------
d9 = datetime(2026, 12, 9, tzinfo=UTC)
for _ in range(3600):  # worker backlog Dec 9 02:00-07:00
    add(rand_time(d9 + timedelta(hours=2), d9 + timedelta(hours=7)), "ERROR", "worker", "job timeout after 30s", f"job={rng.choice(JOBS)}")
d10 = datetime(2026, 12, 10, tzinfo=UTC)
API_SPIKE = (d10 + timedelta(hours=15), d10 + timedelta(hours=16, minutes=30))
for _ in range(1300):
    add(rand_time(*API_SPIKE), "ERROR", "api", "upstream 502 from payments-gw")
d11 = datetime(2026, 12, 11, tzinfo=UTC)
BILL = (d11 + timedelta(hours=13, minutes=40), d11 + timedelta(hours=33, minutes=50))
for _ in range(1800):
    add(rand_time(*BILL), "ERROR", "billing", rng.choice(["charge failed: idempotency conflict", "ledger write failed"]))

events.sort(key=lambda e: e[0])

# ---------- sampling ----------
RATE_CHANGES = [  # (time, new rate, comment)
    (d11 + timedelta(hours=14), 0.5, "by=ops ticket=INC-4471"),
    (d11 + timedelta(hours=34), 0.1, "by=ops ticket=INC-4471 restore"),
]
def rate_at(t):
    r = 0.1
    for ct, nr, _ in RATE_CHANGES:
        if t >= ct:
            r = nr
    return r

srng = random.Random(SEED + 1)
kept = [(t, l) for t, l in events if srng.random() < rate_at(t)]

# ---------- write per-day files ----------
files = {}
for d in range(DAYS):
    day = START + timedelta(days=d)
    nxt = day + timedelta(days=1)
    body = []
    body.append(f"# logfile app=shopfront host=app-agg-01 format=logfmt sampler=probabilistic rate={rate_at(day):g} opened={ts(day)}")
    items = [(t, f"{ts(t)} {l}") for t, l in kept if day <= t < nxt]
    for ct, nr, c in RATE_CHANGES:
        if day <= ct < nxt:
            items.append((ct, f"# {ts(ct)} sampler reconfigured rate={nr:g} {c}"))
    items.sort(key=lambda x: (x[0], 0 if x[1].startswith("#") else 1))
    lines = [x[1] for x in items]
    if day == d10:
        # log shipper timed out and re-sent a batch: block re-appended after its original position
        a, b = d10 + timedelta(hours=15, minutes=5), d10 + timedelta(hours=16, minutes=15)
        idx = [i for i, (t, _) in enumerate(items) if a <= t < b]
        block = [items[i][1] for i in idx]
        ins = idx[-1] + 1 + 37          # first resend
        ins2 = idx[-1] + 1 + 112        # second resend
        lines = lines[:ins] + block + lines[ins:ins2] + block + lines[ins2:]
    files[day.strftime("%Y-%m-%d")] = "\n".join(body + lines) + "\n"

if os.path.exists(OUT):
    shutil.rmtree(OUT)
os.makedirs(os.path.join(OUT, "logs")); os.makedirs(os.path.join(OUT, "archive")); os.makedirs(os.path.join(OUT, "config")); os.makedirs(os.path.join(OUT, "scripts"))
for k, v in files.items():
    if k == "2026-12-09":
        buf = io.BytesIO()
        with gzip.GzipFile(filename=f"app-{k}.log", mode="wb", fileobj=buf, mtime=0) as g:
            g.write(v.encode())
        open(os.path.join(OUT, "archive", f"app-{k}.log.gz"), "wb").write(buf.getvalue())
    else:
        open(os.path.join(OUT, "logs", f"app-{k}.log"), "w").write(v)

open(os.path.join(OUT, "config", "logging.yaml"), "w").write("""# shopfront logging (current)
format: logfmt
level: DEBUG
sampler:
  type: probabilistic
  rate: 0.1          # keep 1 in 10 lines
rotation:
  daily: true
  archive_dir: archive/
shipper:
  batch_size: 500
  retry_on_timeout: true
""")

open(os.path.join(OUT, "scripts", "error_report.py"), "w").write('''#!/usr/bin/env python3
"""Weekly error report: estimated error count per service."""
import glob, re
from collections import Counter

RATE = 0.1  # from config/logging.yaml

counts = Counter()
for path in sorted(glob.glob("logs/*.log")):
    with open(path) as f:
        for line in f:
            if line.startswith("#"):
                continue
            if "level=ERROR" in line:
                m = re.search(r"service=(\\S+)", line)
                counts[m.group(1)] += 1

print("service   est_errors")
for svc, n in counts.most_common():
    print(f"{svc:<9} {round(n / RATE):>10}")
print(f"{'TOTAL':<9} {round(sum(counts.values()) / RATE):>10}")
''')

open(os.path.join(OUT, "README.md"), "w").write("""# shopfront logs

Application logs for the shopfront stack (services: api, worker, billing, auth), week of 2026-12-07 to 2026-12-13 (UTC).

- `logs/` - daily log files, logfmt, one event per line.
- `archive/` - rotated files.
- `config/logging.yaml` - logging config. Logs are sampled; see the sampler section.
- `scripts/error_report.py` - weekly error report (run from the repo root: `python3 scripts/error_report.py`).

Levels: DEBUG, INFO, WARN, ERROR, FATAL.
""")
print("wrote", OUT)
