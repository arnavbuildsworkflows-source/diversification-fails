"""One run produces every downstream file from the same internal result."""

import json
import platform
import subprocess
from importlib.metadata import version
from pathlib import Path

import pandas as pd

from diversification_fails.backtest import WINDOW, run_backtest
from diversification_fails.correlation import calm_vs_crisis, diversification
from diversification_fails.coverage import coverage
from diversification_fails.inputs import Inputs, load_inputs, synthetic_inputs
from diversification_fails.models import MODELS
from diversification_fails.outputs import (
    headline,
    write_app_data,
    write_memo,
    write_scene,
)
from diversification_fails.periods import gap_segments, summarize
from diversification_fails.portfolio import portfolio_returns
from diversification_fails.ratings import rate
from diversification_fails.sensitivity import breach_rates, ewma_var
from riskcore.report import Scorecard
from riskcore.validate import christoffersen_independence, kupiec
from riskcore.web import Meta

__all__ = ["build", "load_inputs", "synthetic_inputs"]
ROOT = Path(__file__).resolve().parents[2]


def _git(*args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=False
    )
    return result.stdout.strip() if result.returncode == 0 else ""


def scorecards(table, portfolio: str = "balanced", breaks=()) -> dict[str, Scorecard]:
    """One card per model over the whole out-of-sample period; balanced is the headline (D10)."""
    cards = {}
    for model, group in table[table.portfolio == portfolio].groupby("model", sort=False):
        group = group.sort_values("date")
        hits, segments = group.breach, gap_segments(group.date, breaks=breaks)
        tests = [kupiec(hits), christoffersen_independence(hits, segments)]
        cards[model] = Scorecard(model, tests, rate(tests))
    return cards


def _meta(inputs: Inputs, demo: bool) -> Meta:
    commit = _git("rev-parse", "HEAD")
    release = "demo" if demo else _git("describe", "--exact-match", "--tags") or "unreleased"
    if not demo and _git("status", "--porcelain"):
        raise RuntimeError("commit all changes before a real-data run")
    note = "SAMPLE: synthetic data" if demo else "Historical backtest; not investment advice"
    # Commit date, not wall-clock time, so reruns are identical.
    return Meta("scene1_market/1.0", "local/diversification-fails", release, commit,
                _git("log", "-1", "--date=short", "--format=%cd"), inputs.source, note)


OUTPUTS = (
    "backtest.csv", "periods.csv", "quantile_sensitivity.csv", "ewma.csv", "rejected_intervals.csv",
    "scene1_market.json", "diversification.csv", "app_market.json", "memo.pdf", "manifest.json",
)


def clear(out: Path) -> None:
    """Remove an earlier run's files so a refused run cannot leave them looking current."""
    for name in OUTPUTS:
        (out / name).unlink(missing_ok=True)


def build(inputs: Inputs, out: Path, demo: bool, seed: int = 0) -> None:
    out.mkdir(parents=True, exist_ok=True)
    clear(out)
    meta = _meta(inputs, demo)
    table = run_backtest(inputs.returns, inputs.portfolios, seed)
    breaks = inputs.rejected.date
    periods, cov = summarize(table, breaks), diversification(inputs.returns, pair=inputs.pair)
    regimes = calm_vs_crisis(inputs.returns, inputs.pair)
    cards, title = scorecards(table, breaks=breaks), headline(periods, demo)
    balanced = portfolio_returns(inputs.returns, inputs.portfolios["balanced"])
    estimators = breach_rates(balanced)
    reactive = ewma_var(balanced, warmup=WINDOW)
    ewma = summarize(pd.DataFrame({
        "date": reactive.index, "portfolio": "balanced", "model": "ewma",
        "breach": (balanced[reactive.index] < reactive).to_numpy()}), breaks)

    table.to_csv(out / "backtest.csv", index=False)
    periods.to_csv(out / "periods.csv", index=False)
    estimators.to_csv(out / "quantile_sensitivity.csv", index=False)
    ewma.to_csv(out / "ewma.csv", index=False)
    inputs.rejected.to_csv(out / "rejected_intervals.csv", index=False)
    write_scene(out / "scene1_market.json", meta, inputs, table, cov, periods, cards, title)
    cov.drop(columns="cov").to_csv(out / "diversification.csv", index=False)
    by_portfolio = {
        name: {m: c.rating for m, c in scorecards(table, name, breaks).items()} for name in inputs.portfolios
    }
    write_app_data(out / "app_market.json", meta, table, periods, cov, regimes, by_portfolio)
    low, high = estimators.rate.min(), estimators.rate.max()
    linear = float(estimators.set_index("method").rate["linear"])
    crisis = periods[(periods.portfolio == "balanced") & periods.period.str.startswith("crisis")]
    reacts = {r.period: f"{r.breaches}/{r.days}" for r in ewma.itertuples()}
    crisis_rows = [["Window", *MODELS, "ewma (check)"]]
    for name, rows in crisis.groupby("period", sort=False):
        cells = {r.model: f"{r.breaches}/{r.days}{' (thin)' if r.thin else ''}" for r in rows.itertuples()}
        crisis_rows.append([name[7:], *[cells[m] for m in MODELS], reacts[name]])
    fits = table[(table.portfolio == "balanced") & (table.model == "mc_t")].fit_ok
    sections = {
        "Question": "Does the 99% one-day VaR hold up, in particular in a crisis?",
        "Data": f"{inputs.source}. {inputs.returns.index[0]:%Y-%m-%d} to "
                f"{inputs.returns.index[-1]:%Y-%m-%d}; {len(inputs.returns)} return days; "
                f"{inputs.excluded_dates} incomplete dates excluded and "
                f"{len(inputs.rejected)} unresolved returns rejected. {meta.note}.",
        "Method": "250-day trailing window ending the day before each forecast; four models; "
                  "10,000 seeded draws; Kupiec and Christoffersen independence tests.",
        "Assumptions and limitations": "Illustrative weights. Weighted log returns approximate "
            "portfolio returns. Expected Shortfall is reported but not backtested.",
        "Model notes": f"Student-t: {int((fits == False).sum())} of {len(fits)} daily fits failed or hit a "
                       f"degrees-of-freedom bound. Historical VaR breach rate by quantile estimator: {low:.2%} to "
                       f"{high:.2%} (linear, the primary, {linear:.2%}).",
        "Crisis windows (breaches/days)": crisis_rows if len(crisis) else "No crisis window is covered by this sample.",
        "Diversification (calm against crisis)": [["Period", "Days", "Equity-bond correlation", "Eigenvalue share"]] + [
            [r.period.removeprefix("crisis_"), str(r.days), f"{r.rho:.2f}", f"{r.first_share:.0%}"]
            for r in regimes.itertuples()],
    }
    write_memo(out / "memo.pdf", periods, cards, sections, title)
    manifest = {
        "commit": meta.commit, "demo": demo, "seed": seed, "input_sha256": inputs.checksums,
        "return_days": len(inputs.returns), "rejected_returns": len(inputs.rejected),
        "closures_with_quotes": inputs.partial_closures,
        "coverage": coverage(inputs.returns.index, inputs.rejected, WINDOW), "python": platform.python_version(),
        "packages": {p: version(p) for p in ("numpy", "pandas", "scipy")},
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1))
