"""scripts/serve_web.py: a local static server for web/ (no dependency, never on the network)."""
import importlib.util
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _module():
    spec = importlib.util.spec_from_file_location("serve_web", ROOT / "scripts" / "serve_web.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def base():
    server = _module().make_server(0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


def _get(url):
    with urllib.request.urlopen(url, timeout=5) as response:
        return response.status, response.headers.get("Content-Type", ""), response.read()


def test_listens_on_the_loopback_only():
    server = _module().make_server(0)
    try:
        assert server.server_address[0] == "127.0.0.1"
    finally:
        server.server_close()


def test_serves_pages_modules_and_data_with_the_right_types(base):
    status, kind, body = _get(base + "/next.html")
    assert status == 200 and b"VeriClaim" in body
    assert _get(base + "/js/main.js")[1].startswith("text/javascript")
    assert _get(base + "/data/data.js")[0] == 200


def test_refuses_to_leave_the_web_folder(base):
    for path in ("/../README.md", "/%2e%2e/README.md", "/..%2fpyproject.toml"):
        with pytest.raises(urllib.error.HTTPError):
            _get(base + path)


def test_busy_port_is_reported_not_raised(capsys):
    module = _module()
    server = module.make_server(0)
    try:
        assert module.main(["--port", str(server.server_address[1])]) == 2
        assert "cannot listen" in capsys.readouterr().err
    finally:
        server.server_close()
