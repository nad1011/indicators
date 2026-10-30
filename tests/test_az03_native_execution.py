"""Execution wire and isolation boundaries; account operations stay native-only."""

import json
import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]


def test_execution_tester_requires_explicit_capability_before_launch():
    result = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-File",
            str(ROOT / "scripts/test_az03_mql5.ps1"),
            "-Suite",
            "execution_tester",
            "-RunRoot",
            str(ROOT / ".tmp/az03-native-tests"),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert (
        "ExecutionTestTrading requires execution_tester and private demo binding" in result.stderr
    )


@pytest.mark.skipif(
    os.environ.get("AZ03_NATIVE_INTEGRATION") != "1",
    reason="explicit guarded native execution only",
)
def test_native_execution_observations():
    from test_az03_native_runner import _run_fresh_native

    _run_fresh_native("execution")
    evidence = json.loads(
        (ROOT / ".tmp/az03-native-tests/latest-execution.json").read_text(encoding="utf-8-sig")
    )
    cases = json.loads(Path(evidence["artifacts"]["summary"]["path"]).read_text())["cases"]
    assert cases["unknown_acceptance_restart"]["send_count"] == 1
    assert cases["execution_guards"]["passed"] is True


def _wire_sample(kind):
    from test_az03_native_contracts import event

    schema = json.loads((ROOT / "contracts/az03-native-v1.schema.json").read_text())
    common = event()

    def sample(spec):
        if "$ref" in spec:
            return sample(schema["$defs"][spec["$ref"].split("/")[-1]])
        if "anyOf" in spec:
            return None
        if "const" in spec:
            return spec["const"]
        if "enum" in spec:
            return spec["enum"][0]
        kind = spec["type"]
        if kind == "object":
            result = {
                key: sample(value)
                for key, value in spec["properties"].items()
                if key in spec.get("required", [])
            }
            if "binding" in result:
                result["binding"] = common["binding"]
            if result.get("time_basis") == "utc":
                result["utc"] = common["utc"]
            return result
        if kind == "array":
            return []
        return {
            "string": common["utc"] if spec.get("format") == "date-time" else "1",
            "number": 1.0,
            "integer": 1,
            "boolean": False,
        }[kind]

    return sample(schema["$defs"][kind])


@pytest.mark.parametrize(
    "kind,fields",
    [
        (
            "position_state",
            {
                "identifier": "9007199254740993",
                "order_id": "9007199254740995",
                "filled_lots": 2.0,
                "closed_lots": 0.5,
                "price_loss": 100.06,
            },
        ),
        (
            "intent",
            {
                "order_id": "9007199254740995",
                "position_id": "9007199254740993",
                "created_server": 123456789,
                "requested_sl": 950.0,
                "requested_tp": 1112.60,
            },
        ),
    ],
)
def test_execution_wire_members_are_complete_bundles(kind, fields):
    from az03_native.contracts import validate_record

    record = _wire_sample(kind)
    if kind == "intent":
        fields = {**fields, "plan": _wire_sample("plan")}
    record.update(fields)
    assert validate_record(record, kind) == record
    for field in fields:
        broken = {key: value for key, value in record.items() if key != field}
        with pytest.raises(ValueError):
            validate_record(broken, kind)


def test_execution_wire_rejects_numeric_native_identifiers():
    from az03_native.contracts import validate_record

    record = _wire_sample("position_state")
    record.update(
        identifier=9007199254740993,
        order_id="1",
        filled_lots=2.0,
        closed_lots=0.0,
        price_loss=100.0,
    )
    with pytest.raises(ValueError):
        validate_record(record, "position_state")


def test_execution_tick_provenance_checks_every_native_time_and_price():
    import struct
    from datetime import UTC, datetime

    from az03_native.fixtures import validate_execution_ticks

    first = int(datetime(2025, 12, 30, tzinfo=UTC).timestamp())
    data = bytearray()
    for minute in range(4320):
        opening = 100.0 + (minute % 10) * 0.01
        for index, bid in enumerate((opening, opening + 0.03, opening - 0.03, opening + 0.01)):
            stamp = first + minute * 60 + index * 15
            data.extend(struct.pack("<qqddd", stamp, stamp * 1000, bid, bid + 0.02, bid))
    assert validate_execution_ticks(bytes(data))
    for offset in (0, 8, 16, 24, 32, len(data) - 1):
        changed = bytearray(data)
        changed[offset] ^= 1
        assert not validate_execution_ticks(bytes(changed))
    assert not validate_execution_ticks(bytes(data[:-1]))


