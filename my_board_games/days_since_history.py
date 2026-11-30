"""Back-compute the "average days since last played" metric over time.

For each sample date D, every game in the collection that had been played on or
before D contributes (D - its most recent play on or before D). The average of
those gaps is the value the metric would have shown on day D.

Caveat: collection membership is taken from the *current* collection, so games
that were sold are ignored and games bought later only count from their first
logged play.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd


def get_days_since_history(logged_plays, game_names, start=None, end=None, freq="7D"):
    plays = logged_plays[logged_plays["game_name"].isin(set(game_names))]
    if plays.empty:
        return []
    play_dates = pd.to_datetime(plays["date"]).dt.normalize()
    # Sorted unique play dates per game, for binary search
    per_game = [
        np.sort(d.unique()) for _, d in play_dates.groupby(plays["game_name"])
    ]

    start = pd.Timestamp(start) if start is not None else play_dates.min()
    end = pd.Timestamp(end) if end is not None else pd.Timestamp("today").normalize()
    dates = pd.date_range(start, end, freq=freq)
    if len(dates) == 0 or dates[-1] != end:
        dates = dates.append(pd.DatetimeIndex([end]))

    history = []
    for date in dates:
        gaps = []
        for game_dates in per_game:
            idx = np.searchsorted(game_dates, date.to_datetime64(), side="right")
            if idx:
                gaps.append((date - pd.Timestamp(game_dates[idx - 1])).days)
        if gaps:
            history.append(
                {
                    "date": date.strftime("%Y-%m-%d"),
                    "average_days_since_last_played": sum(gaps) / len(gaps),
                }
            )
    return history


def save_days_since_history(history, path="data/days_since_history.json"):
    Path(path).write_text(json.dumps(history))
