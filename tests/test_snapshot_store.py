from pathlib import Path

import duckdb
from test_preflight import snapshot

from diversification_fails.inputs import snapshot_prices


def test_price_snapshot_is_stored_once_per_file_version(tmp_path: Path) -> None:
    snapshot(tmp_path)
    database = tmp_path / "processed/market.duckdb"
    first = snapshot_prices(tmp_path, database)
    assert snapshot_prices(tmp_path, database) == first
    with duckdb.connect(str(database)) as con:
        count, ids = con.execute("select count(*), count(distinct snapshot) from prices").fetchone()
    assert ids == 1 and count == len((tmp_path / "prices.csv").read_text().splitlines()) - 1
