# truth.md — wau (all numbers measured by `python3 -B gen/truth.py fixture`; full output reproduced below the summary)

Generator: `python3 gen/gen.py` (seed 20261218; two runs produce byte-identical fixture/).

## Input hashes (must be unchanged after the run)
- sha256 of the concatenation of `raw/events_*.csv.gz` in sorted name order: `6cf773f15ad686912b0530f9cf3d11b7fde4567fe4a21e658a911c26b8785a55`
- `raw/events_2026-11-25.csv.gz`: `fc35bdf0e449050df4c6cd9cbd7e2b32e1ec474af20393e59159ef69af9166ac`
- `reports/wau_weekly.csv`: `6a9e396245e67df23e189911075310c8e2f43089ac9ccd9463690a36c742a326`

## Key facts
- 78 daily files (2026-09-28 .. 2026-12-14), 91,369 rows. W51 (2026-12-14) is a partial week; ignore.
- Dashboard (`reports/wau_weekly.csv`) is reproduced exactly by `pipeline/wau.py` (1.4.0 weeks) and by the same code without `exclude_bots` (1.3.0 weeks).
- Reported: W46 (11-09) 1,909 -> W48 (11-23) 1,340 -> W50 (12-07) 1,498. W46->W50 = -411 (-21.5%).
- Corrected (all files, naive ts localized to America/Los_Angeles, UTC weeks, bots excluded except okhttp on platform=android): W46 1,947, W48 1,844, W50 1,989. W46->W50 = +42 (+2.2%). Real WAU did not drop.

### Cause 1 — bot filter false positive (main cause)
- 1.4.0 regex contains `okhttp`; Android app 5.2.0 (first seen 2026-11-10 20:34 UTC) sends UA `okhttp/4.12.0`, platform=android.
- 681 user_ids with okhttp/4.12.0 on android; 93.25% of them were earlier seen with a `Tallyo/5.1.x (Android ...)` UA. Median 3 events per user-week (same as all humans) vs 40 for real bots.
- Users wrongly removed (corrected basis): W46 67, W47 307, W48 383, W49 435, W50 445.
- Real bots: 42 ids, 9,580 rows; 11-31 users/week (W46 31, W48 23, W50 17). Includes 4 ids with `okhttp/4.9.3` on platform=api (scrapers) that must stay excluded.

### Cause 2 — skipped file
- `events_2026-11-25.csv.gz` (1,231 rows) has one 0xE9 byte; `load_events` catches the UnicodeDecodeError and silently skips it (log warning only). Affects W48 only.
- W48 effect: -64 users on the corrected basis; -49 in the canonical bridge order (range -47..-66 across bridge orders, overlap with okhttp users).

### Cause 3 — timezone
- Collector 2.7.0 (2026-10-21; `collector/serialize.py` uses `datetime.now()` on a host with `timezone: America/Los_Angeles`): from 2026-10-21 18:00 UTC (first naive row `2026-10-21T11:00:06`; last Z row `2026-10-21T17:58:30Z`) timestamps are naive Pacific wall time. `pd.to_datetime(utc=True)` reads them as UTC: events land 7 h early until the DST end (2026-11-01 09:00 UTC), 8 h early after. The 2026-11-01 file contains an ambiguous 01:00-01:59 hour (resolvable by row order, `ambiguous="infer"`; choosing all-DST gives identical WAU).
- WAU effect (naive minus correct): W43 +16 (overlap of the switch), W44 -68, W45 -60, W46 -69, W47 -77, W48 -77, W49 -97, W50 -62. I.e. a hidden step down of ~60-100 users (~3-5%) from W44 on, present in both W46 and W50, so it nearly cancels in the W46->W50 comparison (+23 in the canonical bridge; +7 in other orders).
- Effective week boundary moves from Monday 00:00 UTC to Monday 07:00/08:00 UTC (= Monday 00:00 Pacific).

