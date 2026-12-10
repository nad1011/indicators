import json
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest


@pytest.fixture
def app():
    from az03_mt5.web import make_server

    class Service:
        calls = []

        def snapshot(self, days):
            return dict(days=days, bot=dict(running=False))

        def command(self, action):
            if action not in ("live", "observe", "stop", "verify", "preflight"):
                raise ValueError("invalid action")
            self.calls.append(action)
            return dict(busy=True, action=action)

        def manual_be(self, payload):
            self.calls.append(payload)
            return dict(queued=True)

        def telegram_command(self, payload):
            self.calls.append(payload)
            return dict(enabled=payload["action"] == "enable")

    service = Service()
    server = make_server(service, port=0)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server, service
    server.shutdown()
    server.server_close()
    thread.join()


def test_local_snapshot_and_page_no_foreign_host(app):
    server, _ = app
    url = f"http://127.0.0.1:{server.server_port}"
    with urlopen(url + "/api/snapshot?days=30") as response:
        assert json.load(response)["days"] == 30
    with urlopen(url) as response:
        html = response.read().decode()
        assert "AZ03" in html and server.token in html
        assert response.headers["Cache-Control"] == "no-store"
    with pytest.raises(HTTPError) as e:
        urlopen(Request(url + "/api/snapshot", headers={"Host": "attacker.example"}))
    assert e.value.code == 403


@pytest.mark.parametrize(
    "override", [{}, {"Origin": "https://evil.example"}, {"Sec-Fetch-Site": "cross-site"}]
)
def test_mutations_require_token_and_same_origin(app, override):
    server, service = app
    url = f"http://127.0.0.1:{server.server_port}"
    headers = {"Content-Type": "application/json", "Origin": url}
    if override:
        headers["X-AZ03-Token"] = server.token
    headers.update(override)
    with pytest.raises(HTTPError) as e:
        urlopen(Request(url + "/api/command", data=b'{"action":"live"}', headers=headers))
    assert e.value.code == 403 and not service.calls


def test_only_predefined_control_routes(app):
    server, service = app
    url = f"http://127.0.0.1:{server.server_port}"
    headers = {"Content-Type": "application/json", "Origin": url, "X-AZ03-Token": server.token}
    with urlopen(
        Request(url + "/api/command", data=b'{"action":"stop"}', headers=headers)
    ) as response:
        assert json.load(response)["action"] == "stop"
    assert service.calls == ["stop"]
    with pytest.raises(HTTPError):
        urlopen(Request(url + "/api/command", data=b'{"action":"order_send"}', headers=headers))


def test_manual_be_uses_same_origin_authenticated_route(app):
    server, service = app
    url = f"http://127.0.0.1:{server.server_port}"
    body = b'{"action":"release","key":"50:500"}'
    with pytest.raises(HTTPError) as error:
        urlopen(
            Request(
                url + "/api/manual-be",
                data=body,
                headers={"Content-Type": "application/json", "Origin": url},
            )
        )
    assert error.value.code == 403 and not service.calls
    with urlopen(
        Request(
            url + "/api/manual-be",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Origin": url,
                "X-AZ03-Token": server.token,
            },
        )
    ) as response:
        assert json.load(response)["queued"]
    assert service.calls == [dict(action="release", key="50:500")]


def test_telegram_setup_requires_authenticated_local_origin(app):
    server, service = app
    url = f"http://127.0.0.1:{server.server_port}"
    body = b'{"action":"enable","chat_id":"123"}'
    with pytest.raises(HTTPError) as error:
        urlopen(
            Request(
                url + "/api/telegram",
                data=body,
                headers={"Content-Type": "application/json", "Origin": url},
            )
        )
    assert error.value.code == 403 and not service.calls
    with urlopen(
        Request(
            url + "/api/telegram",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Origin": url,
                "X-AZ03-Token": server.token,
            },
        )
    ) as response:
        assert json.load(response)["enabled"]
    assert service.calls == [dict(action="enable", chat_id="123")]
