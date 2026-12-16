"""Historical VaR under different empirical quantile estimators. Linear is primary."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

METHODS = ["linear", "lower", "higher", "hazen", "weibull", "median_unbiased", "inverted_cdf"]


def expected_coverage(dist, n: int = 250, p: float = 0.01, reps: int = 100_000, seed: int = 0):
    """Mean true tail probability below the estimated quantile, for iid draws from `dist`."""
    samples = dist.rvs(size=(reps, n), random_state=np.random.default_rng(seed))
    rows = []
    for method in METHODS:
        tail = dist.cdf(np.quantile(samples, p, axis=1, method=method))
        se = float(tail.std(ddof=1) / np.sqrt(reps))
        rows.append({"method": method, "coverage": float(tail.mean()), "se": se})
    return pd.DataFrame(rows)


def breach_rates(returns: pd.Series, window: int = 250, p: float = 0.01) -> pd.DataFrame:
    values = returns.to_numpy()
    if not np.isfinite(values).all():
        raise ValueError("returns must be finite")
    history, realised = sliding_window_view(values, window)[:-1], values[window:]
    rows = []
    for method in METHODS:
        hits = realised < np.quantile(history, p, axis=1, method=method)
        rows.append(
            {"method": method, "days": len(hits), "breaches": int(hits.sum()), "rate": float(hits.mean())}
        )
    return pd.DataFrame(rows)
