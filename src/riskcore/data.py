from pathlib import Path

import duckdb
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
    if not ((frame["price"] > 0) & np.isfinite(frame["price"])).all():
        raise ValueError("prices must be positive and finite")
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


def cash_returns(annual_percent: pd.Series) -> pd.Series:
    """Actual/365 accrual of the previous date's quote, as daily log returns."""
    if annual_percent.isna().any():
        raise ValueError("missing cash quote")
    days = annual_percent.index.to_series().diff().dt.days
    rate = annual_percent.shift(1) / 100
    return np.log1p(rate * days / 365).iloc[1:]


def store_prices(con: duckdb.DuckDBPyConnection, frame: pd.DataFrame, snapshot_id: str) -> None:
    """Idempotent per (snapshot, series, date); a changed value needs a new snapshot id."""
    con.execute(
        "create table if not exists prices (snapshot varchar, date timestamp, series varchar,"
        " price double, currency varchar, primary key (snapshot, series, date))"
    )
    con.register("incoming", frame[COLUMNS].assign(snapshot=snapshot_id))
    changed = con.execute(
        "select count(*) from incoming i join prices p using (snapshot, series, date)"
        " where i.price != p.price or i.currency != p.currency"
    ).fetchone()[0]
    if changed:
        raise ValueError(f"{changed} stored rows changed; use a new snapshot id")
    con.execute(
        "insert or ignore into prices select snapshot, date, series, price, currency from incoming"
    )
    con.unregister("incoming")
