import pytest

from riskcore.validate import auc, gini, ks


@pytest.mark.parametrize(
    "y, s, a, g, k",
    [
        ([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9], 1.0, 1.0, 1.0),
        ([0, 0, 1, 1], [0.5] * 4, 0.5, 0.0, 0.0),
        ([0, 0, 1, 1], [0.9, 0.8, 0.2, 0.1], 0.0, -1.0, 1.0),
        ([0, 1, 0, 1], [0.5, 0.5, 0.1, 0.9], 3.5 / 4, 0.75, 0.5),  # pairs counted by hand
    ],
)
def test_ranking_known_answers(y, s, a, g, k):
    assert (auc(y, s), gini(y, s), ks(y, s)) == pytest.approx((a, g, k))


def test_single_class_is_unavailable():
    assert auc([0, 0], [0.1, 0.2]) is None
    assert gini([1, 1], [0.1, 0.2]) is None
    assert ks([0, 0], [0.1, 0.2]) is None
