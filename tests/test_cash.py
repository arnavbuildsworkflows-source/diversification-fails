import math

import pandas as pd
import pytest

from riskcore.data import cash_returns


def quotes(values):
    return pd.Series(values, index=pd.to_datetime(["2020-01-02", "2020-01-03", "2020-01-06"]))


def test_accrues_previous_quote_over_calendar_days():
    out = cash_returns(quotes([5.0, 3.65, 9.0]))
    assert out.tolist() == pytest.approx([math.log(1 + 0.05 / 365), math.log(1 + 0.0365 * 3 / 365)])


def test_zero_yield_is_zero_return():
    assert cash_returns(quotes([0.0, 0.0, 0.0])).tolist() == [0.0, 0.0]


def test_missing_quote_refused():
    with pytest.raises(ValueError):
        cash_returns(quotes([1.0, None, 1.0]))
