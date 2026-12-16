import pandas as pd
import pytest

from diversification_fails.backtest import run_backtest, windows
from diversification_fails.portfolio import PORTFOLIOS


def test_windows_end_before_the_forecast_date(synthetic_returns):
    (date, train), = windows(synthetic_returns.iloc[:251])
    assert len(train) == 250
    assert date == synthetic_returns.index[250] and train.index[-1] == synthetic_returns.index[249]


def test_insufficient_history_refused(synthetic_returns):
    with pytest.raises(ValueError, match="history"):
        list(windows(synthetic_returns.iloc[:250]))


def test_twelve_rows_per_day_and_breach_from_raw_values(synthetic_returns):
    out = run_backtest(synthetic_returns.iloc[:253], PORTFOLIOS, seed=0)
    assert len(out) == 3 * 12
    assert not out.duplicated(["date", "portfolio", "model"]).any()
    assert out.date.min() == synthetic_returns.index[250]
    assert (out.breach == (out.ret < out["var"])).all()
