import math

import pytest

from riskcore.validate import kupiec


def days(x, total):
    return [True] * x + [False] * (total - x)


def test_exact_coverage_gives_zero_statistic():
    r = kupiec(days(10, 1000))
    assert r.statistic == pytest.approx(0, abs=1e-9)
    assert r.p_value == pytest.approx(1)
    assert r.verdict == "pass"


def test_twice_expected_breaches():
    lr = -2 * (980 * math.log(0.99 / 0.98) + 20 * math.log(0.5))  # 7.8272
    r = kupiec(days(20, 1000))
    assert r.statistic == pytest.approx(lr)
    assert r.p_value == pytest.approx(math.erfc(math.sqrt(lr / 2)))  # chi2(1) tail
    assert r.verdict == "fail"


@pytest.mark.parametrize("x, expected", [(0, -200 * math.log(0.99)), (100, -200 * math.log(0.01))])
def test_no_and_all_breaches(x, expected):
    assert kupiec(days(x, 100)).statistic == pytest.approx(expected)


def test_empty_sample_is_unavailable():
    r = kupiec([])
    assert (r.statistic, r.p_value, r.verdict) == (None, None, "unavailable")
