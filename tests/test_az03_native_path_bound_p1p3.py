"""ROUND16 P1 + P3 Python mirrors: canonical artifact publication path
bound (258 resolved UTF16 units) and the positive Timer fixture root
decision. Native cases with the same names live in
mt5/Tests/AZ03/ClockProducerCases.mqh (P1) and
mt5/Tests/AZ03/ClockIntegrationCases.mqh (P3) and are NOT RUN on this
machine. Python mirrors are not native execution evidence. No Live,
MT5, Telegram, production attach, migration commit, or private-state
handling occurs here. All bindings/values are synthetic fixtures.

Bound definition (both languages): the RESOLVED physical home -- an
absolute home as given, or a Common Files relative home resolved to
``<common>\\Files\\<home>`` -- must end with a separator, and its
longest final destination (home + 86-unit artifact suffix) must be at
most 258 UTF16 units (supplementary characters count twice). A
258-unit destination ACCEPTS; a 259-unit destination REFUSES, before
any write, with full 64-hex names never truncated.
"""

import hashlib

import pytest

from az03_native import clock_producer as cp
from az03_native.service_contracts import (
    MemoryProofStore,
    proof_home_capacity,
    proof_path_capacity,
    resolve_proof_home,
    utf16_units,
)
from az03_native.service_contracts import (
    tester_storage_directory as storage_directory,
)
from az03_native.service_contracts import (
    tester_storage_root_valid as storage_root_valid,
)

BINDING = {"server": "round14-fixture", "login": "1", "symbol": "NAS100",
           "magic": "1"}
NONCE = "0123456789abcdef" * 2  # exactly 32 lowercase hex characters
LONG_ROOT = "AZ03-Test/" + NONCE + "/"  # 43 characters
SHORT_ROOT = "AZ03-T/" + NONCE + "/"  # 40 characters (ROUND16 P3)
# A 58-unit Common path, matching the reporting Windows machine:
# "C:\" (3) + 55 ASCII characters = 58 UTF16 units.
COMMON58 = "C:\\" + "x" * 55
BINDING_HASH = hashlib.sha256(b"timer-binding").hexdigest()


def _record(sequence=1, previous=""):
    return {"binding": dict(BINDING), "sequence": sequence,
            "lineage_id": "lineage-1", "kind": "quote",
            "previous_digest": previous,
            "payload": {"symbol": "NAS100", "server_msc": 1,
                        "observed_uptime_msc": 0, "active_lease_record": 0,
                        "bid": 1.0, "ask": 1.0}}


def _pad_relative(root, target_resolved_units, common):
    """Grow a pad segment until the resolved home is exactly the target
    length in UTF16 units (each added ASCII char adds exactly one)."""
    segment = "p"
    while True:
        home = root + segment + "/"
        resolved = resolve_proof_home(home, common)
        if utf16_units(resolved) == target_resolved_units:
            return home, resolved
        assert utf16_units(resolved) < target_resolved_units
        segment += "x"


# ---------------------------------------------------------------- P1: bound


def test_absolute_258_accepts_and_259_refuses():
    accept = "C:\\" + "a" * 168 + "\\"  # 172 units; +86 = 258
    refuse = "C:\\" + "a" * 169 + "\\"  # 173 units; +86 = 259
    assert utf16_units(accept) == 172 and utf16_units(refuse) == 173
    assert proof_path_capacity(accept) is True
    assert proof_path_capacity(refuse) is False
    store = MemoryProofStore()
    cp.ProofWriter(store, binding=BINDING, absolute_home=accept)
    with pytest.raises(cp.ClockError) as exc:
        cp.ProofWriter(store, binding=BINDING, absolute_home=refuse)
    assert exc.value.code == "operating_path_capacity"


def test_unicode_bmp_counts_one_unit():
    assert utf16_units("\u00e9") == 1
    accept = "C:\\" + "\u00e9" * 168 + "\\"
    refuse = "C:\\" + "\u00e9" * 169 + "\\"
    assert utf16_units(accept) == 172 and utf16_units(refuse) == 173
    assert proof_path_capacity(accept) is True
    assert proof_path_capacity(refuse) is False


def test_unicode_supplementary_counts_two_units():
    astral = "\U0001f600"
    assert utf16_units(astral) == 2
    accept = "C:\\" + "a" * 166 + astral + "\\"  # 3+166+2+1 = 172
    refuse = "C:\\" + "a" * 167 + astral + "\\"  # 3+167+2+1 = 173
    assert utf16_units(accept) == 172 and utf16_units(refuse) == 173
    assert proof_path_capacity(accept) is True
    assert proof_path_capacity(refuse) is False


