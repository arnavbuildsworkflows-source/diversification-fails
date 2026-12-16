"""Joint trading calendar: every weekday that is not a declared closure.

A return is valid only between two consecutive complete sessions. Anything else is
recorded and rejected, so a move over several sessions is never scored as one day.
"""

import pandas as pd


def complete_sessions(
    wide: pd.DataFrame, closures: pd.DatetimeIndex, end: pd.Timestamp
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return the complete sessions and the rejected return dates with the reason."""
    start = max(wide[c].first_valid_index() for c in wide.columns)  # all series exist
    expected = pd.bdate_range(start, end).difference(closures)
    quoted = wide.drop(columns="yield_percent").loc[start:end].dropna()
    unexpected = quoted.index.difference(expected)
    if len(unexpected):
        raise ValueError(
            f"complete quotes on a closure or weekend: {unexpected[0]:%Y-%m-%d}"
        )
    sessions = wide.reindex(expected)
    complete = sessions.notna().all(axis=1)
    rows = []
    for i in range(1, len(sessions)):
        if complete.iloc[i] and complete.iloc[i - 1]:
            continue
        gaps = sessions.columns[sessions.iloc[i].isna()]
        rows.append((expected[i], ", ".join(gaps) or "previous session"))
    rejected = pd.DataFrame(rows, columns=["date", "missing"])
    rejected["date"] = pd.to_datetime(rejected.date)
    return sessions[complete], rejected
