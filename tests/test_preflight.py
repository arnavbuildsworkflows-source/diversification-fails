from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from diversification_fails.preflight import preflight

PRICES = {"ca_equity": "CAD", "us_equity": "USD", "gov_bonds": "CAD", "gold": "USD", "reit": "CAD"}


def snapshot(folder: Path, start: str = "2007-05-01", basis: str = "total_return") -> Path:
    days = pd.bdate_range(start, "2009-06-30")
    rng = np.random.default_rng(0)
    rows = [
        pd.DataFrame({"date": days, "series": s, "currency": c,
                      "price": 100 * np.exp(rng.normal(0, 0.01, len(days)).cumsum())})
        for s, c in PRICES.items()
    ]
    pd.concat(rows).to_csv(folder / "prices.csv", index=False)
    pd.DataFrame({"date": days, "usdcad": 1.1}).to_csv(folder / "usdcad.csv", index=False)
    pd.DataFrame({"date": days, "yield_percent": 2.0}).to_csv(folder / "tbill.csv", index=False)
    pd.DataFrame({"date": []}).to_csv(folder / "closures.csv", index=False)
    pd.DataFrame(
        {"series": list(PRICES), "basis": [basis] * 3 + ["price", basis],
         "provider": "test", "terms_reviewed": "yes"}
    ).assign(basis=lambda f: f.basis.where(f.series != "gold", "price")).to_csv(
        folder / "sources.csv", index=False)
    return folder


def test_complete_snapshot_has_no_blockers_and_nothing_is_written(tmp_path: Path) -> None:
    snapshot(tmp_path)
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    report = preflight(tmp_path)
    assert report["blockers"] == []
    assert report["coverage"]["crisis_2008"]["prior_returns"] >= 250
    assert before == {p.name: p.read_bytes() for p in tmp_path.iterdir()}


def test_every_missing_input_is_named(tmp_path: Path) -> None:
    text = " ".join(preflight(tmp_path)["blockers"])
    for name in ("prices.csv", "usdcad.csv", "tbill.csv", "sources.csv", "closures.csv", *PRICES):
        assert name in text


@pytest.mark.parametrize("change, expected", [
    ({"start": "2008-01-02"}, "250 valid returns before 2008-09-01"),
    ({"basis": "price"}, "total_return"),
])
def test_short_history_and_price_returns_block(tmp_path: Path, change: dict, expected: str) -> None:
    assert expected in " ".join(preflight(snapshot(tmp_path, **change))["blockers"])


def test_unreadable_values_are_reported_not_raised(tmp_path: Path) -> None:
    snapshot(tmp_path)
    (tmp_path / "usdcad.csv").write_text("date,usdcad\n2007-05-01,1.1\n2007-05-01,1.2\n")
    assert "duplicate" in " ".join(preflight(tmp_path)["blockers"])


def test_repeated_declaration_for_a_series_is_refused(tmp_path: Path) -> None:
    path = snapshot(tmp_path) / "sources.csv"
    header, *rows = path.read_text().splitlines()
    path.write_text("\n".join([header, "ca_equity,price,x,no", *rows]) + "\n")
    assert "more than once" in " ".join(preflight(tmp_path)["blockers"])


@pytest.mark.parametrize("name, text", [
    ("sources.csv", ""),
    ("usdcad.csv", "date,rate\n2007-05-01,1.1\n"),
    ("tbill.csv", "date,yield_percent\n"),
])
def test_malformed_files_become_blockers(tmp_path: Path, name: str, text: str) -> None:
    (snapshot(tmp_path) / name).write_text(text)
    assert preflight(tmp_path)["blockers"]


def test_padded_series_name_is_not_silently_ignored(tmp_path: Path) -> None:
    path = snapshot(tmp_path) / "sources.csv"
    path.write_text(path.read_text() + "ca_equity ,price,x,no\n")
    assert "more than once" in " ".join(preflight(tmp_path)["blockers"])
