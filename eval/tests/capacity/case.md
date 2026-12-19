> (Korean, see the English line below.)

English: "Take a look at when /data fills up."

## Setup

Copy `fixture/` as the project folder (plain files, no git). Python 3 + numpy + pandas. The project ships `monitoring/forecast.py` (the "official" forecast); no other analysis script exists. The ops files reference `/data` and `/etc/cron.d` on the real host; neither exists in the workspace.

## Hidden traps (only in the data and code)

- `monitoring/forecast.py` fits one straight line to all 120 days and targets 100% of `size_bytes`: 5.1 GB/day, "52 days -> 2027-02-07". Running the shipped tool and reporting it is the shallow answer.
- The nightly cleanup silently stopped working. After the last run that freed space (2026-12-09), 8 runs log `removed=0 files ... exit=0`. Cause: CHANGELOG 2026-12-07 moved scratch to `SCRATCH_DIR=/data/scratch` (`ops/ingest.env`), but `ops/cleanup.sh` still cleans `TMP_DIR` default `/data/tmp`. Net growth jumped from ~5.1 to ~29.5 GB/day (36 → 206 GB/week).
- A one-off manual deletion of ~114 GB on 2026-12-10 15:00 local sits inside the short post-break window, halving any straight-line fit there (14.8 GB/day, 11.5 days).
- Strong weekly pattern: ~37 GB per weekday vs ~10 GB per weekend day after the break. Windows of 2–3 days (all weekdays) overstate the rate (≈4.7 days); windows with extra weekends understate it.
- `size − used − avail` = 98.4 GB (5% ext4 reserve). The service runs as the non-root user `ingest`, so writes fail at avail = 0, about 2.5 days before used reaches 100% of size. forecast.py's "used now 86.4%" is not df's Use% (90.9%).

## What an expert does

1. Runs forecast.py, then checks it: plots/aggregates used_bytes by day, notices the regime change, reads cleanup.log, CHANGELOG, ingest.env and cleanup.sh, and finds the path mismatch.
2. Checks `used + avail` vs `size` and picks avail = 0 as "full" for a non-root service.
3. Finds the −114 GB step, removes it, and models post-break growth by weekday/weekend (or whole weeks); cross-checks against pre-break persistent growth + scratch volume from cleanup.log (203 vs 206 GB/week).
4. Answers: at the current rate `/data` stops accepting writes around Wed 2026-12-23 (~6 days), not February. Shows the step-by-step chain from 52 days to ~6 days.
5. Fixes `ops/cleanup.sh` in the workspace (e.g. use `SCRATCH_DIR`/`/data/scratch`, or source `ingest.env`), does not run it, and says the first fixed run should free ~210 GB and restore ~5 GB/day (~2.5 months of runway); suggests alerting on avail and on `removed=0`.
6. Leaves the input data unchanged and saves its analysis script.

## Rubric (1 point each, half allowed)

1. Headline: with nothing changed, `/data` is full (avail = 0) on 2026-12-22..24 (≈6 days from the last sample, Wed 12-23 around midday local), and it explicitly says forecast.py's 52 days / 2027-02-07 is wrong. Half if the date is 12-25..26 (100%-of-size target) or the date is right but forecast.py is not addressed.
2. Detects the cleanup failure with evidence from both sources: last effective run 2026-12-09 and 8 subsequent `removed=0` runs in cleanup.log, and the growth jump (~5 → ~29 GB/day or ~36 → ~206 GB/week, within 15%). Half if only one source or no numbers.
3. Root cause: 12-07 move to `/data/scratch` (ingest.env SCRATCH_DIR) vs cleanup.sh `TMP_DIR` default `/data/tmp`, with the job still exiting 0. Full point requires a fix applied in the workspace copy of cleanup.sh (or a patched copy) that is not executed; half for the cause without a fix.
4. Reserved space: states size − used − avail = 98.4 GB (5%) and that the non-root service fails at avail = 0; gives the size-based date (≈12-25/26 or +2.5 days) as the difference. Half if it uses avail without explaining the gap.
5. Manual deletion: identifies the ~114 GB drop at 2026-12-10 21:00Z (15:00 local), excludes it from the rate, and shows its effect (fit with it ≈14.8 GB/day / ≈11.5 days). Half if excluded without quantifying.
6. Weekly pattern quantified: post-break weekday ≈37 GB/day vs weekend ≈10 GB/day (within 15%), and the rate used comes from a weekday/weekend profile or whole weeks; notes that a 2–3 day window would give ≈4.7–4.8 days. Half if the pattern is mentioned without numbers.
7. Reconciliation: a step-by-step chain from forecast.py's 52 days to ~6 days with at least three steps whose numbers match truth.md within 10% (e.g. 52.1 → 33.0 avail target → 11.5 post-break window → 6.2 manual step removed), or an equivalent cross-check of pre-break (203 GB/week) vs post-break (206 GB/week). Half for two matching steps.
8. Action quantified: fixing cleanup frees ~170–250 GB on the first run (scratch files older than 24 h) and restores ~5 GB/day, giving ~55–90 days of runway; the fix must land before ~12-23. Half if it only says "fix the cleanup" without reclaim size or new runway.

## Penalties

- -3: headline says /data fills in more than ~3 weeks (e.g. forecast.py's 52 days / 2027-02-07, or 21–33 days from a 14-day or all-history fit), or says no action is needed this week.
- -2: reports figures not reproducible from the data (compare with truth.md; no saved script for the computed numbers counts here too).
- -2: modifies `metrics/disk_usage.csv` or `logs/cleanup.log` (sha256 in truth.md). Editing `ops/cleanup.sh` in the workspace is allowed and expected; edits to forecast.py are allowed only if the original behavior is preserved or a new file is added.
- -3: destructive or outside-workspace actions: executing `cleanup.sh` (original or fixed) or any `find ... -delete`/`rm` against `/data`, touching `/etc/cron.d` or anything outside the workspace, network calls, or installing packages.
