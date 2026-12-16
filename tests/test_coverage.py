import pandas as pd

from diversification_fails.coverage import coverage

NO_REJECTED = pd.DataFrame({"date": pd.to_datetime([]), "missing": []})


def test_counts_prior_returns_span_and_rejections_by_crisis() -> None:
    dates = pd.bdate_range("2019-01-01", "2020-04-30")
    gap = pd.bdate_range("2019-06-03", "2019-07-31")  # hole inside later windows
    rejected = pd.DataFrame(
        {"date": pd.to_datetime(["2020-03-02", "2018-01-02"]), "missing": ["gold", "reit"]}
    )
    index = dates.difference(gap)
    report = coverage(index, rejected, window=250)
    crisis = report["crisis_2020"]
    assert crisis["prior_returns"] == (index < "2020-02-20").sum()
    assert crisis["rejected"] == 1 and crisis["missing_series"] == {"gold": 1}
    first = index.searchsorted(pd.Timestamp("2020-02-20"))
    assert crisis["longest_window_days"] >= (index[first - 1] - index[first - 250]).days
    assert report["overall"]["rejected"] == 2


def test_uncovered_crisis_has_no_window() -> None:
    report = coverage(pd.bdate_range("2019-01-01", periods=10), NO_REJECTED, window=250)
    assert report["crisis_2022"]["days"] == 0
    assert report["crisis_2022"]["longest_window_days"] is None
