import hashlib

import numpy as np
from numpy.typing import ArrayLike


def stream(seed: int, *keys: str | int) -> np.random.Generator:
    """Independent generator for (seed, keys), stable across processes."""
    text = repr((seed, *map(str, keys))).encode()
    return np.random.default_rng(int.from_bytes(hashlib.sha256(text).digest()[:16], "big"))


def _factor(cov: np.ndarray) -> np.ndarray:
    """Cholesky factor; falls back to an eigen factor for exactly singular matrices."""
    if not np.allclose(cov, cov.T):
        raise ValueError("covariance is not symmetric")
    try:
        return np.linalg.cholesky(cov)
    except np.linalg.LinAlgError:
        values, vectors = np.linalg.eigh(cov)
        if values.min() < -1e-10 * max(values.max(), 0.0):
            raise ValueError("covariance is not positive semidefinite") from None
        return vectors * np.sqrt(np.clip(values, 0.0, None))


def mvn_draws(mean: ArrayLike, cov: ArrayLike, n: int, rng: np.random.Generator) -> np.ndarray:
    mean, cov = np.asarray(mean, dtype=float), np.asarray(cov, dtype=float)
    return mean + rng.standard_normal((n, mean.size)) @ _factor(cov).T


def mvt_draws(
    mean: ArrayLike, cov: ArrayLike, df: float, n: int, rng: np.random.Generator
) -> np.ndarray:
    """Multivariate t whose covariance equals cov: one chi-square mix per vector."""
    if not df > 2:
        raise ValueError("df must exceed 2")
    mean, cov = np.asarray(mean, dtype=float), np.asarray(cov, dtype=float)
    shocks = mvn_draws(np.zeros(mean.size), cov * (df - 2) / df, n, rng)
    return mean + shocks * np.sqrt(df / rng.chisquare(df, size=(n, 1)))
