"""Tests for the player-count menu in the generated 11ty site."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest

SITE_DIR = Path(__file__).resolve().parent.parent / "11ty_site"


@pytest.fixture(scope="module")
def built_site(tmp_path_factory):
    if shutil.which("npx") is None or not (SITE_DIR / "node_modules").exists():
        pytest.skip("Node/11ty not available")
    out = tmp_path_factory.mktemp("site")
    subprocess.run(
        ["npx", "@11ty/eleventy", f"--output={out}", "--quiet"],
        cwd=SITE_DIR,
        check=True,
        capture_output=True,
    )
    return out


def _players_menu(html: str) -> str:
    match = re.search(r"<!-- Players Menu -->(.*?)<!-- End Players Menu -->", html, re.S)
    assert match, "Players menu not found"
    return match.group(1)


def test_all_page_player_buttons_link_to_filtered_normal_page(built_site):
    menu = _players_menu((built_site / "indexall.html").read_text())
    for n in range(1, 9):
        assert re.search(rf'<a[^>]*href="index\.html\?players={n}"[^>]*>\s*P{n}\s*</a>', menu), (
            f"P{n} on the All page should link to index.html?players={n}"
        )
    # In-page filter buttons don't work on the All page (single combined section)
    assert "player-filter-btn" not in menu


def test_normal_page_keeps_in_page_filter_buttons(built_site):
    menu = _players_menu((built_site / "index.html").read_text())
    for n in range(1, 9):
        assert re.search(rf'<button[^>]*player-filter-btn[^>]*data-player-count="{n}"', menu, re.S)
