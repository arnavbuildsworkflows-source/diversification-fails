import numpy as np
import pandas as pd
import pytest
from scipy.stats import norm, uniform

from diversification_fails.sensitivity import METHODS, breach_rates, expected_coverage


def test_uniform_coverage_matches_order_statistic_theory():
    # E[U_(k)] = k/(n+1) with fractional k: linear (n-1)p+1 = 3.49, Weibull (n+1)p = 2.51
    out = expected_coverage(uniform(), n=250, reps=100_000, seed=0).set_index("method")
    assert out.loc["linear", "coverage"] == pytest.approx(3.49 / 251, abs=4 * out.loc["linear", "se"])
    assert out.loc["weibull", "coverage"] == pytest.approx(0.01, abs=4 * out.loc["weibull", "se"])


def test_coverage_depends_on_the_distribution():
    out = expected_coverage(norm(), n=250, reps=40_000, seed=0).set_index("method")
    assert set(out.index) == set(METHODS)
    # pointwise lower <= linear <= higher, so the coverages must be ordered
    assert out.loc["lower", "coverage"] < out.loc["linear", "coverage"] < out.loc["higher", "coverage"]
    assert 0.01 < out.loc["linear", "coverage"] < 0.0139  # below the uniform value


def test_breach_rates_use_only_the_prior_window():
    values = np.r_[np.arange(250) / 1000, -1.0, 1.0]
    out = breach_rates(pd.Series(values)).set_index("method")
    assert (out.days == 2).all() and (out.breaches == 1).all()
