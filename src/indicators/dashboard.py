"""Local read-only research and account dashboard."""

from __future__ import annotations

import argparse
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from dotenv import load_dotenv

from indicators.account import reconcile_deals
from indicators.domain import canonical_json
from indicators.market_data import MT5Reader


class AccountProvider:
    def __init__(self, path=None):
        self.path = path
        self.lock = threading.Lock()
        self.cached = None
        self.updated = 0

    def __call__(self):
        with self.lock:
            if self.cached is not None and time.monotonic() - self.updated < 10:
                return self.cached
            with MT5Reader(path=self.path) as reader:
                snapshot = reader.account_snapshot()
            reconciliation = reconcile_deals(snapshot["deals"], snapshot["account"]["currency"])
            self.cached = dict(
                snapshot,
                status="connected",
                reconciliation=reconciliation,
                history_scope="last 180 calendar days; entries before range may be incomplete",
            )
            self.updated = time.monotonic()
            return self.cached


def make_server(reports_root, port=8765, account_provider=None, host="127.0.0.1"):
    if host not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError("dashboard binds only to localhost")
    root = Path(reports_root).resolve()
    provider = account_provider or AccountProvider()
    ui = (Path(__file__).parent / "ui" / "dashboard.html").read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def respond(self, status, body, content_type="application/json; charset=utf-8"):
            if not isinstance(body, bytes):
                body = canonical_json(body).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            request_host = self.headers.get("Host", "").split(":")[0]
            if request_host not in ("127.0.0.1", "localhost"):
                self.respond(403, {"error": "localhost Host required"})
                return
            path = unquote(urlsplit(self.path).path)
            if path == "/":
                self.respond(200, ui, "text/html; charset=utf-8")
            elif path == "/api/runs":
                runs = []
                for manifest in sorted(root.rglob("manifest.json")) if root.exists() else []:
                    if root not in manifest.resolve().parents:
                        continue
                    try:
                        data = json.loads(manifest.read_text(encoding="utf-8"))
                        data["directory"] = manifest.parent.relative_to(root).as_posix()
                        runs.append(data)
                    except (ValueError, OSError):
                        continue
                self.respond(200, runs)
            elif path == "/api/account":
                try:
                    self.respond(200, provider())
                except (RuntimeError, ValueError, OSError) as error:
                    self.respond(200, dict(status="unavailable", reason=str(error)))
            elif path.startswith("/runs/"):
                target = (root / path[len("/runs/") :]).resolve()
                if (
                    root not in target.parents
                    or not target.is_file()
                    or target.suffix not in (".html", ".json", ".csv", ".md")
                ):
                    self.respond(404, {"error": "artifact not found"})
                    return
                types = {
                    ".html": "text/html; charset=utf-8",
                    ".json": "application/json; charset=utf-8",
                    ".csv": "text/csv; charset=utf-8",
                    ".md": "text/plain; charset=utf-8",
                }
                self.respond(200, target.read_bytes(), types[target.suffix])
            else:
                self.respond(404, {"error": "not found"})

        def do_POST(self):
            self.respond(405, {"error": "read-only dashboard"})

        do_PUT = do_POST
        do_PATCH = do_POST
        do_DELETE = do_POST

    return ThreadingHTTPServer((host, port), Handler)


def main(argv=None):
    load_dotenv()
    parser = argparse.ArgumentParser(
        description="Local read-only research and MT5 account dashboard"
    )
    parser.add_argument("--reports", type=Path, default=Path("reports/nas100"))
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--mt5-path", default=os.getenv("MT5_PATH") or None)
    args = parser.parse_args(argv)
    server = make_server(args.reports, args.port, AccountProvider(args.mt5_path))
    print(f"NAS100 dashboard: http://127.0.0.1:{server.server_port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0
