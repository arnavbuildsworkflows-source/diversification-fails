import numpy as np
import pandas as pd
import pytest

from diversification_fails.periods import summarize


def table():
    dates = pd.bdate_range("2019-07-01", periods=500)
    hit = np.zeros(500, dtype=bool)
    hit[[10, 11, 300]] = True
    return pd.DataFrame({"date": dates, "portfolio": "balanced", "model": "hist", "breach": hit})


def test_counts_and_expectations():
    out = summarize(table()).set_index("period")
    assert out.loc["overall", ["days", "expected", "breaches"]].tolist() == [500, 5.0, 3]
    years = out[out.index.str.fullmatch(r"\d{4}")]
    assert years.days.sum() == 500 and years.breaches.sum() == 3
    assert out.loc["crisis_2020", "days"] == len(pd.bdate_range("2020-02-20", "2020-04-30"))
    assert bool(out.loc["crisis_2020", "thin"]) and not bool(out.loc["overall", "thin"])
    assert "crisis_2008" not in out.index
