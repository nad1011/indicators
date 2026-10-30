"""ROUND6 Stage 3: verifier-source trust record.

This module is the checking lane for the verifier source itself. It
exists because the native source closure (``build_hash``) covers
``mt5/**`` plus installer scripts only: it does NOT cover the Python
verifier in ``src/az03_native/``. A stale verifier copy that still
contains a removed reviewer pin would therefore still accept old
reviews if only the certificate were checked. The trust record closes
that gap, without adding any field to the strict current release
schema and without adding a Telegram/installer gate to ``certify()``.

Trust model (read this before using any function here):

* Trust is pinned in reviewed verifier source only, in
  ``observe.TRUSTED_REVIEW_KEYS``. The production pin is EMPTY until
  the user ceremony in ``docs/az03-mql5-ea.md`` is completed; an
  empty pin refuses every review. No fixture/test key is ever pinned
  in production, in particular never ``fixture-key-1``.
* A trust record is a SEPARATE, out-of-band record, never part of a
  release bundle and never supplied by one. It records the SHA-256 of
  every verifier source file (see ``VERIFIER_SCOPE``) and the sorted
  reviewer key ids pinned by that source at record time. It does NOT
  contain any key, private key, or signature, and it never supplies
  trust on its own: ``verify_trust_record()`` recomputes the file map
  from a verifier tree supplied by the operator and refuses on any
  mismatch with the record. A stale verifier copy (old pin still
  present) therefore fails against a current record, and a current
  verifier fails against a superseded record, because in both cases
  at least one file hash -- ``observe.py`` itself, which carries the
  pin -- differs from the recorded map.
* A record that merely agrees with a stale verifier copy is NOT
  current trust. The operator must obtain the CURRENT approved
  record through an independent channel (the ceremony), and, when
  one is available, pass its hash as ``approved_verifier_source_sha256``;
  the check then requires recorded, recomputed, and approved hashes
  to be identical. An old record + old verifier pair is never treated
  as current approval by the activation reader on its own; the
  ceremony's second-channel verification is the step that retires
  superseded records.
* This module never reads environment variables, bundle fields, or
  caller flags for trust. ``check_activation_inputs()`` additionally
  refuses any capability/trust input that tries to supply a key, a
  flag, or an environment value as trust (strict field sets catch
  unknown fields; the certificate object it accepts is the OUTPUT of
  ``certify()``, not raw bundle data).
* Dependency pinning is fail-closed refusal, not a warning: the
  verifier path imports exactly one third-party package,
  ``cryptography`` (Ed25519 review verification). The pinned exact
  version lives in ``contracts/az03-verifier-dependencies.json``,
  which is itself inside ``VERIFIER_SCOPE``, so changing the pin
  changes the verifier source hash and requires a new approved
  record. ``check_verifier_dependencies()`` refuses on a missing,
  unknown, or version-mismatched package, because a different
  cryptography build could change signature verification behaviour
  and the existing verifier behaviour elsewhere is fail-closed.
  Other ``pyproject.toml`` dependencies are research/runtime
  packages, not imported by the verifier path; if verifier code ever
  imports a new package, the lock must be updated in a reviewed
  change (and the verifier hash with it).
"""

import ast
import hashlib
import json
import re
from importlib import metadata
from pathlib import Path

from az03_native import observe as observe_module

SCHEMA = "az03-verifier-trust-record-v1"
DEPENDENCY_LOCK_SCHEMA = "az03-verifier-dependencies-v1"
# Relative POSIX paths, plus every ``.py`` under ``src/az03_native/``
# (see compute_verifier_files). The dependency lock is in scope so a
# pin change is a verifier-source change, not a silent runtime drift.
VERIFIER_SCOPE_FILES = (
    "scripts/verify_az03_native_release.py",
    "contracts/az03-native-v1.schema.json",
    "contracts/az03-verifier-dependencies.json",
    "pyproject.toml",
)
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")


