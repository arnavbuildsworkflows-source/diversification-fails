import json
from dataclasses import replace
from pathlib import Path

import pandas as pd
import pytest

from diversification_fails.pipeline import build, load_inputs, synthetic_inputs

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    out = tmp_path_factory.mktemp("demo")
    build(synthetic_inputs(days=300), out, demo=True)
    return out


def test_demo_scene_matches_schema_and_internal_result(demo):
    scene = json.loads((demo / "scene1_market.json").read_text())
    table = pd.read_csv(demo / "backtest.csv", parse_dates=["date"])
    balanced = table[table.portfolio == "balanced"]
    assert scene["meta"]["schema"] == "scene1_market/1.0"
    assert "SAMPLE" in scene["meta"]["note"] and scene["headline"].startswith("SAMPLE")
    assert len(scene["days"]) == 300 - 250
    for row in scene["scorecard"]:
        part = balanced[balanced.model == row["model"]]
        assert row["breaches"] == part.breach.sum()
        assert row["expected"] == pytest.approx(len(part) / 100)
    first = scene["days"][0]
    raw = balanced[(balanced.date == first["d"]) & (balanced.model == "hist")].iloc[0]
    assert first["var"]["hist"] == round(raw["var"], 5) and first["breach"]["hist"] == int(raw.breach)


def test_rerun_is_numerically_identical(demo, tmp_path):
    build(synthetic_inputs(days=300), tmp_path, demo=True)
    for name in ("backtest.csv", "periods.csv", "scene1_market.json", "app_market.json"):
        assert (tmp_path / name).read_bytes() == (demo / name).read_bytes()


def test_missing_real_inputs_stop_with_a_message(tmp_path):
    with pytest.raises(FileNotFoundError, match="prices.csv"):
        load_inputs(tmp_path)


def test_real_inputs_are_converted_and_aligned(tmp_path):
    dates = ["2020-01-02", "2020-01-03", "2020-01-06"]
    names = {"ca_equity": "CAD", "us_equity": "USD", "gov_bonds": "CAD", "gold": "USD", "reit": "CAD"}
    rows = [f"{d},{s},100,{c}" for d in dates for s, c in names.items()]
    (tmp_path / "prices.csv").write_text("date,series,price,currency\n" + "\n".join(rows))
    (tmp_path / "usdcad.csv").write_text("date,usdcad\n" + "\n".join(f"{d},{r}" for d, r in zip(dates, [1.3, 1.25, 1.25])))
    (tmp_path / "tbill.csv").write_text("date,yield_percent\n" + "\n".join(f"{d},0" for d in dates))
    inputs = load_inputs(tmp_path)
    assert inputs.returns.us_equity.tolist() == pytest.approx([-0.0392207, 0], abs=1e-6)
    assert inputs.returns.cash.tolist() == [0, 0] and len(inputs.checksums) == 3


def test_memo_is_two_pages_from_the_same_run(demo):
    from pypdf import PdfReader

    reader = PdfReader(demo / "memo.pdf")
    text = " ".join(page.extract_text() for page in reader.pages)
    assert len(reader.pages) == 2 and "SAMPLE" in text and "kupiec" in text


def test_app_shows_portfolio_choice(demo, monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("APP_DATA", str(demo / "app_market.json"))
    app = AppTest.from_file(str(ROOT / "app/streamlit_app.py"), default_timeout=60).run()
    assert not app.exception
    app.selectbox[0].set_value("aggressive").run()
    app.radio[0].set_value("mc_t").run()
    assert not app.exception and "SAMPLE" in app.warning[0].value


def test_weekly_cash_quote_is_carried_forward_but_not_indefinitely(tmp_path):
    dates = ["2020-01-02", "2020-01-03", "2020-01-06", "2020-01-27"]
    names = ["ca_equity", "us_equity", "gov_bonds", "gold", "reit"]
    rows = [f"{d},{s},100,CAD" for d in dates for s in names]
    (tmp_path / "prices.csv").write_text("date,series,price,currency\n" + "\n".join(rows))
    (tmp_path / "usdcad.csv").write_text("date,usdcad\n" + "\n".join(f"{d},1.3" for d in dates))
    (tmp_path / "tbill.csv").write_text("date,yield_percent\n2019-12-31,3.65\n")
    inputs = load_inputs(tmp_path)
    # 2020-01-27 is more than 10 days after the only quote, so it is excluded and counted
    assert inputs.returns.index.day.tolist() == [3, 6] and inputs.excluded_dates == 1
    assert inputs.returns.cash.tolist() == pytest.approx([0.000099995, 0.000299955], abs=1e-9)


def test_memo_uses_tables_and_does_not_repeat_boilerplate(demo):
    from pypdf import PdfReader

    text = " ".join(p.extract_text() for p in PdfReader(demo / "memo.pdf").pages)
    assert text.count("No change indicated by this test") <= 1
    assert "Eigenvalue share" in text and "Window" in text


def test_memo_still_fits_when_all_three_crisis_windows_are_covered(tmp_path):
    starts = [("2007-01-01", 250), ("2008-09-02", 30), ("2020-02-21", 30), ("2022-01-04", 30)]
    dates = pd.DatetimeIndex([d for start, n in starts for d in pd.bdate_range(start, periods=n)])
    inputs = synthetic_inputs(len(dates))
    build(replace(inputs, returns=inputs.returns.set_axis(dates)), tmp_path, demo=True)
    assert (tmp_path / "memo.pdf").is_file()
