"""Read-only check of a real-data snapshot. It never writes or deletes anything."""

from pathlib import Path

import pandas as pd

from diversification_fails.backtest import WINDOW
from diversification_fails.coverage import coverage
from diversification_fails.inputs import load_inputs
from diversification_fails.periods import CRISES

# Required return basis per price series. Gold pays no income, so its price is its return.
BASIS = {"ca_equity": "total_return", "us_equity": "total_return", "gov_bonds": "total_return",
         "gold": "price", "reit": "total_return"}
FILES = ("prices.csv", "usdcad.csv", "tbill.csv", "closures.csv", "sources.csv")


def declaration_problems(folder: Path) -> list[str]:
    """sources.csv: series, basis, provider, terms_reviewed (yes/no)."""
    path = folder / "sources.csv"
    if not path.is_file():
        return ["sources.csv missing: declare basis, provider and terms_reviewed per series"]
    try:
        frame = pd.read_csv(path, dtype=str).fillna("")
    except ValueError as error:
        return [f"sources.csv cannot be read: {error}"]
    if not {"series", "basis", "provider", "terms_reviewed"} <= set(frame.columns):
        return ["sources.csv needs columns series, basis, provider, terms_reviewed"]
    frame = frame.apply(lambda column: column.str.strip())
    repeated = sorted(set(frame.series[frame.series.duplicated()]))
    rows = {r.series: r for r in frame.itertuples()}
    problems = [f"{series}: declared more than once in sources.csv" for series in repeated]
    for series, basis in BASIS.items():
        row = rows.get(series)
        if row is None or not row.provider:
            problems.append(f"{series}: no provider declared in sources.csv")
            continue
        if row.basis != basis:
            problems.append(f"{series}: basis must be {basis}, declared {row.basis or 'nothing'}")
        if row.terms_reviewed.lower() != "yes":
            problems.append(f"{series}: provider terms not marked as reviewed")
    return problems


def preflight(folder: Path) -> dict:
    missing = [name for name in FILES if not (folder / name).is_file()]
    blockers = [f"{name} missing from {folder}" for name in missing]
    if "prices.csv" in missing:
        blockers += [f"{series}: no daily {basis} series" for series, basis in BASIS.items()]
    blockers += declaration_problems(folder)
    report = {"blockers": blockers, "coverage": {}, "closures_with_quotes": {}}
    if {"prices.csv", "usdcad.csv", "tbill.csv"} & set(missing):
        return report
    try:
        inputs = load_inputs(folder)
    except (ValueError, KeyError, TypeError) as error:
        blockers.append(f"inputs cannot be loaded: {type(error).__name__}: {error}")
        return report
    report["coverage"] = coverage(inputs.returns.index, inputs.rejected, WINDOW)
    report["closures_with_quotes"] = inputs.partial_closures
    first_crisis = CRISES["crisis_2008"][0]
    prior = report["coverage"]["crisis_2008"]["prior_returns"]
    if prior < WINDOW:
        blockers.append(f"need {WINDOW} valid returns before {first_crisis}, found {prior}")
    return report
