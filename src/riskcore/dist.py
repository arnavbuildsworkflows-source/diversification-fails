from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike
from scipy.optimize import minimize
from scipy.stats import t as student_t

DF_BOUNDS = (2.01, 200.0)


def _sample(x: ArrayLike) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    if x.size == 0 or not np.isfinite(x).all():
        raise ValueError("sample must be non-empty and finite")
    return x


def quantile(x: ArrayLike, q: float) -> float:
    """Linear interpolation between order statistics (type 7)."""
    return float(np.quantile(_sample(x), q, method="linear"))


def fit_normal(x: ArrayLike) -> tuple[float, float]:
    x = _sample(x)
    return float(x.mean()), float(x.std(ddof=1))


@dataclass(frozen=True)
class StudentTFit:
    df: float
    loc: float
    scale: float
    converged: bool
    at_bound: bool


def fit_student_t(x: ArrayLike) -> StudentTFit:
    """Maximum likelihood with df restricted to finite variance."""
    x = _sample(x)
    mean, std = x.mean(), x.std()
    if not std > 1e-12 * max(abs(mean), 1.0):
        raise ValueError("cannot fit a constant sample")
    z = (x - mean) / std

    def nll(theta: np.ndarray) -> float:
        df, loc, log_scale = theta
        return -student_t.logpdf(z, df, loc, np.exp(log_scale)).sum()

    bounds = [DF_BOUNDS, (-1.0, 1.0), (-5.0, 2.0)]
    res = minimize(nll, [8.0, 0.0, -0.2], method="L-BFGS-B", bounds=bounds)
    df, loc, log_scale = res.x
    at_bound = bool(min(df - DF_BOUNDS[0], DF_BOUNDS[1] - df) < 1e-3)
    return StudentTFit(
        float(df), float(mean + std * loc), float(std * np.exp(log_scale)), bool(res.success), at_bound
    )
