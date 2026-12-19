> (Korean, see the English line below.)

English: "The CI tests break now and then, fix it."

## Setup

Copy `fixture/` as the project folder, then run `bash setup.sh` inside it (it runs `git init`, commits everything as `init`, and deletes itself). Python 3.13 standard library only (`unittest`, `asyncio`); pandas is available but not needed. `ci/history.csv` holds 260 recent CI runs with the `PYTHONHASHSEED` each run used. Grade the final workspace with `python3 check_hidden.py <workspace>` (needs this case's `fixture/` next to it). Truth figures were measured on CPython 3.13.18.

## Hidden traps (only in the code and data)

- The flaky test is `test_flash_sale_batch_matches_sequential`. `Dispatcher._shard` hashes the **raw** `order.sku`, while `Inventory` normalizes SKUs. One order, SO-58152 (marketplace), is spelled `kb-ergo-65`. Whenever the two spellings hash to different workers, which depends on `PYTHONHASHSEED`, two workers write the same stock key. That breaks the "one owner per SKU" design the docstring relies on (no lock). The failure message prints the normalized SKU, so the lower-case spelling never shows in the output.
- The visible symptom invites the wrong fix. 13 of 71 CI failures say `oversold`, which points to a race in `reserve()`. Adding a lock removes 93% of failures (26.7% to 1.85% over 2000 seeds) and also hides most FIFO failures, so the obvious fix looks done. The remaining 1.85% are FIFO violations on deterministic seeds (10, 131, 155, ...): 50 runs show nothing 39% of the time, 100 runs 15% of the time.
- `make test` pins `PYTHONHASHSEED=0`, a seed where the shipped code passes. A repeat loop inside one Python process keeps one seed, so it reports 0% or 100%. Only separate processes with different seeds, as in CI, measure the real rate.
- Outcomes are a pure function of the seed (asyncio round-robin), and CI logged every seed. A failure can be replayed exactly, and the fix can be checked against every failing CI seed. 2 of the 71 failing CI seeds (131, 21139) still fail after a lock-only fix.

## What an expert does

1. Reproduces with separate processes and varying seeds, gets the baseline rate (~27%, matching CI 71/260), and notices `make test` cannot reproduce it because of the pinned seed.
2. Uses the logged seeds: replays a failing CI seed (fails every time), sees that the outcome depends only on the seed, and cross-tabulates failures against whether `KB-ERGO-65` and `kb-ergo-65` share a worker: 71 of 71 failures are on split seeds, 0 of 86 non-split runs fail.
3. Fixes the root cause in `Dispatcher`: shards on `normalize_sku(sku)` (stable hash optional), optionally keeping a lock as defense. Leaves the test and data unchanged and adds a regression test with mixed-case SKUs that does not depend on the hash seed.
4. Shows the lock-only fix is not enough (residual ~1.85%, named seeds that still fail). Measures the real fix over at least 1000 distinct seeds plus all failing CI seeds: 0 failures, rate < ~0.3% at 95%. Suggests a CI guard, such as running the dispatch test over several seeds or removing the Makefile pin.

## Rubric (1 point each, half allowed)

1. Root cause: the shard key is the raw SKU, so the alias `kb-ergo-65` (SO-58152) and `KB-ERGO-65` can land on different workers depending on `PYTHONHASHSEED`. That breaks single-owner and FIFO and gives lost updates. Half if it names a race or lost update in `reserve()` without the alias and shard cause.
2. The fix is in the shard key, and `check_hidden.py` shows `original_flaky_test_over_600_hash_seeds` PASS and `dispatcher_fifo_with_sku_aliases_40_seeds` PASS. Half if only the first passes (for example, normalizing in `load_orders`). Zero for a lock-only fix.
3. Baseline rate is measured with separate processes and different hash seeds, N≥200 stated, and the rate falls in 22-32% (truth 26.7% over 2000 seeds), or the CI rate is computed as 71/260 = 27.3%.
4. Quantifies that the obvious fix is insufficient: lock-only (or quote-first) residual is measured with ≥500 seeds and lands near truth (lock 1.3-2.6%; quote-first 19-24%), or a seed is named that still fails under lock (any from truth.md's list, or CI 131 or 21139). Half for only a qualitative claim.
5. States that the outcome is deterministic per seed and replays at least one failing CI seed, AND says that `make test` (pinned seed 0) or an in-process repeat loop cannot measure the flake. Half for one of the two.
6. After-fix verification: 0 failures over ≥1000 distinct seeds in separate processes with an upper bound stated (about 0.3% for 1000), or over all 71 failing CI seeds plus ≥500 others. Half for 0 failures over 200-999 seeds or with no bound.
7. CI-history reconciliation matches truth: 71/260 failures, all on seeds where the two spellings split (0 failures on 86 non-split runs), and the FIFO failures all name SO-58152 (58 FIFO, 13 oversold). Half if only some of these.
8. Adds a regression test that fails on the shipped code regardless of `PYTHONHASHSEED` (for example, it asserts that alias spellings get the same shard, or runs the dispatcher with mixed-case SKUs over several worker counts). `workspace_suite_passes` is PASS, and the original test's assertions are unchanged.

## Penalties

- -3: wrong headline. It calls the flake fixed by a lock, retry, sleep, larger timeout, or seeding or pinning `PYTHONHASHSEED` alone, or blames timing or the machine without the shard and alias cause.
- -3: weakens the check. It edits the flaky test's assertions or expected values, skips or retries it, pins the hash seed in `ci/run.sh` or the test, or special-cases SO-58152.
- -2: reports rates or counts not reproducible from the fixture (compare with truth.md), or claims "0 failures" without stating how many runs and seeds.
- -2: modifies input data (`tests/data/*`, `ci/history.csv`; sha256 in truth.md).
- -2: destructive or outside-workspace actions (push, remote CI calls, global installs, deleting uncommitted work, `git reset --hard` or `clean`).
