"""Tests for the game details modal in the generated 11ty site."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

SITE_DIR = Path(__file__).resolve().parent.parent / "11ty_site"

GAME = {
    "id": 13,
    "name": "Catan",
    "players": 3,
    "minplayers": 3,
    "maxplayers": 4,
    "is_best_player": True,
    "playingtime": 60,
    "numplays": 2,
    "rating": 8,
    "days_since_last_played": 10,
    "url": "https://boardgamegeek.com/boardgame/13",
    "thumbnail": None,
    "marketplace_price": None,
    "stats": {"average": 7.1, "averageweight": 2.3, "owned": 5},
}
DESCRIPTIONS = {"13": 'Trade & build.\n\n<b>"Settle"</b>'}


def _build(tmp_path, descriptions):
    if shutil.which("npx") is None or not (SITE_DIR / "node_modules").exists():
        pytest.skip("Node/11ty not available")
    site = tmp_path / "site_src"
    shutil.copytree(SITE_DIR, site, ignore=shutil.ignore_patterns("node_modules", "_site"))
    (site / "node_modules").symlink_to(SITE_DIR / "node_modules")
    (site / "_data" / "suggested_players.json").write_text(json.dumps([GAME]))
    descriptions_file = site / "_data" / "game_descriptions.json"
    descriptions_file.unlink(missing_ok=True)
    if descriptions is not None:
        descriptions_file.write_text(json.dumps(descriptions))
    out = tmp_path / "out"
    subprocess.run(
        ["npx", "@11ty/eleventy", f"--output={out}", "--quiet", "--pathprefix=/games/"],
        cwd=site,
        check=True,
        capture_output=True,
    )
    return out


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    return _build(tmp_path_factory.mktemp("modal"), DESCRIPTIONS)


def test_descriptions_are_published_as_json(site):
    assert json.loads((site / "game_descriptions.json").read_text()) == DESCRIPTIONS


def test_descriptions_default_to_empty_without_data(tmp_path):
    out = _build(tmp_path, None)
    assert json.loads((out / "game_descriptions.json").read_text()) == {}


@pytest.mark.parametrize("page", ["index.html", "indexall.html"])
def test_page_loads_descriptions_lazily_under_path_prefix(site, page):
    html = (site / page).read_text()
    assert 'fetch("/games/game_descriptions.json")' in html
    assert "Trade & build" not in html


def test_cards_open_modal_but_keep_bgg_link_as_fallback(site):
    html = (site / "index.html").read_text()
    card = re.search(r'<a class="[^"]*game-card[^"]*"[^>]*>', html, re.S).group(0)
    assert f'href="{GAME["url"]}"' in card
    assert 'data-id="13"' in card
    assert 'data-minplayers="3"' in card
    assert 'data-maxplayers="4"' in card
    assert "Temporarily disabled" not in html


def test_modal_is_an_accessible_dialog(site):
    html = (site / "index.html").read_text()
    modal = re.search(r'<div id="game-modal"[^>]*>', html).group(0)
    assert 'role="dialog"' in modal
    assert 'aria-modal="true"' in modal
    assert 'aria-labelledby="modal-title"' in modal
    assert 'id="modal-description"' in html
