"""Tests for the dark/light mode toggle in the 11ty site."""
import re
from pathlib import Path

SITE_DIR = Path(__file__).resolve().parent.parent / "11ty_site"


def test_tailwind_uses_class_based_dark_variant():
    css = (SITE_DIR / "static" / "input.css").read_text(encoding="utf-8")
    assert "@custom-variant dark (&:where(.dark, .dark *));" in css


def test_theme_toggle_button_in_header():
    template = (SITE_DIR / "index.liquid").read_text(encoding="utf-8")
    header_match = re.search(r"<header[^>]*>(.*?)</header>", template, re.S)
    assert header_match, "Header element with theme toggle not found"
    header = header_match.group(1)
    assert 'id="theme-toggle"' in header
    assert 'data-lucide="sun"' in header
    assert 'data-lucide="moon"' in header


def test_theme_toggle_persists_preference_and_toggles_root_dark_class():
    template = (SITE_DIR / "index.liquid").read_text(encoding="utf-8")
    assert "localStorage.getItem('theme')" in template
    assert "localStorage.setItem('theme'" in template
    assert "document.documentElement.classList.add('dark')" in template
    assert "root.classList.toggle('dark')" in template
    assert ".dark .days-since-chart" in template
