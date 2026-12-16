import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from diversification_fails.pipeline import build, synthetic_inputs

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def results(tmp_path_factory):
    out = tmp_path_factory.mktemp("app")
    build(synthetic_inputs(days=300), out, demo=True)
    return out / "app_market.json"


def start(path, monkeypatch):
    monkeypatch.setenv("APP_DATA", str(path))
    return AppTest.from_file(str(ROOT / "app/streamlit_app.py"), default_timeout=60).run()


def test_rating_follows_the_portfolio_and_the_headline_stays_balanced(
    results, monkeypatch, tmp_path
):
    data = json.loads(results.read_text())
    assert data["portfolio_ratings"]["balanced"] == data["ratings"]
    data["ratings"]["normal"] = "pass"
    data["portfolio_ratings"]["aggressive"]["normal"] = "fail"
    edited = tmp_path / "app.json"
    edited.write_text(json.dumps(data))
    app = start(edited, monkeypatch)
    app.selectbox[0].set_value("aggressive").run()
    assert [m.value for m in app.metric] == ["pass", "fail"]
    assert "balanced" in app.metric[0].label and "aggressive" in app.metric[1].label


def test_older_results_show_the_selected_rating_as_unavailable(
    results, monkeypatch, tmp_path
):
    data = json.loads(results.read_text())
    del data["portfolio_ratings"]
    old = tmp_path / "old.json"
    old.write_text(json.dumps(data))
    app = start(old, monkeypatch)
    assert not app.exception and app.metric[1].value == "unavailable"


def test_missing_results_stop_with_a_message(monkeypatch, tmp_path):
    app = start(tmp_path / "absent.json", monkeypatch)
    assert not app.exception and "No results" in app.error[0].value
