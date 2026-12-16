import numpy as np
from numpy.typing import ArrayLike

from riskcore.dist import quantile


def expected_loss(pd: ArrayLike, lgd: ArrayLike, ead: ArrayLike) -> np.ndarray:
    """PD x LGD x EAD, in the currency of EAD, unrounded."""
    pd, lgd, ead = (np.asarray(v, dtype=float) for v in (pd, lgd, ead))
    for name, value, upper in (("pd", pd, 1), ("lgd", lgd, 1), ("ead", ead, np.inf)):
        if not (np.isfinite(value).all() and (value >= 0).all() and (value <= upper).all()):
            raise ValueError(f"{name} out of range")
    return pd * lgd * ead


def expected_shortfall(returns: ArrayLike, level: float = 0.025) -> float:
    """Mean of returns at or below the `level` quantile; a signed return."""
    r = np.asarray(returns, dtype=float)
    return float(r[r <= quantile(r, level)].mean())


def breaches(returns: ArrayLike, var: ArrayLike) -> np.ndarray:
    r, v = np.asarray(returns, dtype=float), np.asarray(var, dtype=float)
    if not (np.isfinite(r).all() and np.isfinite(v).all()):
        raise ValueError("returns and VaR must be finite")
    return r < v
