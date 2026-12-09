"""The new web front-end (web/js, web/css, next.html): static rules, and a real browser run when Playwright is installed."""
import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
SOURCES = sorted([*(WEB / "js").glob("*.js"), *(WEB / "css").glob("*.css"), WEB / "next.html"])
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿⭐⬆↔-↪⌀-⏿]")


def test_no_emoji_and_no_html_injection_in_the_new_front_end():
    assert SOURCES
    for path in SOURCES:
        text = path.read_text(encoding="utf-8")
        assert not EMOJI.search(text), f"emoji or pictograph in {path.name}"
        if path.suffix == ".js":
            assert "innerHTML" not in text and "insertAdjacentHTML" not in text and "eval(" not in text, path.name


def test_every_file_the_new_page_loads_exists_and_nothing_comes_from_the_network():
    html = (WEB / "next.html").read_text(encoding="utf-8")
    for ref in re.findall(r'(?:src|href)="([^"#:]+)"', html):
        if not ref.startswith("index.html"):
            assert (WEB / ref).is_file(), ref
    for path in SOURCES:
        assert not re.search(r"https?://(?!www\.w3\.org|localhost)", path.read_text(encoding="utf-8")), f"remote URL in {path.name}"
    for path in (WEB / "js").glob("*.js"):
        for ref in re.findall(r'from "(\./[^"]+)"', path.read_text(encoding="utf-8")):
            assert (path.parent / ref).is_file(), f"{path.name} imports {ref}"
    css = "".join(p.read_text(encoding="utf-8") for p in (WEB / "css").glob("*.css"))
    for font in re.findall(r'url\("\.\./([^"]+)"\)', css):
        assert (WEB / font).is_file(), font


def test_opening_from_disk_shows_a_clear_banner_with_the_command():
    html = (WEB / "next.html").read_text(encoding="utf-8")
    assert 'location.protocol === "file:"' in html and "python scripts/serve_web.py" in html and 'role="alert"' in html


def test_legacy_demo_files_are_untouched():
    assert (WEB / "app.js").is_file() and (WEB / "styles.css").is_file()  # Marwa's version stays reachable


def _shots():
    spec = importlib.util.spec_from_file_location("ui_screenshots", ROOT / "scripts" / "ui_screenshots.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def browser_run(tmp_path_factory):
    pytest.importorskip("playwright.sync_api")
    try:
        return _shots().capture("next.html", ["#/claims", "#/claim/CLM-DEMO-RING"], "t", tmp_path_factory.mktemp("shots"), ["desktop"])
    except Exception as exc:  # no browser installed on this machine
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Chromium for Playwright is not installed")
        raise


def test_pages_load_in_a_real_browser_without_errors(browser_run):
    files, problems = browser_run
    assert len(files) == 2 and all(f.stat().st_size > 20_000 for f in files)
    assert problems == []
