"""M2 HTTP tests: read-only routes, mutation refusal, host validation."""

import http.client
import json
import threading
from pathlib import Path

from az03_native.monitor_web import make_server


class FakeService:
    def __init__(self):
        self.calls = []

    def snapshot(self, days=7):
        if days not in (7, 30, 90):
            raise ValueError("days")
        self.calls.append(days)
        return {
            "valid": True,
            "stale": False,
            "errors": [],
            "data": {
                "positions": [
                    {"ticket": "9007199254740993", "be": 1010},
                    {"ticket": "9007199254740994", "be": 1020},
                    {"ticket": "77", "be": 1000},
                ]
            },
            "events": [],
            "days": days,
        }


def _start():
    service = FakeService()
    server = make_server(service, port=0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return service, server, port


def _request(port, method, path, host="127.0.0.1", body=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    headers = {"Host": host}
    if body is not None:
        headers["Content-Type"] = "application/json"
    conn.request(method, path, body=body, headers=headers)
    response = conn.getresponse()
    data = response.read()
    conn.close()
    return response.status, response.getheaders(), data


def test_get_routes_and_snapshot_positions():
    service, server, port = _start()
    try:
        status, _, data = _request(port, "GET", "/api/health")
        assert status == 200 and json.loads(data)["ok"] is True
        status, _, data = _request(port, "GET", "/api/snapshot?days=7")
        payload = json.loads(data)
        assert status == 200
        assert [p["ticket"] for p in payload["data"]["positions"]] == [
            "9007199254740993",
            "9007199254740994",
            "77",
        ]
        status, _, _ = _request(port, "GET", "/")
        assert status == 200
    finally:
        server.shutdown()


def test_mutation_methods_and_legacy_routes_return_405_and_change_nothing():
    service, server, port = _start()
    try:
        before = list(service.calls)
        for path in ["/api/command", "/api/manual-be", "/api/telegram", "/api/snapshot"]:
            status, _, _ = _request(port, "POST", path, body=b'{"action":"live"}')
            assert status == 405
        for method in ["PUT", "PATCH", "DELETE"]:
            status, _, _ = _request(port, method, "/api/snapshot")
            assert status == 405
        assert service.calls == before
    finally:
        server.shutdown()


def test_other_paths_404_and_foreign_host_rejected():
    _, server, port = _start()
    try:
        status, _, _ = _request(port, "GET", "/nope")
        assert status == 404
        status, _, _ = _request(port, "GET", "/api/health", host="evil.example")
        assert status == 403
        status, _, _ = _request(port, "GET", "/api/snapshot?days=99")
        assert status == 400
    finally:
        server.shutdown()


def test_repeated_rejected_bodies_receive_405_without_socket_abort():
    service, server, port = _start()
    try:
        for _ in range(64):
            status, _, data = _request(port, "POST", "/api/command", body=b"x" * 1024)
            assert status == 405 and json.loads(data)["error"] == "method not allowed"
        assert service.calls == []
    finally:
        server.shutdown()
        server.server_close()


def test_ui_has_no_forms_or_control_dialogs():
    html = Path(__file__).parents[1].joinpath("src/az03_native/ui/monitor.html").read_text()
    assert "<form" not in html.lower()
    assert "fetch('/api/snapshot" in html
    assert "POST" not in html and "PUT" not in html and "DELETE" not in html
