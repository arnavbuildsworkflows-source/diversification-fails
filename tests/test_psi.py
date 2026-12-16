import math

import pytest

from riskcore.validate import psi


def test_identical_distributions_give_zero():
    x = [0.1, 0.4, 0.6, 0.9]
    assert psi(x, x, [0.5]) == pytest.approx(0)


def test_hand_computed_shift():
    expected = -0.25 * math.log(0.5) + 0.25 * math.log(1.5)
    assert psi([0.1, 0.1, 0.9, 0.9], [0.1, 0.9, 0.9, 0.9], [0.5]) == pytest.approx(expected)


def test_value_on_an_edge_goes_to_the_upper_bin():
    assert psi([0.5, 0.1], [0.7, 0.1], [0.5]) == pytest.approx(0)


def test_empty_bin_uses_smoothing_and_stays_finite():
    value = psi([0.1, 0.9], [0.1, 0.1], [0.5])
    assert value == pytest.approx(0.5 * math.log(2) + (1e-6 - 0.5) * math.log(1e-6 / 0.5))


def test_empty_sample_raises():
    with pytest.raises(ValueError):
        psi([], [0.1], [0.5])
