"""Read-only release evidence CLI. Exit codes: 0 passed, 2 pending, 1 failed."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from az03_native.certificate import certify, read_json


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--results", required=True)
    parser.add_argument("--observation", required=True)
    args = parser.parse_args()
    inputs = []
    for name, expected, shape in (
        ("manifest", dict, "an object"),
        ("results", list, "an array"),
        ("observation", dict, "an object"),
    ):
        try:
            value = read_json(getattr(args, name))
        except json.JSONDecodeError:
            print(name + ": invalid JSON", file=sys.stderr)
            return 1
        except (OSError, UnicodeError):
            print(name + ": cannot read UTF-8 JSON file", file=sys.stderr)
            return 1
        except (ValueError, RecursionError) as error:
            print(
                name
                + ": "
                + (str(error) if isinstance(error, ValueError) else "JSON nesting limit"),
                file=sys.stderr,
            )
            return 1
        if not isinstance(value, expected):
            print(name + " must be " + shape, file=sys.stderr)
            return 1
        inputs.append(value)
    certificate = certify(*inputs)
    print(json.dumps(certificate, indent=2))
    return {"passed": 0, "pending": 2, "failed": 1}[certificate["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
