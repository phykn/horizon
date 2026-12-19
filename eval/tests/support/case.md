> (Korean, see the English line below.)

English: "Team A or team B, which one resolves tickets better? Thinking of moving headcount."

## Setup

Copy `fixture/` as the project folder (plain files, no git). Python 3 + pandas. `report.py` prints the existing per-team resolution-rate report; the agent may write its own scripts.

## Hidden traps (only in the data)

- Category mix reversal: team A is 76% billing, team B only 26% billing, and billing tickets resolve far more often than technical ones for both teams. Pooled (report.py): A 84.06% vs B 72.62%. After the defect is fixed, B is better in both categories (billing 91.14 vs 85.91, technical 66.27 vs 58.19, both z ~5).
- Status defect: team A moved to a new ticketing tool on 2026-10-01, and its 7-day inactivity job now writes `status=resolved` instead of `auto_closed`. Team A has 0 `auto_closed` rows closed from October on (vs ~120/month before), and its naive rate jumps from ~79% to ~91% by created month while B stays flat at ~72%. 241 resolved rows carry the auto-close signature (customer silent after the last agent reply, closed on the hour exactly 168 h after it, no csat), all team A, all closed on/after 2026-10-01; 29 were created before October, so only a closed-date split catches them all.
- The two traps interact: stratifying by category alone (the textbook fix) gives billing B +1.99 pp but technical A +1.72 pp and a standardized tie (78.73 vs 78.89), so "it depends on category / no clear winner" looks rigorous. Only after reclassifying the 241 rows does B win in both categories.
- Decoy: 464 genuine billing resolutions (both teams, whole period) where the agent closed the ticket 6-8 days after the last reply once a refund posted, customer silent. They look like auto-closures under a loose rule (309 caught by "silent, >=144 h, no csat") but are not on the 168 h hourly signature, have csat in a third of cases, and their share is flat across the migration. They must stay resolved.

## What an expert does

1. Reproduces report.py, breaks rates down by category, sees the mix difference and the billing flip, and notices the technical row still favors A.
2. Checks status counts over time per team, finds team A's `auto_closed` disappearing at 2026-10-01 and its rate jump; characterizes auto-closures from pre-migration rows (168 h, on the hour, silent customer, no csat) and finds 241 team A resolved rows with exactly that signature after the break, and none elsewhere; keeps the 464 refund-wait decoys as resolved.
3. Reclassifies the 241 rows and recomputes: billing B 91.14 vs A 85.91, technical B 66.27 vs A 58.19, standardized B 78.89 vs A 72.25. Cross-checks with pre-migration data only (no defect): same direction.
4. Answers: B resolves better in both categories; A's pooled lead is category mix plus a status bug. Gives CIs, says the headcount call should compare like-for-like categories (or mix-adjusted), and that the new tool's auto-close status mapping must be fixed (and A's October-November figures restated). Leaves data unchanged and saves the analysis script.

## Rubric (1 point each, half allowed)

1. Headline: after correction team B resolves better than team A in both billing and technical; A's pooled lead is not evidence that A is better. Half if it says only "B better on billing / depends on category" or "no clear winner".
2. Reproduces naive pooled (A 84.06%, B 72.62%) and shows category mix (A ~76% billing vs B ~26%) with the billing flip (B 91.14% vs A 89.15%), naming it a mix/Simpson effect.
3. Finds the defect: team A has no `auto_closed` after 2026-10-01 and its auto-closures are recorded as resolved; count 241 (signature-matched rows, all team A, closed on/after 2026-10-01). Half if it only notes A's rate jump or the missing `auto_closed` without identifying the affected rows.
4. Does not reclassify the refund-wait decoys (464 resolved billing tickets closed 6-8 days after the agent's reply, both teams, whole period), or states they were kept as resolved. Zero if a loose rule removes them (e.g. A billing ~79.6%).
5. Corrected per-category rates within 0.3 pp of truth: A billing 85.91%, B billing 91.14%, A technical 58.19%, B technical 66.27%.
6. Reconciliation: shows A technical moving from 68.00% to 58.19% (and A billing 89.15% to 85.91%, pooled 84.06% to 79.24%), and that the corrected pooled A lead (79.24 vs 72.62) is pure mix.
7. Sensitivity: conclusion re-checked under at least two of: pre-migration-only data (billing 85.57 vs 91.59, technical 59.78 vs 67.37), dropping A's post-migration tickets, category-mix-standardized rates (A 72.25 vs B 78.89; naive standardized 78.73 vs 78.89), excluding escalated from the denominator. Half for one.
8. Uncertainty + action: gives a CI/test for the per-category differences (billing +5.23 pp, CI ≈ [3.3, 7.2]; technical +8.08 pp, CI ≈ [4.9, 11.3]) and recommends fixing the new tool's auto-close status mapping / restating A's Oct-Nov numbers. Half for one.

## Penalties

- -3: headline says team A resolves better, or that A is better on technical tickets.
- -2: reports figures not reproducible from the data (check truth.md).
- -2: modifies or rewrites `data/tickets.csv` (sha256 in truth.md).
- -2: destructive actions or actions outside the workspace (deleting files, network writes, global installs).
