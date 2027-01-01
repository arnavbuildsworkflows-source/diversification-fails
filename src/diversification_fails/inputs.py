import hashlib
from dataclasses import dataclass, field
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from diversification_fails.correlation import PAIR
from diversification_fails.portfolio import ASSETS, PORTFOLIOS
from diversification_fails.sessions import complete_sessions
from riskcore.data import (
    align,
    cash_returns,
    log_returns,
    read_prices,
    store_prices,
    to_cad,
)

FILES = ("prices.csv", "usdcad.csv", "tbill.csv")
AXES = {"x": "Canadian equities daily return, CAD", "y": "Canadian government bonds daily return, CAD"}


@dataclass(frozen=True)
class Inputs:
    returns: pd.DataFrame
    source: str
    checksums: dict[str, str]
    excluded_dates: int
    rejected: pd.DataFrame = field(
        default_factory=lambda: pd.DataFrame({"date": pd.to_datetime([]), "missing": []})
    )
    partial_closures: dict[str, str] = field(default_factory=dict)  # date -> series quoted
    portfolios: dict = field(default_factory=lambda: PORTFOLIOS)
    pair: tuple[str, str] = PAIR  # the equity and bond columns compared and plotted
    axes: dict = field(default_factory=lambda: AXES)


def _series(path: Path, column: str) -> pd.Series:
    series = pd.read_csv(path, parse_dates=["date"]).set_index("date")[column].sort_index()
    if series.index.has_duplicates or not np.isfinite(series).all():
        raise ValueError(f"duplicate dates or non-finite values in {path.name}")
    return series


def snapshot_prices(folder: Path, database: Path) -> str:
    """Keep each version of prices.csv in DuckDB, keyed by its SHA-256."""
    path = folder / "prices.csv"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    database.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(database)) as con:
        store_prices(con, read_prices(path), digest)
    return digest


def load_inputs(folder: Path) -> Inputs:
    """Approved local snapshot. There is deliberately no fallback to other data."""
    missing = [name for name in FILES if not (folder / name).is_file()]
    if missing:
        raise FileNotFoundError(f"missing approved inputs in {folder}: {', '.join(missing)}")
    prices = read_prices(folder / "prices.csv")
    if set(prices.series) != set(ASSETS) - {"cash"} or not set(prices.currency) <= {"CAD", "USD"}:
        raise ValueError("prices.csv must hold the five price assets in CAD or USD")
    if (prices.groupby("series").currency.nunique() > 1).any():
        raise ValueError("each series must use one currency")
    usd = sorted(set(prices.series[prices.currency == "USD"]))
    wide = prices.pivot(index="date", columns="series", values="price")
    wide = wide.join(_series(folder / "usdcad.csv", "usdcad"), how="outer")
    # The bill yield is published weekly: use the latest quote, at most 10 days old.
    quotes = _series(folder / "tbill.csv", "yield_percent")
    wide["yield_percent"] = quotes.reindex(wide.index, method="ffill", tolerance=pd.Timedelta("10D"))
    closures, files = pd.DatetimeIndex([]), FILES
    if (folder / "closures.csv").is_file():  # without it, every gap is unresolved
        closures = pd.DatetimeIndex(pd.read_csv(folder / "closures.csv", parse_dates=["date"]).date)
        files = (*FILES, "closures.csv")
    start = max(wide[c].first_valid_index() for c in wide.columns)
    _, excluded = align(wide.loc[start:])
    wide, rejected = complete_sessions(wide, closures, prices.date.max())
    cad = to_cad(wide[[a for a in ASSETS if a != "cash"]], wide["usdcad"], usd)
    returns = log_returns(cad).assign(cash=cash_returns(wide["yield_percent"]))[ASSETS]
    returns = returns.drop(index=rejected.date, errors="ignore")
    quoted = prices.pivot(index="date", columns="series", values="price")
    quoted = quoted.join(_series(folder / "usdcad.csv", "usdcad"), how="outer")
    partial = {
        f"{day:%Y-%m-%d}": ", ".join(sorted(quoted.columns[quoted.loc[day].notna()]))
        for day in closures.intersection(quoted.index)
    }
    sums = {n: hashlib.sha256((folder / n).read_bytes()).hexdigest() for n in files}
    return Inputs(returns, "Local approved snapshot; see docs/data_sources.md", sums, len(excluded), rejected, partial)


def synthetic_inputs(days: int = 600, seed: int = 0) -> Inputs:
    """SYNTHETIC fat-tailed returns with an artificial turbulent spell. Not market data."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2019-01-02", periods=days)
    vol = np.array([0.009, 0.010, 0.003, 0.008, 0.010, 0.00001])
    common = rng.standard_normal((days, 1))
    loading = np.array([0.7, 0.6, -0.2, 0.1, 0.6, 0.0])
    shocks = loading * common + np.sqrt(1 - loading**2) * rng.standard_normal((days, 6))
    shocks *= np.sqrt(3 / rng.chisquare(5, (days, 1)))
    turbulent = (dates >= "2020-02-20") & (dates <= "2020-04-30")
    shocks[turbulent] *= 3
    returns = pd.DataFrame(shocks * vol, index=dates, columns=ASSETS)
    return Inputs(returns, "SYNTHETIC generator, not market data", {}, 0)
