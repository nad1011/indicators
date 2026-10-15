"""Dedicated offline replay server; no account adapter or terminal import."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from indicators.s04_replay import ReplayStore


def make_server(root, port=8766):
    store = ReplayStore(root)
    ui = (Path(__file__).parent / "ui" / "s04_replay.html").read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, code, value):
            body = (
                value if isinstance(value, bytes) else json.dumps(value, allow_nan=False).encode()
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
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.headers.get("Host", "").split(":")[0] not in ("127.0.0.1", "localhost"):
                self.reply(403, dict(error="localhost Host required"))
                return
            url = urlsplit(self.path)
            args = parse_qs(url.query)

            def get(key, default=None):
                return args.get(key, [default])[0]

            try:
                if url.path == "/":
                    self.reply(200, ui)
                elif url.path == "/api/index":
                    self.reply(200, store.index)
                elif url.path == "/api/month":
                    self.reply(200, store.metadata(get("month")))
                elif url.path == "/api/snapshot":
                    self.reply(
                        200, store.snapshot(get("month"), get("clock"), phase=get("phase", "close"))
                    )
                elif url.path == "/api/review":
                    result = store.review(get("month"), get("id"))
                    self.reply(200 if result else 404, result or dict(error="trade not found"))
                else:
                    self.reply(404, dict(error="route not found"))
            except (ValueError, TypeError, KeyError):
                self.reply(400, dict(error="invalid replay query"))

        def do_POST(self):
            self.reply(405, dict(error="offline read-only replay"))

        do_PUT = do_PATCH = do_DELETE = do_POST

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)
