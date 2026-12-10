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
import sys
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

    ROUND8 Stage 2: annotated assignments (``AnnAssign``) are covered
    on the same terms as plain assignments -- ``TRUSTED_REVIEW_KEYS:
    dict = {...}`` and ``TRUSTED_REVIEW_KEYS =
    MappingProxyType({...})`` with an annotation parse exactly like
    their unannotated forms. An annotation-only declaration (no
    value) assigns nothing and does not count as an assignment, so
    it still returns ``None`` rather than inventing a pin; an
    annotated assignment combined with a plain assignment counts
    as multiple assignments and refuses.
    """
    try:
        tree = ast.parse(text)
    except SyntaxError as error:
        raise ValueError(
            "verifier observe.py source is not parseable for review key ids"
        ) from error
    assignments = []
    for node in tree.body:
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id == "TRUSTED_REVIEW_KEYS"
        ):
            assignments.append(node.value)
        elif (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "TRUSTED_REVIEW_KEYS"
            and node.value is not None
        ):
            assignments.append(node.value)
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


# Verifier-local package roots: first-party code, never a lock package.
_LOCAL_VERIFIER_PACKAGES = frozenset({"az03_native", "az03_mt5"})


def verifier_third_party_imports(root):
    """AST-collected third-party top-level imports of the verifier scope.

    Scans every ``.py`` file under ``root/src/az03_native/`` (the
    trust-record scope) plus ``root/scripts/verify_az03_native_release.py``
    when present, with ``ast`` only -- a module name mentioned in a
    comment, docstring, or string literal is not an import and does
    not count, and a dynamic ``import_module("pkg...")`` string
    argument does count, so neither a grep miss nor a grep false
    positive can hide or invent a dependency. Standard-library
    modules (``sys.stdlib_module_names``) and verifier-local roots
    (``az03_native``, ``az03_mt5``) are excluded; everything else
    is third-party. Raises ``ValueError`` naming the file when a
    verifier file is not parseable, because an unparseable verifier
    cannot be audited. Returns the sorted third-party names.
    """
    root = Path(root)
    files = []
    src = root / "src" / "az03_native"
    if src.is_dir():
        for path in sorted(src.rglob("*.py")):
            if "__pycache__" not in path.parts:
                files.append(path)
    script = root / "scripts" / "verify_az03_native_release.py"
    if script.is_file():
        files.append(script)
    stdlib = set(getattr(sys, "stdlib_module_names", ()))
    third_party = set()
    for path in files:
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeError, OSError) as error:
            raise ValueError(
                f"verifier file is not parseable for import audit: "
                f"{path.relative_to(root).as_posix() if path.is_relative_to(root) else path}"
            ) from error
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    third_party.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom):
                if node.level == 0 and node.module:
                    third_party.add(node.module.split(".")[0])
            elif isinstance(node, ast.Call):
                func = node.func
                name = None
                if isinstance(func, ast.Name) and func.id == "import_module":
                    name = "import_module"
                elif (
                    isinstance(func, ast.Attribute)
                    and func.attr == "import_module"
                ):
                    name = "import_module"
                if name is not None and node.args:
                    arg = node.args[0]
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        third_party.add(arg.value.split(".")[0])
    return sorted(third_party - stdlib - _LOCAL_VERIFIER_PACKAGES)


def audit_verifier_dependencies(lock, root):
    """ROUND8 Stage 2 lock-vs-import audit (fail on any drift).

    Compares the dependency lock's package names against
    ``verifier_third_party_imports(root)`` exactly: an imported
    third-party package missing from the lock is an unpinned
    verifier dependency, and a locked package no verifier file
    imports is a stale pin -- both fail, because either drift
    means the lock no longer describes the verifier that runs.
    This audit is a reviewed-change-time check, not a runtime
    gate inside ``check_activation_inputs()``: fixture verifier
    trees deliberately contain no real verifier imports, so
    wiring it into the activation gate would refuse fixture
    activation tests for a reason unrelated to trust. The audit
    result for the real tree at ``448dcb2`` is: imports
    ``{cryptography}`` == lock ``{cryptography}`` -- no lock
    change was needed, and the lock file is unchanged by this
    stage. Returns a passed/failed result dict; it never raises
    on malformed input.
    """
    try:
        if not isinstance(lock, dict) or set(lock) != {"schema", "packages"}:
            raise ValueError("dependency lock requires schema and packages only")
        if lock["schema"] != DEPENDENCY_LOCK_SCHEMA:
            raise ValueError("unsupported dependency lock schema")
        if not isinstance(lock["packages"], list) or not lock["packages"]:
            raise ValueError("dependency lock packages required")
        names = []
        for package in lock["packages"]:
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
            names.append(package["name"])
        if len(names) != len(set(names)):
            raise ValueError("dependency lock package names must be unique")
        imported = verifier_third_party_imports(root)
        locked = set(names)
        missing = sorted(set(imported) - locked)
        stale = sorted(locked - set(imported))
        reasons = []
        if missing:
            reasons.append(
                "verifier imports third-party package(s) missing from dependency lock: "
                + ", ".join(missing)
            )
        if stale:
            reasons.append(
                "dependency lock names package(s) no verifier file imports: " + ", ".join(stale)
            )
        if reasons:
            return _result("failed", reasons, {"third_party_imports": imported})
        return _result(
            "passed",
            [],
            {"third_party_imports": imported, "packages": sorted(locked)},
        )
    except (ValueError, TypeError, OSError) as error:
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

    ROUND8 Stage 2 review-age policy (refuse, never silently
    accept): the certificate's ``review_max_age_days`` stamp must
    be an integer (booleans refused) no looser than the production
    policy of 90 days (``observe.REVIEW_MAX_AGE_DAYS``). A stamp of
    ``None`` -- the age rule disabled for test/deterministic
    ``certify()`` callers -- refuses, as does a missing stamp or
    a stamp looser than 90 days, because such a certificate may
    rest on an arbitrarily stale review. A stricter stamp (fewer
    than 90 days) passes: its review is at least as fresh as the
    production policy requires. The production verify script
    passes no ``review_max_age_days``, so production certificates
    stamp exactly 90 and are unaffected.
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
    stamp = certificate.get("review_max_age_days")
    if type(stamp) is not int or not 0 <= stamp <= observe_module.REVIEW_MAX_AGE_DAYS:
        reasons.append(
            "certificate review_max_age_days is not the production review-age policy: "
            "it must be an integer no looser than 90 days; None (age rule disabled), "
            "a missing stamp, or a looser stamp is refused for activation"
        )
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
