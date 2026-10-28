"""Task 15 CLI: verify a native release certificate from JSON inputs.

Usage: python scripts/verify_az03_native_release.py --manifest M
       --results R --observation O
Exit codes: 0 passed, 2 pending, 1 failed. This script never
mutates an account, configuration or EA mode and never activates
Live; a passed certificate only permits explicit user activation
in MT5.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from az03_native.certificate import certify


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--results", required=True)
    parser.add_argument("--observation", required=True)
    args = parser.parse_args()
    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    results = json.loads(Path(args.results).read_text(encoding="utf-8"))
    observation = json.loads(Path(args.observation).read_text(encoding="utf-8"))
    certificate = certify(manifest, results, observation)
    print(json.dumps(certificate, indent=2))
    return {"passed": 0, "pending": 2, "failed": 1}[certificate["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
