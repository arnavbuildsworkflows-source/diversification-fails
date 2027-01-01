"""Three US assets from two public files: broad equity, a rebuilt 10-year Treasury, and cash.

Equity and cash come from the Fama-French daily factors (percent, simple returns). The bond is
not observed: its return is rebuilt from the constant-maturity yield (docs/concepts.md).
"""

import hashlib
import io
import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from diversification_fails.inputs import Inputs

FACTORS, YIELDS = "F-F_Research_Data_Factors_daily_CSV.zip", "DGS10.csv"
US_ASSETS = ["us_equity", "us_treasury", "cash"]
US_PAIR = ("us_equity", "us_treasury")
US_AXES = {"x": "US equities daily return, USD", "y": "US 10-year Treasury daily return, USD (rebuilt from yields)"}
# Illustrative weights, fixed before any backtest result was seen.
US_PORTFOLIOS = {
    "conservative": dict(zip(US_ASSETS, [0.30, 0.60, 0.10])),
    "balanced": dict(zip(US_ASSETS, [0.60, 0.35, 0.05])),
    "aggressive": dict(zip(US_ASSETS, [0.85, 0.10, 0.05])),
}


def read_factors(path: Path) -> pd.DataFrame:
    """Simple daily returns in decimals: total equity return and the one-month bill."""
    with zipfile.ZipFile(path) as archive:
        text = archive.read(archive.namelist()[0]).decode("latin1")
    lines = [line for line in text.splitlines() if re.match(r"\s*\d{8},", line)]
    names = ["date", "excess", "smb", "hml", "rf"]
    raw = pd.read_csv(io.StringIO("\n".join(lines)), header=None, names=names)
    raw.index = pd.to_datetime(raw.pop("date").astype(str), format="%Y%m%d")
    if raw.index.has_duplicates or (raw <= -99).any().any() or raw.isna().any().any():
        raise ValueError("factor file holds duplicate dates or missing-value codes")
    return pd.DataFrame({"us_equity": raw.excess + raw.rf, "cash": raw.rf}) / 100


def read_yields(path: Path) -> pd.Series:
    """Ten-year yield in decimals. Blank rows are market holidays and are dropped, not filled."""
    frame = pd.read_csv(path, parse_dates=["observation_date"]).set_index("observation_date")
    return pd.to_numeric(frame["DGS10"], errors="coerce").dropna() / 100


def par_bond_return(before: float, after: float, days: float, years: int = 10) -> float:
    """Simple return on a par bond bought at yield `before` and revalued at yield `after`.

    Carry for the days held, plus the full repricing of its semi-annual cash flows, so
    convexity is included. Maturity is held constant and roll-down is ignored.
    """
    k = np.arange(1, 2 * years + 1)
    growth = 1 + after / 2
    price = (before / 2 / growth**k).sum() + growth ** -(2 * years)
    return float(price - 1 + before * days / 365)


def joint_returns(factors: pd.DataFrame, yields: pd.Series) -> pd.DataFrame:
    """Log returns between consecutive days on which both markets are quoted.

    Equity trades on some bond holidays (13 October 2008, +11%). Compounding over the gap
    keeps that move; dropping the day would delete it.
    """
    dates = factors.index.intersection(yields.index)
    growth = np.log1p(factors).cumsum().loc[dates].diff()
    y, days = yields.loc[dates].to_numpy(), np.diff(dates).astype("timedelta64[D]").astype(float)
    bond = [np.nan, *(np.log1p(par_bond_return(*args)) for args in zip(y[:-1], y[1:], days))]
    return growth.assign(us_treasury=bond)[US_ASSETS].iloc[1:]


def load_us(folder: Path) -> Inputs:
    paths = [folder / FACTORS, folder / YIELDS]
    if missing := [p.name for p in paths if not p.is_file()]:
        raise FileNotFoundError(f"missing in {folder}: {', '.join(missing)}")
    factors, yields = read_factors(paths[0]), read_yields(paths[1])
    factors = factors.loc[yields.index[0] :]
    both = factors.index.intersection(yields.index)
    return Inputs(
        joint_returns(factors, yields),
        "Kenneth R. French Data Library daily factors; FRED DGS10. Treasury returns rebuilt from yields",
        {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
        len(factors.index.union(yields.index)) - len(both),
        portfolios=US_PORTFOLIOS, pair=US_PAIR, axes=US_AXES,
    )
