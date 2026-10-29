"""M2: read-only HTTP monitor app.

Only GET routes exist: ``/``, ``/api/health`` and
``/api/snapshot?days=7``. Every POST/PUT/PATCH/DELETE, including
legacy command/manual-BE/Telegram paths, returns 405 and changes
nothing. Other paths return 404. The server binds loopback only,
validates Host, sends CSP/no-store headers, and never serves a path
supplied by the browser. No entry, amendment, close, baseline,
consent or process-control route exists.
"""

import json
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

UI_PATH = Path(__file__).parent / "ui" / "monitor.html"
ALLOWED_HOSTS = {"127.0.0.1", "localhost"}


def make_server(service, port=8780):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # keep test output quiet
            pass

        def _headers(self, status, content_type, nonce=None):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            policy = ("default-src 'self'; object-src 'none'; base-uri 'none'; "
                      "frame-ancestors 'none'")
            if nonce:
                policy += f"; script-src 'nonce-{nonce}'; style-src 'nonce-{nonce}'"
            self.send_header("Content-Security-Policy", policy)
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()

        def _host_ok(self):
            host = (self.headers.get("Host") or "").split(":")[0].lower()
            return host in ALLOWED_HOSTS

        def do_GET(self):
            if not self._host_ok():
                self._headers(403, "application/json")
                self.wfile.write(b'{"error":"foreign host"}')
                return
            parsed = urlparse(self.path)
            if parsed.path == "/":
                nonce = secrets.token_urlsafe(24)
                self._headers(200, "text/html; charset=utf-8", nonce=nonce)
                self.wfile.write(UI_PATH.read_bytes().replace(b"__CSP_NONCE__", nonce.encode()))
            elif parsed.path == "/api/health":
                self._headers(200, "application/json")
                self.wfile.write(json.dumps({"ok": True}).encode())
            elif parsed.path == "/api/snapshot":
                days = parse_qs(parsed.query).get("days", ["7"])[0]
                try:
                    days_int = int(days)
                except ValueError:
                    self._headers(400, "application/json")
                    self.wfile.write(b'{"error":"days must be 7, 30 or 90"}')
                    return
                try:
                    payload = service.snapshot(days=days_int)
                except ValueError:
                    self._headers(400, "application/json")
                    self.wfile.write(b'{"error":"days must be 7, 30 or 90"}')
                    return
                payload = {k: v for k, v in payload.items() if k != "_receipt_time"}
                if isinstance(payload.get("data"), dict):
                    clean = payload["data"]
                    payload["data"] = {k: v for k, v in clean.items() if k != "_receipt_time"}
                self._headers(200, "application/json")
                self.wfile.write(json.dumps(payload, default=str).encode())
            else:
                self._headers(404, "application/json")
                self.wfile.write(b'{"error":"not found"}')

        def _method_not_allowed(self):
            self.close_connection = True
            # Closing a Windows TCP socket with an unread request body can
            # reset it before the client receives the refusal. Consume only a
            # bounded ordinary body; never parse it or dispatch any command.
            length = self.headers.get("Content-Length", "0")
            if (not self.headers.get("Transfer-Encoding")
                    and length.isascii() and length.isdecimal()):
                count = int(length) if len(length) <= 4 else 1025
                if 0 < count <= 1024:
                    timeout = self.connection.gettimeout()
                    try:
                        self.connection.settimeout(1)
                        self.rfile.read(count)
                    except OSError:
                        pass
                    finally:
                        self.connection.settimeout(timeout)
            self._headers(405, "application/json")
            self.wfile.write(b'{"error":"method not allowed"}')

        do_POST = _method_not_allowed
        do_PUT = _method_not_allowed
        do_PATCH = _method_not_allowed
        do_DELETE = _method_not_allowed

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)
