"""Serve the VeriClaim web front-end (`web/`) on this computer only.

    python scripts/serve_web.py            # then open http://localhost:8000
    python scripts/serve_web.py --port 8010 --open

Static files only, from the `web/` folder; the server listens on 127.0.0.1 (never on the network) and refuses
anything outside `web/`. Plain `python -m http.server 8000 --directory web` serves the same pages. No dependency.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import sys
import threading
import webbrowser
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
HOST = "127.0.0.1"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    """Static handler: correct types for ES modules and WAV, no request log noise."""

    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".mjs": "text/javascript",
                      ".svg": "image/svg+xml", ".wav": "audio/wav", ".woff2": "font/woff2", ".json": "application/json"}

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        pass


def make_server(port: int = 8000, directory: Path = WEB) -> http.server.ThreadingHTTPServer:
    """A server on 127.0.0.1 for `directory` (port 0 picks a free port)."""
    handler = functools.partial(QuietHandler, directory=str(directory))
    return http.server.ThreadingHTTPServer((HOST, port), handler)


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Serve the VeriClaim web front-end on this computer.")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--open", action="store_true", help="open the page in the default browser")
    args = parser.parse_args(argv)
    try:
        server = make_server(args.port)
    except OSError as exc:
        print(f"error: cannot listen on port {args.port} ({exc.strerror}). Try --port {args.port + 1}.", file=sys.stderr)
        return 2
    url = f"http://localhost:{server.server_address[1]}"
    print(f"VeriClaim web front-end on {url} (this computer only). Press Ctrl+C to stop.")
    if args.open:
        threading.Timer(0.5, webbrowser.open, args=(url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("stopped")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
