"""Exercise monitor startup without opening a real browser or production port."""

import importlib.util
import json
import socket
import sys
import webbrowser
from pathlib import Path
from urllib.parse import urlparse

import pytest

from az03_native.monitor_web import make_server


@pytest.mark.parametrize("open_browser", [False, True])
def test_monitor_binds_before_opening_browser_and_closes_listener(
    tmp_path, monkeypatch, open_browser
):
    source = Path(__file__).parents[1] / "scripts/az03_native_monitor.py"
    spec = importlib.util.spec_from_file_location("native_monitor_cli", source)
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    binding = tmp_path / "binding.json"
    binding.write_text(json.dumps({
        "server": "fixture", "login": "1", "symbol": "NAS100", "magic": "9713",
    }))
    servers, opened = [], []

    def bind(service, port):
        server = make_server(service, port=0)
        servers.append(server)
        monkeypatch.setattr(server, "serve_forever", lambda: None)
        return server

    def browser(url):
        parsed = urlparse(url)
        # A browser launched before the listener exists fails this real connection.
        with socket.create_connection((parsed.hostname, parsed.port), timeout=2):
            opened.append(url)
        return True

    monkeypatch.setattr(cli, "make_server", bind)
    monkeypatch.setattr(webbrowser, "open", browser)
    arguments = [str(source), "--root", str(tmp_path), "--binding", str(binding), "--port", "0"]
    if open_browser:
        arguments.append("--open-browser")
    monkeypatch.setattr(sys, "argv", arguments)
    try:
        cli.main()
        assert opened == ([f"http://127.0.0.1:{servers[0].server_port}"] if open_browser else [])
        assert servers[0].socket.fileno() == -1
    finally:
        for server in servers:
            server.server_close()
