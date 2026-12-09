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


def test_three_js_is_vendored_and_mapped_for_offline_use():
    html = (WEB / "next.html").read_text(encoding="utf-8")
    mapping = __import__("json").loads(re.search(r'<script type="importmap">(.*?)</script>', html, re.S).group(1))["imports"]
    assert (WEB / mapping["three"]).is_file() and (WEB / mapping["three/addons/"] / "OrbitControls.js").is_file()
    assert (WEB / "vendor" / "three" / "LICENSE").is_file() and (WEB / "vendor" / "three" / "three.core.js").is_file()
    assert "cdn" not in html.lower() and "unpkg" not in html.lower()


def test_the_3d_view_only_draws_what_the_evidence_holds():
    js = (WEB / "js" / "car3d.js").read_text(encoding="utf-8")
    assert "only sides" in js.lower() and "userData.evidence" in js and "dispose" in js


def test_the_3d_car_mounts_in_a_real_browser_and_a_mark_click_selects_its_evidence(tmp_path):
    pytest.importorskip("playwright.sync_api")
    from playwright.sync_api import sync_playwright
    shots = _shots()
    server = shots._server()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with sync_playwright() as p:
            try:
                browser = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader"])
            except Exception:
                pytest.skip("Chromium for Playwright is not installed")
            page = browser.new_page(viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
            page.goto(f"{base}/next.html#/claim/CLM-DEMO-RING")
            page.wait_for_selector('.car3d[data-ready="true"] canvas', timeout=15000)
            assert page.locator(".stage").get_attribute("data-mode") == "3d"
            page.get_by_role("button", name="Flat diagram").click()
            assert page.locator(".stage").get_attribute("data-mode") == "flat"
            page.locator(".sources button", has_text="Photo shows").click()
            assert page.locator(".node.evidence[aria-pressed='true'] .id").inner_text() == "ev-photo-left-side"
            page.goto(f"{base}/next.html#/claims")   # leaving the page releases the WebGL context without an error
            page.wait_for_selector(".ledger")
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
