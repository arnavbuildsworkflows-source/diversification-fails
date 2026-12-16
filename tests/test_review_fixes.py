import numpy as np
import pandas as pd
import pytest

from diversification_fails.inputs import load_inputs
from diversification_fails.periods import gap_segments, summarize
from riskcore.validate import auc, christoffersen_independence, kupiec, ks


@pytest.mark.parametrize("y, score", [([1, 0], [np.nan, 0.1]), ([1, 0, 1], [0.1, 0.2]), ([np.nan, 0], [0.1, 0.2])])
def test_ranking_refuses_bad_input(y, score):
    for metric in (auc, ks):
        with pytest.raises(ValueError):
            metric(y, score)


@pytest.mark.parametrize("breaches", [[0, np.nan, 1], [0, 2, 1], [None, True]])
def test_backtests_refuse_non_boolean_breaches(breaches):
    for test in (kupiec, christoffersen_independence):
        with pytest.raises(ValueError):
            test(breaches)


def test_series_with_mixed_currency_refused(tmp_path):
    names = ["ca_equity", "us_equity", "gov_bonds", "gold", "reit"]
    rows = [f"2020-01-0{d},{s},100,{'USD' if (s, d) == ('gold', 3) else 'CAD'}" for d in (2, 3) for s in names]
    (tmp_path / "prices.csv").write_text("date,series,price,currency\n" + "\n".join(rows))
    (tmp_path / "usdcad.csv").write_text("date,usdcad\n2020-01-02,1.3\n2020-01-03,1.3\n")
    (tmp_path / "tbill.csv").write_text("date,yield_percent\n2020-01-02,1\n")
    with pytest.raises(ValueError, match="one currency"):
        load_inputs(tmp_path)


def test_dates_before_every_series_exists_are_not_counted_as_excluded(tmp_path):
    names = ["ca_equity", "us_equity", "gov_bonds", "gold", "reit"]
    rows = [f"2020-01-0{d},{s},100,CAD" for d in (2, 3, 6) for s in names if not (s == "reit" and d == 2)]
    (tmp_path / "prices.csv").write_text("date,series,price,currency\n" + "\n".join(rows))
    (tmp_path / "usdcad.csv").write_text("date,usdcad\n2019-01-02,1.3\n" + "".join(f"2020-01-0{d},1.3\n" for d in (2, 3, 6)))
    (tmp_path / "tbill.csv").write_text("date,yield_percent\n2020-01-02,1\n")
    assert load_inputs(tmp_path).excluded_dates == 0


def test_long_date_gap_breaks_the_transition_chain():
    dates = pd.to_datetime(["2020-01-02", "2020-01-03", "2020-03-02", "2020-03-03"])
    assert gap_segments(dates).tolist() == [0, 0, 1, 1]
    table = pd.DataFrame({"date": dates, "portfolio": "p", "model": "m", "breach": [False, False, True, True]})
    out = summarize(table).set_index("period")
    # only 0->0 and 1->1 remain: LR = 4 ln 2, p = erfc(sqrt(LR/2))
    assert out.loc["overall", "independence_p"] == pytest.approx(0.09588, abs=1e-4)
