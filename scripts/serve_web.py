"""Serve the VeriClaim web front-end (`web/`) on this computer only.

    python scripts/serve_web.py            # then open http://localhost:8000
    python scripts/serve_web.py --port 8010 --open

Static files from the `web/` folder, plus one endpoint for the Attack lab: `POST /api/attack` with
`{"attack": <one of the 12 names in scripts/attack.py>, "claim": <a dev claim id>}`. It runs the real pipeline on a
perturbed copy of that claim in a temporary folder (never in data/) and returns the verdicts. The server listens on
127.0.0.1 only, accepts only a localhost Host header (against DNS rebinding) and refuses any other attack name.
Plain `python -m http.server 8000 --directory web` serves the same pages, without the live Attack lab (the page then
replays the stored 230 results). No dependency.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import socket
import sys
import tempfile
import threading
import webbrowser
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
SCRIPTS = ROOT / "scripts"
HOST = "127.0.0.1"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    """Static handler: correct types for ES modules and WAV, no request log noise."""

    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".mjs": "text/javascript",
                      ".svg": "image/svg+xml", ".wav": "audio/wav", ".woff2": "font/woff2", ".json": "application/json"}

    timeout = 10  # seconds: a client that stalls mid-request frees its thread instead of holding it forever

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        pass

    def _reply(self, status: int, body: dict) -> None:
        data = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionError):
            pass  # the page was closed during the request: nobody is waiting for the reply

    def do_POST(self) -> None:  # noqa: N802
        """`POST /api/attack`: run one whitelisted attack on one dev claim; nothing else is accepted."""
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]")
        if host not in ("127.0.0.1", "localhost"):
            return self._reply(403, {"error": "this endpoint answers on localhost only"})
        if self.path != "/api/attack":
            return self._reply(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if length < 0 or length > 2048 or "json" not in (self.headers.get("Content-Type") or ""):
                raise ValueError("expected a small JSON body")
            body = json.loads(self.rfile.read(length))
            name, claim = str(body["attack"]), str(body["claim"])
        except (ValueError, KeyError, TypeError, RecursionError):  # RecursionError: deeply nested JSON
            return self._reply(400, {"error": 'send {"attack": "...", "claim": "CLM-SYN-001"} as JSON'})
        if str(SCRIPTS) not in sys.path:
            sys.path.insert(0, str(SCRIPTS))
        import attack as lab  # noqa: PLC0415 - heavy import, only when the lab is used
        try:
            with tempfile.TemporaryDirectory(prefix="vericlaim-attack-") as work:
                return self._reply(200, lab.run_attack(name, claim, Path(work)))
        except ValueError as exc:
            return self._reply(400, {"error": str(exc)})


class LocalServer(http.server.ThreadingHTTPServer):
    """A busy port is refused, never shared: on Windows, SO_REUSEADDR lets two servers listen on one port."""

    allow_reuse_address = sys.platform != "win32"

    def server_bind(self) -> None:
        if sys.platform == "win32":
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def make_server(port: int = 8000, directory: Path = WEB) -> http.server.ThreadingHTTPServer:
    """A server on 127.0.0.1 for `directory` (port 0 picks a free port)."""
    handler = functools.partial(QuietHandler, directory=str(directory))
    return LocalServer((HOST, port), handler)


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