def test_execution_events_preserve_native_identity_reason_and_time():
    from test_az03_native_contracts import event

    from az03_native.contracts import validate_record

    record = {
        **event(),
        "ticket": "9007199254740995",
        "ticket_basis": "order",
        "order_id": "9007199254740995",
        "position_id": "9007199254740997",
        "deal_id": "9007199254740999",
        "reason": "4",
        "server_msc": 1234567890123,
    }
    assert validate_record(record, "event") == record
    for name in ("ticket_basis", "order_id", "position_id", "deal_id", "reason", "server_msc"):
        with pytest.raises(ValueError):
            validate_record({key: value for key, value in record.items() if key != name}, "event")
    for name in ("order_id", "position_id", "deal_id"):
        with pytest.raises(ValueError):
            validate_record({**record, name: 9007199254740997}, "event")
    with pytest.raises(ValueError):
        validate_record({**record, "ticket_basis": "inferred_position"}, "event")


def test_protection_conflict_wire_requires_expected_and_observed_proof():
    from az03_native.contracts import validate_record

    record = {
        **_wire_sample("intent"),
        "action": "protection_conflict",
        "plan": _wire_sample("plan"),
        "order_id": "701",
        "position_id": "901",
        "created_server": 123456789,
        "requested_sl": 950.0,
        "requested_tp": 1112.5,
        "observed_sl": 940.0,
        "observed_tp": 1120.0,
        "snapshot_digest": "a" * 64,
    }
    assert validate_record(record, "intent") == record
    for name in ("observed_sl", "observed_tp", "snapshot_digest", "requested_sl", "requested_tp"):
        with pytest.raises(ValueError):
            validate_record({key: value for key, value in record.items() if key != name}, "intent")

    for invalid in ("", "a" * 63, "g" * 64, "a" * 64 + "\n"):
        with pytest.raises(ValueError):
            validate_record({**record, "snapshot_digest": invalid}, "intent")


# ---------------------------------------------------------------------------
# ROUND6 Stage 5 (O1 regression, TEST FIXTURE only)
#
# The native executor/journal/commit logic has no Python mirror in
# src/az03_native (execution stays native-only; this file's other tests
# cover wire/contracts only). The two tests below therefore do two things
# that are runnable on Linux without MT5:
#  1. pin the native source ordering that makes the behaviour correct
#     (receipt before TP loop, commit before send, poison on failed
#     write, exact-target management guard, controller phase gate);
#  2. run a small abstract model that follows exactly those orderings
#     through the failure scenario, so the assertions themselves are
#     executed here. The native case
#     AZExecutionTPCorrectionJournalFailureCases (ExecutionCases.mqh)
#     is the authoritative test and is labelled NOT RUN on Linux.
# Nothing here is real broker evidence and no fixture value is a trade.
# ---------------------------------------------------------------------------


class _O1Error(Exception):
    pass


class _O1Journal:
    """Journal with the native commit/poison semantics, in miniature.

    A commit is three writes (header, payload, commit marker). A refused
    write poisons the journal and leaves durable state untouched, exactly
    as CAZJournal::Commit does (Journal.mqh): on failure it sets the
    poison flag, closes the session and returns journal_write, and the
    cursor advances only after both flushes succeed.
    """

    def __init__(self, sequence=1, intents=(), position_target=None):
        self.sequence = sequence
        self.intents = list(intents)
        self.position_target = position_target
        self.poisoned = False
        self.write_count = 0
        self.fail_at = None

    def commit(self, intents, position_target):
        if self.poisoned:
            raise _O1Error("journal_unavailable")
        for _ in range(3):
            self.write_count += 1
            if self.fail_at is not None and self.write_count == self.fail_at:
                self.fail_at = None
                self.poisoned = True
                raise _O1Error("journal_write")
        self.sequence += 1
        self.intents = list(intents)
        self.position_target = position_target


