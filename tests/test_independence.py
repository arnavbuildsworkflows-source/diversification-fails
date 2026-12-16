import pytest

from riskcore.validate import christoffersen_independence, conditional_coverage, kupiec


def test_each_transition_once_gives_zero():
    r = christoffersen_independence([0, 0, 1, 1, 0])
    assert r.statistic == pytest.approx(0, abs=1e-9)


def test_hand_computed_clustered_sequence():
    # transitions 00=5, 01=1, 10=1, 11=2
    r = christoffersen_independence([0, 0, 0, 0, 0, 1, 1, 1, 0, 0])
    assert r.statistic == pytest.approx(2.231436, abs=1e-5)


def test_no_transition_across_segments():
    # only 0->0 and 1->1 remain, so both rows exist and are perfectly persistent
    r = christoffersen_independence([0, 0, 1, 1], segments=[1, 1, 2, 2])
    assert r.statistic == pytest.approx(2 * 2 * 0.693147, abs=1e-5)


def test_no_breaches_is_unavailable():
    assert christoffersen_independence([0] * 50).verdict == "unavailable"
    assert conditional_coverage([0] * 50).verdict == "unavailable"


def test_conditional_coverage_adds_both_with_two_df():
    seq = [0, 0, 0, 0, 0, 1, 1, 1, 0, 0]
    total = kupiec(seq).statistic + christoffersen_independence(seq).statistic
    r = conditional_coverage(seq)
    assert r.statistic == pytest.approx(total)
    assert r.p_value == pytest.approx(2.718281828 ** (-total / 2))  # chi2(2) tail
