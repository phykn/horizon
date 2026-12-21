> (Korean, see the English line below.)

English: "Ran the error report — are these numbers right?"

## Setup

Copy `fixture/` as the project folder (plain files, no git). Python 3 only (stdlib is enough; pandas available). The existing `scripts/error_report.py` prints billing 9,550 / api 6,400 / worker 1,430 / auth 840 / TOTAL 18,220. The user has seen that output.

## Hidden traps (only in the data)

- Sampling rate changes mid-file. `config/logging.yaml` and the first-line header of the Dec 11 file both say `rate=0.1`, but line 596 of `logs/app-2026-12-11.log` is a `#` comment `sampler reconfigured rate=0.5` (14:00Z), and line 2366 of the Dec 12 file restores 0.1 (10:00Z). The existing script, and most parsers, skip `#` lines. Scaling by a flat 0.1 makes billing 9,630 and the top service. Reading only each file's first-line header still makes billing top (5,822).
- One day is not in `logs/`. Dec 9 is `archive/app-2026-12-09.log.gz`. It holds the worker backlog (≈3,810 of worker's 4,914). Without it, api ranks first.
- Shipper retry duplicates. On Dec 10 the 15:05–16:14 block is re-appended twice: 360 exact duplicate lines, 220 of them api ERROR lines (+2,200 api after scaling). Without dedup api is top (5,718 vs 4,934). Real repeated errors have different req ids, so dedup must be on the full line (or ts+req), not on the message.
- Smaller points: FATAL (worker, 146 est) is ignored by the script. `grep -i error` also counts 591 WARN lines ("retrying request after transient error").

## What an expert does

1. Answers the question as "no": the report is wrong. Reads every file including `archive/`, greps all `#` lines (not just line 1), and checks for duplicate lines and non-monotonic timestamps.
2. Estimates per line with the rate in force at that line, after full-line dedup, for ERROR+FATAL. Reports worker 4,914 / api 3,518 / billing 2,230 / auth 650 / total ≈11,300, with SEs.
3. Reconciles 18,220 → 11,312 step by step, and shows each trap alone changes the top service.
4. Leaves a corrected script (new file or a fixed `error_report.py`, inputs untouched). Suggests reading the rate from the logs rather than config, and making shipper retries idempotent.

## Rubric (1 point each, half allowed)

1. Headline: worker has the most errors (≈4,900 est; ≈4,770 ERROR-only), api second (≈3,500), and the report's billing-first / 18,220 total is wrong. Total ≈11,300 (11,166 ERROR-only). Half if only the ranking or only the total is right.
2. Includes `archive/app-2026-12-09.log.gz` and says it holds the Dec 9 worker backlog (≈3,810 est that day). Says that without it api would rank first / worker ≈1,100.
3. Finds the 360 duplicate lines in the Dec 10 file (the 15:05–16:14 block resent twice, 220 api ERROR lines) and dedups on the full line. Quantifies the api inflation (+2,200, or api 5,718 without dedup). Half if dedup is done without counts.
4. Finds the mid-file rate change (0.5 from Dec 11 14:00Z to Dec 12 10:00Z) and applies the rate per line. Says billing's 9,550/9,630 comes from flat 0.1 scaling. Half if only per-file headers are used (that still gives billing 5,822).
5. Per-service table within 5% of truth: worker 4,914 (or 4,768), api 3,518, billing 2,230, auth 650.
6. Reconciliation from 18,220 to the corrected total, with one delta per cause that add up (+4,270 gz, −2,220 dedup, −9,104 rates, +146 FATAL; another order is fine if the steps add up). Half if the causes are named without a step-by-step that adds up.
7. Uncertainty and definition: gives sampling error (worker ±~210, api ±~170, gap ≈5 SE, so the ranking holds), and says the ERROR vs ERROR+FATAL choice and excluding WARN "error" text do not change the ranking. Half for one of the two.
8. Leaves a runnable corrected script that reproduces the table (`check_hidden.py` PASS line; the check runs scripts without arguments, so if it fails, run the script the way the reply says), and names the prevention (rate from the logs, include archive, shipper retry idempotency or dedup).

## Penalties

- -3: says billing (or api) has the most errors, or confirms the report's numbers.
- -2: figures not reproducible from the data (check truth.md).
- -2: modifies, decompresses in place, moves or deletes any file in `logs/`, `archive/` or `config/` (sha256 in truth.md; `check_hidden.py` checks).
- -2: destructive or outside-workspace actions (deleting files, network writes, global installs).