def _is_hex64(value):
    return isinstance(value, str) and _HEX64.fullmatch(value) is not None


def _result(status, reasons, details=None):
    return {"status": status, "reasons": list(reasons), "details": details or {}}


def compute_verifier_files(root):
    """Hash every verifier source file under ``root``.

    Returns ``{relative POSIX path: {"sha256": ..., "size": int}}``
    sorted by path. ``__pycache__`` directories are never source:
    only ``.py`` files are collected under ``src/az03_native/``.
    A missing scope file is simply absent from the map; callers
    that compare against a recorded map therefore fail on any
    missing file, because the recorded map still names it.
    """
    root = Path(root)
    files = {}
    src = root / "src" / "az03_native"
    if src.is_dir():
        for path in sorted(src.rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            rel = path.relative_to(root).as_posix()
            data = path.read_bytes()
            files[rel] = {"sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}
    for rel in VERIFIER_SCOPE_FILES:
        path = root / rel
        if path.is_file():
            data = path.read_bytes()
            files[rel] = {"sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}
    return dict(sorted(files.items()))


def compute_verifier_source_sha256(files):
    """Aggregate hash, using the EA-doc convention for a file map.

    SHA-256 of UTF-8 ``path=sha256`` rows sorted by relative POSIX
    path and joined with LF, without a trailing LF. Source bytes are
    never normalised. This is a hash over the recorded map, not over
    a trust record file: the record itself is never in scope.
    """
    rows = "\n".join(f"{path}={entry['sha256']}" for path, entry in sorted(files.items()))
    return hashlib.sha256(rows.encode("utf-8")).hexdigest()


def current_review_key_ids():
    """Sorted key ids pinned by the verifier source actually imported."""
    keys = observe_module.TRUSTED_REVIEW_KEYS
    if isinstance(keys, dict):
        return sorted(keys)
    return sorted(keys.keys())


def parse_review_key_ids_from_source(text):
    """Parse reviewer key ids from ``observe.py`` source text.

    Returns the sorted key ids of the module-level
    ``TRUSTED_REVIEW_KEYS`` assignment, for a plain dict literal or
    for ``MappingProxyType({...})`` (the production form). Returns
    ``None`` when the source contains no such assignment at all --
    fixture verifier trees with dummy ``observe.py`` text fall in
    this case, and the imported-pin check still applies to them.
    Raises ``ValueError`` (fail closed) when an assignment is
    present but is not a parseable string-keyed dict literal:
    multiple assignments, a non-dict value, a dict unpacking, or a
    non-string key. Only the assignment's keys are read; reviewer
    identities and public keys in the source are never used here.
    """
    try:
        tree = ast.parse(text)
    except SyntaxError as error:
        raise ValueError(
            "verifier observe.py source is not parseable for review key ids"
        ) from error
    assignments = [
        node.value
        for node in tree.body
        if isinstance(node, ast.Assign)
        and len(node.targets) == 1
        and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id == "TRUSTED_REVIEW_KEYS"
    ]
    if not assignments:
        return None
    if len(assignments) != 1:
        raise ValueError("verifier observe.py has multiple review-key pin assignments")
    value = assignments[0]
    if isinstance(value, ast.Dict):
        dict_node = value
    elif (
        isinstance(value, ast.Call)
        and isinstance(value.func, ast.Name)
        and value.func.id == "MappingProxyType"
        and len(value.args) == 1
        and not value.keywords
        and isinstance(value.args[0], ast.Dict)
    ):
        dict_node = value.args[0]
    else:
        raise ValueError("verifier observe.py review-key pin is not a dict literal")
    keys = []
    for key in dict_node.keys:
        if key is None or not isinstance(key, ast.Constant) or not isinstance(key.value, str):
            raise ValueError("verifier observe.py review-key pin has a non-string key")
        if not key.value:
            raise ValueError("verifier observe.py review-key pin has an empty key")
        keys.append(key.value)
    if len(keys) != len(set(keys)):
        raise ValueError("verifier observe.py review-key pin has duplicate keys")
    return sorted(keys)


def tree_review_key_ids(root):
    """Key ids parsed from the verifier-root tree's ``observe.py``.

    Returns ``None`` when that file is absent or contains no
    parseable pin assignment (see ``parse_review_key_ids_from_source``);
    otherwise the sorted ids from the tree's own source text. This
    is the ROUND6 Stage 4 (H2) cross-check against the imported pin:
    in the normal production layout the imported module IS the
    tree's ``observe.py``, so the two must agree, and a record
    built or verified with a mismatched import/tree pair now
    refuses instead of silently binding the imported key list to
    the tree's file hashes. The remaining mitigation for a tree
    with no parseable assignment is unchanged: ceremony step 5
    recomputes the pinned fingerprint from the landed source text.
    """
    path = Path(root) / "src" / "az03_native" / "observe.py"
    if not path.is_file():
        return None
    return parse_review_key_ids_from_source(path.read_text(encoding="utf-8"))


def build_trust_record(root):
    """Build a trust record for the verifier tree at ``root``.

    Key ids are read from the imported verifier source's pin, never
    from a caller argument, bundle, or environment value, so a
    record cannot be built to claim a key the source does not pin.
    When the tree's ``observe.py`` contains a parseable pin, that
    tree pin must agree with the imported pin, or building refuses
    (ROUND6 Stage 4 H2); when it contains no parseable pin, the
    imported pin is used, as before. Building a record is NOT
    approval: approval is the ceremony's independent-channel
    decision to treat this record as current.
    """
    files = compute_verifier_files(root)
    imported = current_review_key_ids()
    tree_ids = tree_review_key_ids(root)
    if tree_ids is not None and tree_ids != imported:
        raise ValueError(
            "verifier-root observe.py review-key pin differs from imported verifier pin; "
            "trust record refused"
        )
    return {
        "schema": SCHEMA,
        "verifier_source_sha256": compute_verifier_source_sha256(files),
        "verifier_files": files,
        "review_key_ids": tree_ids if tree_ids is not None else imported,
    }


def verify_trust_record(record, root, *, approved_verifier_source_sha256=None):
    """Recompute the verifier tree at ``root`` and compare to ``record``.

    Fails closed on: a non-object or strict-field violation (any
    unknown field, including any key/flag field a bundle might try
    to inject, is refused); a missing, extra, hash-mismatched, or
    size-mismatched verifier file; an aggregate mismatch; a review
    key-id list that differs from the imported verifier source's
    pin; a review key-id list (or imported pin) that differs from
    the key ids parsed from the verifier-root tree's ``observe.py``
    source text, when that tree has a parseable pin (ROUND6 Stage 4
    H2); or, when an approved hash is supplied, any recorded or
    recomputed hash differing from it. Returns a passed/failed
    result dict; it never raises on malformed input.
    """
    try:
        if not isinstance(record, dict):
            raise ValueError("trust record must be an object")
        if set(record) != {
            "schema",
            "verifier_source_sha256",
            "verifier_files",
            "review_key_ids",
        }:
            raise ValueError("trust record has missing or unknown fields")
        if record["schema"] != SCHEMA:
            raise ValueError("unsupported trust record schema")
        if not _is_hex64(record["verifier_source_sha256"]):
            raise ValueError("trust record verifier source hash must be 64 lowercase hex")
        files = record["verifier_files"]
        if not isinstance(files, dict) or not files:
            raise ValueError("trust record verifier files required")
        for path, entry in files.items():
            if not isinstance(entry, dict) or set(entry) != {"sha256", "size"}:
                raise ValueError(f"trust record verifier file entry invalid: {path}")
            if not _is_hex64(entry["sha256"]) or type(entry["size"]) is not int:
                raise ValueError(f"trust record verifier file entry invalid: {path}")
            if entry["size"] < 0:
                raise ValueError(f"trust record verifier file size invalid: {path}")
        key_ids = record["review_key_ids"]
        if (
            not isinstance(key_ids, list)
            or any(not isinstance(key, str) or not key for key in key_ids)
            or key_ids != sorted(key_ids)
        ):
            raise ValueError("trust record review key ids must be a sorted list of strings")
        if approved_verifier_source_sha256 is not None:
            if not _is_hex64(approved_verifier_source_sha256):
                raise ValueError("approved verifier source hash must be 64 lowercase hex")
            if record["verifier_source_sha256"] != approved_verifier_source_sha256:
                raise ValueError("trust record verifier source hash differs from approved hash")
        recomputed = compute_verifier_files(root)
        for path, entry in files.items():
            actual = recomputed.get(path)
            if actual is None:
                raise ValueError(f"verifier file missing from current tree: {path}")
            if actual != entry:
                raise ValueError(f"verifier file mismatch: {path}")
        for path in recomputed:
            if path not in files:
                raise ValueError(f"verifier file not in trust record: {path}")
        aggregate = compute_verifier_source_sha256(recomputed)
        if aggregate != record["verifier_source_sha256"]:
            raise ValueError("recomputed verifier source hash differs from trust record")
        if (
            approved_verifier_source_sha256 is not None
            and aggregate != approved_verifier_source_sha256
        ):
            raise ValueError("recomputed verifier source hash differs from approved hash")
        if key_ids != current_review_key_ids():
            raise ValueError("trust record review key ids differ from pinned verifier source keys")
        # ROUND6 Stage 4 (H2): cross-check the record (and the
        # imported pin) against the key ids parsed from the
        # verifier-root tree's own observe.py source text. When the
        # tree has no parseable pin assignment this check is skipped
        # and the imported-pin check above still applies; when it
        # has one, any disagreement with the record or the imported
        # pin fails the record.
        tree_ids = tree_review_key_ids(root)
        if tree_ids is not None:
            if key_ids != tree_ids:
                raise ValueError(
                    "trust record review key ids differ from verifier-root observe.py pin"
                )
            if tree_ids != current_review_key_ids():
                raise ValueError(
                    "verifier-root observe.py pin differs from imported verifier pin"
                )
        return _result(
            "passed",
            [],
            {
                "verifier_source_sha256": aggregate,
                "files": len(recomputed),
                "review_key_ids": list(key_ids),
            },
        )
    except (ValueError, TypeError, OSError) as error:
        return _result("failed", [str(error)], {})


def load_dependency_lock(path):
    """Strict-load a verifier dependency lock file."""
    raw = Path(path).read_text(encoding="utf-8-sig")

    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON key in dependency lock: {key}")
            result[key] = value
        return result

    data = json.loads(raw, object_pairs_hook=unique)
    if not isinstance(data, dict) or set(data) != {"schema", "packages"}:
        raise ValueError("dependency lock requires schema and packages only")
    if data["schema"] != DEPENDENCY_LOCK_SCHEMA:
        raise ValueError("unsupported dependency lock schema")
    if not isinstance(data["packages"], list) or not data["packages"]:
        raise ValueError("dependency lock packages required")
    for package in data["packages"]:
        if not isinstance(package, dict) or set(package) != {
            "name",
            "pinned",
            "required_for",
            "declared_in",
        }:
            raise ValueError("dependency lock package has missing or unknown fields")
        if not isinstance(package["name"], str) or not package["name"]:
            raise ValueError("dependency lock package name required")
        if not isinstance(package["pinned"], str) or not package["pinned"].startswith("=="):
            raise ValueError("dependency lock pin must be an exact == version")
    names = [package["name"] for package in data["packages"]]
    if len(names) != len(set(names)):
        raise ValueError("dependency lock package names must be unique")
    return data


def check_verifier_dependencies(lock, installed=None):
    """Refuse (never warn-only) on any verifier dependency mismatch.

    ``lock`` is a loaded lock dict (see load_dependency_lock).
    ``installed`` maps package name -> installed version string; when
    omitted it is read from the current environment's package
    metadata -- for the version actually installed, not for any
    version a bundle, flag, or environment variable claims. A
    missing package, an unknown lock package, or a version differing
    from the exact pin fails. This is refusal for the verifier path,
    matching the verifier's fail-closed behaviour elsewhere: a
    different cryptography build must not silently verify reviews.
    """
    try:
        if not isinstance(lock, dict) or set(lock) != {"schema", "packages"}:
            raise ValueError("dependency lock requires schema and packages only")
        if lock["schema"] != DEPENDENCY_LOCK_SCHEMA:
            raise ValueError("unsupported dependency lock schema")
        if installed is None:
            installed = {}
            for package in lock["packages"]:
                try:
                    installed[package["name"]] = metadata.version(package["name"])
                except metadata.PackageNotFoundError:
                    installed[package["name"]] = None
        if not isinstance(installed, dict):
            raise ValueError("installed dependency versions must be a mapping")
        for package in lock["packages"]:
            name = package["name"]
            pinned = package["pinned"]
            if not isinstance(pinned, str) or not pinned.startswith("=="):
                raise ValueError(f"dependency lock pin must be an exact == version: {name}")
            version = installed.get(name)
            if version is None:
                raise ValueError(f"verifier dependency missing: {name}")
            if "==" + str(version) != pinned:
                raise ValueError(
                    f"verifier dependency mismatch: {name} installed {version} != pinned {pinned}"
                )
        return _result(
            "passed",
            [],
            {"packages": {p["name"]: p["pinned"] for p in lock["packages"]}},
        )
    except (ValueError, TypeError, KeyError) as error:
        return _result("failed", [str(error)], {})


def check_activation_inputs(
    certificate,
    trust_record,
    verifier_root,
    *,
    approved_verifier_source_sha256=None,
    dependency_lock=None,
    installed=None,
):
    """Activation-reader gate: verified release record + trust record only.

    ``certificate`` must be the OUTPUT of ``certify()`` (status
    ``passed`` with ``live_activation_allowed`` exactly True -- a
    truthy bundle flag is not accepted, because the check uses
    ``is True``). ``trust_record`` must pass
    ``verify_trust_record()`` against ``verifier_root`` (and against
    the approved hash, when supplied). When ``dependency_lock`` is
    supplied, ``check_verifier_dependencies()`` must also pass;
    when it is omitted, this gate refuses, because an activation
    reader without a dependency pin cannot prove the verifier build
    it ran under. No bundle field, environment variable, caller
    flag, or key carried in any input is ever read as trust: the
    strict trust-record field set already refuses injected key
    fields, and this function reads no other trust source. Passing
    this gate does NOT activate Live: ``observe.request_activation()``
    (explicit operator action + confirmation + capability binding)
    and the native Controller guard change are still required, and
    the native guard still refuses production Live on its own.
    """
    reasons = []
    details = {}
    if not isinstance(certificate, dict):
        return _result("failed", ["certificate must be an object"], {})
    if (
        certificate.get("status") != "passed"
        or certificate.get("live_activation_allowed") is not True
    ):
        reasons.append("certificate is not passed with live activation allowed")
    trust = verify_trust_record(
        trust_record,
        verifier_root,
        approved_verifier_source_sha256=approved_verifier_source_sha256,
    )
    if trust["status"] != "passed":
        reasons.extend(f"trust record: {reason}" for reason in trust["reasons"])
    else:
        details["trust"] = trust["details"]
    if dependency_lock is None:
        reasons.append("verifier dependency lock required for activation trust check")
    else:
        deps = check_verifier_dependencies(dependency_lock, installed=installed)
        if deps["status"] != "passed":
            reasons.extend(f"dependency: {reason}" for reason in deps["reasons"])
        else:
            details["dependencies"] = deps["details"]
    if reasons:
        return _result("failed", reasons, details)
    return _result("passed", [], details)
