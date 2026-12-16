from collections.abc import Iterator

import numpy as np
import pandas as pd

from diversification_fails.models import MODELS
from diversification_fails.portfolio import portfolio_returns
from riskcore.metrics import breaches

WINDOW = 250


def windows(returns: pd.DataFrame, size: int = WINDOW) -> Iterator[tuple[pd.Timestamp, pd.DataFrame]]:
    """Yield (forecast date, the `size` rows strictly before it)."""
    if not returns.index.is_monotonic_increasing or returns.index.has_duplicates:
        raise ValueError("dates must be unique and increasing")
    if len(returns) <= size:
        raise ValueError("insufficient history for one forecast")
    for i in range(size, len(returns)):
        yield returns.index[i], returns.iloc[i - size : i]


def run_backtest(
    returns: pd.DataFrame, portfolios: dict, seed: int, models: dict = MODELS
) -> pd.DataFrame:
    """One row per date, portfolio and model, at full precision."""
    bad = returns.index[~np.isfinite(returns.to_numpy(dtype=float)).all(axis=1)]
    if len(bad):
        raise ValueError(f"missing or infinite returns on {', '.join(f'{d:%Y-%m-%d}' for d in bad[:5])}")
    realised = {name: portfolio_returns(returns, w) for name, w in portfolios.items()}
    rows = []
    for date, train in windows(returns):
        day = returns.loc[[date]]
        for portfolio, weights in portfolios.items():
            for key, make in models.items():
                model = make(weights, seed=seed).fit(train)
                var, es = model.predict(day).iloc[0], model.predict_es(day).iloc[0]
                ret, fit = realised[portfolio][date], model.fit_info
                if not np.isfinite([ret, var, es]).all():
                    raise ValueError(f"non-finite forecast for {portfolio} {key} on {date:%Y-%m-%d}")
                rows.append(
                    {"date": date, "portfolio": portfolio, "model": key, "ret": ret,
                     "var": var, "es": es, "breach": bool(breaches([ret], [var])[0]), "n_train": len(train), "window_start": train.index[0],
                     "df": fit.df if fit else None,
                     "fit_ok": (fit.converged and not fit.at_bound) if fit else None}
                )
    return pd.DataFrame(rows)
