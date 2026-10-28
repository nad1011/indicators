"""M2: run the read-only native AZ03 monitor.

Usage: python scripts/az03_native_monitor.py --root <telemetry-root>
       --binding <monitor-only-config.json> [--port 8780]

The binding config is a locally provisioned monitor-only JSON file
with server/login/symbol/magic. No trading credential is read, and
no mutation route is served.
"""

import argparse
import json
from pathlib import Path

from az03_native.monitor_service import NativeMonitorService
from az03_native.monitor_web import make_server


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--binding", required=True)
    parser.add_argument("--port", type=int, default=8780)
    args = parser.parse_args()
    binding = json.loads(Path(args.binding).read_text(encoding="utf-8"))
    service = NativeMonitorService(Path(args.root), binding)
    server = make_server(service, port=args.port)
    print(f"AZ03 native monitor (read-only) on 127.0.0.1:{args.port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
