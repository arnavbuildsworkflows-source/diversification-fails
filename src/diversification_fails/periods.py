import numpy as np
import pandas as pd

from riskcore.validate import christoffersen_independence, conditional_coverage, kupiec

CRISES = {
    "crisis_2008": ("2008-09-01", "2009-03-31"),
    "crisis_2020": ("2020-02-20", "2020-04-30"),
    "crisis_2022": ("2022-01-01", "2022-12-31"),
}
THIN_DAYS = 250


def gap_segments(dates, max_days: int = 10, breaks=()) -> np.ndarray:
    """Segment labels. A long gap or a rejected date in between breaks the transition chain."""
    days = np.asarray(dates, dtype="datetime64[D]")
    cut = np.diff(days).astype(int) > max_days
    rejected = np.sort(np.asarray(breaks, dtype="datetime64[D]"))
    cut |= np.diff(np.searchsorted(rejected, days)) > 0
    return np.concatenate([[0], np.cumsum(cut)])


def _row(period: str, hits: pd.Series, breaks) -> dict:
    segments = gap_segments(hits.index, breaks=breaks)
    tests = (
        kupiec(hits),
        christoffersen_independence(hits, segments),
        conditional_coverage(hits, segments=segments),
    )
    return {
        "period": period,
        "days": len(hits),
        "expected": len(hits) / 100,
        "breaches": int(hits.sum()),
        "rate": float(hits.mean()),
        "kupiec_p": tests[0].p_value,
        "independence_p": tests[1].p_value,
        "combined_p": tests[2].p_value,
        "thin": len(hits) < THIN_DAYS,
    }


def summarize(backtest: pd.DataFrame, breaks=()) -> pd.DataFrame:
    """Overall, by year and by crisis. Crisis and year rows overlap: never add them."""
    rows = []
    for (portfolio, model), group in backtest.groupby(["portfolio", "model"], sort=False):
        hits = group.set_index("date")["breach"].sort_index()
        slices = [("overall", hits)]
        slices += [(str(year), part) for year, part in hits.groupby(hits.index.year)]
        slices += [(name, hits[start:end]) for name, (start, end) in CRISES.items()]
        rows += [
            {"portfolio": portfolio, "model": model} | _row(name, part, breaks)
            for name, part in slices
            if len(part)
        ]
    return pd.DataFrame(rows)
