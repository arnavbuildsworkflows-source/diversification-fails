"""What the sample covers: history before each crisis, rejected dates and window spans."""

import pandas as pd

from diversification_fails.periods import CRISES


def coverage(index: pd.DatetimeIndex, rejected: pd.DataFrame, window: int) -> dict[str, dict]:
    """A window span is the calendar days from the first to the last return date of a window."""
    spans = pd.Series(
        [(index[i - 1] - index[i - window]).days for i in range(window, len(index))],
        index=index[window:], dtype="float64",
    )
    periods = {"overall": (None, None), **CRISES}
    report = {}
    for name, (start, end) in periods.items():
        days = index.to_series()[start:end]
        lost = rejected.set_index("date").sort_index()[start:end]
        series = lost.missing.astype(str).str.split(", ").explode().value_counts()
        longest = spans[start:end].max()
        report[name] = {
            "days": len(days),
            "prior_returns": int((index < start).sum()) if start else 0,
            "rejected": len(lost),
            "missing_series": {k: int(v) for k, v in series.items()},
            "longest_window_days": None if pd.isna(longest) else int(longest),
        }
    return report