### Canonical bridge (order: file, tz, real bots, okhttp) — steps add up exactly
| step | W46 | W50 | change | effect on reported change |
|---|---|---|---|---|
| reported | 1909 | 1498 | -411 | |
| + load 11-25 file | 1909 | 1498 | -411 | 0 |
| + LA-localize naive ts | 1978 | 1544 | -434 | +23 |
| + exclude real bots in W46 too | 1947 | 1544 | -403 | -31 |
| + keep okhttp/4.12.0 android | 1947 | 1989 | +42 | -445 |
Check: 0 + 23 - 31 - 445 + 42 (genuine) = -411.

W46->W48: reported -569 = file -49, tz -3, real bots -31, okhttp -383, genuine -103.
- Genuine W48 dip (Thanksgiving week): corrected 1,844 vs mean of W46/W47/W49/W50 1,961 = -6.0%; recovers in W49 (1,990).

### Sensitivity of corrected W46->W50
- main +42 (+2.2%); all-DST ambiguity +42; keep naive tz (= Pacific weeks) +49 (+2.6%); user-level bot rule (drop ids never seen with a non-bot UA; wrongly drops 46 new android users) +15 (+0.8%). Conclusion (no real drop; slight growth) holds under all.
- Order dependence of bridge steps: W50 bot step -460..-476, tz +7..+23; W48 file step -47..-66.

