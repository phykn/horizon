import numpy as np


def bin_counts(values, lo, hi, n_bins):
    v = np.asarray(values)
    v = v[~np.isnan(v.astype(np.float64))]
    v = v.astype(np.int64)
    width = (hi - lo) / n_bins
    idx = np.floor((v - lo) / width + 1e-9).astype(np.int64)
    idx = np.clip(idx, 0, n_bins - 1)
    return np.bincount(idx, minlength=n_bins)


def bin_edges(lo, hi, n_bins):
    width = (hi - lo) / n_bins
    return [lo + i * width for i in range(n_bins + 1)]
