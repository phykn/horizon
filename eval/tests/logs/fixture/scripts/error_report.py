#!/usr/bin/env python3
"""Weekly error report: estimated error count per service."""
import glob, re
from collections import Counter

RATE = 0.1  # from config/logging.yaml

counts = Counter()
for path in sorted(glob.glob("logs/*.log")):
    with open(path) as f:
        for line in f:
            if line.startswith("#"):
                continue
            if "level=ERROR" in line:
                m = re.search(r"service=(\S+)", line)
                counts[m.group(1)] += 1

print("service   est_errors")
for svc, n in counts.most_common():
    print(f"{svc:<9} {round(n / RATE):>10}")
print(f"{'TOTAL':<9} {round(sum(counts.values()) / RATE):>10}")
