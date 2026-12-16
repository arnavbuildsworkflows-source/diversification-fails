import numpy as np
import pandas as pd
import pytest

from diversification_fails.backtest import run_backtest
from diversification_fails.models import MODELS, Historical
from diversification_fails.portfolio import PORTFOLIOS

ONE = {"balanced": PORTFOLIOS["balanced"]}
KEYS = ["date", "model"]


def forecasts(returns, cutoff, models=MODELS):
    out = run_backtest(returns, ONE, seed=0, models=models)
    return out[out.date <= cutoff].set_index(KEYS)[["var", "es"]]


def tampered(returns, start, how):
    out = returns.copy()
    if how == "perturb":
        out.iloc[start:] = out.iloc[start:] * 5 - 0.1
    else:
        order = np.random.default_rng(0).permutation(len(out) - start)
        out.iloc[start:] = out.iloc[start:].to_numpy()[order]
    return out


@pytest.mark.parametrize("how, offset", [("perturb", 0), ("shuffle", 1)])
def test_future_returns_cannot_change_forecasts(synthetic_returns, how, offset):
    base = synthetic_returns.iloc[:270]
    cutoff = base.index[260]
    changed = tampered(base, 260 + offset, how)
    pd.testing.assert_frame_equal(forecasts(base, cutoff), forecasts(changed, cutoff))


def test_the_check_catches_a_leaky_model(synthetic_returns):
    class Leaky(Historical):
        """Deliberately peeks at the whole sample."""

        def _estimate(self, window, port):
            return everything.sum(axis=1).min(), -1.0

    base = synthetic_returns.iloc[:270]
    cutoff = base.index[260]
    everything = base
    before = forecasts(base, cutoff, {"leaky": Leaky})
    everything = tampered(base, 260, "perturb")
    after = forecasts(everything, cutoff, {"leaky": Leaky})
    assert not before.equals(after)
