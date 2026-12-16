import numpy as np
import pytest

from diversification_fails.correlation import diversification, first_share


def test_identity_and_perfect_correlation():
    assert first_share(np.eye(6)) == pytest.approx(1 / 6)
    assert first_share(np.ones((6, 6))) == pytest.approx(1)


def test_rolling_output_ends_on_its_own_date(synthetic_returns):
    out = diversification(synthetic_returns.iloc[:252])
    assert out.date.tolist() == list(synthetic_returns.index[249:252])
    last = synthetic_returns.iloc[2:252]
    assert out.rho.iloc[-1] == pytest.approx(last.ca_equity.corr(last.gov_bonds))
    assert out.n_assets.iloc[-1] == 6


def test_constant_cash_is_dropped_and_counted(synthetic_returns):
    frame = synthetic_returns.iloc[:250].assign(cash=0.0)
    assert diversification(frame).n_assets.iloc[0] == 5


def test_calm_against_crisis_uses_only_returns_inside_each_period():
    import pandas as pd

    from diversification_fails.correlation import calm_vs_crisis

    index = pd.DatetimeIndex(["2019-06-03", "2019-06-04", "2019-06-05", "2020-03-02", "2020-03-03", "2020-03-04"])
    x = [0.01, -0.02, 0.03, 0.01, -0.02, 0.03]
    bonds = x[:3] + [-v for v in x[3:]]  # moves with equity when calm, against it in the crisis
    returns = pd.DataFrame({"ca_equity": x, "gov_bonds": bonds}, index=index)
    out = calm_vs_crisis(returns).set_index("period")
    assert out.index.tolist() == ["calm", "crisis_2020"]
    assert out.days.tolist() == [3, 3]
    assert out.rho.tolist() == pytest.approx([1, -1])
    assert out.first_share.tolist() == pytest.approx([1, 1])
