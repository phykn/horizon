"""Quick timing: old (pandas) vs new (single-pass) summarize."""
import sys
import time

from skuagg import legacy, summarize

path = sys.argv[1] if len(sys.argv) > 1 else "data/sample_orders.csv"

t0 = time.perf_counter()
old = legacy.summarize([path])
t1 = time.perf_counter()
new = summarize.summarize([path])
t2 = time.perf_counter()

assert old == new, "outputs differ"
print(f"old {1000 * (t1 - t0):.1f} ms | new {1000 * (t2 - t1):.1f} ms | {(t1 - t0) / (t2 - t1):.1f}x faster")
