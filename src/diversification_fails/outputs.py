import json
from pathlib import Path

import pandas as pd

from diversification_fails.periods import CRISES
from riskcore.report import Finding, Scorecard, render_memo
from riskcore.web import Meta, write_results

SCHEMA = Path(__file__).resolve().parents[2] / "web/scene1_market.schema.json"
LABELS = {"normal": "parametric normal", "hist": "historical", "mc_norm": "Monte Carlo normal",
          "mc_t": "Monte Carlo Student-t"}


def headline(periods: pd.DataFrame, sample: bool) -> str:
    rows = periods[(periods.portfolio == "balanced") & (periods.period == "overall")]
    worst = rows.loc[rows.breaches.idxmax()]
    text = (
        f"In the balanced portfolio, {LABELS[worst.model]} 99% VaR was breached on "
        f"{worst.breaches} of {worst.days} days ({worst.rate:.2%}) against 1% promised."
    )
    return f"SAMPLE (synthetic data): {text}" if sample else text


def write_scene(path: Path, meta: Meta, returns, table, cov, periods, cards, title: str) -> None:
    balanced = table[table.portfolio == "balanced"]
    days = []
    for date, group in balanced.groupby("date"):
        by = group.set_index("model")
        days.append(
            {"d": f"{date:%Y-%m-%d}",
             "x": round(float(returns.ca_equity[date]), 5),
             "y": round(float(returns.gov_bonds[date]), 5),
             "p": round(float(by.ret.iloc[0]), 5),
             "var": {m: round(float(v), 5) for m, v in by["var"].items()},
             "breach": {m: int(v) for m, v in by.breach.items()}}
        )
    overall = periods[(periods.portfolio == "balanced") & (periods.period == "overall")]
    value = lambda p: None if pd.isna(p) else float(p)
    scorecard = [
        {"model": r.model, "breaches": int(r.breaches), "expected": float(r.expected),
         "kupiec_p": value(r.kupiec_p), "christoffersen_p": value(r.independence_p),
         "rating": cards[r.model].rating}
        for r in overall.itertuples()
    ]
    payload = {
        "axes": {"x": "Canadian equities daily return, CAD",
                 "y": "Canadian government bonds daily return, CAD"},
        "portfolio": "balanced",
        "days": days,
        "cov": [{"d": f"{r.date:%Y-%m-%d}", "rho": r.rho, "cov": r.cov, "window": r.window}
                for r in cov.itertuples() if r.date >= balanced.date.min()],
        "windows": [{"name": n.removeprefix("crisis_"), "start": s, "end": e}
                    for n, (s, e) in CRISES.items()],
        "scorecard": scorecard,
        "headline": title,
    }
    write_results(meta, payload, SCHEMA, path)


def _finding(card: Scorecard, test, row) -> Finding:
    number = f"{row.breaches} breaches in {row.days} days (expected {row.expected:.1f})"
    if test.p_value is not None:
        number += f", p = {test.p_value:.4f}"
    if test.verdict == "pass":
        cause = "Not rejected. This is not proof the model is right; test power is limited."
        fix = "No change indicated by this test; keep monitoring."
    elif test.name == "kupiec":
        side = "more" if row.breaches > row.expected else "fewer"
        cause = f"Significantly {side} breaches than 1%. The test alone does not identify why."
        fix = "Examine tail shape and window length on training data before any change."
    else:
        cause = "Breach days depend on the previous day (clustering or alternation), or "\
                "there were too few transitions to judge."
        fix = "Consider volatility-responsive estimation, selected without the test period."
    return Finding(f"{LABELS[card.model]}: {test.name}", number, test.verdict, cause, fix)


def write_memo(path: Path, periods, cards, sections: dict, title: str) -> None:
    overall = periods[(periods.portfolio == "balanced") & (periods.period == "overall")]
    rows = {r.model: r for r in overall.itertuples()}
    findings = [_finding(c, t, rows[m]) for m, c in cards.items() for t in c.tests]
    render_memo(title, list(cards.values()), findings, sections, path, compact=True)


def write_app_data(path: Path, meta: Meta, table, periods, cov, regimes, by_portfolio) -> None:
    columns = ["date", "portfolio", "model", "ret", "var", "es", "breach"]
    daily = table[columns].assign(date=table.date.dt.strftime("%Y-%m-%d")).round(5)
    shares = cov[["date", "rho", "first_share"]].assign(date=cov.date.dt.strftime("%Y-%m-%d"))
    path.write_text(json.dumps(
        {"schema": "app_market/1.0", "note": meta.note, "daily": daily.to_dict("records"),
         "periods": json.loads(periods.to_json(orient="records")),
         "diversification": shares.to_dict("records"),
         "regimes": regimes.to_dict("records"), "ratings": by_portfolio["balanced"],
         "portfolio_ratings": by_portfolio},
        allow_nan=False))
