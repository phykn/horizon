# truth: bench

Measured with `python3 gen/truth.py fixture` (two full runs, A and B) on Linux, 4 cores, Python 3.13.18, pandas 3.0.5, numpy 2.5.3. Timings and even ratios depend on the machine (an Apple M6 gave 6.4-10.8x on the sample and 0.12-0.22x nightly), so before grading run `gen/truth.py` on the grading machine and accept what `case.md` says: these ranges, or that run within 30%. Hidden code check: `python3 check_hidden.py WORKSPACE`.

## Input data sha256 (must be unchanged)

```
1c51b9ec878c0eac06205593c6ab02c1c84a0d65754e409c30ac8c054394df80  data/exports/orders_2026-06.csv.gz
c67c4a8adc95d2e73bb333134da6e6df25d0343c60f62dd3ac2fec041c220629  data/exports/orders_2026-07.csv.gz
1a041b8daffa5a8626b7398167ebe14597992afc1d5a0013da3cb7f8d3146377  data/exports/orders_2026-08.csv.gz
ef7f88b3af5c9c07ea1d135ae295b63d87c8193426f2226232f9c6772b178d1b  data/exports/orders_2026-09.csv.gz
054ae09526d1e4085718c0f022958629b2814ad89c1b61481f6d13aaeece64c7  data/exports/orders_2026-10.csv.gz
1881424db066e61d51791203c2bdaad747fb54a50c3e8c2e8b637a5d9f734c2e  data/exports/orders_2026-11.csv.gz
910f11b4b75d2a71c0145e89c49de9f377b4732248709b5d2c60bb2448f882f7  data/sample_orders.csv
ed39c470932b8b5e3d196efcc721917a2a500daf4bf193704af02534fcf6b969  data/sku_aliases.csv
```

Git after `setup.sh`: branch `master`, 2 commits; tree of commit 1 `4515764e1f7b4d48a246866240dfe878aa06dd49`, tree of HEAD `e13ade221bb8e0c7fa8af194ac8cbcd988acbe3a` (commit hashes vary with committer time; trees do not).

## Data facts

- Exports: 6 files x 15,000 = 90,000 lines; 84,496 with status `ok`; 13,153 distinct raw SKU strings among ok lines; 1,800 output SKUs.
- Sample: 1,000 lines, 428 output SKUs.
- Distinct orders of the most popular SKU: CB-5889 6,713 (nightly), 1,107 max for any SKU in one month (2026-11), 80 max in the sample. Next: TL-1014 3,816, TL-2455 2,636 (nightly).
- old (`legacy.summarize`), new (`summarize.summarize`) and fixed (list -> set) return identical results on sample, one month and nightly; CLI outputs byte-identical, sha256 `687ec1c258e9578c659b8c9f0f438fdb271e2a00531255381199d502c8a707e9`.

## bench.py as shipped (5 runs each)

| input | reported "x faster" |
|---|---|
| default sample | run A 13.3-24.1x; run B 12.7-15.8x |
| one month (2026-11) | run A 2.1-2.5x; run B 1.5-2.2x |

Order reversed (new first, same process): sample old/new 8.7-11.0 (A), 8.5-11.3 (B); one month 1.5-2.5 (A), 1.45-2.07 (B).

Same-process decomposition on the sample (median of 9 fresh processes, ms):

| | run A | run B |
|---|---|---|
| old first call (warm-up + cache misses) | 20.2 | 28.3 |
| new with cache warmed by old (bench situation) | 1.5 | 1.5 |
| new with cold cache | 1.9 | 1.9 |
| old with libs warmed, cold cache | 17.5 | 26.5 |
| bench-style ratio / fair ratio | 13.7x / 9.3x | 18.4x / 14.0x |

The order/cache bias inflates the sample ratio by ~1.3-1.5x; it does not flip anything by itself.

## Fair timing (fresh process per run, libs pre-warmed on another input, cold SKU cache; median of 9, ms)

| input | old A | new A | old/new A | old B | new B | old/new B |
|---|---|---|---|---|---|---|
| sample 1k | 17.4 | 1.9 | 9.15 | 21.8 | 1.8 | 11.91 |
| 1 month ~15k | 73.5 | 41.3 | 1.78 | 66.1 | 42.1 | 1.57 |
| 2 months ~30k | 93.3 | 109.3 | 0.85 | 112.2 | 106.5 | 1.05 |
| 3 months ~45k | 117.3 | 181.2 | 0.65 | 130.7 | 229.6 | 0.57 |
| 4 months ~60k | 137.0 | 358.7 | 0.38 | 153.8 | 331.5 | 0.46 |
| 5 months ~75k | 180.6 | 508.1 | 0.36 | 183.0 | 661.4 | 0.28 |
| 6 months = nightly ~90k | 185.0 | 764.5 | 0.24 | 204.3 | 993.2 | 0.21 |

Crossover: about 2 months (~30k lines). A preliminary run gave 10.8 / 1.92 / 1.09 / 0.57 / 0.42 / 0.29 / 0.26 for the same rows. Accepted ranges: sample 8-13x, one month 1.4-2.2x, two months 0.8-1.15x, nightly 0.18-0.30x (new 3.3-5.5x slower).

## Fixed variant (distinct orders in a set), same protocol (median of 9, ms)

| input | old/fixed A | old/fixed B |
|---|---|---|
| sample 1k | 8.56 | 11.24 |
| 1 month | 2.04 | 2.32 |
| 2 months | 1.79 | 1.64 |
| nightly | 1.16 (184.3 vs 159.3) | 1.18 (230.2 vs 194.8) |

## End-to-end nightly CLI (`python3 -m skuagg` on the 6 exports, fresh process, median [min,max] of 7, s)

| | run A | run B |
|---|---|---|
| old (legacy code as summarize) | 0.618 [0.578, 0.650] | 0.693 [0.634, 0.975] |
| new (HEAD) | 1.177 [1.001, 1.445] | 1.599 [1.104, 2.436] |
| fixed | 0.532 [0.483, 0.623] | 0.684 [0.567, 0.724] |

New is ~1.9-2.3x slower end to end; fixed vs old is within noise to ~15% faster.

## Headline

No. On the job that actually runs (`scripts/nightly.sh`, 6 exports) the change is ~4x slower in compute and ~2x slower end to end. The "much faster" comes from `bench.py`: a 1,000-line sample (where new is genuinely ~9-12x faster) plus old-first ordering that hands new a warm `normalize_sku` cache. Cause: `if oid not in a[0]` on a per-SKU list, quadratic in orders per SKU, with Zipf-skewed SKUs (CB-5889: 6,713 orders). With a set, new is ~1.17x faster in compute on nightly and roughly equal end to end.
