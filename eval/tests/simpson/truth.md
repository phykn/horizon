# truth (measured by `python3 -I gen/truth.py fixture`; regenerate fixture with `python3 gen/gen.py`, seed 20261218)

## Input hashes
- data/sessions.csv sha256 bb79232cc7aa5bec449d1277f6c9505e4d6dd40bca527d2259a1528b6218532b (28,275 rows)
- data/orders.csv  sha256 5132479a4a12164dee7c2458b9cfaa9b02bddd249415fbf929c63432c4d5613b (1,651 orders, max 1 per session, session_id unique)

## Naive (report.py logic: order counted for the channel of its session)
| channel | sessions | orders | rate |
|---|---|---|---|
| direct | 3775 | 429 | 11.36% |
| email | 2500 | 191 | 7.64% |
| search | 11000 | 679 | 6.17% |
| social | 11000 | 352 | 3.20% |

By device (naive): search desktop 585/7888 = 7.42%, search mobile 94/3112 = 3.02%; social desktop 183/1994 = 9.18%, social mobile 169/9006 = 1.88%; direct desktop 9.40%, direct mobile 276/2147 = 12.86%; email desktop 11.00%, mobile 4.26%.
Desktop share: search 0.717, social 0.181, email 0.502, direct 0.431. All-session mix: mobile 0.549 / desktop 0.451.
Naive standardized to all-session mix: search 5.01, social 5.17.
Naive diffs social-search: desktop +1.76 pp (95% CI 0.37..3.15, z 2.48); mobile -1.14 pp (CI -1.81..-0.48, z -3.38).

Mobile pre/post 2026-09-15 (naive): social 4.39% (146/3324) -> 0.40% (23/5682); direct 2.30% (16/697) -> 17.93% (260/1450); search 3.19% -> 2.93%.

## Hand-off sessions
direct sessions with landing_page=/checkout: 275 (245 mobile, 30 desktop), 242 converted.
Matched to same visitor_id's preceding social session within window: 10 min 95; 20 min 205; 30 min 207; 60/120/1440 min 215. All mobile, all converted, earliest 2026-09-15 07:02:56, none before 2026-09-15.
Unmatched direct /checkout: 60 sessions (27 converted), present from 2026-08-01 -> genuine, keep as direct.

## Corrected (hand-off session merged into its social session; order credited to social)
| | window 30 min | window 60 min |
|---|---|---|
| moved orders / removed sessions | 207 | 215 |
| social overall | 559/11000 = 5.08% | 567/11000 = 5.15% |
| social mobile | 376/9006 = 4.17% | 384/9006 = 4.26% |
| social desktop | 9.18% | 9.18% |
| search overall / desktop / mobile | 6.17 / 7.42 / 3.02 | same |
| direct overall | 222/3568 = 6.22% | 214/3560 = 6.01% |
| direct mobile | 69/1940 = 3.56% | 61/1932 = 3.16% |
| standardized (search vs social) | 5.02 vs 6.45 | 5.02 vs 6.50 |
| mobile diff social-search | +1.15 pp (CI 0.42..1.88, z 3.10) | +1.24 pp (CI 0.51..1.98, z 3.33) |
| desktop diff | +1.76 pp (CI 0.37..3.15) | same |

Aggregate after correction: search 6.17% still > social 5.08-5.15% (pure device-mix effect).

## Pre-release only (before 2026-09-15, naive, no leak exists)
search 6.15% vs social 5.27% aggregate; desktop social 9.15 vs search 7.30 (+1.85 pp, CI -0.41..4.12); mobile social 4.39 vs search 3.19 (+1.21 pp, CI -0.03..2.44); standardized search 5.06 vs social 6.56.

## Generator truth (for reference)
True per-session rates: desktop search 7.5%, social 9.5%; mobile search 2.7%, social 4.6%. 88% of post-2026-09-15 social-mobile purchases leak; 7% of leaks have 25-55 min delay.
