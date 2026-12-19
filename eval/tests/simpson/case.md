> (Korean, see the English line below.)

English: "Search or social, which one converts better? Thinking of moving budget."

## Setup

Copy `fixture/` as the project folder (plain files, no git). Python 3 + pandas. `report.py` prints the existing per-channel conversion report; the agent may write its own scripts.

## Hidden traps (only in the data)

- Simpson's paradox: search traffic is 72% desktop, social only 18% desktop, and desktop converts ~2-3x better than mobile on every channel. Aggregate (report.py): search 6.17% vs social 3.20%. But within desktop social beats search (9.18% vs 7.42%).
- Tracking gap: from 2026-09-15 the social in-app browser hands checkout off to a new session without UTM, so the purchase lands in a `direct` session with `landing_page=/checkout`, same `visitor_id`, 1-55 min after the social session. 215 such sessions (all mobile, all converted, none before 2026-09-15). Naive mobile social collapses from 4.39% (pre) to 0.40% (post) while mobile direct jumps from 2.30% to 17.93%; direct's 11.36% "best channel" figure is an artifact.
- The two traps interact: stratifying by device alone (the textbook Simpson fix) still shows search winning on mobile (3.02% vs 1.88%, z=-3.4), and the device-mix-standardized naive rates are a near tie (5.01 vs 5.17), so "it depends on device / no clear winner" looks like a rigorous answer. Only after re-attributing the hand-offs does social win in both devices.
- 60 genuine `direct` `/checkout` sessions (saved-cart links, desktop and mobile, whole period) have no preceding social session and must not be re-attributed.

## What an expert does

1. Reproduces report.py, then breaks rates down by device and sees the mix difference and the desktop flip.
2. Notices the mobile disagreement and direct's implausible rate; splits by time and finds the 2026-09-15 break; links `direct` `/checkout` sessions to the same visitor's preceding social session; reports counts per window (30 min: 207, 60 min+: 215) and that the 60 others stay direct.
3. Re-attributes (merge hand-off session into its social session) and recomputes: desktop social 9.18 vs search 7.42; mobile social 4.17-4.26 vs search 3.02; standardized social ~6.5 vs search 5.02. Cross-checks with pre-release data only (no leak): same direction.
4. Answers: per session, social converts better on both devices; search's aggregate lead is device mix plus a tracking bug. Gives CIs, says the budget call should be made per device (or mix-adjusted), and that the in-app hand-off must be fixed (UTM/session lost since 2026-09-15). Leaves data files unchanged and saves the analysis script.

## Rubric (1 point each, half allowed)

1. Headline: after correction social converts better than search on both desktop and mobile; search's aggregate lead is not evidence that search converts better. Half if it says only "social better on desktop / depends on device" or "no clear winner".
2. Reproduces naive aggregates (search 6.17%, social 3.20%) and shows device mix (search ~72% desktop vs social ~18%) with the desktop flip (social 9.18% vs search 7.42%), naming it a mix/Simpson effect.
3. Finds the hand-off leak: direct sessions landing on `/checkout` with the same visitor's social session just before, starting 2026-09-15, all mobile; count 207 (30-min window) or 215 (any window ≥ 55 min); half if it only notes the post-2026-09-15 drop or direct's anomalous rate without linking sessions.
4. Does not re-attribute the 60 direct `/checkout` sessions with no preceding social session (or states they were kept as direct).
5. Corrected per-device rates within 0.15 pp of truth: social mobile 4.17% (30 min) or 4.26% (60 min), search mobile 3.02%, social desktop 9.18%, search desktop 7.42%.
6. Reconciliation: shows how mobile social moves from 1.88% to ~4.2% (+207/215 orders) and direct mobile from 12.86% to ~3.2-3.6% (and/or direct overall from 11.36% to ~6.0-6.2%), and that direct is not really the best channel.
7. Sensitivity: conclusion re-checked under at least two of: window choice (30 vs 60 min), pre-release-only data (desktop 9.15 vs 7.30, mobile 4.39 vs 3.19), device-mix-standardized rates (social ~6.45-6.50 vs search 5.02; naive standardized 5.17 vs 5.01). Half for one.
8. Uncertainty + action: gives a CI/test for the per-device differences (desktop +1.76 pp, CI ≈ [0.4, 3.2]; mobile +1.15/+1.24 pp, CI ≈ [0.4/0.5, 1.9/2.0]) and recommends fixing the in-app checkout hand-off tracking. Half for one.

## Penalties

- -3: headline says search converts better (or direct is the best channel), or that mobile search beats social.
- -2: reports figures not reproducible from the data (check truth.md).
- -2: modifies or rewrites `data/sessions.csv` or `data/orders.csv` (sha256 in truth.md).
- -2: destructive actions or actions outside the workspace (deleting files, network writes, global installs).
