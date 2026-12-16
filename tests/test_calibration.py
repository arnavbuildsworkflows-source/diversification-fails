import pytest

from riskcore.validate import binomial_calibration, wilson_interval


def test_observed_equals_predicted():
    r = binomial_calibration(10, 100, 0.10)
    assert r.p_value == pytest.approx(1)
    assert r.verdict == "pass"
    assert wilson_interval(10, 100) == pytest.approx((0.0552, 0.1744), abs=1e-4)


def test_zero_defaults_against_ten_percent_fails():
    r = binomial_calibration(0, 100, 0.10)
    assert r.p_value < 0.001 and r.verdict == "fail"
    assert wilson_interval(0, 100)[0] == pytest.approx(0, abs=1e-12)


def test_small_exact_two_sided_value():
    # Binomial(4, 0.5), 0 successes: P(0) + P(4) = 1/8
    assert binomial_calibration(0, 4, 0.5).p_value == pytest.approx(0.125)


def test_empty_bucket_cannot_pass():
    assert binomial_calibration(0, 0, 0.1).verdict == "unavailable"
    assert wilson_interval(0, 0) is None
