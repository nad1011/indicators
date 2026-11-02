"""M2: run the read-only native AZ03 monitor.

Usage: python scripts/az03_native_monitor.py --root <telemetry-root>
       --binding <monitor-only-config.json> [--port 8780]

The binding config is a locally provisioned monitor-only JSON file
with server/login/symbol/magic. No trading credential is read, and
no mutation route is served.
"""

import argparse
import json
import webbrowser
from pathlib import Path

from az03_native.monitor_service import NativeMonitorService
from az03_native.monitor_web import make_server


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--binding", required=True)
    parser.add_argument("--port", type=int, default=8780)
    parser.add_argument("--open-browser", action="store_true")
    parser.add_argument("--warn-before-seconds", type=int, default=300,
                        help="Read-only activation expiry warning threshold (default: 300 seconds)")
    args = parser.parse_args()
    binding = json.loads(Path(args.binding).read_text(encoding="utf-8"))
    service = NativeMonitorService(
        Path(args.root), binding, warn_before_seconds=args.warn_before_seconds,
    )
    with make_server(service, port=args.port) as server:
        url = f"http://127.0.0.1:{server.server_port}"
        print(f"AZ03 native monitor (read-only) on {url}")
        # make_server has bound/listened before the browser can connect.
        if args.open_browser:
            webbrowser.open(url)
        server.serve_forever()


if __name__ == "__main__":
    main()
