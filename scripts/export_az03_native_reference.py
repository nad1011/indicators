"""Offline exact-byte freezer and read-only fixture-pack command."""

import argparse
import json
from pathlib import Path

from az03_native.fixtures import export_pack
from az03_native.reference import freeze_reference


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("freeze", "pack"))
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    operation = freeze_reference if args.mode == "freeze" else export_pack
    print(json.dumps(operation(args.source, args.output), indent=2))


if __name__ == "__main__":
    main()
