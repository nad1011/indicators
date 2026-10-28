"""Task 14 CLI: inspect | prepare | apply-observe. No apply-live exists.

inspect: read-only summary of an artifact.
prepare: build and write a prepared artifact (no config change).
apply-observe: verify the broker envelope, fence Python
(execution_owner -> handoff_pending) and write a staged handoff.
All actions refuse halted/unknown execution, open positions,
pending orders/amendments, wrong account, expired daily evidence
or a changed artifact hash. Live stays DISABLED.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from az03_native.migration import apply_observe, build_migration, verify_migration


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("inspect", "prepare", "apply-observe"))
    parser.add_argument("--home", required=True)
    parser.add_argument("--reference", default="frozen-reference")
    parser.add_argument("--output")
    parser.add_argument("--artifact")
    parser.add_argument("--broker")
    args = parser.parse_args()
    home = Path(args.home)
    if args.action == "inspect":
        artifact = json.loads(Path(args.artifact).read_text(encoding="utf-8"))
        summary = {k: artifact.get(k) for k in ("schema", "state", "binding", "hash")}
        print(json.dumps(summary, indent=2))
        return 0
    if args.action == "prepare":
        if not args.output:
            parser.error("--output is required for prepare")
        artifact = build_migration(home, args.reference, args.output, dry_run=False)
        print(f"prepared {args.output} hash={artifact['hash']}")
        return 0
    # apply-observe
    artifact = json.loads(Path(args.artifact).read_text(encoding="utf-8"))
    broker = json.loads(Path(args.broker).read_text(encoding="utf-8"))
    ok, errors = verify_migration(artifact, broker)
    if not ok:
        print("refused: " + "; ".join(errors))
        return 1
    handoff = apply_observe(home, artifact, broker)
    print(f"staged handoff hash={handoff['artifact_hash']}; Live stays DISABLED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
