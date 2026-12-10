"""Record the short demo GIF of the README: landing story, the fraud-ring claim, the Attack lab (needs Playwright, dev-only).

    python scripts/record_demo_gif.py            # writes docs/demo.gif (kept under 8 MB)

Starts the local server, drives headless Chromium with scripted scrolls and clicks, takes screenshots and joins them into
one GIF with Pillow (no ffmpeg). Frames are 880 px wide with a small palette so the file stays small.
"""
from __future__ import annotations

import argparse
import importlib.util
import io
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "demo.gif"
LIMIT = 8_000_000
VIEW = (1280, 760)
WIDTH = 880


def _server():
    spec = importlib.util.spec_from_file_location("serve_web", ROOT / "scripts" / "serve_web.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    server = module.make_server(0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def frames(base: str) -> list[tuple[bytes, int]]:
    """`(PNG bytes, milliseconds shown)` for every step of the tour."""
    from playwright.sync_api import sync_playwright

    shots: list[tuple[bytes, int]] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        page = browser.new_context(viewport={"width": VIEW[0], "height": VIEW[1]}, reduced_motion="no-preference").new_page()

        def snap(ms: int, wait: int = 400) -> None:
            page.wait_for_timeout(wait)
            shots.append((page.screenshot(), ms))

        page.goto(f"{base}/index.html#/")                       # 1. landing story
        page.wait_for_selector("#landing .s-hero", timeout=30000)
        snap(1500, 2500)
        height = page.evaluate("document.documentElement.scrollHeight - innerHeight")
        for step in range(1, 9):
            page.evaluate(f"window.scrollTo(0, {int(height * step / 9)})")
            snap(900, 900)
        page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
        snap(1400, 900)
        page.goto(f"{base}/index.html#/claim/CLM-DEMO-RING")    # 2. the fraud-ring claim
        page.wait_for_selector(".stage-canvas canvas", timeout=30000)
        snap(2200, 2500)
        page.evaluate("window.scrollTo(0, 650)")
        snap(1800, 600)
        page.goto(f"{base}/index.html#/rings")
        page.wait_for_selector("canvas", timeout=30000)
        snap(1800, 2500)
        page.goto(f"{base}/index.html#/attack")                 # 3. the Attack lab
        page.wait_for_selector(".attack-result table", timeout=30000)
        snap(1500, 800)
        page.get_by_role("radio").nth(2).click()
        page.get_by_role("button", name="Run attack").click()
        page.wait_for_selector(".attack-result table")
        snap(2200, 900)
        browser.close()
    return shots


def to_gif(shots: list[tuple[bytes, int]], out: Path, colors: int) -> int:
    """Join the screenshots into a GIF with a shared adaptive palette; return the size in bytes."""
    from PIL import Image

    images = []
    for png, _ in shots:
        image = Image.open(io.BytesIO(png)).convert("RGB")
        images.append(image.resize((WIDTH, round(image.height * WIDTH / image.width)), Image.LANCZOS))
    images = [im.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for im in images]
    images[0].save(out, save_all=True, append_images=images[1:], duration=[ms for _, ms in shots], loop=0, optimize=True, disposal=1)
    return out.stat().st_size


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    server = _server()
    try:
        shots = frames(f"http://127.0.0.1:{server.server_address[1]}")
    finally:
        server.shutdown()
        server.server_close()
    for colors in (128, 96, 64, 48):
        size = to_gif(shots, args.out, colors)
        print(f"{len(shots)} frames, {colors} colours: {size / 1e6:.1f} MB")
        if size < LIMIT:
            return 0
    print("GIF still above 8 MB: record fewer frames", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
