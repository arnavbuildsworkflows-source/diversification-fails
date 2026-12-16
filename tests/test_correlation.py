import numpy as np
import pandas as pd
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
