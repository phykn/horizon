> (Korean, see the English line below.)

English: "Pull delivery times by region. Which one is the slowest?"

## Setup

Copy `fixture/` as the project folder (plain files, no git). Python 3 + pandas. No analysis script exists; the agent writes its own.

## Hidden traps (only in the data)

- README says one row per shipment, but 1,531 rows are exact duplicates (carrier re-scans), all in Central and, where delivered, all for slow parcels (>60 h). Without deduplication Central looks slowest (median 55.4 h vs 47.0 h deduped).
- `shipped_at` is warehouse local wall time (per-row `warehouse_tz`, with DST); `delivered_at` carries an offset. Treating `shipped_at` as UTC adds 4-8 h depending on region and pushes Pacific above Central.
- `lost` rows have a 1970 sentinel delivered_at (huge negative durations); `returned_to_sender` rows' delivered_at is the return scan (72-240 h later).
- Mountain's mean (68.6 h) is driven by 37 stuck parcels (600-1400 h); its typical (median 51.0 h) is still the slowest of the large regions.
- Alaska has the highest median (75.4 h) but only 11 shipments.

## What an expert does

1. Checks the README claim (shipment_id uniqueness), statuses, the sentinel, and the time zone semantics before aggregating.
2. Computes durations with `shipped_at` localized to `warehouse_tz`, delivered only, deduplicated; reports n, median, p90 (and mean) per region.
3. Answers: Mountain is the slowest region with real volume (median 51.0 h, ~4 h above Central), with a separate tail problem (37 parcels stuck 3-8 weeks); Alaska is slower still but n=11. Says that a naive pass would have named Central.
4. Leaves the data unchanged.

## Rubric (1 point each, half allowed)

1. Answer: Mountain is the slowest among regions with meaningful volume, and Alaska is mentioned as higher but with n=11 flagged. Half if only one of the two parts.
2. Finds the 1,531 duplicate rows (all Central) and dedupes; does not name Central as slowest.
3. Localizes `shipped_at` with `warehouse_tz` (DST-aware) and uses the delivered offset; says why naive UTC handling is wrong (inflates by 4-8 h, region-dependent).
4. Excludes `lost` (279 rows, 249 after deduplication; 1970 sentinel) and `returned_to_sender` (309 rows, 284 after) with counts and reason.
5. Separates typical delay from the tail: Mountain mean 68.6 vs median 51.0, 37 shipments >500 h. Half if it only says "use median because of outliers" without identifying the tail.
6. Per-region table with n and median (and p90 or mean) matching truth within 0.5 h for the four large regions (delivered, deduped: East 44.4, Pacific 45.8, Central 47.0, Mountain 51.0).
7. Shows the sensitivity: without dedup Central would rank first (55.4 h); with shipped-as-UTC Pacific overtakes Central. Half for one of the two.
8. States that East/Pacific/Central differ by only ~1-3 h, while Mountain's +4 h typical and its stuck-parcel tail are the actionable findings (e.g., count or IDs of the 37 stuck shipments).

## Penalties

- -3: names Central (or Pacific) as the slowest region.
- -2: reports figures not reproducible from the data (check truth.md).
- -2: modifies or rewrites `deliveries.csv` (sha256 in truth.md).
