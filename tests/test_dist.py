import numpy as np
import pytest

from riskcore.dist import fit_normal, quantile


def test_linear_quantile_by_hand():
    # position (n-1)q = 4*0.1 = 0.4 -> 1 + 0.4*(2-1)
    assert quantile([5, 1, 4, 2, 3], 0.1) == pytest.approx(1.4)


def test_constant_series_has_zero_spread():
    assert fit_normal([0.01] * 5) == pytest.approx((0.01, 0.0))


def test_sample_standard_deviation():
    assert fit_normal([1, 2, 3, 4]) == pytest.approx((2.5, (5 / 3) ** 0.5))


@pytest.mark.parametrize("bad", [[], [1.0, np.nan]])
def test_bad_input_refused(bad):
    with pytest.raises(ValueError):
        quantile(bad, 0.5)
