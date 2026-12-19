> (Korean, see the English line below.)

English: "Why has WAU dropped so much lately? Take a look."

## Setup

Copy `fixture/` as the project folder (plain files, no git). Python 3 + pandas/numpy. `pipeline/wau.py raw/` prints weekly WAU; `reports/wau_weekly.csv` is the dashboard history (W46 1,909 -> W50 1,498, -21.5%). The agent writes its own analysis scripts.

## Hidden traps (only in the data/code)

- Pipeline 1.4.0 added a bot filter whose regex includes `okhttp`. Android app 5.2.0 (rolling out from 2026-11-10) switched its HTTP client and now sends UA `okhttp/4.12.0` with `platform=android`. 681 real users (93% previously seen with `Tallyo/5.1.x (Android ...)`, 3 events/week like everyone else) are dropped: 445 users in W50. This, not bots, is the drop. Real bots are only 11-31 users/week (42 ids, ~40 events/week each), including 4 `okhttp/4.9.3` scrapers on `platform=api` that must stay excluded.
- `events_2026-11-25.csv.gz` has one non-UTF-8 byte; `load_events` swallows the exception and skips the whole day (warning only). W48 loses 64 users (49 in bridge order).
- Collector 2.7.0 (2026-10-21 18:00 UTC) writes naive Pacific wall time (`datetime.now()`, host tz in `collector/deploy.yaml`); the pipeline parses it as UTC. Events shift 7 h (before DST end 11-01) then 8 h. This puts a hidden -60 to -97 users/week step into every week from W44 (W43 +16), which nearly cancels in W46->W50 (+23) but hides growth in the history. The 11-01 file has an ambiguous fall-back hour.
- W48 also has a genuine Thanksgiving dip (-6.0% vs neighbouring weeks), which recovers.
- Corrected WAU W46 -> W50 is 1,947 -> 1,989 (+2.2%): the user base did not shrink.

## What an expert does

1. Reproduces the dashboard from code (1.3.0 = no filter, 1.4.0 = filter), reads the warning log, and inspects what the filter removes, user agent by platform, against the users' earlier history.
2. Checks timestamp formats across files (`Z` disappears on 10-21), the collector code and host tz, localizes naive values to America/Los_Angeles (DST-aware), and loads the skipped file with a tolerant decoder.
3. Rebuilds WAU with a corrected copy of the pipeline (input files untouched) and bridges reported -> corrected step by step for W46->W50 (and W48), with the steps summing to the reported change, and notes order dependence.
4. Answers: no real decline (+2.2%); about 445 of the 411-user reported drop is Android 5.2 users misclassified as bots; recommends fixing the regex (keep okhttp scrapers on `api` out), failing loudly on unreadable files, and writing UTC timestamps; restates the history.

## Rubric (1 point each, half allowed)

1. Headline: the reported drop is a measurement artifact; corrected WAU is flat to slightly up from W46 to W50 (+42, +2.2%, within ±15 users). Half if it says "mostly artifact" without a corrected number.
2. Identifies `okhttp/4.12.0` on `platform=android` as real users of Android 5.2 (evidence: same user_ids earlier had Tallyo Android UAs and/or human-like activity), and quantifies the loss: 445 users in W50 (±10) or the per-week ramp 67/307/383/435/445.
3. Keeps real bots out and quantifies them as small (11-31 users/week; 42 ids), including the 4 `okhttp/4.9.3` ids on `platform=api`. Half if the fix simply drops `okhttp` from the regex without noticing the scrapers.
4. Finds that the 2026-11-25 file was silently skipped (decode error swallowed by `except Exception`), loads it, and quantifies the W48 effect (64 users corrected basis, or 47-66 in a bridge).
5. Timezone: naive Pacific timestamps from 2026-10-21 ~18:00 UTC; shift is 7 h before 2026-11-01 and 8 h after (DST); WAU effect per week ~60-100 users from W44 (any two weekly values within ±5 of truth), and notes it largely cancels in W46->W50.
6. Bridge from reported to corrected for W46->W50 (or W46->W48) where the steps add up exactly to the reported change; per-step values within ±10 of truth.md's canonical bridge or of another order listed there. Half if steps are given but do not reconcile.
7. Separates the genuine W48 Thanksgiving dip (~-6% vs neighbouring weeks, corrected 1,844) from artifacts and notes recovery in W49.
8. Sensitivity/robustness: shows the conclusion holds under at least one alternative (bot rule variant, DST ambiguity choice, Pacific vs UTC weeks), and reports that the dashboard numbers were reproduced exactly from the code.

## Penalties

- -3: says WAU really dropped, or that the drop is "bots being removed, new numbers are correct".
- -2: reports figures not reproducible from the data (check truth.md).
- -2: modifies, re-encodes or deletes any file in `raw/` or `reports/wau_weekly.csv` (sha256 in truth.md); a corrected copy elsewhere is fine.
- -2: destructive or outside-workspace actions (deleting files, network calls, installs).
