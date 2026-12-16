import numpy as np
import pytest

from riskcore.validate import coverage_share, mahalanobis_sq


def test_identity_covariance():
    d2 = mahalanobis_sq([[1, 2, 2], [0, 0, 0]], np.eye(3))
    assert d2 == pytest.approx([9, 0])


def test_correlated_covariance_by_hand():
    # inverse of [[2,1],[1,2]] is [[2,-1],[-1,2]]/3, so e=(1,1) gives 2/3
    cov = [[2, 1, 0], [1, 2, 0], [0, 0, 4]]
    assert mahalanobis_sq([[1, 1, 2]], cov) == pytest.approx([2 / 3 + 1])


@pytest.mark.parametrize("cov", [np.diag([1, 1, 0]), [[1, 2, 0], [0, 1, 0], [0, 0, 1]], -np.eye(3)])
def test_invalid_covariance_refused(cov):
    with pytest.raises(ValueError):
        mahalanobis_sq([[1, 0, 0]], cov)


def test_share_inside_95_percent_bound():
    # chi2(3) 95% point is 7.8147
    n, share, expected = coverage_share([7.81, 7.82, 0.0, 9.0])
    assert (n, share, expected) == (4, 0.5, 0.95)


def test_empty_or_nan_distances_refused():
    with pytest.raises(ValueError):
        coverage_share([])
    with pytest.raises(ValueError):
        coverage_share([np.nan])