class _O1Executor:
    """Abstract mirror of CAZExecutor::ReconcileOne/SubmitAmend ordering.

    Reconcile: durable reconciliation commit first; only then the
    volatile receipt advances (m_reconciliation_sequence++); only then
    the TP-correction loop runs SubmitAmend, which commits the
    tp_correction intent before any send. Management is blocked while
    the durable state target differs from the live broker target.
    """

    PLAN_TARGET = 1112.5
    ACTUAL_TARGET = 1112.60

    def __init__(self, journal, live_target):
        self.journal = journal
        self.live_target = live_target
        self.receipt = 0
        self.reconciled_digest = None
        self.sends = 0
        self.reconciled = False

    def management_blocked(self):
        return self.journal.position_target != self.live_target

    def reconcile(self):
        if not self.reconciled:
            self.journal.commit([("entry", "filled")], self.ACTUAL_TARGET)
            self.reconciled = True
        # Volatile receipt: deliberately before the TP-correction work
        # below, and never moved to the end (late-readiness recovery).
        self.receipt += 1
        self.reconciled_digest = "sample-digest"
        if self.journal.position_target != self.live_target:
            self._submit_tp_correction()
        else:
            self._resolve_correction()
        return True

    def _submit_tp_correction(self):
        intents = self.journal.intents + [("tp_correction", "unknown")]
        self.journal.commit(intents, self.journal.position_target)
        # Commit-before-send: the send is only reached after the commit.
        self.sends += 1
        self.live_target = self.ACTUAL_TARGET

    def _resolve_correction(self):
        intents = [
            (action, "filled" if action == "tp_correction" else status)
            for action, status in self.journal.intents
        ]
        if intents != self.journal.intents:
            self.journal.commit(intents, self.journal.position_target)


def test_o1_native_source_ordering_pins_receipt_commit_and_guards():
    execution = (ROOT / "mt5/Include/AZ03/Execution.mqh").read_text()
    journal = (ROOT / "mt5/Include/AZ03/Journal.mqh").read_text()
    management = (ROOT / "mt5/Include/AZ03/Management.mqh").read_text()
    controller = (ROOT / "mt5/Include/AZ03/Controller.mqh").read_text()
    # Receipt advances before the TP-correction loop, not after it.
    assert execution.index("m_reconciliation_sequence++;") < execution.index(
        "return SubmitAmend(i,m_state.value.positions[i].current_stop,"
        "m_state.value.positions[i].target,true,error);"
    )
    # SubmitAmend commits the correction intent before it sends.
    amend = execution[execution.index("bool SubmitAmend(") :]
    amend = amend[: amend.index("public:")]
    assert amend.index("if(!Commit(next,error)) return false;") < amend.index(
        "m_broker.Send(request,result,error);"
    )
    # Journal: failed append poisons and reports journal_write; the
    # sequence cursor moves only after the commit marker write.
    commit = journal[journal.index("bool Commit(const AZState &state") :]
    commit = commit[: commit.index("bool CommitFeed")]
    assert "journal_write" in commit and "m_poisoned=true" in commit
    assert commit.index("m_file.Write(commit)") < commit.index("m_sequence=next;")
    # Management blocks unless the live target is exactly the state target.
    assert "live.target!=p.target" in management
    # The controller bot phase needs a fresh receipt AND refreshed
    # readiness AND EffectiveLive; the receipt alone never authorises it.
    assert "if(phase_receipt && ready && EffectiveLive()" in controller


def test_o1_round6_misstatement_pins():
    """Pin the three ROUND6 misstatement corrections as source slices.

    (1) The bot gate is gated on ``phase_receipt``, not on the
    ``settled`` boolean: ``settled`` feeds only the Status line, so a
    future reader cannot reintroduce "settled means reconciliation
    succeeded" as a gate condition. (2) ``fresh_receipt`` is set
    whenever the reconciliation sequence advances, even when the
    executor call itself failed (the O1 journal_write case): it means
    "sample receipted", not "reconciliation succeeded". (3)
    ``RefreshReadiness`` contains no poison/settled check at all: the
    journal poison lives in the executor/journal, not in readiness.
    """
    controller = (ROOT / "mt5/Include/AZ03/Controller.mqh").read_text()
    # (1) Bot gate: the condition mentions phase_receipt, never settled.
    gate = controller[controller.index("if(phase_receipt && ready && EffectiveLive()") :]
    gate = gate[: gate.index("startup_server)") + len("startup_server)")]
    assert "phase_receipt" in gate
    assert "settled" not in gate
    # ...while settled does exist, but only on the Status line above it.
    assert 'Status("reconciliation","entry_and_management",settled' in controller
    # (2) fresh_receipt is set on sequence advance, not on ok.
    reconcile = controller[
        controller.index("bool Reconcile(AZError &error,bool &fresh_receipt)") :
    ]
    reconcile = reconcile[: reconcile.index("bool Reconcile(AZError &error) { bool fresh")]
    assert (
        "if(m_executor.ReconciliationSequence()>prior"
        " && m_executor.LastReconciled(actual,sample))" in reconcile
    )
    assert "fresh_receipt=true" in reconcile
    assert "if(ok" not in reconcile and "if (ok" not in reconcile
    assert reconcile.index("fresh_receipt=true") < reconcile.index("return ok;")
    # (3) RefreshReadiness has no poison check and no settled token.
    readiness = controller[controller.index("bool RefreshReadiness(AZError &error)") :]
    readiness = readiness[
        : readiness.index("bool Reconcile(AZError &error,bool &fresh_receipt)")
    ]
    assert "r.reconciliation.snapshot_digest" in readiness  # real body, not empty
    assert "poison" not in readiness
    assert "m_poisoned" not in readiness
    assert "settled" not in readiness


