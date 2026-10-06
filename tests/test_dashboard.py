import json
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from indicators import dashboard


def test_local_dashboard_serves_research_and_denies_mutations(tmp_path):
    run = tmp_path / "sample"
    run.mkdir()
    (run / "manifest.json").write_text(json.dumps({"run_id": "abc", "source": "fixture"}))
    (run / "report.html").write_text("<h1>Sample Research</h1>")
    server = dashboard.make_server(
        tmp_path, port=0, account_provider=lambda: {"status": "connected"}
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        with urlopen(base) as response:
            assert "NAS100" in response.read().decode()
        with urlopen(base + "/api/runs") as response:
            assert json.load(response)[0]["directory"] == "sample"
        with urlopen(base + "/api/account") as response:
            assert json.load(response)["status"] == "connected"
        with urlopen(base + "/runs/sample/report.html") as response:
            assert "Sample Research" in response.read().decode()
        with pytest.raises(HTTPError) as error:
            urlopen(Request(base + "/api/order", data=b"{}", method="POST"))
        assert error.value.code == 405
        with pytest.raises(HTTPError):
            urlopen(base + "/runs/sample/../../.env")
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def test_absent_mt5_is_displayed_as_unavailable(tmp_path):
    def unavailable():
        raise RuntimeError("terminal absent")

    server = dashboard.make_server(tmp_path, port=0, account_provider=unavailable)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with urlopen(f"http://127.0.0.1:{server.server_port}/api/account") as response:
            result = json.load(response)
        assert result["status"] == "unavailable"
        assert result["reason"] == "terminal absent"
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
