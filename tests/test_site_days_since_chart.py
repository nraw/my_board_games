"""Tests for the 'average days since last played' history chart in the 11ty site."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

SITE_DIR = Path(__file__).resolve().parent.parent / "11ty_site"

HISTORY = [
    {"date": "2024-01-01", "average_days_since_last_played": 0.0},
    {"date": "2024-01-08", "average_days_since_last_played": 7.5},
]


def _build(tmp_path, history):
    if shutil.which("npx") is None or not (SITE_DIR / "node_modules").exists():
        pytest.skip("Node/11ty not available")
    site = tmp_path / "site_src"
    shutil.copytree(SITE_DIR, site, ignore=shutil.ignore_patterns("node_modules", "_site"))
    (site / "node_modules").symlink_to(SITE_DIR / "node_modules")
    history_file = site / "_data" / "days_since_history.json"
    if history is None:
        history_file.unlink(missing_ok=True)
    else:
        history_file.write_text(json.dumps(history))
    out = tmp_path / "out"
    subprocess.run(
        ["npx", "@11ty/eleventy", f"--output={out}", "--quiet"],
        cwd=site,
        check=True,
        capture_output=True,
    )
    return (out / "index.html").read_text()


def test_chart_embeds_history_data(tmp_path):
    html = _build(tmp_path, HISTORY)
    assert 'id="days-since-chart"' in html
    match = re.search(
        r'<script id="days-since-data" type="application/json">(.*?)</script>', html, re.S
    )
    assert match, "history data script not found"
    assert json.loads(match.group(1)) == HISTORY


def test_chart_hidden_without_history(tmp_path):
    html = _build(tmp_path, None)
    assert 'id="days-since-chart"' not in html
