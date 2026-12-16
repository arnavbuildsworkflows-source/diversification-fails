"""Descriptive only: each row includes its own date and never feeds a forecast."""

import numpy as np
import pandas as pd

from diversification_fails.backtest import WINDOW

PAIR = ["ca_equity", "gov_bonds"]


def first_share(correlation: np.ndarray) -> float:
    """Share of standardised variance in the largest eigenvalue."""
    return float(np.linalg.eigvalsh(correlation)[-1] / len(correlation))


def diversification(returns: pd.DataFrame, size: int = WINDOW) -> pd.DataFrame:
    rows = []
    for end in range(size, len(returns) + 1):
        window = returns.iloc[end - size : end]
        spread = window.max() - window.min()
        moving = window.loc[:, spread > 1e-12]  # a constant series has no correlation
        rows.append(
            {
                "date": window.index[-1],
                "rho": float(window[PAIR[0]].corr(window[PAIR[1]])),
                "cov": window[PAIR].cov().to_numpy().tolist(),
                "first_share": first_share(np.corrcoef(moving.to_numpy().T)),
                "n_assets": moving.shape[1],
                "window": size,
            }
        )
    return pd.DataFrame(rows)
