"""Offline exact-byte freezer and read-only fixture-pack command."""

import argparse
import json
from datetime import datetime
from pathlib import Path

from az03_native.fixtures import export_h1_vectors, export_pack, validate_native_evidence
from az03_native.reference import freeze_reference


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("freeze", "pack", "verify", "h1"))
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.mode == "verify":
        evidence = json.loads(args.source.read_text(encoding="utf-8-sig"))
        result = validate_native_evidence(
            evidence, args.output, suite=evidence["suite"], invocation_nonce=evidence["nonce"],
            not_before=datetime.fromisoformat(evidence["started_utc"]),
        )
        print(json.dumps(result))
        raise SystemExit(0 if result["accepted"] else 2)
    if args.mode == "h1":
        result = export_h1_vectors(args.source, args.output)
        print(json.dumps({"reference_manifest_sha256": result["reference_manifest_sha256"],
                          "fixture_count": len(result["cases"]),
                          "observations": sum(len(c["inputs"]) for c in result["cases"].values()),
                          "output": str(args.output)}))
        return
    operation = freeze_reference if args.mode == "freeze" else export_pack
    print(json.dumps(operation(args.source, args.output), indent=2))


if __name__ == "__main__":
    main()
