import pandas as pd
import pytest

from diversification_fails.boc import download


def payload(series, rows):
    return {"observations": [{"d": d, series: {"v": v}} for d, v in rows]}


FAKE = {
    "IEXE0101": payload("IEXE0101", [("2016-12-30", "1.34"), ("2017-01-03", "9.99")]),
    "FXUSDCAD": payload("FXUSDCAD", [("2017-01-03", "1.3435")]),
    "V80691344": payload("V80691344", [("2017-01-04", "0.48")]),
}


def test_splices_at_2017_and_records_checksums(tmp_path):
    sums = download(tmp_path, FAKE.__getitem__)
    fx = pd.read_csv(tmp_path / "usdcad.csv")
    assert fx.date.tolist() == ["2016-12-30", "2017-01-03"] and fx.usdcad.tolist() == [1.34, 1.3435]
    assert pd.read_csv(tmp_path / "tbill.csv").yield_percent.tolist() == [0.48]
    assert set(sums) == {"usdcad.csv", "tbill.csv"}


@pytest.mark.parametrize("broken", [OSError("timeout"), {"message": "bad series"}])
def test_failure_leaves_no_output(tmp_path, broken):
    def fetch(series):
        if series == "V80691344":
            if isinstance(broken, Exception):
                raise broken
            return broken
        return FAKE[series]

    with pytest.raises((OSError, ValueError)):
        download(tmp_path, fetch)
    assert list(tmp_path.iterdir()) == []