def test_o1_tp_correction_journal_failure_after_receipt():
    # TEST FIXTURE: slippage fill, plan TP 1112.5, actual-fill TP 1112.60.
    journal = _O1Journal(sequence=3, intents=[("entry", "prepared")])
    executor = _O1Executor(journal, live_target=1112.5)
    # Entry send already happened in the fixture; only the correction
    # send is at stake below.
    executor.sends = 1
    journal.write_count = 0
    journal.fail_at = 4  # reconciliation commit writes 1-3, TP header 4
    prior_journal = journal.sequence
    with pytest.raises(_O1Error) as failed:
        executor.reconcile()
    assert str(failed.value) == "journal_write"
    # (1) Receipt is durable and identifiable despite the failure.
    assert executor.receipt == 1
    assert executor.reconciled_digest == "sample-digest"
    # (2) The failure is surfaced, not swallowed: no correction send,
    # no tp_correction intent persisted, correction not applied.
    assert executor.sends == 1
    assert journal.intents == [("entry", "filled")]
    assert journal.position_target == 1112.60
    assert executor.live_target == 1112.5
    assert journal.sequence == prior_journal + 1
    # (3) Management's exact-target guard blocks on the divergence.
    assert executor.management_blocked()
    # (4) Retry through the poisoned journal cannot send or duplicate.
    with pytest.raises(_O1Error) as retry:
        executor.reconcile()
    assert str(retry.value) == "journal_unavailable"
    assert executor.sends == 1
    assert journal.sequence == prior_journal + 1
    assert journal.intents == [("entry", "filled")]
    # (5) Recovery is a fresh Load session only: it completes the
    # correction exactly once and resolves it, without duplication.
    recovered = _O1Journal(
        sequence=journal.sequence,
        intents=list(journal.intents),
        position_target=journal.position_target,
    )
    restarted = _O1Executor(recovered, live_target=1112.5)
    restarted.sends = executor.sends
    restarted.reconciled = True
    assert restarted.reconcile() is True
    assert restarted.sends == 2
    assert restarted.reconcile() is True
    assert recovered.intents == [("entry", "filled"), ("tp_correction", "filled")]
    assert restarted.live_target == 1112.60
    assert not restarted.management_blocked()


def test_o1_native_case_count_matches_suites_json():
    cases = (ROOT / "mt5/Tests/AZ03/ExecutionCases.mqh").read_text()
    function = cases[cases.index("void AZExecutionTPCorrectionJournalFailureCases()") :]
    function = function[: function.index("void AZExecutionO1ManagerGuardCases()")]
    added = function.count("AZAssert(")
    assert added == 17
    guard = cases[cases.index("void AZExecutionO1ManagerGuardCases()") :]
    guard = guard[: guard.index("string AZExecutionCases()")]
    guard_added = guard.count("AZAssert(")
    assert guard_added == 14
    suites = json.loads((ROOT / "mt5/Tests/AZ03/suites.json").read_text())
    # Original197 + O1 seventeen + six fixed-capital sell-reconciliation
    # assertions + ROUND13 Task 3 O1 direct-manager fourteen.
    assert suites["execution"]["case_count"] == 197 + added + 6 + guard_added
    # Other suites grow independently. Their exact counts are checked against
    # their fresh native summaries by the runner, not this O1-specific test.
