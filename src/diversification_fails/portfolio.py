import numpy as np
import pandas as pd

ASSETS = ["ca_equity", "us_equity", "gov_bonds", "gold", "reit", "cash"]

# Illustrative research assumptions, not investment advice (docs/method.md).
PORTFOLIOS = {
    name: dict(zip(ASSETS, weights))
    for name, weights in {
        "conservative": [0.10, 0.10, 0.50, 0.05, 0.05, 0.20],
        "balanced": [0.25, 0.20, 0.35, 0.08, 0.07, 0.05],
        "aggressive": [0.35, 0.35, 0.10, 0.08, 0.10, 0.02],
    }.items()
}


def portfolio_returns(returns: pd.DataFrame, weights: dict[str, float]) -> pd.Series:
    """Weighted sum of log returns, rebalanced daily (approximation, see PRD)."""
    finite = np.isfinite(list(weights.values())).all()
    if set(weights) != set(returns.columns) or not finite or abs(sum(weights.values()) - 1) > 1e-9:
        raise ValueError("weights must name every asset column once, be finite and sum to one")
    return returns[list(weights)] @ pd.Series(weights)
