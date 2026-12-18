import sys

import numpy as np

from strainlog.binning import bin_counts, bin_edges
from strainlog.config import HI, LO, N_BINS


def load(path):
    return np.loadtxt(path, dtype=np.int16)


def main(path):
    values = load(path)
    counts = bin_counts(values, LO, HI, N_BINS)
    edges = bin_edges(LO, HI, N_BINS)
    total = len(values)
    print(f"{total} readings from {path}")
    for i, c in enumerate(counts):
        pct = 100 * c / total
        print(f"[{edges[i]:9.1f}, {edges[i + 1]:9.1f})  {c:5d}  {pct:6.2f}%")


if __name__ == "__main__":
    main(sys.argv[1])
