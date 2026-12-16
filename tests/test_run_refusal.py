import importlib.util
import sys
from pathlib import Path

import pytest
from test_preflight import snapshot

RUN = Path(__file__).resolve().parents[1] / "pipelines/run.py"


def test_production_run_refuses_price_returns(tmp_path: Path, monkeypatch) -> None:
    spec = importlib.util.spec_from_file_location("run_script", RUN)
    run = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run)
    (tmp_path / "data/raw").mkdir(parents=True)
    snapshot(tmp_path / "data/raw", basis="price")
    monkeypatch.setattr(run, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["run.py"])
    with pytest.raises(SystemExit, match="total_return"):
        run.main()
    assert not list((tmp_path / "output/production").glob("*"))
