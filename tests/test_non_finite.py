import numpy as np
import pytest

from diversification_fails.backtest import run_backtest
from diversification_fails.inputs import load_inputs, synthetic_inputs
from diversification_fails.models import Normal
from diversification_fails.portfolio import PORTFOLIOS, portfolio_returns
from diversification_fails.sensitivity import breach_rates

BALANCED = {"balanced": PORTFOLIOS["balanced"]}


@pytest.mark.parametrize("value", [np.nan, np.inf, -np.inf])
@pytest.mark.parametrize("row", [5, -1])
def test_backtest_refuses_non_finite_returns_and_names_the_date(value, row):
    returns = synthetic_inputs(251).returns.copy()
    returns.iloc[row, 0] = value
    with pytest.raises(ValueError, match=f"{returns.index[row]:%Y-%m-%d}"):
        run_backtest(returns, BALANCED, 0, {"normal": Normal})


class Broken(Normal):
    def _estimate(self, window, port):
        return np.nan, -0.02


def test_backtest_refuses_a_non_finite_forecast():
    returns = synthetic_inputs(251).returns
    with pytest.raises(ValueError, match="forecast"):
        run_backtest(returns, BALANCED, 0, {"normal": Broken})


@pytest.mark.parametrize("value", [np.nan, np.inf])
def test_weights_must_be_finite(value):
    weights = dict(PORTFOLIOS["balanced"], gold=value)
    with pytest.raises(ValueError, match="weights"):
        portfolio_returns(synthetic_inputs(5).returns, weights)


def test_estimator_sensitivity_refuses_a_missing_return():
    returns = portfolio_returns(synthetic_inputs(260).returns, PORTFOLIOS["balanced"])
    returns.iloc[-1] = np.nan
    with pytest.raises(ValueError, match="finite"):
        breach_rates(returns)


@pytest.mark.parametrize("file", ["prices.csv", "usdcad.csv", "tbill.csv"])
def test_loader_refuses_infinite_quotes(tmp_path, file):
    days = ["2020-01-02", "2020-01-03"]
    names = ["ca_equity", "us_equity", "gov_bonds", "gold", "reit"]
    rows = [f"{d},{s},100,CAD" for d in days for s in names]
    (tmp_path / "prices.csv").write_text("date,series,price,currency\n" + "\n".join(rows))
    (tmp_path / "usdcad.csv").write_text("date,usdcad\n" + "\n".join(f"{d},1.3" for d in days))
    (tmp_path / "tbill.csv").write_text("date,yield_percent\n" + "\n".join(f"{d},1" for d in days))
    path = tmp_path / file
    bad = {"prices.csv": (",100,", ",inf,"), "usdcad.csv": ("03,1.3", "03,inf"), "tbill.csv": ("03,1", "03,inf")}
    path.write_text(path.read_text().replace(*bad[file], 1))
    with pytest.raises(ValueError, match="finite"):
        load_inputs(tmp_path)
