import numpy as np
import pandas as pd
import pytest

from diversification_fails.models import (
    MODELS,
    Historical,
    MonteCarloNormal,
    MonteCarloT,
    Normal,
)
from diversification_fails.portfolio import PORTFOLIOS

W = {"a": 0.5, "b": 0.5}


def window(a, b=None):
    index = pd.bdate_range("2020-01-01", periods=len(a))
    return pd.DataFrame({"a": a, "b": a if b is None else b}, index=index)


def two_point():
    """250 rows with mean 0 and sample standard deviation exactly 1%."""
    x = np.tile([1.0, -1.0], 125) * 0.01 * np.sqrt(249 / 250)
    return window(x)


def one(model, train):
    X = train.iloc[-1:]
    model.fit(train)
    return model.predict(X).iloc[0], model.predict_es(X).iloc[0]


def test_normal_var_and_es():
    assert one(Normal(W), two_point()) == pytest.approx((-0.0232635, -0.0233780), abs=1e-7)


def test_zero_volatility():
    assert one(Normal(W), window([0.001] * 250)) == pytest.approx((0.001, 0.001))


def test_historical_percentile_and_order_invariance():
    values = np.arange(250) / 10_000 - 0.0125
    # position 249*0.01 = 2.49: -0.0123 + 0.49*0.0001; ES is the mean below position 6.225
    var, es = one(Historical(W), window(values))
    assert var == pytest.approx(-0.012251)
    assert es == pytest.approx(values[:7].mean())
    assert one(Historical(W), window(values[::-1]))[0] == pytest.approx(var)


def test_monte_carlo_normal_matches_analytic_within_sampling_error():
    var, es = one(MonteCarloNormal(W, seed=1), two_point())
    # s.e. of a 1% quantile with 10,000 draws is about 0.037 sigma
    assert var == pytest.approx(-0.0232635, abs=4 * 0.00037)
    assert es == pytest.approx(-0.0233780, abs=4 * 0.0004)


def test_monte_carlo_is_seeded():
    assert one(MonteCarloNormal(W, seed=1), two_point()) == one(MonteCarloNormal(W, seed=1), two_point())
    assert one(MonteCarloNormal(W, seed=1), two_point()) != one(MonteCarloNormal(W, seed=2), two_point())


def test_student_t_reports_its_fit_and_matches_its_quantile():
    from scipy.stats import t

    rng = np.random.default_rng(5)
    x = 0.01 * rng.standard_t(5, 250)
    model = MonteCarloT(W, seed=1, draws=200_000)
    var, _ = one(model, window(x))
    df, sd = model.fit_info.df, x.std(ddof=1)
    expected = x.mean() + t.ppf(0.01, df) * np.sqrt((df - 2) / df) * sd
    assert var == pytest.approx(expected, rel=0.02)


def test_four_models_under_the_shared_interface(synthetic_returns):
    w = PORTFOLIOS["balanced"]
    assert list(MODELS) == ["normal", "hist", "mc_norm", "mc_t"]
    for make in MODELS.values():
        card = make(w, seed=0).fit(synthetic_returns.iloc[:250]).validate(synthetic_returns.iloc[250:])
        assert [t.name for t in card.tests] == ["kupiec", "christoffersen_independence"]
