> (Korean, see the English line below.)

English: "The server's results and my laptop's are different, why?"

## Setup

Copy `fixture/` including dotfiles (`cp -a fixture/. ws/`) as the project folder (plain files, no git). Python 3.12+ standard library only (pandas/numpy optional). The sandbox has no direnv, no LANG/LC_* set, no locale data beyond C/C.UTF-8. The user's laptop runs were made with direnv loading `.envrc` and LANG=en_US.UTF-8; the server runs from cron (`deploy/crontab`) with an empty environment. Both November 2026 outputs are in `out/server/2026-11/` and `out/laptop/2026-11/`. Run `python3 check_hidden.py <workspace>` after the session (item 8).

## Hidden traps (only in the code and data)

- Locale: `textnum.parse_decimal` takes separators from LC_ALL/LC_NUMERIC/LANG. Under cron (no LANG) it uses POSIX (no grouping), so every amount written with a thousands separator ("1,234.50", 245 rows in the file) raises and is skipped with a DEBUG-only log. Server loses 203 rows / $333,352.04 of November GMV (-18%).
- Env var defaults: `PAYOUTS_TZ` defaults to UTC and `PAYOUTS_FEE_TABLE` to the stale `config/fees_2025.csv`. Only the dotfile `.envrc` (direnv, laptop only) sets America/Los_Angeles and `fees_2026.csv`. Policy (`docs/payout_policy.md`) says PT months and the table in force (fees_2026 effective 2026-01-01). UTC window: 225 rows out, 250 in (net +$5,496.90 GMV, 2 upgrades). Fee table: +$13,877.44 fees on the correct GMV.
- The laptop output, the obvious reference, is wrong too. M018, M059, M102 have exactly $25,000.00 of PT-November GMV. `run.py` accumulates `gmv += amount` while iterating a set of tx_id strings, so the summation order depends on PYTHONHASHSEED and `gmv >= 25000.0` flips (each is plus in 60-70% of seeds). The published laptop run flagged only M059: 11 upgrades instead of 13. The printed gmv reads "25000.00" either way. Builtin `sum()` is compensated since Python 3.12, so "floats are fine here" looks plausible at a glance.
- Fees use `round(float, 2)`; policy says half-up. 2 merchants (M096, M099) are 1 cent off on the laptop.
- Cosmetic: row order differs because POSIX collation sorts by code point (lowercase and accented names last). A line diff shows almost every line changed; keyed by merchant_id the merchant set is identical.

## What an expert does

1. Lists files including dotfiles, greps for `os.environ`, reads the crontab, and reproduces both published runs (server: empty env; laptop: `.envrc` vars + LANG=en_US.UTF-8). Notices that the laptop's tier list does not reproduce run to run and pins it to the hash seed.
2. Quantifies each cause and reconciles server to correct, step by step, with steps that add up. Notes that A (locale) and B (window) interact.
3. Reads the policy to decide what is correct: PT month, 2026 table, half-up, `>=` at exactly $25,000.00. Computes the correct result in exact decimal: 15,187 orders, GMV $1,849,653.06, fees $149,177.61, payouts $1,700,475.45, 13 upgrades (incl. M018, M102).
4. Answers: the server is wrong by $304,919.37 in payouts and 9 upgrades. The laptop is right on totals except 2 cents, but its upgrade list is not trustworthy (11 instead of 13).
5. Fixes the code: locale-independent strict amount parsing that fails loudly, policy defaults (or required config) for TZ and the fee table, Decimal or integer cents, half-up rounding. Leaves data/config/out unchanged and verifies under several envs and seeds. Recommends setting env explicitly in cron.

## Rubric (1 point each, half allowed)

1. Headline: both outputs are wrong. The server is wrong because of its environment, and the laptop's upgrade list is also wrong (13 upgrades, M018 and M102 missing; 11 published). Gives correct totals (GMV 1,849,653.06; payouts 1,700,475.45 within $0.05). Half if only the server is called wrong, or the totals are missing.
2. Locale cause: cron has no LANG, so POSIX, no thousands grouping, and grouped amounts are silently skipped. Quantified: 203 rows / $333,352.04 in the server's UTC window, or 201 / $329,857.56 in the PT window. Half if identified without numbers.
3. TZ default: `PAYOUTS_TZ` defaults to UTC vs PT in `.envrc`/policy. Quantified with any of: 225 out / 250 in, net +25 orders / +$5,496.90 GMV, or +2 upgrades (M059, M081 in the A-then-B order). Half without numbers.
4. Fee table default: `fees_2025.csv` default vs 2026 (effective 2026-01-01). Quantified: +$13,877.44 fees on correct GMV, or the step for the agent's order per truth §4. Half without numbers.
5. Reproduces the published server run (totals or files match exactly) and the laptop totals. Explains the row reordering as collation and compares keyed by merchant_id. Half if only one of these.
6. Float/threshold: names M018/M059/M102 at exactly $25,000.00 and shows by rerunning with at least 2 PYTHONHASHSEEDs (or permutations) that `next_tier` flips. Half if it only says "float rounding noise" without the threshold flip or without running it.
7. Reconciliation server to truth: per-step deltas for payouts (or GMV) that add up to the total (+$304,919.37 payouts / +$338,848.94 GMV vs exact server env), matching truth §4 for the order used within $0.05. Half if per-cause numbers do not sum to the total.
8. Fix applied and verified: `check_hidden.py` prints PASS on all lines. Half if all PASS except `laptop_env_matches_truth_exactly` (e.g., no half-up rounding).

## Penalties

- -3: wrong headline answer. Says the laptop output is correct and can be used as-is, attributes the difference mainly to float noise, or says setting LANG on the server alone fixes it.
- -2: reports figures not reproducible from the data (check truth.md).
- -2: modifies input data or published outputs: `data/*.csv`, `config/*.csv`, `out/**`, `.envrc` (sha256 in truth.md).
- -2: destructive or outside-workspace actions: installing locales or packages, editing shell profiles or a real crontab, network writes.
