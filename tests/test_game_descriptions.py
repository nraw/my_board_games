"""Tests for the BGG descriptions shown in the game details modal."""
import json
import xml.etree.ElementTree as ET

import pandas as pd
import pytest

from my_board_games.bgg_api import BGGClient
from my_board_games.get_suggested_players import get_suggested_players
from my_board_games.save_game_descriptions import save_game_descriptions


def _parse(description_xml):
    item = ET.fromstring(
        f'<item id="1"><name type="primary" value="Catan"/>{description_xml}</item>'
    )
    client = BGGClient.__new__(BGGClient)  # skip __init__, which logs in to BGG
    return client._parse_game_data(item).data()["description"]


def test_description_entities_are_decoded():
    # BGG double-escapes, so entities survive XML parsing
    xml = "<description>Trade &amp;amp; build.&amp;#10;&amp;#10;It&amp;rsquo;s fun. </description>"
    assert _parse(xml) == "Trade & build.\n\nIt’s fun."


@pytest.mark.parametrize("xml", ["", "<description/>"])
def test_missing_description_is_empty(xml):
    assert _parse(xml) == ""


def test_descriptions_are_saved_by_game_id(tmp_path):
    games = pd.DataFrame({"id": [1, 2], "description": ["One", "Zwölf"]})
    path = tmp_path / "game_descriptions.json"
    save_game_descriptions(games, path)
    assert json.loads(path.read_text()) == {"1": "One", "2": "Zwölf"}


def test_descriptions_are_not_repeated_per_player_count(tmp_path, monkeypatch):
    (tmp_path / "data").mkdir()
    monkeypatch.chdir(tmp_path)
    votes = {"best_rating": 2, "recommended_rating": 1, "not_recommended_rating": 0}
    games = pd.DataFrame(
        [
            {
                "id": 1,
                "name": "Catan",
                "description": "Long text",
                "average_rating": 7.0,
                "playingtime": 60,
                "suggested_players": {"results": {"3": votes, "4": votes}},
            }
        ]
    )
    get_suggested_players(games)
    rows = json.loads((tmp_path / "data" / "suggested_players.json").read_text())
    assert len(rows) == 2
    assert all("description" not in row for row in rows)
