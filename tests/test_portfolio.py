import pandas as pd
import pytest

from diversification_fails.portfolio import PORTFOLIOS, portfolio_returns


def test_weighted_sum_is_independent_of_column_order():
    r = pd.DataFrame({"a": [0.02], "b": [-0.01]})
    w = {"a": 0.6, "b": 0.4}
    assert portfolio_returns(r, w).iloc[0] == pytest.approx(0.008)
    assert portfolio_returns(r[["b", "a"]], w).iloc[0] == pytest.approx(0.008)


@pytest.mark.parametrize("w", [{"a": 0.6, "b": 0.3}, {"a": 1.0}, {"a": 0.5, "b": 0.5, "c": 0.0}])
def test_invalid_weights_refused(w):
    with pytest.raises(ValueError):
        portfolio_returns(pd.DataFrame({"a": [0.0], "b": [0.0]}), w)


def test_approved_portfolios_sum_to_one():
    assert set(PORTFOLIOS) == {"conservative", "balanced", "aggressive"}
    for weights in PORTFOLIOS.values():
        assert sum(weights.values()) == pytest.approx(1)
    assert PORTFOLIOS["balanced"]["gov_bonds"] == 0.35
