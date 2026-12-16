import numpy as np
import pandas as pd
import pytest

ASSETS = ["ca_equity", "us_equity", "gov_bonds", "gold", "reit", "cash"]


@pytest.fixture
def synthetic_returns():
    """SYNTHETIC daily returns, not market data."""
    rng = np.random.default_rng(3)
    vol = np.array([0.011, 0.012, 0.004, 0.009, 0.013, 0.00002])
    values = rng.standard_normal((300, 6)) * vol
    return pd.DataFrame(values, index=pd.bdate_range("2019-01-02", periods=300), columns=ASSETS)
