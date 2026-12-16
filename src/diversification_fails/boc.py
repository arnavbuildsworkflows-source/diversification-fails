"""Bank of Canada Valet adapter for FX and 3-month bill yields (docs/data_sources.md)."""

import hashlib
import json
from collections.abc import Callable
from pathlib import Path
from urllib.request import urlopen

import pandas as pd

URL = "https://www.bankofcanada.ca/valet/observations/{}/json"
NOON, DAILY, BILL = "IEXE0101", "FXUSDCAD", "V80691344"
SPLICE = "2017-01-01"


def fetch_json(series: str) -> dict:
    with urlopen(URL.format(series), timeout=30) as response:
        return json.load(response)


def _parse(payload: dict, series: str) -> pd.Series:
    rows = [(o["d"], float(o[series]["v"])) for o in payload.get("observations", [])
            if o.get(series, {}).get("v")]
    if not rows:
        raise ValueError(f"no observations for {series}: {payload.get('message', '')}")
    return pd.Series(dict(rows)).sort_index()


def download(folder: Path, fetch: Callable[[str], dict] = fetch_json) -> dict[str, str]:
    """Fetch everything before writing anything; return SHA-256 per file."""
    data = {name: _parse(fetch(name), name) for name in (NOON, DAILY, BILL)}
    noon, daily = data[NOON], data[DAILY]
    fx = pd.concat([noon[noon.index < SPLICE], daily[daily.index >= SPLICE]])
    folder.mkdir(parents=True, exist_ok=True)
    checksums = {}
    for name, series, column in (("usdcad.csv", fx, "usdcad"), ("tbill.csv", data[BILL], "yield_percent")):
        series.rename(column).rename_axis("date").to_csv(folder / name)
        checksums[name] = hashlib.sha256((folder / name).read_bytes()).hexdigest()
    return checksums
