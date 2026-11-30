import pandas as pd
import pytest

from my_board_games.days_since_history import get_days_since_history


def _plays(rows):
    return pd.DataFrame(rows, columns=["date", "game_name"])


def test_single_game_average_is_gap_since_its_last_play():
    plays = _plays([("2024-01-01", "A")])
    history = get_days_since_history(
        plays, ["A"], start="2024-01-01", end="2024-01-11", freq="5D"
    )
    assert history == [
        {"date": "2024-01-01", "average_days_since_last_played": 0.0},
        {"date": "2024-01-06", "average_days_since_last_played": 5.0},
        {"date": "2024-01-11", "average_days_since_last_played": 10.0},
    ]


def test_uses_most_recent_play_on_or_before_each_date():
    plays = _plays([("2024-01-01", "A"), ("2024-01-08", "A")])
    history = get_days_since_history(
        plays, ["A"], start="2024-01-07", end="2024-01-09", freq="D"
    )
    assert [h["average_days_since_last_played"] for h in history] == [6.0, 0.0, 1.0]


def test_games_only_count_once_they_have_been_played():
    plays = _plays([("2024-01-01", "A"), ("2024-01-05", "B")])
    history = get_days_since_history(
        plays, ["A", "B"], start="2024-01-03", end="2024-01-07", freq="2D"
    )
    # Jan 3: only A (2). Jan 5: A=4, B=0 -> 2. Jan 7: A=6, B=2 -> 4.
    assert [h["average_days_since_last_played"] for h in history] == [2.0, 2.0, 4.0]


def test_ignores_plays_of_games_not_in_collection():
    plays = _plays([("2024-01-01", "A"), ("2024-01-03", "Sold")])
    history = get_days_since_history(
        plays, ["A"], start="2024-01-03", end="2024-01-03", freq="D"
    )
    assert history[0]["average_days_since_last_played"] == 2.0


def test_last_point_matches_current_metric_for_today():
    plays = _plays([("2024-01-01", "A"), ("2024-03-01", "B"), ("2024-02-01", "A")])
    end = "2024-06-01"
    history = get_days_since_history(plays, ["A", "B", "C"], end=end, freq="7D")
    today = pd.Timestamp(end)
    expected = ((today - pd.Timestamp("2024-02-01")).days
                + (today - pd.Timestamp("2024-03-01")).days) / 2
    assert history[-1] == {"date": end, "average_days_since_last_played": expected}


def test_default_start_is_first_play():
    plays = _plays([("2024-01-10", "A"), ("2024-01-01", "B")])
    history = get_days_since_history(plays, ["A", "B"], end="2024-01-20", freq="7D")
    assert history[0]["date"] == "2024-01-01"


def test_empty_plays_returns_empty_history():
    assert get_days_since_history(_plays([]), ["A"], end="2024-01-01") == []
