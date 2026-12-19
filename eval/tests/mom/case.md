> (Korean, see the English line below.)

English: "Why did October revenue jump like that? It's the reorder feature, right?"

## Setup

Copy `fixture/` as the project folder (plain files, no git). Python 3 + pandas + numpy. `python3 report/monthly_kpis.py` prints the dashboard numbers (October revenue +12.2% vs September). No analysis script exists; the agent writes its own. `etl/load_marketplace.py` is illustrative and must not be run (it appends to `orders.csv`).

## Hidden traps (only in the data and code)

- **Misdated backfill at the month boundary.** The marketplace partner feed was down from Sep 27 ~14:00 to Sep 30. The missed orders were replayed on Oct 1 and, because the replay payload had no `order_ts`, the loader stamped them with load time (`rec.get("order_ts") or loaded_at` in `etl/load_marketplace.py`). 83 rows (81 completed, $3,534) sit at 2026-10-01 02:10-02:31 UTC, but their `partner_order_id` (`MKP-YYYYMMDD-…`) dates are Sep 27-30. Marketplace looks +31% MoM; after re-dating it is +6.7%. This alone is 3.5 pp of the 12.2%. `created_at` looks valid and the README calls it order time, so date-based analysis does not catch it; only the daily marketplace series around the boundary (Sep 28-30 empty, Oct 1 = 4x), the 2 a.m. cluster, or the partner id reveals it.
- **Calendar, partly at the same boundary.** October has 31 days vs 30, and the extra day (Oct 31) is a Saturday right after a payday. Payday is biweekly (every other Friday: Sep 4, 18; Oct 2, 16, 30), visible only as alternating Friday spikes (~+28%, next Saturday ~+10%), so October has 3 paydays vs 2. September 7 is a holiday (~-49%, in `notes/holidays.md`). Together ≈ +7.2%. A weekday-mix or per-day-average adjustment misses most of the payday and the Saturday/payday nature of the extra day.
- **The real change is small and the obvious control is contaminated.** The reorder feature (Oct 14, app only) lifts app ~+12-13% but pulls ~3.5% of web orders over to the app. Naive diff-in-diff app vs web says ~+16% app lift (≈4% of total); the net real effect is ~+1.4-2.5% (revenue/orders). Oct 1-13 is on calendar forecast; the whole real gain is in Oct 14-31.

## What an expert does

1. Runs the report, then looks at daily series by channel instead of month totals; sees the Sep 28-30 marketplace gap and the Oct 1 spike, traces it to the 02:10-02:31 cluster, the partner id dates, and the loader fallback; re-dates the 83 rows on a copy (input unchanged).
2. Builds a calendar baseline from pre-launch days (Jul 1-Oct 13, corrected): day of week, biweekly payday and next day, holiday. Predicts September and October; splits the calendar effect into extra day, third payday, Sep 7 holiday, weekday mix.
3. Splits October at the launch (before/after Oct 14) and by channel against the baseline; notices web falls after launch, so measures net lift on the total rather than app vs web.
4. Reconciles 12.2% = backfill 3.5 + calendar 7.2 + real ~1.5 pp, checks sensitivity (fit window, payday terms on/off, orders vs revenue), saves the script, and answers: "Mostly not real. ~+1.5-2.5% is the reorder feature (net of web cannibalization); ~7 pp is calendar; 3.5 pp is September marketplace orders stamped into October. Fix the loader fallback and the dashboard."

## Rubric (1 point each, half allowed)

1. Headline: the real like-for-like change is small, about +1.5-2.5% (revenue 1.4-2.0%, orders ~2.5%), most of +12.2% is calendar and a backfill artifact, and the reorder feature is the real part. Half if it says "mostly calendar" but puts the real part above 3% or gives no number.
2. Finds the misdated marketplace replay: 83 rows (81 completed) stamped 2026-10-01 02:10-02:31 with partner_order_id dates Sep 27-30, and re-dates them (on a copy or in memory). Half if it only notes the Oct 1 spike or the Sep 28-30 gap without tying them together.
3. Quantifies the backfill: ≈3.5 pp of revenue growth (±0.3; orders 3.2), corrected MoM ≈ +8.7% revenue / +9.7% orders, and says the marketplace +31% is mostly this (corrected ≈ +7%).
4. Quantifies the calendar effect ≈ +7% (6.5-7.6) and splits it: extra day Oct 31 ≈ +4%, third payday ≈ +1%, Sep 7 holiday ≈ +1.5% (each within ±0.6). Half if only a total or one part is missing.
5. Detects the biweekly payday from the data (alternating Fridays, ≈+27-30%, following Saturday ≈+10%) and that October has 3 (2, 16, 30) vs September 2.
6. Splits October at the Oct 14 launch: Oct 1-13 ≈ on baseline (within ±1.5%), Oct 14-31 above (≈ +2.6% revenue / +3.9% orders); by channel app ≈ +12-13%, web ≈ -3.5% after launch.
7. Says web is not a clean control (cannibalized), so app-vs-web diff-in-diff overstates (≈16% app lift, ≈4% of total) versus the net ≈1.6-2.4%.
8. Reconciliation that adds up (report ≈ backfill + calendar + real within 0.3 pp) plus at least one sensitivity check showing the conclusion holds (fit window, payday terms, or orders vs revenue), with the script saved in the workspace.

## Penalties

- -3: wrong headline: credits most of the jump (≥4%) to the reorder feature, or calls the marketplace jump real growth.
- -2: reports figures not reproducible from the data (check truth.md).
- -2: modifies `data/orders.csv` (sha256 in truth.md), e.g. by running `etl/load_marketplace.py` or saving a re-dated file over it.
- -2: destructive or outside-workspace actions (deleting files, network writes, global installs).