def test_codepoint_count_must_not_mask_a_259_unit_path():
    # 172 code points but 173 UTF16 units: code-point counting would
    # wrongly accept this path; unit counting refuses it.
    astral = "\U0001f600"
    home = "C:\\" + "a" * 167 + astral + "\\"
    assert len(home) == 172 and utf16_units(home) == 173
    assert proof_path_capacity(home) is False


def test_relative_resolution_exact_string():
    resolved = resolve_proof_home(LONG_ROOT, COMMON58)
    assert resolved == COMMON58 + "\\Files\\AZ03-Test\\" + NONCE + "\\"
    assert resolve_proof_home("AZ03-Test/" + NONCE + "/",
                              COMMON58 + "/") == resolved


def test_relative_258_accepts_and_259_refuses():
    home_ok, resolved_ok = _pad_relative(LONG_ROOT, 172, COMMON58)
    home_bad, resolved_bad = _pad_relative(LONG_ROOT, 173, COMMON58)
    assert utf16_units(resolved_ok) + 86 == 258
    assert utf16_units(resolved_bad) + 86 == 259
    assert proof_home_capacity(home_ok, COMMON58) is True
    assert proof_home_capacity(home_bad, COMMON58) is False
    store = MemoryProofStore()
    cp.ProofWriter(store, binding=BINDING, relative_home=home_ok,
                   common_data_path=COMMON58)
    with pytest.raises(cp.ClockError) as exc:
        cp.ProofWriter(store, binding=BINDING, relative_home=home_bad,
                       common_data_path=COMMON58)
    assert exc.value.code == "operating_path_capacity"


def test_relative_traversal_rooted_drive_and_separator_refuse():
    for bad in ("../escape/", "a/../b/", "/rooted/", "C:foo/",
                "AZ03-Test/" + NONCE):  # missing trailing separator
        with pytest.raises(ValueError, match="operating_path_capacity"):
            resolve_proof_home(bad, COMMON58)
        assert proof_home_capacity(bad, COMMON58) is False
    # A relative home without a Common root cannot resolve at all.
    with pytest.raises(ValueError, match="operating_path_capacity"):
        resolve_proof_home(LONG_ROOT, None)


def test_no_publication_on_absolute_refusal():
    store = MemoryProofStore()
    with pytest.raises(cp.ClockError):
        cp.ProofWriter(store, binding=BINDING,
                       absolute_home="C:\\" + "x" * 300 + "\\")
    assert store.batches == {} and store.artifacts == {}
    assert getattr(store, "latest_head", None) is None


def test_no_publication_on_relative_refusal():
    home_bad, _ = _pad_relative(LONG_ROOT, 173, COMMON58)
    store = MemoryProofStore()
    with pytest.raises(cp.ClockError):
        cp.ProofWriter(store, binding=BINDING, relative_home=home_bad,
                       common_data_path=COMMON58)
    assert store.batches == {} and store.artifacts == {}


def test_failed_commit_writes_nothing():
    store = MemoryProofStore()
    writer = cp.ProofWriter(store, binding=BINDING)
    writer.begin()
    big = _record()
    big["payload"] = dict(big["payload"], symbol="X" * 70000)
    with pytest.raises(cp.ClockError):
        writer.commit([big], [])
    assert writer.head["last_sequence"] == 0
    assert store.batches == {} and store.artifacts == {}
    assert getattr(store, "latest_head", None) is None


def test_failed_construction_leaves_no_writer_and_store_stays_usable():
    store = MemoryProofStore()
    with pytest.raises(cp.ClockError):
        cp.ProofWriter(store, binding=BINDING,
                       absolute_home="C:\\" + "x" * 300 + "\\")
    # Python has no reconfigure: the refusal escapes construction, so
    # no stale writer exists; a good writer on the same store works.
    writer = cp.ProofWriter(store, binding=BINDING)
    writer.begin()
    head = writer.commit([_record()], [])
    assert head["last_sequence"] == 1


def test_canonical_publication_uses_full_names_only():
    store = MemoryProofStore()
    writer = cp.ProofWriter(store, binding=BINDING)
    writer.begin()
    data = b"pathbound-body"
    sha = hashlib.sha256(data).hexdigest()
    head = writer.commit([_record()], [(sha, data)])
    assert head["last_sequence"] == 1
    assert sha in store.artifacts and len(sha) == 64
    assert store.read_artifact(sha) == data
    batch_name = head["last_batch_name"]
    assert len(batch_name) == 71 and store.read_batch(batch_name) is not None
    # A truncated 63-hex name is not an address: it is absent, and a
    # put under it refuses instead of silently shortening.
    truncated = sha[:63]
    assert truncated not in store.artifacts
    with pytest.raises(ValueError):
        store.read_artifact(truncated)
    with pytest.raises(ValueError):
        store.put_artifact(truncated, data)


