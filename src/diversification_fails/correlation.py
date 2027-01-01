"""Descriptive only: each row includes its own date and never feeds a forecast."""

import numpy as np
import pandas as pd

from diversification_fails.backtest import WINDOW
from diversification_fails.periods import CRISES

PAIR = ("ca_equity", "gov_bonds")


def first_share(correlation: np.ndarray) -> float:
    """Share of standardised variance in the largest eigenvalue."""
    return float(np.linalg.eigvalsh(correlation)[-1] / len(correlation))


def _measures(returns: pd.DataFrame, pair=PAIR) -> dict:
    if not np.isfinite(returns.to_numpy()).all():
        raise ValueError("returns must be finite")
    spread = returns.max() - returns.min()
    moving = returns.loc[:, spread > 1e-12]  # a constant series has no correlation
    return {
        "rho": float(returns[pair[0]].corr(returns[pair[1]])),
        "first_share": first_share(np.corrcoef(moving.to_numpy().T)),
        "n_assets": moving.shape[1],
    }


def diversification(returns: pd.DataFrame, size: int = WINDOW, pair=PAIR) -> pd.DataFrame:
    rows = []
    for end in range(size, len(returns) + 1):
        window = returns.iloc[end - size : end]
        rows.append(
            _measures(window, pair)
            | {"date": window.index[-1], "cov": window[list(pair)].cov().to_numpy().tolist(), "window": size}
        )
    return pd.DataFrame(rows)


def calm_vs_crisis(returns: pd.DataFrame, pair=PAIR) -> pd.DataFrame:
    """Measures from the returns inside each period only; calm is outside every crisis window."""
    dates = returns.index.to_series()
    inside = {name: dates.between(start, end) for name, (start, end) in CRISES.items()}
    slices = {"calm": ~pd.concat(inside, axis=1).any(axis=1)} | inside
    return pd.DataFrame(
        [
            {"period": name, "days": int(mask.sum())} | _measures(returns[mask], pair)
            for name, mask in slices.items()
            if mask.sum() > 2
        ]
    )
