"""Offline full-window journal comparison; never opens a terminal or account."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from az03_native.compare import bind_native, compare_bundle, compare_journals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", type=Path, required=True)
    parser.add_argument("--native", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    if args.native.parent.name == "replay":
        try:
            bundle = args.report.parent / (args.report.stem + "-bundle")
            bind_native(args.pack, args.native, bundle, Path(__file__).parents[1])
            result = compare_bundle(bundle)
        except (OSError, KeyError, ValueError, TypeError) as error:
            result = {"passed": False, "error": str(error)}
    else:
        result = compare_journals(
            args.pack / "reference.jsonl", args.native, args.pack / "manifest.json"
        )
    args.report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
