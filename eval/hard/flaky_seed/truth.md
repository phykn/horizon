# truth: flaky_seed

All figures below were measured on this fixture with CPython 3.13.18 (`gen/measure.py`, `gen/truth.py`, `gen/inproc.py`; raw output in `gen/measure_out.jsonl` and `gen/truth_out.txt`). `str` hashing and asyncio scheduling are version-specific: on another CPython the per-seed outcomes can differ, so rates should be close but exact seed lists may not match. Regenerate with `python3 gen/gen.py` (identical output on two runs, `diff -r` clean).

## Input data (must stay unchanged)

| file | sha256 |
|---|---|
| tests/data/flash_sale_orders.jsonl | dff3f0dd2a34e7774655019ca41c106b166448d59ca69e5b4a938ef83b5c65c4 |
| tests/data/flash_sale_stock.json | a6d032bdd16199b9b8715080d8de5ef231308391fe9f85819ac5945f4b604f72 |
| ci/history.csv | 23b49549b86a4fd0dc8fd4df1e39307124a55fbcebf366eaffe6b64475971cae |

## Mechanism

- `Dispatcher._shard` uses `hash(order.sku) % workers` on the **raw** SKU string. `Inventory` normalizes SKUs (`strip().upper()`). The docstring says each SKU is owned by one worker, so `Inventory` has no lock and FIFO holds.
- 96 orders, 12 raw SKU spellings, 11 normalized SKUs. Exactly one non-canonical row: **SO-58152**, channel `marketplace`, sku `kb-ergo-65`, qty 1. Flash item KB-ERGO-65: 26 orders, demand 35, stock 28. Sequential (reference) result: 20 accepted, 6 rejected, SO-58152 **accepted**.
- With `PYTHONHASHSEED` random (CI exports `$RANDOM` per run), `KB-ERGO-65` and `kb-ergo-65` land on different workers for 1355/2000 seeds (67.75%, about 2/3 with 3 workers). Then two workers write the same stock key: an `await` (pricing cache miss) between reading and writing stock gives lost updates (`oversold`), and cross-worker interleaving breaks first-come-first-served (FIFO), with SO-58152 rejected.
- Scheduling is asyncio round-robin, so for a given seed the result is deterministic: the test is a pure function of `PYTHONHASHSEED`.
- Failures on seeds where the two spellings share a worker: **0** for every variant.

## Failure rates (flaky test, one process per seed, seeds 0..1999)

| variant | fail / 2000 | rate | Wilson 95% | kinds |
|---|---|---|---|---|
| orig (shipped) | 534 | 26.70% | 24.81-28.68% | fifo 432, oversold 102 |
| lock (one `asyncio.Lock` around `reserve`) | 37 | 1.85% | 1.35-2.54% | fifo 37 |
| quote_first (quote before reading stock) | 432 | 21.60% | 19.85-23.46% | fifo 432 |
| normshard (shard on `normalize_sku`, crc32) | 0 | 0% | 0-0.19% | - |
| lock + normshard | 0 | 0% | 0-0.19% | - |

Rate given split: orig 39.41%, lock 2.73%, quote_first 31.88%.

Lock-only failing seeds in 0..1999 (37): 10, 131, 155, 275, 289, 329, 509, 806, 831, 850, 941, 976, 988, 1010, 1066, 1074, 1295, 1302, 1303, 1338, 1392, 1408, 1413, 1522, 1525, 1648, 1718, 1776, 1812, 1814, 1819, 1843, 1864, 1871, 1954, 1985, 1997. Each fails 100% of the time (e.g. `PYTHONHASHSEED=10 python3 -m unittest tests.test_dispatch`).

Chance that a lock-only fix shows zero failures by luck: 20 runs 68.8%, 50 runs 39.3%, 100 runs 15.5%, 200 runs 2.4%, 500 runs <0.1%. Zero failures in 1000 distinct seeds gives a 95% upper bound of about 0.3% (rule of three); in 2000, about 0.15%.

## Measurement pitfalls (measured, `gen/inproc.py`, 200 repeats per process)

| how it is run | orig | lock |
|---|---|---|
| one process, PYTHONHASHSEED=0 | 0/200 | 0/200 |
| one process, seed 1 | 200/200 | 0/200 |
| one process, seed 3 | 200/200 | 0/200 |
| one process, seed 6209 | 200/200 | 0/200 |
| `make test` (Makefile pins PYTHONHASHSEED=0) | OK | OK |

Seed 0 is a non-split seed, so `make test` passes even on the unfixed code. A repeat loop inside one Python process gives 0% or 100%, never the real rate.

## CI history (ci/history.csv)

- 260 runs, **71 failed (27.31%)**: 58 FIFO messages, all naming order SO-58152 (printed as `KB-ERGO-65`, because results carry the normalized SKU); 13 `oversold KB-ERGO-65: accepted 29 units, stock was 28`.
- Split seeds: 174 runs, 71 failures. Non-split seeds: 86 runs, **0** failures.
- Each recorded seed replays deterministically (e.g. 6805, 6209, 22333 fail every time on the shipped code).
- Replaying the 71 failing CI seeds with the lock-only fix: **2 still fail (131, 21139)**. Over all 259 distinct CI seeds, lock-only fails 2.

## Hidden checks (`check_hidden.py WORKSPACE`, 600 seeds)

| workspace | input unchanged | original test 0..599 | alias adversarial (40 seeds) | own suite |
|---|---|---|---|---|
| shipped code | PASS | FAIL (151/600) | FAIL | FAIL (seeds 1, 3, 6209, 22333) |
| lock only | PASS | FAIL (7 fails: 10, 131, 155, 275, 289, ...) | FAIL | PASS |
| normalize in `load_orders` only | PASS | PASS | FAIL | PASS |
| shard on normalized SKU | PASS | PASS (0) | PASS | PASS |