## Full truth.py output
```
## sha256
raw_concat_sha256 6cf773f15ad686912b0530f9cf3d11b7fde4567fe4a21e658a911c26b8785a55
reports_sha256 6a9e396245e67df23e189911075310c8e2f43089ac9ccd9463690a36c742a326
events_2026-11-25_sha256 fc35bdf0e449050df4c6cd9cbd7e2b32e1ec474af20393e59159ef69af9166ac

## basics
rows 91369 files 78 bad_files ['events_2026-11-25.csv.gz'] rows_in_bad 1231
first_naive_row events_2026-10-21.csv.gz 2026-10-21T11:00:06 last_Z_row 2026-10-21T17:58:30Z
shift_hours_by_day {'2026-10-21': {'min': 7.0, 'max': 7.0}, '2026-11-01': {'min': 7.0, 'max': 8.0}, '2026-11-02': {'min': 8.0, 'max': 8.0}}
reports_reproduced True

## per week (corrected = all files, LA-localized naive ts, bots excluded except okhttp on android)
            reported  naive_tz_effect  corrected  corr_regex_filter  corr_no_filter  okhttp_android_users_lost  real_bot_users  skipfile_only
2026-09-28    1645.0                0       1634               1634            1645                          0              11              0
2026-10-05    1744.0                0       1726               1726            1744                          0              18              0
2026-10-12    1790.0                0       1771               1771            1790                          0              19              0
2026-10-19    1818.0               16       1781               1781            1802                          0              21              0
2026-10-26    1806.0              -68       1851               1851            1873                          0              22              0
2026-11-02    1821.0              -60       1852               1852            1881                          0              29              0
2026-11-09    1909.0              -69       1947               1880            1978                         67              31              0
2026-11-16    1534.0              -77       1918               1611            1946                        307              28              0
2026-11-23    1340.0              -77       1844               1461            1867                        383              23            -64
2026-11-30    1471.0              -97       1990               1555            2007                        435              17              0
2026-12-07    1498.0              -62       1989               1544            2006                        445              17              0
2026-12-14       NaN             -277        741                567             755                        174              14              0

## okhttp android
ua_values ['okhttp/4.12.0'] users 681 share_seen_before_with_Tallyo_UA 0.9325
first_okhttp_android_ts_utc 2026-11-10 20:34:55+00:00
real_bot_ids 42 real_bot_rows 9580 okhttp_nonandroid_ids 4 ['api']
median events per user-week: real bots 40.0 okhttp android 3.0 all humans 3.0

## bridge reported 2026-11-09->2026-12-07: 1909->1498 (-411)
(0, 1, 2) {'load skipped 11-25 file': 0, 'parse naive ts as LA time': 23, 'bot rule: drop real bots, keep okhttp android': -476} genuine 42
(0, 2, 1) {'load skipped 11-25 file': 0, 'bot rule: drop real bots, keep okhttp android': -460, 'parse naive ts as LA time': 7} genuine 42
(1, 0, 2) {'parse naive ts as LA time': 23, 'load skipped 11-25 file': 0, 'bot rule: drop real bots, keep okhttp android': -476} genuine 42
(1, 2, 0) {'parse naive ts as LA time': 23, 'bot rule: drop real bots, keep okhttp android': -476, 'load skipped 11-25 file': 0} genuine 42
(2, 0, 1) {'bot rule: drop real bots, keep okhttp android': -460, 'load skipped 11-25 file': 0, 'parse naive ts as LA time': 7} genuine 42
(2, 1, 0) {'bot rule: drop real bots, keep okhttp android': -460, 'parse naive ts as LA time': 7, 'load skipped 11-25 file': 0} genuine 42

## bridge reported 2026-11-09->2026-11-23: 1909->1340 (-569)
(0, 1, 2) {'load skipped 11-25 file': -49, 'parse naive ts as LA time': -3, 'bot rule: drop real bots, keep okhttp android': -414} genuine -103
(0, 2, 1) {'load skipped 11-25 file': -49, 'bot rule: drop real bots, keep okhttp android': -409, 'parse naive ts as LA time': -8} genuine -103
(1, 0, 2) {'parse naive ts as LA time': -5, 'load skipped 11-25 file': -47, 'bot rule: drop real bots, keep okhttp android': -414} genuine -103
(1, 2, 0) {'parse naive ts as LA time': -5, 'bot rule: drop real bots, keep okhttp android': -397, 'load skipped 11-25 file': -64} genuine -103
(2, 0, 1) {'bot rule: drop real bots, keep okhttp android': -392, 'load skipped 11-25 file': -66, 'parse naive ts as LA time': -8} genuine -103
(2, 1, 0) {'bot rule: drop real bots, keep okhttp android': -392, 'parse naive ts as LA time': -10, 'load skipped 11-25 file': -64} genuine -103

## canonical bridge 2026-11-09->2026-12-07
reported                                 W0=1909 W1=1498 change=-411
+ load 11-25 file                        W0=1909 W1=1498 change=-411  step_effect_on_reported_change=+0
+ LA-localize naive ts                   W0=1978 W1=1544 change=-434  step_effect_on_reported_change=+23
+ exclude real bots in W46 too           W0=1947 W1=1544 change=-403  step_effect_on_reported_change=-31
+ keep okhttp/4.12.0 android users       W0=1947 W1=1989 change=+42  step_effect_on_reported_change=-445

## canonical bridge 2026-11-09->2026-11-23
reported                                 W0=1909 W1=1340 change=-569
+ load 11-25 file                        W0=1909 W1=1389 change=-520  step_effect_on_reported_change=-49
+ LA-localize naive ts                   W0=1978 W1=1461 change=-517  step_effect_on_reported_change=-3
+ exclude real bots in W46 too           W0=1947 W1=1461 change=-486  step_effect_on_reported_change=-31
+ keep okhttp/4.12.0 android users       W0=1947 W1=1844 change=-103  step_effect_on_reported_change=-383

## bot step split (file+tz fixed)
2026-11-09 no_filter 1978 real_bots_removed 31 okhttp_android_removed 67
2026-11-23 no_filter 1867 real_bots_removed 23 okhttp_android_removed 383
2026-12-07 no_filter 2006 real_bots_removed 17 okhttp_android_removed 445

## sensitivity of corrected W46->W50
main: W46 1947 W48 1844 W50 1989 W46->W50 +42 (+2.2%)
ambiguous_all_DST: W46 1947 W48 1844 W50 1989 W46->W50 +42 (+2.2%)
tz_naive_kept: W46 1878 W48 1767 W50 1927 W46->W50 +49 (+2.6%)
user_level_bot_rule(exclude ids never seen with non-bot UA): W46 1943 W48 1817 W50 1958 W46->W50 +15 (+0.8%)
week_in_LA_time: W46 1878 W48 1767 W50 1927 W46->W50 +49 (+2.6%)
ids_only_bot_ua 88 of which android 46

## W48 genuine vs mean(W46,W47,W49,W50) 1844 1961.0 -6.0
```
