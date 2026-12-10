"""Strict bounded JSON CLI for one-time local AZ03 proposals. No Live.

Preview is the default and writes nothing. Only an explicit ``--write``
writes a new versioned proposal file, and only after MT5 review/confirmation
can the proposal be applied elsewhere; this CLI grants no permission.

The input JSON is bounded and strict: duplicate keys and non-finite
values are refused, and oversized input is refused before parsing. Errors
are reported as a single ``refused: ...`` line with a nonzero exit code
and no traceback.
"""

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from az03_native.control_pack import LIMIT, write_control_proposal

MAX_JSON_BYTES = 4 * LIMIT
DEFAULT_TYPES = Path(__file__).resolve().parents[1] / "mt5/Include/AZ03/Types.mqh"


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field; proposal refused")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError(f"nonfinite JSON value {value!r}; proposal refused")


def _reject_nonfinite_float(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("nonfinite JSON value; proposal refused")
    return number


def _reject_nonfinite(value):
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("nonfinite JSON value; proposal refused")
    if isinstance(value, dict):
        for item in value.values():
            _reject_nonfinite(item)
    elif isinstance(value, list):
        for item in value:
            _reject_nonfinite(item)


def load_proposal(path):
    raw = Path(path).read_bytes()
    if len(raw) > MAX_JSON_BYTES:
        raise ValueError("proposal JSON exceeds bounded input size")
    try:
        document = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_pairs,
            parse_constant=_reject_constant,
            parse_float=_reject_nonfinite_float,
        )
    except (ValueError, UnicodeError) as exc:
        raise ValueError("invalid proposal JSON input: " + str(exc)) from exc
    _reject_nonfinite(document)
    if type(document) is not dict:
        raise ValueError("proposal object required")
    return document


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="strict JSON proposal file")
    parser.add_argument("--output", required=True, help="proposal output file")
    parser.add_argument(
        "--types",
        default=str(DEFAULT_TYPES),
        help="Types.mqh source (default: repo mt5/Include/AZ03/Types.mqh)",
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="explicitly write the proposal; without this flag, preview only",
    )
    args = parser.parse_args(argv)
    try:
        document = load_proposal(args.input)
        types_source = Path(args.types).read_text(encoding="utf-8-sig")
        result = write_control_proposal(
            document, types_source, args.output, write=args.write)
        print(json.dumps(result, indent=2, sort_keys=True))
    except (ValueError, OSError) as exc:
        print("refused: " + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
