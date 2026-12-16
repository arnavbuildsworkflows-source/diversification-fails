import pytest

from riskcore.metrics import breaches, expected_shortfall


def test_es_is_mean_at_or_below_the_quantile():
    assert expected_shortfall([-0.04, -0.01, 0.0, 0.01, 0.02]) == pytest.approx(-0.04)


def test_es_averages_ties_and_the_whole_tail():
    r = [-0.05, -0.03, -0.03, 0.0, 0.01]
    assert expected_shortfall(r, level=0.5) == pytest.approx((-0.05 - 0.03 - 0.03) / 3)


def test_breach_is_strictly_below_threshold():
    assert breaches([-0.03, -0.02, -0.01], -0.02).tolist() == [True, False, False]
