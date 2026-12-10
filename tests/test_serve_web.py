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
    status, kind, body = _get(base + "/index.html")
    assert status == 200 and b"VeriClaim" in body
    assert _get(base + "/js/main.js")[1].startswith("text/javascript")
    assert _get(base + "/data/data.js")[0] == 200


def test_refuses_to_leave_the_web_folder(base):
    for path in ("/../README.md", "/%2e%2e/README.md", "/..%2fpyproject.toml"):
        with pytest.raises(urllib.error.HTTPError):
            _get(base + path)


def test_second_server_on_a_busy_port_is_refused():
    # Windows lets SO_REUSEADDR share a listening port; the server must refuse it, not share it
    module = _module()
    server = module.make_server(0)
    try:
        with pytest.raises(OSError):
            module.make_server(server.server_address[1]).server_close()
    finally:
        server.server_close()


def test_busy_port_is_reported_not_raised(capsys):
    module = _module()
    server = module.make_server(0)
    result = []
    # run main in a thread: if the port were shared, main would serve forever instead of returning
    runner = threading.Thread(target=lambda: result.append(module.main(["--port", str(server.server_address[1])])),
                              daemon=True)
    try:
        runner.start()
        runner.join(timeout=10)
        assert result == [2], "main did not report the busy port (it is serving on a shared port)"
        assert "cannot listen" in capsys.readouterr().err
    finally:
        server.server_close()


def _post(url, body, headers=None):
    import json
    request = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", **(headers or {})}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read())


def test_attack_endpoint_runs_a_whitelisted_attack_in_a_temp_folder(base):
    before = sorted(p.name for p in (ROOT / "data" / "synthetic-dataset").iterdir())
    status, body = _post(base + "/api/attack", {"attack": "shift_incident_date", "claim": "CLM-SYN-001"})
    assert status == 200 and body["n"] == body["handled"] > 0 and body["before"]["decision"] == "covered"
    assert {"variant", "outcome", "handled"} <= set(body["rows"][0])
    assert sorted(p.name for p in (ROOT / "data" / "synthetic-dataset").iterdir()) == before  # nothing written into data/


@pytest.mark.parametrize("body", [{"attack": "rm -rf /", "claim": "CLM-SYN-001"}, {"attack": "shift_incident_date", "claim": "../../etc"},
                                  {"attack": "shift_incident_date"}, {}])
def test_attack_endpoint_refuses_anything_off_the_whitelist(base, body):
    status, answer = _post(base + "/api/attack", body)
    assert status == 400 and "error" in answer


def test_attack_endpoint_refuses_a_foreign_host_and_other_paths(base):
    assert _post(base + "/api/attack", {"attack": "shift_incident_date", "claim": "CLM-SYN-001"}, {"Host": "evil.example"})[0] == 403
    assert _post(base + "/api/other", {})[0] == 404


def _raw_post(base, head_extra, body=b"", timeout=5):
    """Send a hand-made POST (headers and body exactly as given) and return the raw reply."""
    import socket
    port = int(base.rsplit(":", 1)[1])
    with socket.create_connection(("127.0.0.1", port), timeout=timeout) as sock:
        sock.sendall(b"POST /api/attack HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Type: application/json\r\n" + head_extra + b"\r\n" + body)
        return sock.recv(4096)


def test_negative_content_length_is_refused_not_waited_for(base):
    reply = _raw_post(base, b"Content-Length: -5\r\n")
    assert reply.startswith(b"HTTP/1.0 400")


def test_deeply_nested_json_gets_a_400_reply(base):
    body = b"[" * 1500 + b"]" * 1500
    reply = _raw_post(base, b"Content-Length: %d\r\n" % len(body), body)
    assert reply.startswith(b"HTTP/1.0 400")


def test_a_stalled_request_is_dropped_after_the_timeout():
    handler = _module().QuietHandler
    assert 0 < handler.timeout <= 10  # StreamRequestHandler applies it to the socket: a stalled client frees its thread


def test_reply_to_a_closed_page_does_not_raise():
    module = _module()

    class Closed:
        def write(self, data):
            raise BrokenPipeError

    handler = module.QuietHandler.__new__(module.QuietHandler)
    handler.wfile = Closed()
    handler.request_version, handler.requestline, handler.command = "HTTP/1.1", "POST /", "POST"
    handler.send_response = lambda *a, **k: None
    handler.send_header = lambda *a, **k: None
    handler.end_headers = lambda: None
    handler._reply(200, {"ok": True})  # must not raise
