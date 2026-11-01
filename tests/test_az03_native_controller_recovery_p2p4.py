"""ROUND16 P4 Python mirrors: the controller recovery fixture's two
layers (unverifiable fake head, then the 258-unit path bound) and the
short-root home arithmetic.

Native fix lives in mt5/Tests/AZ03/ControllerCases.mqh
(AZControllerShortRoot + a genuinely published head/coverage fixture)
and is NOT RUN on this machine. Python mirrors are not native
execution evidence. No Live, MT5, Telegram, production attach,
migration commit, or private-state handling occurs here. All
bindings/values are synthetic fixtures.

Layer 1 (baseline): the old recovery fixture hand-built a proof head
with last_sequence 1, last_digest 64x"a", first_sequence 0, and empty
manifest/batch fields. No writer ever published it, so no cursor can
verify it: native VerifyHeadBasics refuses it first on the manifest
digest mismatch (and would also refuse first_sequence != 1); the
Python mirror refuses the same head at the batch-name walk (empty
name cannot equal the canonical batch name). Timer therefore never
reached the path bound on the baseline at all.

Layer 2 (current tree): Timer configures its proof store on the
controller owner directory BEFORE replay, so on a machine whose
Common path is 58 units the long-root owner home (108 relative
characters) resolves to a 259-unit artifact destination and refuses
with operating_path_capacity. The short tester root (105 relative
characters) resolves to 256 units and fits. The bound itself is
unchanged; only the fixture root moved, and only for this case.
"""

from az03_native import clock_producer as cp
from az03_native.service_contracts import (
    MemoryProofStore,
    proof_home_capacity,
    resolve_proof_home,
    utf16_units,
)

BINDING = {"server": "round14-fixture", "login": "1", "symbol": "NAS100",
           "magic": "9821"}
NONCE = "0123456789abcdef" * 2  # exactly 32 lowercase hex characters


def _fake_head():
    """The old recovery fixture's hand-built head, verbatim in shape:
    last_sequence 1 with a 64x"a" digest, but first_sequence 0 and
    empty manifest/batch fields -- never published by any writer."""
    return {"binding": dict(BINDING), "first_sequence": 0, "last_sequence": 1,
            "last_digest": "a" * 64, "last_batch_name": "",
            "last_batch_sha256": "", "retained_record_count": 1,
            "retained_byte_count": 100, "manifest_digest": ""}


def _drive_cursor_to_status(cursor, head, store, lineages):
    status = cursor.reset_and_verify(head, store, lineages)
    while status == cp.ReplayStatus.PENDING:
        status = cursor.advance(head, store, lineages)
    return status


def test_recovery_fake_head_refused_by_replay():
    """The old hand-built head verifies nowhere: the Python mirror
    refuses it at the batch-name walk, the native at the manifest
    digest first -- either way Timer could never accept the frame."""
    store = MemoryProofStore()
    cursor = cp.ReplayCursor()
    status = _drive_cursor_to_status(cursor, _fake_head(), store, [])
    assert status == cp.ReplayStatus.ERROR
    assert cursor.error_code() != ""


def _genuine_single_quote_head():
    """Publish exactly what the native fixture now publishes: one
    quote record (sequence 1, previous digest empty) through a real
    writer, and return (store, head, record digest, lineage id)."""
    store = MemoryProofStore()
    writer = cp.ProofWriter(store, binding=BINDING)
    writer.begin()
    lineage_id = "lineage-test-recovery"
    payload = {"symbol": "NAS100", "server_msc": 1_700_010_802_000,
               "observed_uptime_msc": 50000, "active_lease_record": 0,
               "bid": 999.0, "ask": 1000.0}
    record = cp.quote_record(BINDING, 1, "", lineage_id, payload)
    encoded = cp.encode_proof_record(record)
    record = dict(record, digest=encoded["digest"])
    writer.commit([record], [])
    return store, writer.head, record["digest"], lineage_id


def test_recovery_genuine_head_accepted_with_empty_coverage():
    """A genuinely published single-quote head verifies READY, and
    its coverage is empty: a quote-only batch folds no rows. Both
    the empty checkpoint lineages (the legacy learn case -- before
    ROUND20 Item 3 the policy Confirm stored no lineages, so the
    cursor learned; Item 3 installs the policy lineage at
    authorization) and a matching lineage array (the native fixture
    cursor's case) must verify."""
    store, head, record_digest, lineage_id = _genuine_single_quote_head()
    assert head["last_sequence"] == 1
    assert head["last_digest"] == record_digest
    assert head["first_sequence"] == 1
    assert head["last_batch_name"] != ""
    assert head["last_batch_sha256"] != ""
    for lineages in ([], [{"id": lineage_id,
                           "historical_digest": "c" * 64,
                           "policy_digest": "d" * 64,
                           "generation": 1, "active": True}]):
        cursor = cp.ReplayCursor()
        status = _drive_cursor_to_status(cursor, head, store, lineages)
        assert status == cp.ReplayStatus.READY
        coverage = cursor.ready_coverage()
        assert coverage["rows"] == []
        assert coverage["row_proof_records"] == []
        assert coverage["proof_chain_digests"] == []


def _owner_home(root):
    """Controller owner directory: root + 64-hex binding hash + "/"."""
    return root + "a" * 64 + "/"


def test_recovery_owner_home_bound_arithmetic():
    """On a 58-unit Common path (the reporting machine), the
    long-root owner home resolves to 173 units and its 86-unit
    artifact destination is 259 -- refused; the short-root home
    resolves to 170 units and its destination is 256 -- accepted.
    The 258 bound is identical in both cases."""
    common = "C:\\" + "x" * 55
    assert utf16_units(common) == 58
    long_home = _owner_home("AZ03-Test/" + NONCE + "/")
    short_home = _owner_home("AZ03-T/" + NONCE + "/")
    assert utf16_units(long_home) == 108
    assert utf16_units(short_home) == 105
    long_resolved = resolve_proof_home(long_home, common)
    short_resolved = resolve_proof_home(short_home, common)
    assert utf16_units(long_resolved) == 173
    assert utf16_units(short_resolved) == 170
    assert utf16_units(long_resolved) + 86 == 259
    assert utf16_units(short_resolved) + 86 == 256
    assert proof_home_capacity(long_home, common) is False
    assert proof_home_capacity(short_home, common) is True
