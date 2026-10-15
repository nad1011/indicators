"""Start S04 offline replay without MT5 or account access."""

import argparse
from pathlib import Path

from indicators.s04_server import make_server

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("reports/nas100/s04-offline-replay"))
    parser.add_argument("--port", type=int, default=8766)
    args = parser.parse_args()
    server = make_server(args.data, args.port)
    print(f"S04 offline replay: http://127.0.0.1:{server.server_port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
