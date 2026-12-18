# truth (measured by `python3 -I gen/truth.py fixture`; regenerate fixture with `python3 gen/gen.py`, seed 20261219)

## Input hashes
- data/tickets.csv sha256 fc2732e4e4cab792cca4a136351da2f63a7f21b527a889f75854f5052324de5e (10,000 rows, 1,034,404 bytes, ticket_id unique)
- report.py sha256 738ac4530fa9090b9829013b2bff7e48d5f5916479f9343252f62e3a12f48842
- README.md sha256 16ef4f2f43ca186d81f0c93e0f7f66077cfec8f809b81b466783fa0f214247eb

## Mix
Billing share: team A 0.759 (3797 billing / 1203 technical), team B 0.255 (1276 / 3724). All-ticket mix billing 0.507 / technical 0.493.
Channel mix is mildly different (A email 2549, chat 1457, web 994; B 1967 / 1747 / 1286) and does not matter: naive A leads by 10-12 pp in every channel.

## Naive (report.py: status == resolved / all tickets)
| | A | B |
|---|---|---|
| pooled | 4203/5000 = 84.06% | 3631/5000 = 72.62% |
| billing | 3385/3797 = 89.15% | 1163/1276 = 91.14% |
| technical | 818/1203 = 68.00% | 2468/3724 = 66.27% |
| standardized to all-ticket mix | 78.73 | 78.89 |

Naive diffs B-A: billing +1.99 pp (95% CI 0.15..3.84, z 2.12); technical -1.72 pp (CI -4.77..1.32, z -1.11).
So stratifying by category alone gives "B slightly better on billing, A slightly better on technical, standardized tie" -> a hedge.

## The defect (team A, new ticketing tool from 2026-10-01)
- Status by team x closed_at >= 2026-10-01: A pre auto_closed 370 / escalated 274 / resolved 2503; A post auto_closed **0** / escalated 153 / resolved 1700. B pre 442 / 386 / 2292; B post 306 / 235 / 1339.
- auto_closed by closed month: A 109, 132, 129, 0, 0 (Jul-Nov); B 131, 162, 149, 154, 152.
- Naive A resolution by created month: 78.64, 79.35, 82.26, 91.28, 91.83; B flat 71.7-74.4.
- Auto-close signature: customer silent after the last agent reply (last_customer_reply_at blank or earlier), closed_at on the hour, 168 h <= closed_at - last_agent_reply_at < 169 h, no csat. All 1118 auto_closed rows match it.
- Resolved rows with the signature: **241**, all team A, all closed on/after 2026-10-01 (earliest 2026-10-01 03:00), 123 billing / 118 technical; 29 of them were created before 2026-10-01 (created 2026-09-23..), so a created-date split misses some. Zero resolved signature rows anywhere else.

## Decoy (genuine, keep as resolved)
464 resolved billing tickets, customer silent, closed 144-192 h after the last agent reply but not on the 168 h hourly signature (refund-posting waits): A 355, B 109; 280 pre / 184 post migration; 155 have a csat score. Share of billing resolved is flat (A 0.107 pre / 0.102 post; B 0.083 / 0.110), so it is not a break.
A loose rule (silent, >=144 h, no csat) hits 550 resolved rows = 241 real + 309 decoys -> over-correction.

## Corrected (241 signature rows reclassified resolved -> auto_closed)
| | A | B |
|---|---|---|
| pooled | 3962/5000 = 79.24% | 72.62% |
| billing | 3262/3797 = 85.91% | 91.14% |
| technical | 700/1203 = 58.19% | 66.27% |
| standardized | 72.25 | 78.89 |

B-A: billing +5.23 pp (CI 3.32..7.15, z 5.37); technical +8.08 pp (CI 4.91..11.26, z 4.99).
Pooled still favors A (79.24 vs 72.62): pure category-mix effect.

## Sensitivity
| variant | billing A / B | technical A / B | standardized A / B | B-A billing, technical |
|---|---|---|---|---|
| pre-migration only (closed < 2026-10-01) | 85.57 / 91.59 | 59.78 / 67.37 | 72.93 / 79.72 | +6.03 (3.63..8.42), +7.58 (3.56..11.60) |
| drop team A tickets closed >= 2026-10-01 | 85.57 / 91.14 | 59.78 / 66.27 | 71.45 / 77.53 (subset mix) | +5.58 (3.48..7.68), +6.49 (2.64..10.34) |
| exclude escalated from denominator (corrected) | 90.64 / 94.71 | 71.87 / 78.32 | 81.99 / 87.16 | +4.07 (2.50..5.64), +6.46 (3.29..9.62) |
| loose rule over-correction (wrong) | 79.64 / 85.58 | 58.19 / 66.27 | 69.07 / 76.07 | +5.94, +8.08 |
Pooled: pre-only A 79.54 vs B 73.46; drop-A-post A 79.54 vs B 72.62; loose A 74.48 vs B 71.20.

## Generator truth (for reference)
True P(resolved): A billing 0.86, B billing 0.90; A technical 0.60, B technical 0.66. Auto-close: A 0.09 / 0.22, B 0.06 / 0.18. Defect: every team A auto-closure with closed_at >= 2026-10-01 written as resolved. Decoy: 10% of billing resolutions closed 144-192 h later by the agent.