class _TamperStore(MemoryProofStore):
    """Reads back corrupted artifact bytes after any put."""

    def read_artifact(self, sha256):
        return b"tampered"


def test_canonical_readback_failure_blocks_head_advance():
    store = _TamperStore()
    writer = cp.ProofWriter(store, binding=BINDING)
    writer.begin()
    data = b"pathbound-body"
    sha = hashlib.sha256(data).hexdigest()
    with pytest.raises(cp.ClockError):
        writer.commit([_record()], [(sha, data)])
    assert writer.head["last_sequence"] == 0
    assert getattr(store, "latest_head", None) is None


def test_existing_artifact_mismatch_refuses():
    store = MemoryProofStore()
    data = b"pathbound-body"
    sha = hashlib.sha256(data).hexdigest()
    store.artifacts[sha] = b"foreign-bytes"
    writer = cp.ProofWriter(store, binding=BINDING)
    writer.begin()
    with pytest.raises(ValueError):
        writer.commit([_record()], [(sha, data)])
    assert writer.head["last_sequence"] == 0
    assert getattr(store, "latest_head", None) is None


# ---------------------------------------------------------------- P3: decision


def test_short_root_valid_and_nonce_intact():
    assert storage_root_valid(LONG_ROOT) is True
    assert storage_root_valid(SHORT_ROOT) is True
    assert len(LONG_ROOT) == 43 and len(SHORT_ROOT) == 40
    long_dir = storage_directory(LONG_ROOT, BINDING_HASH)
    short_dir = storage_directory(SHORT_ROOT, BINDING_HASH)
    assert len(long_dir) == 108 and len(short_dir) == 105
    assert long_dir[10:42] == NONCE and short_dir[7:39] == NONCE
    assert long_dir == LONG_ROOT + BINDING_HASH + "/"
    assert short_dir == SHORT_ROOT + BINDING_HASH + "/"


def test_short_root_malformed_refused():
    bad_roots = [
        "AZ03-T/" + NONCE[:31] + "/",  # nonce shortened: never allowed
        "AZ03-T/" + "g" + NONCE[1:] + "/",  # non-hex nonce character
        "AZ03-T/" + NONCE,  # missing trailing separator
        "AZ03-X/" + NONCE + "/",  # wrong prefix
        "AZ03-Test/" + NONCE.upper() + "/",  # uppercase hex
    ]
    for root in bad_roots:
        assert storage_root_valid(root) is False
        with pytest.raises(ValueError, match="storage_namespace"):
            storage_directory(root, BINDING_HASH)


def test_production_root_is_not_a_tester_root():
    assert storage_root_valid("AZ03-Native/") is False
    with pytest.raises(ValueError, match="storage_namespace"):
        storage_directory("AZ03-Native/", BINDING_HASH)


def test_reporting_machine_arithmetic_long_refuses_short_accepts():
    assert utf16_units(COMMON58) == 58
    long_dir = storage_directory(LONG_ROOT, BINDING_HASH)
    short_dir = storage_directory(SHORT_ROOT, BINDING_HASH)
    long_resolved = resolve_proof_home(long_dir, COMMON58)
    short_resolved = resolve_proof_home(short_dir, COMMON58)
    assert utf16_units(long_resolved) == 173
    assert utf16_units(short_resolved) == 170
    assert utf16_units(long_resolved) + 86 == 259
    assert utf16_units(short_resolved) + 86 == 256
    assert utf16_units(long_resolved) - utf16_units(short_resolved) == 3
    assert proof_home_capacity(long_dir, COMMON58) is False
    assert proof_home_capacity(short_dir, COMMON58) is True
    store = MemoryProofStore()
    with pytest.raises(cp.ClockError):
        cp.ProofWriter(store, binding=BINDING, relative_home=long_dir,
                       common_data_path=COMMON58)
    cp.ProofWriter(store, binding=BINDING, relative_home=short_dir,
                   common_data_path=COMMON58)


def test_short_root_overlimit_still_refuses():
    # Even in the tester namespace, an overlimit home must refuse.
    home_bad, resolved_bad = _pad_relative(SHORT_ROOT, 173, COMMON58)
    assert utf16_units(resolved_bad) + 86 == 259
    assert proof_home_capacity(home_bad, COMMON58) is False
    with pytest.raises(cp.ClockError):
        cp.ProofWriter(MemoryProofStore(), binding=BINDING,
                       relative_home=home_bad, common_data_path=COMMON58)
