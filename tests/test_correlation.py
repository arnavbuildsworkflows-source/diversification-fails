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


def test_calm_against_crisis_by_hand():
    import pandas as pd

    from diversification_fails.correlation import calm_vs_crisis

    table = pd.DataFrame({
        "date": pd.to_datetime(["2019-06-03", "2020-03-02", "2020-03-03", "2021-06-01"]),
        "rho": [0.1, -0.4, -0.2, 0.3],
        "first_share": [0.3, 0.6, 0.8, 0.5],
    })
    out = calm_vs_crisis(table).set_index("period")
    assert out.index.tolist() == ["calm", "crisis_2020"]
    assert out.loc["calm", ["days", "rho", "first_share"]].tolist() == pytest.approx([2, 0.2, 0.4])
    assert out.loc["crisis_2020", ["days", "rho", "first_share"]].tolist() == pytest.approx([2, -0.3, 0.7])
