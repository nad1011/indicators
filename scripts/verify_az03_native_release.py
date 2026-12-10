"""Read-only release evidence CLI. Exit codes: 0 passed, 2 pending, 1 failed.

ROUND6 Stage 3 activation-trust option (no new certificate gate, no
new strict-schema field): when ``--trust-record`` is supplied, the
certificate output is additionally passed through
``az03_native.trust_record.check_activation_inputs()`` together with
that record, the verifier tree at ``--verifier-root`` (default: this
checkout), the approved verifier hash (when ``--approved-verifier-
source-sha256`` is given), and the dependency lock at
``--dependency-lock`` (default: the lock inside the verifier tree).
A trust-record, dependency, or approved-hash failure turns an
otherwise passed certificate into exit 1, and the printed JSON
carries the trust check under ``activation_trust``. When no trust
record is supplied, this script checks the certificate ONLY and
says so explicitly: exit 0 then does NOT establish verifier-source
trust, and it also does NOT verify the out-of-band installer or
Telegram records (those are release-reviewer checks, not certify()
gates). The trust record must be obtained through an independent
channel, never from the release bundle directory: a record file
found inside a bundle/observation input is not an independent
trust anchor, and this script refuses to treat a bundle-supplied
key, flag, or environment value as trust (it reads none of them).
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from az03_native.certificate import certify, read_json
from az03_native.trust_record import (
    check_activation_inputs,
    load_dependency_lock,
)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--results", required=True)
    parser.add_argument("--observation", required=True)
    parser.add_argument(
        "--trust-record",
        default=None,
        help="Path to an independently obtained verifier trust record JSON. "
        "Omit to run the certificate check only (trust NOT established).",
    )
    parser.add_argument(
        "--verifier-root",
        default=None,
        help="Executing verifier checkout (default: this checkout). "
        "Trust mode refuses a different tree.",
    )
    parser.add_argument("--approved-verifier-source-sha256", default=None)
    parser.add_argument(
        "--dependency-lock",
        default=None,
        help="Verifier dependency lock JSON (default: <verifier-root>/"
        "contracts/az03-verifier-dependencies.json). Required when "
        "--trust-record is given.",
    )
    parser.add_argument("--revoked-review-key-id", action="append", default=[])
    args = parser.parse_args(argv)
    executing_root = Path(__file__).resolve().parents[1]
    verifier_root = Path(args.verifier_root).resolve() if args.verifier_root else executing_root
    if args.trust_record is not None and verifier_root != executing_root:
        print(json.dumps({
            "status": "failed", "live_activation_allowed": False,
            "activation_trust": {
                "status": "failed",
                "reasons": ["verifier root must be the executing checkout; "
                            "a different tree cannot attest executing code"],
                "details": {},
            },
        }, indent=2))
        return 1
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
    certificate = certify(
        *inputs,
        revoked_review_key_ids=tuple(args.revoked_review_key_id),
    )
    if args.trust_record is None:
        certificate["activation_trust"] = {
            "status": "not_checked",
            "reasons": [
                "no trust record supplied: certificate only; verifier-source "
                "trust, installer, and Telegram records are NOT verified by "
                "this run",
            ],
            "details": {},
        }
        print(json.dumps(certificate, indent=2))
        return {"passed": 0, "pending": 2, "failed": 1}[certificate["status"]]
    try:
        trust_record = read_json(args.trust_record)
        lock_path = (
            Path(args.dependency_lock)
            if args.dependency_lock
            else verifier_root / "contracts" / "az03-verifier-dependencies.json"
        )
        lock = load_dependency_lock(lock_path)
    except (json.JSONDecodeError, OSError, UnicodeError, ValueError) as error:
        print(f"trust input unreadable: {error}", file=sys.stderr)
        return 1
    trust = check_activation_inputs(
        certificate,
        trust_record,
        verifier_root,
        approved_verifier_source_sha256=args.approved_verifier_source_sha256,
        dependency_lock=lock,
    )
    certificate["activation_trust"] = trust
    print(json.dumps(certificate, indent=2))
    if trust["status"] != "passed":
        return 1
    return {"passed": 0, "pending": 2, "failed": 1}[certificate["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
