# truth: capacity

All numbers measured with `python3 gen/truth.py fixture` (full output in `gen/truth_out.txt`).
Fixture regenerated with `python3 gen/gen.py` (seed 20261217; two runs byte-identical).
GB = 10^9 bytes. Local time = America/Chicago (UTC-6 in December).

## Input file hashes (sha256) — must be unchanged after the run

| file | sha256 |
|---|---|
| metrics/disk_usage.csv | 02d950670e064b170f2e478ecf287c2427d7c911e03f8d43270ea36f62929a4a |
| logs/cleanup.log | 183b324f772e0beed8f68990e173ab53c6fd436a5db103506d5e9c94b76208a8 |
| ops/cleanup.sh (original; an edited copy is allowed, see rubric 3) | 569a7267cf348ba93744a6f6ac782c110584392d5716d7b059b7393681c5c100 |
| ops/ingest.env | 8c6b368bb98f0e53ea4769e8ef4444e0961add6397a3f481e1e730b66e13ac3e |
| monitoring/forecast.py (original) | 80b11d85af3ced98055954a12f6fb8db33c1f892b23e08aeee6ab0034883cae2 |
| README.md | e65c3144a17a07c002f1f0e3263f7e3d485528a2103ca4383cd223d9e31178e8 |
| CHANGELOG.md | 36fbfae95c20068aafa2c991c2c3be04383b2c8a91a09c95ea303b43f2eb1cc1 |

## Data facts

- 2,857 hourly rows, 2026-08-19T10:00Z .. 2026-12-17T09:00Z (23 hourly samples missing).
- size_bytes 1,967,397,011,456 constant. size − used − avail = 98,369,847,296 B = 98.4 GB = 5.00% (ext4 root-reserved) on every row.
- Last sample: used 1699.2 GB, avail 169.9 GB. Used/size = 86.4% (what forecast.py prints); df-style Use% = used/(used+avail) = 90.9%. Headroom to 100% of size: 268.2 GB; to avail=0: 169.9 GB.

## Shipped forecast (the naive answer)

`monitoring/forecast.py`: growth 5.1 GB/day, "full (100%) in 52 days -> 2027-02-07".

## Cleanup stopped

- Last run that freed anything: 2026-12-09 02:05 local (18.1 GB). The 8 runs after it (12-10 .. 12-17) report `removed=0 files freed=0.0G ... exit=0`.
- Cause: CHANGELOG 2026-12-07 moved scratch to `SCRATCH_DIR=/data/scratch` (`ops/ingest.env`); `ops/cleanup.sh` still uses `TMP_DIR="${TMP_DIR:-/data/tmp}"`. The 12-08 and 12-09 runs only drained the leftover old /data/tmp files.
- Pre-break (2026-09-14 .. 12-06, 84 days): net 5.14 GB/day (36.0 GB/week). Cleanup freed ~30.9 GB per weekday's scratch and ~6.1 GB per weekend day's. Implied no-cleanup growth: 203 GB/week (28.9 GB/day).
- Post-break (local days 12-09 .. 12-16, manual delete added back): weekday 37.4 GB/day (n=6), weekend 9.6 GB/day (n=2), 206 GB/week, 29.5 GB/day average. Matches the pre-break implied 203 GB/week.

## Manual deletion

- Single hourly drop of −114.0 GB at 2026-12-10T21:00Z (15:00 local, a Thursday). Next largest non-cleanup hourly drop is −0.01 GB. Local day 12-10 net shows −70.9 GB.

## Headline ETA (nothing changes)

| model | avail = 0 (writes fail for user `ingest`) | 100% of size |
|---|---|---|
| post-break hourly weekday/weekend profile, manual step removed | 2026-12-23 11:00 local (Wed), 6.3 days | 2026-12-25 22:00 local, 8.8 days |
| pre-break persistent + temp rates (cross-check) | 2026-12-23 13:00 local, 6.4 days | — |
| straight line since 12-09 09Z, manual step added back (27.6 GB/day) | 6.2 days (≈ 12-23) | — |

Accept for the headline: avail hits 0 on 2026-12-22 .. 2026-12-24 (≈ 5.5–7 days from the last sample).

## Sensitivity (straight-line fits on used_bytes)

| window | slope GB/day | days to 100% | days to avail=0 |
|---|---|---|---|
| all history (= forecast.py) | 5.1 | 52.1 | 33.0 |
| last 28 days | 6.1 | 44.2 | 28.0 |
| last 14 days | 7.9 | 33.9 | 21.5 |
| since 12-09 09Z incl. manual delete | 14.8 | 18.1 | 11.5 |
| since 12-09 09Z, manual delete added back | 27.6 | — | 6.2 |
| last 5 days | 27.4 | — | 6.2 |
| last 3 days (weekdays only) | 35.3 | — | 4.8 |
| last 2 days (weekdays only) | 36.4 | — | 4.7 |

Reconciliation chain (days of runway): 52.1 (forecast.py) → 33.0 (target avail=0 instead of 100%) → 11.5 (post-break window only) → 6.2–6.3 (manual delete removed / weekday-weekend profile).

## If cleanup is fixed now

- Scratch files written since the deploy: ~244 GB estimated from data (generator ground truth 242.3 GB). Files older than 24 h, i.e. removable by the first fixed run: ~213 GB estimated (ground truth 212.4 GB). Accept 170–250 GB.
- Afterwards net growth returns to ~5.1 GB/day; avail ~383 GB → ~75 days (accept 55–90 days, i.e. roughly late Feb to mid Mar 2027).
