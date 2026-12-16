import math

import pandas as pd
import pytest

from riskcore.data import align, log_returns, read_prices, to_cad


def csv(tmp_path, rows):
    path = tmp_path / "p.csv"
    path.write_text("date,series,price,currency\n" + "\n".join(rows) + "\n")
    return path


def test_reads_sorted(tmp_path):
    frame = read_prices(csv(tmp_path, ["2020-01-03,a,110,CAD", "2020-01-02,a,100,CAD"]))
    assert frame.price.tolist() == [100, 110]


@pytest.mark.parametrize(
    "rows, message",
    [
        (["2020-01-02,a,1,CAD"] * 2, "duplicate"),
        (["2020-01-02,a,0,CAD"], "positive"),
        (["2020-01-02,a,,CAD"], "missing"),
    ],
)
def test_bad_rows_refused(tmp_path, rows, message):
    with pytest.raises(ValueError, match=message):
        read_prices(csv(tmp_path, rows))


def wide(**columns):
    index = pd.to_datetime(["2020-01-02", "2020-01-03", "2020-01-06"])
    return pd.DataFrame(columns, index=index)


def test_align_drops_and_lists_incomplete_dates():
    kept, dropped = align(wide(a=[1, 2, 3], b=[1, None, 3]))
    assert kept.index.day.tolist() == [2, 6] and dropped.day.tolist() == [3]


def test_cad_conversion_by_hand():
    prices = wide(us=[100, 110, 120], ca=[100, 100, 100]).astype(float)
    fx = wide(x=[1.30, 1.25, 1.0]).x
    out = to_cad(prices, fx, usd_columns=["us"])
    assert out.us.tolist() == pytest.approx([130, 137.5, 120])
    assert out.ca.tolist() == [100, 100, 100]


def test_missing_fx_refused():
    with pytest.raises(ValueError, match="FX"):
        to_cad(wide(us=[1, 1, 1]), wide(x=[1.3, None, 1.3]).x, usd_columns=["us"])


def test_log_returns():
    out = log_returns(wide(a=[100.0, 110.0, 99.0]))
    assert out.a.tolist() == pytest.approx([math.log(1.1), math.log(0.9)])
    assert len(out) == 2


def test_returns_refuse_gaps():
    with pytest.raises(ValueError, match="missing"):
        log_returns(wide(a=[100.0, None, 99.0]))
