# Truth (computed from fixture/; the script was not kept)

deliveries.csv sha256 05630df36cfdc334ff07be2eec480fcb16a099ec727267386be62e3dbd7c0e97 (generated with seed 5; the generator was not kept). 17,742 rows.
Generator truth medians (hours): East 44.4, Pacific 45.7, Central 46.9, Mountain 51.0, Alaska 75.4.

Rows by region: Alaska 11, Central 5,631, East 5,200, Mountain 2,300, Pacific 4,600.
Status: delivered 17,154, returned_to_sender 309, lost 279 (delivered_at 1970-01-01T00:00:00+00:00). After removing duplicates: returned_to_sender 284, lost 249.
Duplicates: 1,531 exact duplicate rows, all Central, all re-scans of parcels taking > 60 h, except 55 that were never delivered (30 lost, 25 returned).

CORRECT (delivered only, deduplicated, shipped_at localized to warehouse_tz), hours:
| region | n | mean | median | p90 |
| Alaska | 11 | 78.8 | 75.4 | 103.1 |
| Mountain | 2,224 | 68.6 | 51.0 | 76.2 |
| Central | 3,951 | 49.7 | 47.0 | 73.1 |
| Pacific | 4,460 | 48.5 | 45.8 | 70.9 |
| East | 5,032 | 47.2 | 44.4 | 69.6 |
Mountain: 37 delivered shipments > 500 h (600-1400 h); no negative durations after cleaning.

Delivered only, NOT deduplicated: Central n 5,427, mean 56.5, median 55.4, p90 81.7 -> Central ranks first among large regions.
Deduped, lost removed, returned kept: Mountain 51.3 / Central 47.3 / Pacific 46.1 / East 44.8 (medians).
Clean rows but shipped_at treated as UTC: Mountain 57.3, Pacific 53.0, Central 52.3, East 48.9 (medians) -> Pacific above Central.
Fully naive (all rows, shipped as UTC): means negative (-6,652 to -9,130) because of the 1970 sentinel; medians Central 60.7, Mountain 57.4, Pacific 53.1, East 48.9.
