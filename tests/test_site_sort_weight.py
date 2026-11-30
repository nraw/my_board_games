"""Tests for the weight (BGG complexity) sort option in the generated 11ty site."""
import json
import re

from tests.test_site_player_buttons import built_site  # noqa: F401  (fixture)


def _sort_attributes(html: str) -> list:
    match = re.search(r"const attributes = (\[.*?\]);", html)
    assert match, "Sort attributes array not found"
    return json.loads(match.group(1).replace("'", '"'))


def test_weight_is_a_sort_option(built_site):
    attrs = _sort_attributes((built_site / "index.html").read_text())
    assert "weight" in attrs


def test_existing_sort_indices_are_unchanged(built_site):
    # Shared URLs use ?sort=<index>, so new options must be appended.
    attrs = _sort_attributes((built_site / "index.html").read_text())
    assert attrs[:9] == ['days', 'numplays', 'name', 'rating', 'average',
                         'owned', 'size', 'playingtime', 'marketplace']


def test_game_cards_expose_weight_data(built_site):
    html = (built_site / "index.html").read_text()
    cards = re.findall(r'<a class="[^"]*game-card[^"]*"[^>]*>', html, re.S)
    assert cards
    for card in cards:
        weight = re.search(r'data-weight="([^"]*)"', card)
        avg = re.search(r'data-averageweight="([^"]*)"', card)
        assert weight, "Game cards should have a data-weight attribute"
        assert weight.group(1) == avg.group(1)
