"""Screenshots of the web front-end for self-checking and for the report (needs Playwright, a dev-only tool).

    python scripts/ui_screenshots.py --prefix step1 --page next.html

Starts the local server, opens each route in headless Chromium at desktop and phone size, saves PNGs to
`docs/report/ui/`, and fails when a page logs a console error, a request fails, or anything leaves localhost.
Install once:  pip install -r requirements-dev.txt  &&  python -m playwright install chromium
"""
from __future__ import annotations

import argparse
import importlib.util
import sys
import threading
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "report" / "ui"
SIZES = {"desktop": (1440, 900), "phone": (390, 844)}
DEFAULT_ROUTES = ["#/claims", "#/claim/CLM-DEMO-RING", "#/claim/CLM-SYN-003"]


def _server():
    spec = importlib.util.spec_from_file_location("serve_web", ROOT / "scripts" / "serve_web.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    server = module.make_server(0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def _name(prefix: str, route: str, size: str) -> str:
    slug = route.strip("#/").replace("/", "-") or "home"
    return f"{prefix}-{slug}-{size}.png"


def capture(page_file: str, routes: list[str], prefix: str, out: Path = OUT, sizes: Optional[list[str]] = None, wait_ms: int = 1500) -> tuple[list[Path], list[str]]:
    """Take the screenshots; returns (files written, problems found)."""
    from playwright.sync_api import sync_playwright

    out.mkdir(parents=True, exist_ok=True)
    server = _server()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    written: list[Path] = []
    problems: list[str] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
            for size in sizes or list(SIZES):
                width, height = SIZES[size]
                context = browser.new_context(viewport={"width": width, "height": height}, reduced_motion="no-preference")
                page = context.new_page()
                # a software GL driver (SwiftShader) warns about reading pixels back for the screenshot: not a page problem
                page.on("console", lambda m: problems.append(f"console {m.type}: {m.text}")
                        if m.type in ("error", "warning") and "GL Driver Message" not in m.text else None)
                page.on("pageerror", lambda e: problems.append(f"page error: {e}"))
                page.on("requestfailed", lambda r: problems.append(f"request failed: {r.url}") if not r.url.startswith("blob:") else None)
                page.on("request", lambda r: problems.append(f"external request: {r.url}") if not r.url.startswith((base, "data:", "blob:")) else None)
                for route in routes:
                    page.goto(f"{base}/{page_file}{route}")
                    page.wait_for_load_state("networkidle")
                    page.wait_for_timeout(wait_ms)  # the trail draws itself once
                    path = out / _name(prefix, route, size)
                    page.screenshot(path=str(path), full_page=True)
                    written.append(path)
                context.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    return written, problems


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Screenshots of the web front-end.")
    parser.add_argument("--page", default="index.html")
    parser.add_argument("--prefix", default="ui")
    parser.add_argument("--route", action="append", help="route to capture (repeatable); default: the main pages")
    parser.add_argument("--size", action="append", choices=list(SIZES))
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--wait", type=int, default=1500, help="milliseconds to wait after a page loads (animations)")
    args = parser.parse_args(argv)
    try:
        files, problems = capture(args.page, args.route or DEFAULT_ROUTES, args.prefix, args.out, args.size, args.wait)
    except ImportError:
        print("error: Playwright is not installed. Run: pip install -r requirements-dev.txt && python -m playwright install chromium", file=sys.stderr)
        return 2
    for f in files:
        print(f)
    for problem in problems:
        print("PROBLEM", problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
