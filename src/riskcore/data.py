from pathlib import Path

import numpy as np
import pandas as pd

COLUMNS = ["date", "series", "price", "currency"]


def read_prices(path: Path) -> pd.DataFrame:
    """Long-format price file, sorted by series and date. Nothing is dropped."""
    frame = pd.read_csv(path, parse_dates=["date"])
    if not set(COLUMNS) <= set(frame.columns) or frame[COLUMNS].isna().any().any():
        raise ValueError("missing required field")
    if frame.duplicated(["series", "date"]).any():
        raise ValueError("duplicate series and date")
    if not (frame["price"] > 0).all():
        raise ValueError("prices must be positive")
    return frame[COLUMNS].sort_values(["series", "date"], ignore_index=True)


def align(wide: pd.DataFrame) -> tuple[pd.DataFrame, pd.DatetimeIndex]:
    """Keep dates where every series is observed; return the dropped dates too."""
    wide = wide.sort_index()
    complete = wide.notna().all(axis=1)
    return wide[complete], wide.index[~complete]


def to_cad(prices: pd.DataFrame, usdcad: pd.Series, usd_columns: list[str]) -> pd.DataFrame:
    """usdcad is CAD per USD on the same dates."""
    rate = usdcad.reindex(prices.index)
    if rate.isna().any():
        raise ValueError("missing FX rate for a price date")
    out = prices.astype(float).copy()
    out[usd_columns] = out[usd_columns].mul(rate, axis=0)
    return out


def log_returns(prices: pd.DataFrame) -> pd.DataFrame:
    if prices.isna().any().any() or not (prices > 0).all().all():
        raise ValueError("missing or non-positive price")
    return np.log(prices).diff().iloc[1:]
