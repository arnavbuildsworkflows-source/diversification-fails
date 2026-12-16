import duckdb
import pandas as pd
import pytest

from riskcore.data import store_prices


def frame(price=1.0):
    return pd.DataFrame({"date": pd.to_datetime(["2020-01-02", "2020-01-03"]), "series": "a",
                         "price": [price, 2.0], "currency": "CAD"})


def test_loading_twice_does_not_duplicate_and_changes_are_refused():
    con = duckdb.connect()
    store_prices(con, frame(), "s1")
    store_prices(con, frame(), "s1")
    assert con.execute("select count(*) from prices").fetchone() == (2,)
    with pytest.raises(ValueError, match="changed"):
        store_prices(con, frame(1.5), "s1")
    assert con.execute("select min(price) from prices").fetchone() == (1.0,)


def test_a_new_snapshot_keeps_both_versions():
    con = duckdb.connect()
    store_prices(con, frame(), "s1")
    store_prices(con, frame(1.5), "s2")
    assert con.execute("select count(*) from prices").fetchone() == (4,)
