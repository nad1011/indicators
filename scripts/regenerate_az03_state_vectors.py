"""Regenerate the test fixture from the original independent inventory oracle.

The reviewed inventory is checked against Types.mqh by
``test_full_state_codec_member_inventory_and_independent_bytes``. This command
uses only that inventory and the original stdlib generator; it neither reads
the shipped fixture nor imports the production codec/parser. Run the offline
state tests after generation to verify the current native layout and codec.

Usage: python scripts/regenerate_az03_state_vectors.py
"""

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

from az03_native_state_vectors import full_state_vectors  # noqa: E402


def main():
    fixture, raw = full_state_vectors()
    output = ROOT / "mt5/Tests/AZ03/StateVectors.mqh"
    output.write_bytes(fixture.encode("utf-8"))
    print(f"StateVectors size={len(raw)} sha256={hashlib.sha256(raw).hexdigest()}")


if __name__ == "__main__":
    main()
