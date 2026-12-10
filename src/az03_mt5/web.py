"""Loopback-only HTTP dashboard with authenticated predefined controls."""

import argparse
import hmac
import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .runtime import DEFAULT_HOME
from .state import ProcessLock
from .web_service import DashboardService


def make_server(service, port=8780):
    token = secrets.token_urlsafe(32)
    page = (
        (Path(__file__).parent / "ui/bot.html")
        .read_text(encoding="utf-8")
        .replace("__TOKEN__", token)
        .encode()
    )

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def local(self):
            return self.headers.get("Host") in (
                f"127.0.0.1:{self.server.server_port}",
                f"localhost:{self.server.server_port}",
            )

        def reply(self, code, value):
            body = (
                value
                if isinstance(value, bytes)
                else json.dumps(value, ensure_ascii=False, allow_nan=False).encode()
            )
            self.send_response(code)
            self.send_header(
                "Content-Type",
                "text/html; charset=utf-8"
                if isinstance(value, bytes)
                else "application/json; charset=utf-8",
            )
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; script-src 'self' 'unsafe-inline'; "
                "style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; "
                "connect-src 'self'; base-uri 'none'",
            )
            self.end_headers()
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def do_GET(self):
            if not self.local():
                return self.reply(403, dict(error="localhost Host required"))
            path = urlsplit(self.path)
            try:
                if path.path == "/":
                    self.reply(200, page)
                elif path.path == "/api/health":
                    self.reply(200, dict(available=True, service="az03-local-web"))
                elif path.path == "/api/snapshot":
                    days = int(parse_qs(path.query).get("days", ["7"])[0])
                    self.reply(200, service.snapshot(days))
                else:
                    self.reply(404, dict(error="route not found"))
            except (ValueError, TypeError, KeyError, OSError) as exc:
                self.reply(503, dict(error=str(exc)))

        def do_POST(self):
            origin = self.headers.get("Origin")
            allowed = (
                f"http://127.0.0.1:{self.server.server_port}",
                f"http://localhost:{self.server.server_port}",
            )
            if (
                not self.local()
                or origin not in allowed
                or self.headers.get("Sec-Fetch-Site") == "cross-site"
                or not hmac.compare_digest(self.headers.get("X-AZ03-Token", ""), token)
            ):
                return self.reply(403, dict(error="local origin and token required"))
            if self.path not in ("/api/command", "/api/manual-be", "/api/telegram"):
                return self.reply(404, dict(error="route not found"))
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 1024 or self.headers.get("Content-Type") != "application/json":
                    raise ValueError("small JSON body required")
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict):
                    raise ValueError("JSON object required")
                self.reply(
                    202,
                    service.telegram_command(payload)
                    if self.path == "/api/telegram"
                    else service.manual_be(payload)
                    if self.path == "/api/manual-be"
                    else service.command(payload["action"]),
                )
            except (ValueError, TypeError, KeyError, OSError) as exc:
                self.reply(409, dict(error=str(exc)))

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.token = token
    return server


def main(argv=None):
    parser = argparse.ArgumentParser(description="AZ03 local operational dashboard")
    parser.add_argument("--port", type=int, default=8780)
    parser.add_argument("--home", type=Path, default=DEFAULT_HOME)
    args = parser.parse_args(argv)
    home = args.home.resolve()
    with ProcessLock(home / "web.lock"):
        service = DashboardService(home)
        server = make_server(service, args.port)
        stop = threading.Event()
        worker = service.start_notifications(stop)
        try:
            server.serve_forever()
        finally:
            stop.set()
            worker.join(timeout=2)
            server.server_close()
    return 0
