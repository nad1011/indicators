"""Offline inspect/prepare/apply-observe/finalize-observe. No Live command.

Envelopes are supplied files, never account queries. Apply-observe
additionally requires a fresh --observe-startup attestation that the
bound EA is already running in Observe under the reviewed startup
procedure in docs/az03-mql5-ea.md; without it, apply-observe refuses
before fencing anything. Apply stages through
the shared cross-home guard and fences Python; finalize-observe only
mirrors an operator-confirmed MT5 Panel commit receipt and stays fail
closed without journal-bound native proof. No command creates a receipt
or grants Live.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from az03_native.migration import (
    _bytes,
    _document,
    _validate_artifact,
    apply_observe,
    build_migration,
    finalize_observe,
    parse_observe_startup,
)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=("inspect", "prepare", "apply-observe", "finalize-observe")
    )
    parser.add_argument("--home", required=True)
    parser.add_argument("--reference")
    parser.add_argument("--clock-map")
    parser.add_argument("--output")
    parser.add_argument("--artifact")
    parser.add_argument("--broker")
    parser.add_argument("--observe-startup")
    parser.add_argument("--receipt-root")
    parser.add_argument(
        "--native-root",
        help=("Observed bound AZ03-Native directory in the actual terminal Common Files; "
              "binding guard still applies"),
    )
    args = parser.parse_args(argv)
    required = {
        "prepare": ("reference", "output"),
        "inspect": ("artifact",),
        # --observe-startup is deliberately NOT an argparse-required
        # option: a missing attestation must refuse with the full
        # startup-procedure message from _validate_observe_startup
        # (exit 1, "refused: ..."), not a terse argparse usage error.
        "apply-observe": ("artifact", "broker"),
        "finalize-observe": ("receipt_root",),
    }
    for name in required[args.action]:
        if not getattr(args, name):
            parser.error("--" + name.replace("_", "-") + " is required for " + args.action)
    try:
        if args.action == "prepare":
            clock = _document(_bytes(args.clock_map)) if args.clock_map else None
            artifact = build_migration(
                args.home, args.reference, args.output, dry_run=False, clock_map=clock
            )
            print(f"prepared {args.output} hash={artifact['hash']}; native import remains pending")
        elif args.action == "inspect":
            artifact = _document(_bytes(args.artifact))
            _validate_artifact(artifact)
            print(
                json.dumps(
                    {
                        k: artifact[k]
                        for k in (
                            "schema",
                            "state",
                            "binding",
                            "hash",
                            "projection_version",
                            "projection_sha256",
                        )
                    },
                    indent=2,
                )
            )
        elif args.action == "finalize-observe":
            finalize_observe(args.home, args.receipt_root)
        else:
            artifact = _document(_bytes(args.artifact))
            broker = _document(_bytes(args.broker))
            # --observe-startup only: parse through the procedure-named
            # loader, so a non-dict startup file refuses naming the
            # Observe startup self-attach procedure in
            # docs/az03-mql5-ea.md, not the generic migration-loader
            # message. Artifact/broker loads stay on _document.
            # parse_observe_startup takes the same raw bytes _document
            # took, returns the parsed object only, and leaves
            # validation to apply_observe.
            startup = (
                parse_observe_startup(_bytes(args.observe_startup))
                if args.observe_startup
                else None
            )
            handoff = apply_observe(
                args.home, artifact, broker, observe_startup=startup, native_root=args.native_root
            )
            print(f"staged handoff hash={handoff['artifact_hash']}; Live stays DISABLED")
    except (ValueError, OSError, RuntimeError) as exc:
        print("refused: " + str(exc))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
