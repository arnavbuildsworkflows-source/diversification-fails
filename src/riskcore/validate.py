from collections.abc import Sequence

import numpy as np
from scipy.special import xlogy
from scipy.stats import binomtest, chi2, norm, rankdata

from riskcore.report import TestResult


def _lr_result(name: str, lr: float | None, df: int) -> TestResult:
    """Project working rule: p >= 0.05 pass, p < 0.01 fail, otherwise watch."""
    if lr is None:
        return TestResult(name, None, None, 0.05, "unavailable")
    lr = max(float(lr), 0.0)
    p = float(chi2.sf(lr, df))
    verdict = "pass" if p >= 0.05 else "fail" if p < 0.01 else "watch"
    return TestResult(name, lr, p, 0.05, verdict)


def _loglik(failures: int, successes: int, p: float) -> float:
    return xlogy(failures, 1 - p) + xlogy(successes, p)


def _pof(breaches: np.ndarray, p: float) -> float | None:
    total, x = len(breaches), int(breaches.sum())
    if total == 0:
        return None
    return 2 * (_loglik(total - x, x, x / total) - _loglik(total - x, x, p))


def _independence(breaches: np.ndarray, segments: Sequence | None) -> float | None:
    before, after = breaches[:-1], breaches[1:]
    if segments is not None:
        seg = np.asarray(segments)
        keep = seg[:-1] == seg[1:]
        before, after = before[keep], after[keep]
    n00 = int((~before & ~after).sum())
    n01 = int((~before & after).sum())
    n10 = int((before & ~after).sum())
    n11 = int((before & after).sum())
    if n00 + n01 == 0 or n10 + n11 == 0:
        return None
    pooled = (n01 + n11) / len(before)
    markov = _loglik(n00, n01, n01 / (n00 + n01)) + _loglik(n10, n11, n11 / (n10 + n11))
    return 2 * (markov - _loglik(n00 + n10, n01 + n11, pooled))


def _flags(values: Sequence) -> np.ndarray:
    """Accept only 0/1 or booleans; NaN must never count as an event."""
    array = np.asarray(values)
    if array.size and not (array.dtype == bool or np.isin(array, [0, 1]).all()):
        raise ValueError("values must be 0/1 or boolean, with none missing")
    return array.astype(bool)


def _ranked(y: Sequence, score: Sequence) -> tuple[np.ndarray, np.ndarray]:
    y, score = _flags(y), np.asarray(score, dtype=float)
    if y.shape != score.shape or not np.isfinite(score).all():
        raise ValueError("scores must be finite and match the outcomes")
    return y, score


def kupiec(breaches: Sequence, p: float = 0.01) -> TestResult:
    return _lr_result("kupiec", _pof(_flags(breaches), p), 1)


def christoffersen_independence(breaches: Sequence, segments: Sequence | None = None) -> TestResult:
    lr = _independence(_flags(breaches), segments)
    return _lr_result("christoffersen_independence", lr, 1)


def conditional_coverage(
    breaches: Sequence, p: float = 0.01, segments: Sequence | None = None
) -> TestResult:
    """Sum of the two statistics; coverage uses T days, independence T-1 transitions."""
    b = _flags(breaches)
    parts = _pof(b, p), _independence(b, segments)
    lr = None if None in parts else sum(parts)
    return _lr_result("conditional_coverage", lr, 2)


def auc(y: Sequence, score: Sequence) -> float | None:
    """P(score of a default > score of a non-default), ties counted as half."""
    y, score = _ranked(y, score)
    pos, neg = int(y.sum()), int((~y).sum())
    if pos == 0 or neg == 0:
        return None
    ranks = rankdata(score)
    return float((ranks[y].sum() - pos * (pos + 1) / 2) / (pos * neg))


def gini(y: Sequence, score: Sequence) -> float | None:
    value = auc(y, score)
    return None if value is None else 2 * value - 1


def ks(y: Sequence, score: Sequence) -> float | None:
    y, score = _ranked(y, score)
    if y.all() or not y.any():
        return None
    cuts = np.unique(score)
    cdf_pos = np.searchsorted(np.sort(score[y]), cuts, side="right") / y.sum()
    cdf_neg = np.searchsorted(np.sort(score[~y]), cuts, side="right") / (~y).sum()
    return float(np.max(np.abs(cdf_pos - cdf_neg)))


def binomial_calibration(defaults: int, n: int, mean_pd: float, alpha: float = 0.05) -> TestResult:
    """Exact two-sided test. Using the bucket's mean PD approximates unequal PDs."""
    if n == 0:
        return TestResult("binomial_calibration", None, None, alpha, "unavailable")
    p = float(binomtest(defaults, n, mean_pd).pvalue)
    verdict = "pass" if p >= alpha else "fail"
    return TestResult("binomial_calibration", defaults / n, p, alpha, verdict)


def wilson_interval(k: int, n: int, level: float = 0.95) -> tuple[float, float] | None:
    if n == 0:
        return None
    z = norm.ppf(0.5 + level / 2)
    rate, shrink = k / n, 1 + z**2 / n
    centre = (rate + z**2 / (2 * n)) / shrink
    half = z * np.sqrt(rate * (1 - rate) / n + z**2 / (4 * n**2)) / shrink
    return float(max(centre - half, 0.0)), float(min(centre + half, 1.0))


def psi(train_scores: Sequence, test_scores: Sequence, edges: Sequence, eps: float = 1e-6) -> float:
    """Edges are interior cut points frozen on training data; end bins are open."""

    def shares(scores: Sequence) -> np.ndarray:
        x = np.asarray(scores, dtype=float)
        if x.size == 0 or not np.isfinite(x).all():
            raise ValueError("scores must be non-empty and finite")
        counts = np.bincount(np.searchsorted(edges, x, side="right"), minlength=len(edges) + 1)
        return np.maximum(counts / x.size, eps)

    expected, actual = shares(train_scores), shares(test_scores)
    return float(np.sum((actual - expected) * np.log(actual / expected)))


def mahalanobis_sq(errors: Sequence, cov: Sequence) -> np.ndarray:
    """Squared distance of each error row; covariance must be symmetric positive definite."""
    e, c = np.atleast_2d(np.asarray(errors, dtype=float)), np.asarray(cov, dtype=float)
    if not np.allclose(c, c.T):
        raise ValueError("covariance is not symmetric")
    try:
        lower = np.linalg.cholesky(c)
    except np.linalg.LinAlgError as error:
        raise ValueError("covariance is not positive definite") from error
    return np.sum(np.linalg.solve(lower, e.T) ** 2, axis=0)


def coverage_share(d2: Sequence, dof: int = 3, level: float = 0.95) -> tuple[int, float, float]:
    d2 = np.asarray(d2, dtype=float)
    if d2.size == 0 or not np.isfinite(d2).all():
        raise ValueError("distances must be non-empty and finite")
    return d2.size, float(np.mean(d2 <= chi2.ppf(level, dof))), level
