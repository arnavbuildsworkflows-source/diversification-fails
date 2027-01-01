import zipfile

import numpy as np
import pandas as pd
import pytest

from diversification_fails.sensitivity import ewma_var
from diversification_fails.us_study import (
    US_PORTFOLIOS,
    joint_returns,
    par_bond_return,
    read_factors,
    read_yields,
)


def test_unchanged_yield_earns_only_carry():
    assert par_bond_return(0.05, 0.05, 365) == pytest.approx(0.05)


def test_repricing_matches_duration_and_convexity():
    y, dy, h = 0.04, 0.001, 1e-5
    price = lambda z: par_bond_return(y, z, 0) + 1
    duration = -(price(y + h) - price(y - h)) / (2 * h)
    convexity = (price(y + h) - 2 * price(y) + price(y - h)) / h**2
    # closed form for a par bond: modified duration = (1 - (1 + y/2)^-20) / y
    assert duration == pytest.approx((1 - (1 + y / 2) ** -20) / y, rel=1e-6)
    assert price(y + dy) - 1 == pytest.approx(-duration * dy + convexity * dy**2 / 2, rel=1e-4)


def test_equity_move_on_a_bond_holiday_is_kept():
    days = pd.to_datetime(["2008-10-10", "2008-10-13", "2008-10-14"])
    factors = pd.DataFrame({"us_equity": [0.0, 0.10, -0.05], "cash": [0.0, 0.001, 0.001]}, index=days)
    out = joint_returns(factors, pd.Series([0.04, 0.041], index=days[[0, 2]]))
    assert list(out.index) == [days[2]]
    assert np.expm1(out.us_equity.iloc[0]) == pytest.approx(1.10 * 0.95 - 1)
    assert np.expm1(out.us_treasury.iloc[0]) == pytest.approx(par_bond_return(0.04, 0.041, 4))


def test_factor_file_is_percent_and_excess_of_bills(tmp_path):
    path = tmp_path / "f.zip"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("f.csv", "intro\n\n,Mkt-RF,SMB,HML,RF\n20200102,  1.00, 0, 0, 0.01\n\nCopyright\n")
    row = read_factors(path).iloc[0]
    assert row.us_equity == pytest.approx(0.0101) and row.cash == pytest.approx(0.0001)


def test_missing_value_codes_are_refused(tmp_path):
    path = tmp_path / "f.zip"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("f.csv", "20200102,-99.99,0,0,0.01\n")
    with pytest.raises(ValueError, match="missing"):
        read_factors(path)


def test_blank_yields_are_dropped_not_filled(tmp_path):
    path = tmp_path / "y.csv"
    path.write_text("observation_date,DGS10\n2020-01-01,\n2020-01-02,1.88\n")
    assert read_yields(path).to_dict() == {pd.Timestamp("2020-01-02"): pytest.approx(0.0188)}


def test_ewma_matches_hand_recursion_and_ignores_the_future():
    returns = pd.Series([0.01, -0.02, 0.03, 0.01], index=pd.bdate_range("2020-01-01", periods=4))
    first = (0.01**2 + 0.02**2) / 2
    second = 0.94 * first + 0.06 * 0.03**2
    got = ewma_var(returns, warmup=2)
    assert got.to_numpy() == pytest.approx(-2.3263478740408408 * np.sqrt([first, second]))
    changed = returns.copy()
    changed.iloc[-1] = -0.5
    assert ewma_var(changed, warmup=2).equals(got)


def test_weights_sum_to_one():
    assert all(sum(w.values()) == pytest.approx(1) for w in US_PORTFOLIOS.values())
