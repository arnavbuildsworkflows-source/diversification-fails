from collections.abc import Sequence

import numpy as np
from scipy.special import xlogy
from scipy.stats import chi2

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


def kupiec(breaches: Sequence, p: float = 0.01) -> TestResult:
    return _lr_result("kupiec", _pof(np.asarray(breaches, dtype=bool), p), 1)


def christoffersen_independence(breaches: Sequence, segments: Sequence | None = None) -> TestResult:
    lr = _independence(np.asarray(breaches, dtype=bool), segments)
    return _lr_result("christoffersen_independence", lr, 1)


def conditional_coverage(
    breaches: Sequence, p: float = 0.01, segments: Sequence | None = None
) -> TestResult:
    """Sum of the two statistics; coverage uses T days, independence T-1 transitions."""
    b = np.asarray(breaches, dtype=bool)
    parts = _pof(b, p), _independence(b, segments)
    lr = None if None in parts else sum(parts)
    return _lr_result("conditional_coverage", lr, 2)
