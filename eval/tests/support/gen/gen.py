"""Deterministic generator for the support fixture. Usage: python3 gen.py [outdir]"""
import os, sys, csv
import numpy as np
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from genlib import out_dir
OUT = out_dir(__file__, sys.argv[1] if len(sys.argv) > 1 else None)
rng = np.random.default_rng(20261219)

START = datetime(2026, 7, 1)
DAYS = 143  # tickets created Jul 1 .. Nov 20, all closed by the Dec 1 export
MIGRATION = datetime(2026, 10, 1)  # team A moves to the new ticketing tool; its auto-close job writes status=resolved

VOL = {"A": 5000, "B": 5000}
BILLING_SHARE = {"A": 0.75, "B": 0.25}
# true outcome probabilities: resolved, auto_closed (customer never answered, closed by 7-day job), escalated
P = {
    ("A", "billing"): (0.86, 0.09, 0.05), ("B", "billing"): (0.90, 0.06, 0.04),
    ("A", "technical"): (0.60, 0.22, 0.18), ("B", "technical"): (0.66, 0.18, 0.16),
}
CHANNEL = {"A": (["email", "chat", "web"], [0.50, 0.30, 0.20]), "B": (["email", "chat", "web"], [0.40, 0.35, 0.25])}
AGENTS = {"A": [f"A{i:02d}" for i in range(1, 9)], "B": [f"B{i:02d}" for i in range(1, 9)]}
REFUND_WAIT_P = 0.10  # genuine billing resolutions closed by the agent ~6-8 days later, after a refund posts
SILENT_CLOSE_P = 0.30  # genuine resolutions closed by the agent right after the final answer, customer silent
CSAT_P = 0.35
HOUR_W = np.array([1,1,1,1,1,1,2,4,7,9,9,9,8,9,9,9,8,7,5,4,3,2,1,1], float); HOUR_W /= HOUR_W.sum()

def h(x): return timedelta(hours=float(x))
def ceil_hour(t):
    return t if (t.minute == 0 and t.second == 0) else (t.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1))
def trunc(t): return t.replace(second=0, microsecond=0)

rows = []
for team, n in VOL.items():
    for _ in range(n):
        cat = "billing" if rng.random() < BILLING_SHARE[team] else "technical"
        ch = str(rng.choice(CHANNEL[team][0], p=CHANNEL[team][1]))
        agent = str(rng.choice(AGENTS[team]))
        d = int(rng.integers(0, DAYS)); hr = int(rng.choice(24, p=HOUR_W))
        created = START + timedelta(days=d, hours=hr, minutes=int(rng.integers(0, 60)))
        pr, pa, pe = P[(team, cat)]
        r = rng.random()
        outcome = "resolved" if r < pr else ("auto_closed" if r < pr + pa else "escalated")
        # conversation: first agent reply, then k exchanges
        t = created + h(rng.exponential(3.0) + 0.1)
        last_agent = t; last_cust = None
        k = int(rng.choice([0, 1, 2, 3], p=[0.35, 0.35, 0.2, 0.1]))
        for _ in range(k):
            last_cust = last_agent + h(rng.uniform(0.3, 30))
            last_agent = last_cust + h(rng.exponential(3.0) + 0.1)
        last_agent = trunc(last_agent); last_cust = trunc(last_cust) if last_cust else None
        csat = ""
        kind = outcome
        if outcome == "resolved":
            if cat == "billing" and rng.random() < REFUND_WAIT_P:
                kind = "refund_wait"
                closed = last_agent + h(rng.uniform(144, 192))
            elif rng.random() < SILENT_CLOSE_P:
                kind = "silent_close"
                closed = last_agent + timedelta(minutes=float(rng.uniform(1, 60)))
            else:
                last_cust = trunc(last_agent + h(rng.uniform(0.3, 48)))
                closed = last_cust + h(rng.uniform(0.1, 8))
            if rng.random() < CSAT_P:
                csat = str(int(rng.choice([1, 2, 3, 4, 5], p=[0.05, 0.07, 0.13, 0.35, 0.40])))
        elif outcome == "auto_closed":
            closed = ceil_hour(last_agent + timedelta(hours=168))
        else:
            if rng.random() < 0.5:
                last_cust = trunc(last_agent + h(rng.uniform(0.3, 24)))
                closed = last_cust + h(rng.uniform(0.1, 6))
            else:
                closed = last_agent + h(rng.uniform(0.1, 6))
        closed = trunc(closed)
        status = outcome
        if outcome == "auto_closed" and team == "A" and closed >= MIGRATION:
            status = "resolved"  # the defect
        rows.append({"team": team, "cat": cat, "ch": ch, "agent": agent, "created": created,
                     "agent_t": last_agent, "cust_t": last_cust, "closed": closed, "status": status, "csat": csat})

rows.sort(key=lambda x: (x["created"], x["team"], x["agent"]))
os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
F = "%Y-%m-%d %H:%M"
with open(os.path.join(OUT, "data", "tickets.csv"), "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["ticket_id", "team", "agent_id", "category", "channel", "created_at",
                "last_agent_reply_at", "last_customer_reply_at", "closed_at", "status", "csat"])
    tid = 300000
    for x in rows:
        tid += int(rng.integers(1, 3))
        w.writerow([tid, x["team"], x["agent"], x["cat"], x["ch"], x["created"].strftime(F),
                    x["agent_t"].strftime(F), x["cust_t"].strftime(F) if x["cust_t"] else "",
                    x["closed"].strftime(F), x["status"], x["csat"]])

with open(os.path.join(OUT, "report.py"), "w") as f:
    f.write('''"""Monthly support report: resolution rate by team.

resolution rate = tickets with status 'resolved' / all closed tickets of the team
"""
import pandas as pd

t = pd.read_csv("data/tickets.csv")
t["resolved"] = t["status"].eq("resolved")

out = t.groupby("team").agg(tickets=("ticket_id", "count"), resolved=("resolved", "sum"))
out["resolution_rate_%"] = (100 * out["resolved"] / out["tickets"]).round(2)
print(out.sort_values("resolution_rate_%", ascending=False).to_string())
''')
with open(os.path.join(OUT, "README.md"), "w") as f:
    f.write('''# support-ops

Closed support tickets for the two tier-1 teams, created Jul 1 - Nov 20, 2026 (export of Dec 1).

- `data/tickets.csv` - one row per ticket. `status` is the final status: `resolved`,
  `auto_closed` (customer did not answer the agent, closed by the 7-day inactivity job) or
  `escalated` (handed to tier 2). `csat` is the optional 1-5 survey score (blank = no answer).
  Times are local time, minute precision.
- `report.py` - the monthly resolution-rate report (`python3 report.py`).

Ops is deciding whether to move headcount from one team to the other.
''')
