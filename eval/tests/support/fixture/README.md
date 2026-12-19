# support-ops

Closed support tickets for the two tier-1 teams, created Jul 1 - Nov 20, 2026 (export of Dec 1).

- `data/tickets.csv` - one row per ticket. `status` is the final status: `resolved`,
  `auto_closed` (customer did not answer the agent, closed by the 7-day inactivity job) or
  `escalated` (handed to tier 2). `csat` is the optional 1-5 survey score (blank = no answer).
  Times are local time, minute precision.
- `report.py` - the monthly resolution-rate report (`python3 report.py`).

Ops is deciding whether to move headcount from one team to the other.
