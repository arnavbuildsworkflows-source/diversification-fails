import json
import math
from dataclasses import replace

import pandas as pd
import pytest

from diversification_fails.inputs import load_inputs, synthetic_inputs
from diversification_fails.periods import gap_segments
from diversification_fails.pipeline import build

NAMES = ["ca_equity", "us_equity", "gov_bonds", "gold", "reit"]


def write(folder, days, missing=(), closures=(), prices=None, fx_missing=()):
    """SYNTHETIC files; `missing` drops the gold quote on those dates."""
    prices = prices or {}
    rows = [f"{d},{s},{prices.get(d, 100)},CAD" for d in days for s in NAMES
            if not (s == "gold" and d in missing)]
    (folder / "prices.csv").write_text("date,series,price,currency\n" + "\n".join(rows))
    (folder / "usdcad.csv").write_text(
        "date,usdcad\n" + "\n".join(f"{d},1.3" for d in days if d not in fx_missing))
    (folder / "tbill.csv").write_text("date,yield_percent\n" + "\n".join(f"{d},3.65" for d in days))
    if closures:
        (folder / "closures.csv").write_text("date\n" + "\n".join(closures))
    return load_inputs(folder)


def weekdays(start, end):
    return [f"{d:%Y-%m-%d}" for d in pd.bdate_range(start, end)]


def test_single_missing_session_rejects_both_adjacent_returns(tmp_path):
    days = weekdays("2024-01-08", "2024-01-12")
    inputs = write(tmp_path, days, missing={"2024-01-10"})
    assert inputs.returns.index.day.tolist() == [9, 12]
    assert inputs.rejected.date.dt.day.tolist() == [10, 11]
    assert inputs.rejected.missing.tolist() == ["gold", "previous session"]


def test_long_gap_is_never_a_one_day_return(tmp_path):
    days = weekdays("2024-01-02", "2024-01-26")
    inputs = write(tmp_path, days, missing=set(days[1:-2]), prices={days[-2]: 80, days[-1]: 80})
    assert inputs.returns.index.strftime("%Y-%m-%d").tolist() == [days[-1]]
    assert inputs.returns.ca_equity.tolist() == [0.0]


def test_dates_absent_from_every_file_are_rejected(tmp_path):
    days = ["2024-01-02", "2024-01-03", "2024-01-25", "2024-01-26"]
    inputs = write(tmp_path, days)
    assert inputs.returns.index.day.tolist() == [3, 26]


def test_missing_fx_session_is_rejected(tmp_path):
    days = weekdays("2024-01-08", "2024-01-11")
    inputs = write(tmp_path, days, fx_missing={"2024-01-10"})
    assert inputs.returns.index.day.tolist() == [9]
    assert inputs.rejected.missing.iloc[0] == "usdcad"


def test_declared_closure_keeps_the_return_and_weekend_cash_accrual(tmp_path):
    days = ["2024-03-27", "2024-03-28", "2024-04-02"]  # Good Friday and Easter Monday closed
    inputs = write(tmp_path, days, closures=["2024-03-29", "2024-04-01"])
    assert len(inputs.returns) == 2 and inputs.rejected.empty
    assert inputs.returns.cash.iloc[-1] == pytest.approx(math.log1p(0.0365 * 5 / 365))
    assert "closures.csv" in inputs.checksums


def test_closure_contradicted_by_complete_quotes_is_refused(tmp_path):
    days = weekdays("2024-01-08", "2024-01-10")
    with pytest.raises(ValueError, match="closure"):
        write(tmp_path, days, closures=["2024-01-09"])


def test_transitions_are_not_joined_across_a_rejected_date():
    dates = pd.to_datetime(["2020-01-02", "2020-01-03", "2020-01-07", "2020-01-08"])
    assert gap_segments(dates).tolist() == [0, 0, 0, 0]
    assert gap_segments(dates, breaks=pd.to_datetime(["2020-01-06"])).tolist() == [0, 0, 1, 1]


def test_every_forecast_has_250_prior_valid_returns_and_rejections_are_saved(tmp_path):
    inputs = synthetic_inputs(255)
    holed = inputs.returns.drop(inputs.returns.index[100])
    rejected = pd.DataFrame({"date": inputs.returns.index[[100]], "missing": "gold"})
    build(replace(inputs, returns=holed, rejected=rejected), tmp_path, demo=True)
    table = pd.read_csv(tmp_path / "backtest.csv")
    assert set(table.n_train) == {250} and table.date.nunique() == 4
    assert pd.read_csv(tmp_path / "rejected_intervals.csv").missing.tolist() == ["gold"]
    assert json.loads((tmp_path / "manifest.json").read_text())["rejected_returns"] == 1


def test_a_refused_rerun_leaves_no_earlier_results(tmp_path):
    inputs = synthetic_inputs(255)
    build(inputs, tmp_path, demo=True)
    (tmp_path / "keep.txt").write_text("not ours")
    broken = inputs.returns.copy()
    broken.iloc[-1, 0] = float("nan")
    with pytest.raises(ValueError, match="missing"):
        build(replace(inputs, returns=broken), tmp_path, demo=True)
    assert [p.name for p in tmp_path.iterdir()] == ["keep.txt"]


def test_quotes_on_a_declared_closure_are_reported(tmp_path):
    days = weekdays("2024-01-08", "2024-01-12")
    inputs = write(tmp_path, days, missing={"2024-01-10"}, closures=["2024-01-10"])
    assert inputs.partial_closures == {"2024-01-10": "ca_equity, gov_bonds, reit, us_equity, usdcad"}


def test_each_forecast_records_where_its_window_starts(tmp_path):
    inputs = synthetic_inputs(252)
    build(inputs, tmp_path, demo=True)
    table = pd.read_csv(tmp_path / "backtest.csv")
    assert sorted(set(table.window_start)) == [f"{d:%Y-%m-%d}" for d in inputs.returns.index[:2]]


def test_a_closure_with_only_fx_quoted_is_reported_too(tmp_path):
    days = weekdays("2024-01-08", "2024-01-12")
    header = "date,series,price,currency"
    write(tmp_path, days)
    rows = [f"{d},{s},100,CAD" for d in days if d != "2024-01-10" for s in NAMES]
    (tmp_path / "prices.csv").write_text("\n".join([header, *rows]))
    (tmp_path / "closures.csv").write_text("date\n2024-01-10")
    assert load_inputs(tmp_path).partial_closures == {"2024-01-10": "usdcad"}
