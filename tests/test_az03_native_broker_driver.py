"""ROUND6: production BrokerSessions driver logic-mirror tests.

Every bundle built here is an explicitly labelled TEST FIXTURE.
Nothing in this file is real broker session evidence, and no fixture
set is presented as a real trading day. The native driver in
``mt5/Include/AZ03/BrokerSessionsDriver.mqh`` is authoritative; this
file tests its mirrored decision logic in Python (``broker_driver``)
plus the chained-bundle consequences through the existing
``broker_sessions`` adapter, which the driver-produced evidence must
pass through unchanged (no new certificate lane).
"""

from copy import deepcopy

import pytest

from az03_native import broker_driver as bd
from az03_native import broker_sessions as bs
from az03_native.observe import _canonical, _digest
from az03_native.service_contracts import (
    CLOCK_LEASE_SOURCE_VERSION,
    CLOCK_SOURCE_ID,
    ClockRuntime,
    lease_policy,
    service_clock_operating,
)

BUILD = "a" * 64
REFERENCE = "b" * 64
BINDING = {"server": "fixture-broker", "login": "123", "symbol": "NAS100", "magic": "9713"}
MIGRATION = {"receipt_sha256": "c" * 64, "commit_sequence": 2, "commit_generation": 1}
BASE = 20000 * 86400
MONDAY = BASE
TUESDAY = BASE + 86400
WEDNESDAY = BASE + 2 * 86400
THURSDAY = BASE + 3 * 86400


def clock_map():
    return {"id": "map-1", "version": "v1"}


def state(**overrides):
    value = {
        "owner_held": True,
        "journal_sequence": 5,
        "journal_owner_generation": 1,
        "owner_generation": 1,
        "binding": dict(BINDING),
        "requested_mode": "Observe",
        "configuration": {
            "confirmed": True,
            "binding": dict(BINDING),
            "build_hash": BUILD,
            "reference_hash": REFERENCE,
            "id": "cfg-1",
            "version": "1",
            "clock_map": clock_map(),
        },
        "migration": {
            "phase": "committed_native",
            "commit_sequence": 2,
            "commit_generation": 1,
            "artifact_hash": BUILD,
            "reference_sha256": REFERENCE,
            "projection_sha256": BUILD,
            "source_archive_sha256": REFERENCE,
            "source_home": "fixture-home",
            "receipt_sha256": "c" * 64,
        },
    }
    for key, patch in overrides.items():
        if isinstance(patch, dict) and isinstance(value.get(key), dict):
            value[key].update(patch)
        else:
            value[key] = patch
    return value


def account(epoch=BASE + 3600, **overrides):
    value = {
        "binding": dict(BINDING),
        "connected": True,
        "complete": True,
        "server_epoch": epoch,
    }
    value.update(overrides)
    return value


def service(epoch=BASE + 3600, **overrides):
    value = {
        "binding": dict(BINDING),
        "config_id": "cfg-1",
        "config_version": "1",
        "clock_status": "ready",
        "clock_proof_id": f"clock-{epoch}",
        "clock_source_id": "cloudflare_trace+google_generate_204",
        "clock_source_version": "az03-clock-v1",
        "clock_map": clock_map(),
        "clock_observed_server": epoch,
        "clock_expires_server": epoch + 600,
        "produced_server": epoch,
        "expires_server": epoch + 600,
    }
    value.update(overrides)
    return value


def gate(epoch=BASE + 3600, state_overrides=None, account_overrides=None, service_overrides=None):
    return bd.gate_driver(
        state(**(state_overrides or {})),
        account(epoch, **(account_overrides or {})),
        service(epoch, **(service_overrides or {})),
        build_hash=BUILD,
        reference_hash=REFERENCE,
    )


def session(day_start, raw_from, raw_to):
    start, end = bs._canonical_session(day_start, raw_from, raw_to)
    return {"raw_from": raw_from, "raw_to": raw_to, "start_server": start, "end_server": end}


def windowed(day_start, windows):
    return [
        dict({"index": index}, **session(day_start, raw_from, raw_to))
        for index, (raw_from, raw_to) in enumerate(windows)
    ]


def tracker():
    return bd.BrokerDriverTracker(
        {
            "binding": dict(BINDING),
            "build_hash": BUILD,
            "config_id": "cfg-1",
            "config_version": "1",
            "reference_hash": REFERENCE,
            "migration": dict(MIGRATION),
        }
    )


def clock(epoch):
    return {"proof_id": f"clock-{epoch}", "map_id": "map-1", "expires_server": epoch + 600}


def collect_one_day(day_start, weekday):
    return windowed(day_start, [(3600, 79200)]), windowed(day_start, [(0, 86399)])


# --- Gate: ownership / account / configuration / migration / clock ---


def test_gate_passes_for_owned_confirmed_committed_fresh_clock():
    assert gate()["ok"] is True


@pytest.mark.parametrize(
    "patch,code",
    [
        ({"owner_held": False}, "broker_driver_owner"),
        ({"journal_sequence": 0}, "broker_driver_owner"),
        ({"journal_owner_generation": 2}, "broker_driver_owner"),
    ],
)
def test_gate_ownership_refusals(patch, code):
    assert gate(state_overrides=patch)["code"] == code


@pytest.mark.parametrize(
    "patch,code",
    [
        (
            {"binding": {"server": "other", "login": "123", "symbol": "NAS100", "magic": "9713"}},
            "broker_driver_account",
        ),
        ({"connected": False}, "broker_driver_account"),
        ({"complete": False}, "broker_driver_account"),
        ({"server_epoch": 0}, "broker_driver_account"),
    ],
)
def test_gate_account_refusals(patch, code):
    assert gate(account_overrides=patch)["code"] == code


def test_gate_unconfirmed_or_default_config_refused():
    assert (
        gate(state_overrides={"configuration": {"confirmed": False}})["code"]
        == "broker_driver_configuration"
    )
    assert (
        gate(state_overrides={"configuration": {"build_hash": "d" * 64}})["code"]
        == "broker_driver_configuration"
    )
    assert (
        gate(state_overrides={"configuration": {"reference_hash": "d" * 64}})["code"]
        == "broker_driver_configuration"
    )
    assert (
        gate(state_overrides={"configuration": {"id": ""}})["code"] == "broker_driver_configuration"
    )
    assert gate(state_overrides={"requested_mode": "Live"})["code"] == "broker_driver_configuration"


def test_gate_uncommitted_or_staged_migration_refused():
    assert (
        gate(state_overrides={"migration": {"phase": "imported_observe"}})["code"]
        == "broker_driver_migration"
    )
    assert (
        gate(state_overrides={"migration": {"commit_sequence": 0}})["code"]
        == "broker_driver_migration"
    )
    assert (
        gate(state_overrides={"migration": {"artifact_hash": "bad"}})["code"]
        == "broker_driver_migration_provenance"
    )
    assert (
        gate(state_overrides={"migration": {"reference_sha256": "d" * 64}})["code"]
        == "broker_driver_migration_provenance"
    )
    assert (
        gate(state_overrides={"migration": {"source_home": ""}})["code"]
        == "broker_driver_migration_provenance"
    )


def test_gate_stale_or_wrong_service_clock_refused():
    epoch = BASE + 3600
    assert (
        gate(epoch, service_overrides={"clock_expires_server": epoch})["code"]
        == "broker_driver_clock"
    )
    assert (
        gate(epoch, service_overrides={"clock_observed_server": epoch - 600})["code"]
        == "broker_driver_clock"
    )
    assert (
        gate(epoch, service_overrides={"clock_source_id": "other"})["code"] == "broker_driver_clock"
    )
    assert (
        gate(epoch, service_overrides={"clock_map": {"id": "map-2", "version": "v1"}})["code"]
        == "broker_driver_clock"
    )
    assert (
        gate(epoch, service_overrides={"produced_server": epoch + 1})["code"]
        == "broker_driver_clock"
    )
    assert (
        gate(epoch, service_overrides={"clock_status": "absent"})["code"] == "broker_driver_clock"
    )


# --- Committed migration identity ---


def receipt(**overrides):
    value = {
        "schema": "az03.migration.commit.v1",
        "state": "committed_native",
        "mode": "Observe",
        "binding": dict(BINDING),
        "source_home": "fixture-home",
        "artifact_hash": BUILD,
        "reference_sha256": REFERENCE,
        "source_archive_sha256": REFERENCE,
        "projection_sha256": BUILD,
        "build_hash": BUILD,
        "commit_sequence": 2,
        "commit_generation": 1,
        "journal_sequence": 5,
        "owner_generation": 1,
        "journal_payload_sha256": "d" * 64,
    }
    value.update(overrides)
    return value


def test_migration_identity_passes_and_archive_digest_is_identity():
    archive_raw = _canonical(receipt())
    result, digest = bd.check_migration_identity(
        receipt(),
        {
            "schema": 1,
            "sha256": _digest(_canonical(receipt())),
            "sequence": 5,
            "owner_generation": 1,
        },
        receipt(),
        archive_raw,
        {"schema": 1, "sha256": _digest(archive_raw)},
        state=state(),
        build_hash=BUILD,
        reference_hash=REFERENCE,
        owner_generation=1,
        journal_sequence=5,
        current_raw=_canonical(receipt()),
    )
    assert result["ok"] is True
    assert digest == _digest(archive_raw)


def test_migration_identity_missing_archive_refuses():
    result, digest = bd.check_migration_identity(
        receipt(),
        {
            "schema": 1,
            "sha256": _digest(_canonical(receipt())),
            "sequence": 5,
            "owner_generation": 1,
        },
        None,
        None,
        None,
        state=state(),
        build_hash=BUILD,
        reference_hash=REFERENCE,
        owner_generation=1,
        journal_sequence=5,
        current_raw=_canonical(receipt()),
    )
    assert result["code"] == "broker_driver_observe_archive_missing"
    assert digest is None


def test_migration_identity_archive_mismatch_refuses():
    archive_raw = _canonical(receipt())
    result, _ = bd.check_migration_identity(
        receipt(),
        {
            "schema": 1,
            "sha256": _digest(_canonical(receipt())),
            "sequence": 5,
            "owner_generation": 1,
        },
        receipt(commit_sequence=3),
        archive_raw,
        {"schema": 1, "sha256": _digest(archive_raw)},
        state=state(),
        build_hash=BUILD,
        reference_hash=REFERENCE,
        owner_generation=1,
        journal_sequence=5,
        current_raw=_canonical(receipt()),
    )
    assert result["code"] == "broker_driver_migration_archive"
    result, _ = bd.check_migration_identity(
        receipt(),
        {
            "schema": 1,
            "sha256": _digest(_canonical(receipt())),
            "sequence": 5,
            "owner_generation": 1,
        },
        receipt(),
        archive_raw,
        {"schema": 1, "sha256": "0" * 64},
        state=state(),
        build_hash=BUILD,
        reference_hash=REFERENCE,
        owner_generation=1,
        journal_sequence=5,
        current_raw=_canonical(receipt()),
    )
    assert result["code"] == "broker_driver_migration_archive"


def test_migration_identity_current_receipt_generation_refuses():
    result, _ = bd.check_migration_identity(
        receipt(owner_generation=2),
        {
            "schema": 1,
            "sha256": _digest(_canonical(receipt(owner_generation=2))),
            "sequence": 5,
            "owner_generation": 2,
        },
        receipt(),
        _canonical(receipt()),
        {"schema": 1, "sha256": _digest(_canonical(receipt()))},
        state=state(),
        build_hash=BUILD,
        reference_hash=REFERENCE,
        owner_generation=1,
        journal_sequence=5,
        current_raw=_canonical(receipt(owner_generation=2)),
    )
    assert result["code"] == "broker_driver_migration_receipt"


# --- Day lifecycle ---


def test_begin_tick_finalize_success():
    driver = tracker()
    assert driver.begin_day(MONDAY, 1, "2026-02-16")["ok"] is True
    assert driver.note_tick(MONDAY + 3600)["ok"] is True
    assert driver.note_tick(MONDAY + 79200)["ok"] is True
    trade, quote = collect_one_day(MONDAY, 1)
    result = driver.finalize_active(MONDAY + 90000, clock(MONDAY + 90000), trade, quote)
    assert result["ok"] is True
    assert driver.sequence == 1
    record = driver.records[0]
    assert record["tick_first_server"] == MONDAY + 3600
    assert record["tick_last_server"] == MONDAY + 79200
    assert record["tick_count"] == 2
    assert driver.active_day == 0


def test_backward_tick_refused_and_not_counted():
    driver = tracker()
    driver.begin_day(MONDAY, 1, "2026-02-16")
    driver.note_tick(MONDAY + 3600)
    assert driver.note_tick(MONDAY + 1800)["code"] == "broker_driver_tick_backward"
    assert driver.suspended is True
    assert driver.tick_count == 1
    assert driver.note_tick(MONDAY + 7200)["ok"] is True
    assert driver.tick_count == 2


def test_tick_outside_day_and_off_midnight_refused():
    driver = tracker()
    assert driver.note_tick(MONDAY + 3600)["code"] == "broker_driver_day"
    assert driver.begin_day(MONDAY + 60, 1, "2026-02-16")["code"] == "broker_driver_off_midnight"
    driver.begin_day(MONDAY, 1, "2026-02-16")
    assert driver.note_tick(MONDAY - 1)["code"] == "broker_driver_tick_day"
    assert driver.note_tick(MONDAY + 86400)["code"] == "broker_driver_tick_day"


def test_duplicate_day_begin_refused():
    driver = tracker()
    driver.begin_day(MONDAY, 1, "2026-02-16")
    driver.note_tick(MONDAY + 3600)
    trade, quote = collect_one_day(MONDAY, 1)
    driver.finalize_active(MONDAY + 90000, clock(MONDAY + 90000), trade, quote)
    assert driver.begin_day(MONDAY, 1, "2026-02-16")["code"] == "broker_driver_day"


def test_early_finalize_and_expired_clock_refused():
    driver = tracker()
    driver.begin_day(MONDAY, 1, "2026-02-16")
    driver.note_tick(MONDAY + 3600)
    trade, quote = collect_one_day(MONDAY, 1)
    assert (
        driver.finalize_active(MONDAY + 80000, clock(MONDAY + 80000), trade, quote)["code"]
        == "broker_session_finalize"
    )
    assert (
        driver.finalize_active(MONDAY + 83000, clock(MONDAY + 83000), trade, quote)["code"]
        == "broker_session_finalize"
    )
    assert (
        driver.finalize_active(
            MONDAY + 90000,
            {"proof_id": "p", "map_id": "m", "expires_server": MONDAY + 90000},
            trade,
            quote,
        )["code"]
        == "broker_driver_clock"
    )
    assert driver.active_day == MONDAY


def test_ninth_session_refused_with_per_index_diagnostic():
    driver = tracker()
    driver.begin_day(WEDNESDAY, 3, "2026-02-18")
    driver.note_tick(WEDNESDAY + 3600)
    trade = windowed(WEDNESDAY, [(i * 7200, i * 7200 + 3600) for i in range(9)])
    quote = windowed(WEDNESDAY, [(i * 7200, i * 7200 + 3600) for i in range(9)])
    result = driver.finalize_active(WEDNESDAY + 90000, clock(WEDNESDAY + 90000), trade, quote)
    assert result["code"] == "broker_session_bound"
    assert "trade index=8 present" in driver.diagnostics
    assert driver.active_day == WEDNESDAY
    assert driver.sequence == 0
    diagnostics, bound = bd.diagnose_sessions(trade, quote)
    assert bound is True
    # ROUND6 Stage 3 F3a: index 8 is "present", never also "ok", and
    # native CollectDiag short-circuits on the first bound kind, so
    # the quote diagnostic is not probed once trade bounds.
    assert "trade index=0 ok" in diagnostics
    assert "trade index=8 present" in diagnostics
    assert "trade index=8 ok" not in diagnostics
    assert "quote index=8 present" not in diagnostics
    # Quote-bound-only case: trade terminates normally, quote bounds.
    diagnostics, bound = bd.diagnose_sessions(
        windowed(WEDNESDAY, [(0, 3600)]),
        windowed(WEDNESDAY, [(i * 7200, i * 7200 + 3600) for i in range(9)]),
    )
    assert bound is True
    assert "trade index=1 absent" in diagnostics
    assert "quote index=8 present" in diagnostics


def test_session_less_day_records_but_is_not_a_session_day():
    driver = tracker()
    driver.begin_day(TUESDAY, 2, "2026-02-17")
    result = driver.finalize_active(TUESDAY + 90000, clock(TUESDAY + 90000), [], [])
    assert result["ok"] is True
    record = driver.records[0]
    assert record["trade_sessions"] == [] and record["quote_sessions"] == []
    assert record["tick_count"] == 0 and record["tick_first_server"] is None


def test_overnight_session_finalizes_at_its_end():
    driver = tracker()
    driver.begin_day(MONDAY, 1, "2026-02-16")
    driver.note_tick(MONDAY + 82800)
    trade = windowed(MONDAY, [(82800, 3600)])  # canonical end: MONDAY + 90000
    assert trade[0]["end_server"] == MONDAY + 90000
    quote = windowed(MONDAY, [(0, 86399)])
    assert (
        driver.finalize_active(MONDAY + 86400 + 1800, clock(MONDAY + 86400 + 1800), trade, quote)[
            "code"
        ]
        == "broker_session_finalize"
    )
    assert driver.finalize_active(MONDAY + 90000, clock(MONDAY + 90000), trade, quote)["ok"] is True


def test_tampered_session_canonical_epochs_refused():
    driver = tracker()
    driver.begin_day(MONDAY, 1, "2026-02-16")
    driver.note_tick(MONDAY + 3600)
    trade = windowed(MONDAY, [(3600, 79200)])
    trade[0]["start_server"] += 60
    quote = windowed(MONDAY, [(0, 86399)])
    assert (
        driver.finalize_active(MONDAY + 90000, clock(MONDAY + 90000), trade, quote)["code"]
        == "broker_session_canonical"
    )


def test_observe_trailing_gap_refuses_finalize_and_resume_keeps_gap_visible():
    driver = tracker()
    driver.begin_day(MONDAY, 1, "2026-02-16")
    driver.note_tick(MONDAY + 3600)
    trade, quote = collect_one_day(MONDAY, 1)
    result = driver.finalize_active(
        MONDAY + 90000, clock(MONDAY + 90000), trade, quote, observe_trailing_kind="gap"
    )
    assert result["code"] == "broker_driver_observe_gap_pending"
    assert driver.active_day == MONDAY and driver.sequence == 0
    # After Observe resumes the driver may finalize, but the gap stays in
    # the Observe chain for the adapter to fail that day's coverage.
    assert (
        driver.finalize_active(
            MONDAY + 90000, clock(MONDAY + 90000), trade, quote, observe_trailing_kind="start"
        )["ok"]
        is True
    )


def test_pump_rollover_finalizes_previous_day_with_current_clock():
    driver = tracker()
    assert (
        driver.pump(MONDAY + 3600, collect=collect_one_day, clock=clock(MONDAY + 3600))["ok"]
        is True
    )
    assert (
        driver.pump(TUESDAY + 3600, collect=collect_one_day, clock=clock(TUESDAY + 3600))["ok"]
        is True
    )
    assert driver.sequence == 1
    assert driver.records[0]["captured_server"] == TUESDAY + 3600
    assert driver.active_day == TUESDAY


def test_pump_backward_day_refused_and_active_day_retained():
    driver = tracker()
    driver.pump(MONDAY + 3600, collect=collect_one_day, clock=clock(MONDAY + 3600),
                actual_quote=actual_quote(MONDAY + 3600))
    result = driver.pump(MONDAY + 1800, collect=collect_one_day, clock=clock(MONDAY + 1800),
                         actual_quote=actual_quote(MONDAY + 1800))
    # MONDAY + 1800 is the same server day, so it is a backward tick, not a day move.
    assert result["code"] == "broker_driver_tick_backward"
    assert driver.active_day == MONDAY


def test_stale_day_discarded_not_backfilled_on_pump():
    driver = tracker()
    driver.pump(MONDAY + 3600, collect=collect_one_day, clock=clock(MONDAY + 3600))
    result = driver.pump(THURSDAY + 3600, collect=collect_one_day, clock=clock(THURSDAY + 3600))
    assert result["ok"] is True
    assert driver.sequence == 0
    assert driver.discarded_day == MONDAY
    assert driver.active_day == THURSDAY
    assert all(record["day_start_server"] != MONDAY for record in driver.records)


def test_clean_restart_restores_chain_without_duplicate():
    first = tracker()
    first.pump(MONDAY + 3600, collect=collect_one_day, clock=clock(MONDAY + 3600))
    first.pump(TUESDAY + 3600, collect=collect_one_day, clock=clock(TUESDAY + 3600))
    assert first.sequence == 1
    restarted = tracker()
    restarted.records = deepcopy(first.records)
    assert (
        restarted.pump(TUESDAY + 7200, collect=collect_one_day, clock=clock(TUESDAY + 7200))["ok"]
        is True
    )
    assert restarted.sequence == 1
    assert restarted.active_day == TUESDAY


def test_unclosed_restart_never_backfills_unclosed_day():
    first = tracker()
    first.pump(MONDAY + 3600, collect=collect_one_day, clock=clock(MONDAY + 3600))
    assert first.sequence == 0
    restarted = tracker()
    restarted.records = deepcopy(first.records)
    assert (
        restarted.pump(TUESDAY + 3600, collect=collect_one_day, clock=clock(TUESDAY + 3600))["ok"]
        is True
    )
    assert (
        restarted.pump(WEDNESDAY + 3600, collect=collect_one_day, clock=clock(WEDNESDAY + 3600))[
            "ok"
        ]
        is True
    )
    assert restarted.sequence == 1
    assert restarted.records[0]["day_start_server"] == TUESDAY


def test_day_record_bound_refused_at_31():
    driver = tracker()
    day = MONDAY
    for _ in range(31):
        driver.begin_day(day, 1, "2026-02-16")
        result = driver.finalize_active(day + 90000, clock(day + 90000), [], [])
        assert result["ok"] is True
        day += 86400
    driver.begin_day(day, 1, "2026-02-16")
    assert (
        driver.finalize_active(day + 90000, clock(day + 90000), [], [])["code"]
        == "broker_session_bound"
    )


# --- Chained-bundle consequences (TEST FIXTURE, via the adapter) ---


def test_driver_bundle_lane_is_the_existing_broker_adapter_not_a_new_lane(tmp_path):
    from test_az03_native_broker_sessions import evaluate, two_trading_days

    result = evaluate(tmp_path, two_trading_days())
    assert result["status"] == "passed"
    assert result["details"]["trading_day_count"] == 2


def test_unclosed_day_bundle_counts_only_the_recorded_day(tmp_path):
    from test_az03_native_broker_sessions import (
        complete_observe,
        expected,
        two_trading_days,
        write_sessions,
    )

    from az03_native.broker_sessions import evaluate_broker_sessions

    days = two_trading_days()[1:]
    observe_root = complete_observe(tmp_path / "observe")
    sessions_root = write_sessions(tmp_path / "sessions", days)
    result = evaluate_broker_sessions(
        sessions_root,
        observe_root,
        expected(),
        now_server=BASE + 176400,
    )
    assert result["status"] == "failed"
    assert result["details"]["trading_day_count"] == 1


def test_session_less_bundle_is_not_a_trading_day(tmp_path):
    from test_az03_native_broker_sessions import (
        complete_observe,
        day_kwargs,
        expected,
        write_sessions,
    )

    from az03_native.broker_sessions import evaluate_broker_sessions

    days = [
        day_kwargs(
            day_start=BASE,
            weekday=5,
            date="2024-10-04",
            trade=[],
            quote=[],
            tick_first=None,
            tick_last=None,
            tick_count=0,
            captured=BASE + 90000,
        ),
        day_kwargs(
            day_start=BASE + 86400,
            weekday=6,
            date="2024-10-05",
            trade=[],
            quote=[],
            tick_first=None,
            tick_last=None,
            tick_count=0,
            captured=BASE + 173400,
        ),
    ]
    observe_root = complete_observe(tmp_path / "observe")
    sessions_root = write_sessions(tmp_path / "sessions", days)
    result = evaluate_broker_sessions(
        sessions_root,
        observe_root,
        expected(),
        now_server=BASE + 176400,
    )
    assert result["status"] == "failed"
    assert result["details"]["trading_day_count"] == 0


# --- ROUND6 Stage 3 fixes (F2/F3/F7a/F7b) ---


def test_migration_identity_current_marker_digest_mismatch_refuses():
    archive_raw = _canonical(receipt())
    result, _ = bd.check_migration_identity(
        receipt(),
        {"schema": 1, "sha256": "0" * 64, "sequence": 5, "owner_generation": 1},
        receipt(),
        archive_raw,
        {"schema": 1, "sha256": _digest(archive_raw)},
        state=state(),
        build_hash=BUILD,
        reference_hash=REFERENCE,
        owner_generation=1,
        journal_sequence=5,
        current_raw=_canonical(receipt()),
    )
    assert result["code"] == "broker_driver_migration_receipt"


def test_migration_identity_missing_current_raw_refuses():
    archive_raw = _canonical(receipt())
    result, _ = bd.check_migration_identity(
        receipt(),
        {
            "schema": 1,
            "sha256": _digest(_canonical(receipt())),
            "sequence": 5,
            "owner_generation": 1,
        },
        receipt(),
        archive_raw,
        {"schema": 1, "sha256": _digest(archive_raw)},
        state=state(),
        build_hash=BUILD,
        reference_hash=REFERENCE,
        owner_generation=1,
        journal_sequence=5,
    )
    assert result["code"] == "broker_driver_migration_receipt"


def test_gate_commit_sequence_or_generation_at_2_to_53_refused():
    assert (
        gate(state_overrides={"migration": {"commit_sequence": 1 << 53}})["code"]
        == "broker_driver_migration"
    )
    assert (
        gate(state_overrides={"migration": {"commit_generation": 1 << 53}})["code"]
        == "broker_driver_migration"
    )
    # Just below the bound passes the gate (the bound is < 2^53, not <=).
    assert gate(state_overrides={"migration": {"commit_sequence": (1 << 53) - 1}})["ok"] is True


def test_note_tick_future_epoch_refused_and_later_tick_recovers():
    driver = tracker()
    driver.begin_day(MONDAY, 1, "2026-02-16")
    assert driver.note_tick(MONDAY + 3600, server_epoch=MONDAY + 3600)["ok"] is True
    result = driver.note_tick(MONDAY + 7200, server_epoch=MONDAY + 3600)
    assert result["code"] == "broker_driver_tick_future"
    assert driver.suspended is True
    assert driver.tick_count == 1
    assert driver.tick_last == MONDAY + 3600
    assert driver.note_tick(MONDAY + 7200, server_epoch=MONDAY + 7200)["ok"] is True
    assert driver.tick_count == 2


def test_note_tick_without_active_day_suspends():
    driver = tracker()
    result = driver.note_tick(MONDAY + 3600)
    assert result["code"] == "broker_driver_day"
    assert driver.suspended is True


def test_pump_cross_day_backward_refused_and_active_day_retained():
    driver = tracker()
    driver.pump(MONDAY + 3600, collect=collect_one_day, clock=clock(MONDAY + 3600))
    driver.pump(TUESDAY + 3600, collect=collect_one_day, clock=clock(TUESDAY + 3600))
    assert driver.sequence == 1
    assert driver.active_day == TUESDAY
    result = driver.pump(MONDAY + 3600, collect=collect_one_day, clock=clock(MONDAY + 3600))
    assert result["code"] == "broker_driver_day"
    assert driver.active_day == TUESDAY
    assert driver.sequence == 1


def test_gated_pump_refuses_on_gate_failure_without_writing():
    driver = tracker()
    bad_state = state()
    bad_state["configuration"]["confirmed"] = False
    result = driver.gated_pump(
        bad_state,
        account(MONDAY + 3600),
        service(MONDAY + 3600),
        MONDAY + 3600,
        collect=collect_one_day,
        clock=clock(MONDAY + 3600),
        build_hash=BUILD,
        reference_hash=REFERENCE,
    )
    assert result["code"] == "broker_driver_configuration"
    assert driver.active_day == 0
    assert driver.sequence == 0
    good = tracker()
    result = good.gated_pump(
        state(),
        account(MONDAY + 3600),
        service(MONDAY + 3600),
        MONDAY + 3600,
        collect=collect_one_day,
        clock=clock(MONDAY + 3600),
        build_hash=BUILD,
        reference_hash=REFERENCE,
    )
    assert result["ok"] is True
    assert good.active_day == MONDAY


def actual_quote(epoch, **overrides):
    quote = {"binding": dict(BINDING), "id": f"quote-{epoch}",
             "server_epoch": epoch, "bid": 100.0, "ask": 101.0, "spread": 1.0}
    quote.update(overrides)
    return quote


def sample(driver, epoch, **overrides):
    return driver.gated_pump(
        state(), account(epoch, **overrides), service(epoch), epoch,
        collect=collect_one_day, clock=clock(epoch),
        build_hash=BUILD, reference_hash=REFERENCE,
    )


def test_timer_without_quotes_cannot_create_trading_activity():
    driver = tracker()
    for day in (MONDAY, TUESDAY):
        for second in (0, 3600, 79200, 86399):
            assert sample(driver, day + second)["ok"]
    assert sample(driver, WEDNESDAY + 3600)["ok"]
    assert [record["tick_count"] for record in driver.records] == [0, 0]
    assert all(record["tick_first_server"] is None for record in driver.records)


@pytest.mark.parametrize("patch", [
    {"quote_ready": False},
    {"quote": actual_quote(MONDAY + 3584)},
    {"quote": actual_quote(MONDAY + 3601)},
    {"quote": actual_quote(MONDAY + 3600, binding={**BINDING, "login": "999"})},
    {"quote": actual_quote(MONDAY + 3600, bid=float("nan"))},
    {"quote": actual_quote(MONDAY + 3600, spread=3.0)},
    {"quote": actual_quote(MONDAY + 3600, id="")},
])
def test_invalid_or_unavailable_quote_is_not_activity(patch):
    driver = tracker()
    observation = {"quote_ready": True, "quote": actual_quote(MONDAY + 3600)}
    observation.update(patch)
    assert sample(driver, MONDAY + 3600, **observation)["ok"]
    assert driver.tick_count == 0


def test_actual_quote_timestamp_preserved_and_duplicate_id_not_counted():
    driver = tracker()
    quote = actual_quote(MONDAY + 3595)
    assert sample(driver, MONDAY + 3600, quote_ready=True, quote=quote)["ok"]
    assert sample(driver, MONDAY + 3601, quote_ready=True, quote=quote)["ok"]
    assert driver.tick_count == 1
    assert driver.tick_first == driver.tick_last == MONDAY + 3595
    quote = actual_quote(MONDAY + 3595, id="second-tick-same-second")
    assert sample(driver, MONDAY + 3602, quote_ready=True, quote=quote)["ok"]
    assert driver.tick_count == 2


def test_rollover_without_new_quote_does_not_copy_previous_day_activity():
    driver = tracker()
    quote = actual_quote(TUESDAY - 1)
    assert sample(driver, TUESDAY - 1, quote_ready=True, quote=quote)["ok"]
    assert sample(driver, TUESDAY + 1, quote_ready=True, quote=quote)["ok"]
    assert driver.records[0]["tick_count"] == 1
    assert driver.active_day == TUESDAY and driver.tick_count == 0
    assert sample(driver, WEDNESDAY + 3600, quote_ready=False)["ok"]
    assert driver.records[1]["tick_count"] == 0


# --- ROUND8: quote-activity gaps found on re-verification ---


def test_timer_progress_with_stale_or_unready_quotes_is_not_round6_tick():
    """ROUND6 discriminator: Timer pumps must never count as ticks.

    Under the ROUND6 driver, Pump called ``NoteTick(server_epoch)`` on
    every Timer pump, so the first pump below would already have set
    ``tick_count`` to 1. Under the ROUND7 fix, Timer progress plus a
    stale previous-day quote (or no ready quote at all) counts nothing:
    the Monday record finalizes with 0 ticks, and a later genuinely
    fresh quote on Tuesday counts exactly once. The assertion after
    every pump (not just on the final record) is what discriminates:
    a ROUND6 mirror fails at the first pump.
    """
    driver = tracker()
    for second in (0, 3600, 7200, 79200, 86399):
        assert sample(driver, MONDAY + second, quote_ready=False)["ok"]
        assert driver.tick_count == 0
    assert sample(driver, TUESDAY + 1, quote_ready=True,
                  quote=actual_quote(TUESDAY - 1))["ok"]
    assert driver.tick_count == 0
    assert [record["tick_count"] for record in driver.records] == [0]
    assert driver.records[0]["tick_first_server"] is None
    assert driver.records[0]["tick_last_server"] is None
    assert sample(driver, TUESDAY + 3600, quote_ready=True,
                  quote=actual_quote(TUESDAY + 3595))["ok"]
    assert driver.tick_count == 1
    assert driver.tick_first == driver.tick_last == TUESDAY + 3595


def test_missing_quote_rollover_still_closes_day_with_zero_ticks():
    """A rollover Pump with no ready quote still finalizes a 0-tick day."""
    driver = tracker()
    assert sample(driver, MONDAY + 3600, quote_ready=False)["ok"]
    assert sample(driver, TUESDAY + 1, quote_ready=False)["ok"]
    assert [record["tick_count"] for record in driver.records] == [0]
    assert driver.records[0]["tick_first_server"] is None
    assert driver.active_day == TUESDAY and driver.tick_count == 0


def test_quote_ready_is_checked_by_direct_pump_not_only_gated_pump():
    """ROUND8 gap: before this fix, direct ``pump`` had no quote_ready.

    The native ``SampleQuote`` checks ``account.quote_ready`` itself;
    the mirror previously relied on ``gated_pump`` pre-filtering the
    quote to ``None``. A direct ``pump`` caller passing a valid quote
    with ``quote_ready=False`` therefore counted it. The sampler now
    checks the flag itself, so both paths refuse, and a later ready
    quote still counts.
    """
    driver = tracker()
    quote = actual_quote(MONDAY + 3600)
    assert driver.pump(MONDAY + 3600, collect=collect_one_day,
                       clock=clock(MONDAY + 3600), actual_quote=quote,
                       quote_ready=False)["ok"]
    assert driver.tick_count == 0
    assert driver.sample_quote(quote, MONDAY + 3601, quote_ready=False)["ok"]
    assert driver.tick_count == 0
    assert driver.sample_quote({**quote, "quote_ready": False},
                               MONDAY + 3602)["ok"]
    assert driver.tick_count == 0
    assert driver.pump(MONDAY + 3603, collect=collect_one_day,
                       clock=clock(MONDAY + 3603), actual_quote=quote)["ok"]
    assert driver.tick_count == 1
    assert driver.tick_first == driver.tick_last == MONDAY + 3600


def test_quote_exactly_15_seconds_old_counts_and_16_seconds_old_does_not():
    """Freshness boundary: 15 s old is fresh, 16 s old is stale (native
    ``AZQuoteValid``: ``server - server_epoch <= 15``)."""
    driver = tracker()
    assert sample(driver, MONDAY + 3600, quote_ready=True,
                  quote=actual_quote(MONDAY + 3585))["ok"]
    assert driver.tick_count == 1
    assert driver.tick_first == driver.tick_last == MONDAY + 3585
    stale = tracker()
    assert sample(stale, MONDAY + 3600, quote_ready=True,
                  quote=actual_quote(MONDAY + 3584))["ok"]
    assert stale.tick_count == 0


def test_quote_at_exact_day_start_counts():
    """Day-membership boundary: a quote at exactly ``active_day`` is in
    the day (native bounds are ``[active_day, active_day + 86400)``)."""
    driver = tracker()
    assert sample(driver, MONDAY + 10, quote_ready=True,
                  quote=actual_quote(MONDAY))["ok"]
    assert driver.tick_count == 1
    assert driver.tick_first == driver.tick_last == MONDAY


def test_quote_id_reused_on_a_new_day_is_not_counted_again():
    """``last_quote_id`` is global, not per-day, in both native and
    mirror: reusing the previous day's last counted ID on the new day
    is ignored (fail closed), and a distinct ID then counts."""
    driver = tracker()
    quote = actual_quote(MONDAY + 3600, id="reused-id")
    assert sample(driver, MONDAY + 3600, quote_ready=True, quote=quote)["ok"]
    assert sample(driver, TUESDAY + 1, quote_ready=True,
                  quote=actual_quote(TUESDAY - 1, id="reused-id"))["ok"]
    assert driver.records[0]["tick_count"] == 1
    assert driver.tick_count == 0
    assert sample(driver, TUESDAY + 3600, quote_ready=True,
                  quote=actual_quote(TUESDAY + 3595, id="reused-id"))["ok"]
    assert driver.tick_count == 0
    assert sample(driver, TUESDAY + 3601, quote_ready=True,
                  quote=actual_quote(TUESDAY + 3595, id="fresh-id"))["ok"]
    assert driver.tick_count == 1
    assert driver.tick_first == driver.tick_last == TUESDAY + 3595


def test_both_bundles_driver_tamper_or_missing_refused_with_writer_valid(tmp_path):
    """ROUND8: driver-bundle refusal with a fully valid writer bundle.

    The runner test already covers a missing driver key and a wrong
    driver hash; this test, in the broker-driver-owned file, additionally
    covers a driver file deleted from disk and driver file CONTENT
    tampered with its evidence hash updated to the tampered bytes
    (which only the chain/canonical re-verification can catch). After
    every driver refusal the restored driver bundle validates again,
    proving the writer bundle was valid throughout and the driver
    bundle alone caused the refusal.
    """
    import hashlib

    from test_az03_native_broker_sessions import two_trading_days, write_sessions

    from az03_native.fixtures import validate_broker_sessions_artifacts

    names = ("manifest.json", "manifest.commit.json", "records.jsonl")
    state_dir = tmp_path / "state"
    writer = write_sessions(state_dir / "broker-sessions-fixture", two_trading_days())
    driver = write_sessions(state_dir / "broker-sessions-driver-fixture", two_trading_days())

    def artifacts(root):
        return {name: {"path": str(root / name),
                       "sha256": hashlib.sha256((root / name).read_bytes()).hexdigest()}
                for name in names}

    evidence = {"artifacts": {"summary": {"path": str(state_dir / "native_summary.json")}},
                "broker_sessions_artifacts": artifacts(writer),
                "broker_sessions_driver_artifacts": artifacts(driver)}
    assert validate_broker_sessions_artifacts(evidence)

    del evidence["broker_sessions_driver_artifacts"]
    assert not validate_broker_sessions_artifacts(evidence)
    evidence["broker_sessions_driver_artifacts"] = artifacts(driver)
    assert validate_broker_sessions_artifacts(evidence)

    (driver / "records.jsonl").unlink()
    assert not validate_broker_sessions_artifacts(evidence)
    write_sessions(driver, two_trading_days())
    evidence["broker_sessions_driver_artifacts"] = artifacts(driver)
    assert validate_broker_sessions_artifacts(evidence)

    (driver / "manifest.commit.json").unlink()
    assert not validate_broker_sessions_artifacts(evidence)
    write_sessions(driver, two_trading_days())
    evidence["broker_sessions_driver_artifacts"] = artifacts(driver)
    assert validate_broker_sessions_artifacts(evidence)

    raw = (driver / "records.jsonl").read_bytes()
    assert b'"tick_count":500' in raw
    (driver / "records.jsonl").write_bytes(raw.replace(b'"tick_count":500', b'"tick_count":501', 1))
    evidence["broker_sessions_driver_artifacts"] = artifacts(driver)
    assert not validate_broker_sessions_artifacts(evidence)
    write_sessions(driver, two_trading_days())
    evidence["broker_sessions_driver_artifacts"] = artifacts(driver)
    assert validate_broker_sessions_artifacts(evidence)

    raw = (driver / "manifest.json").read_bytes()
    assert b'"config_id":"cfg-1"' in raw
    (driver / "manifest.json").write_bytes(
        raw.replace(b'"config_id":"cfg-1"', b'"config_id":"cfg-2"', 1))
    evidence["broker_sessions_driver_artifacts"] = artifacts(driver)
    assert not validate_broker_sessions_artifacts(evidence)
    write_sessions(driver, two_trading_days())
    evidence["broker_sessions_driver_artifacts"] = artifacts(driver)
    assert validate_broker_sessions_artifacts(evidence)


# --- Task 2 Task C operating-coverage evidence (driver shape) ---

def _driver_operating_service(version):
    coverage = {"rows": [{"server_from": 1700000000, "server_until": 1700000001}],
                "row_proof_records": [2]}
    head = {"last_sequence": 4, "last_digest": "a" * 64}
    return {"clock_source_version": version, "coverage": coverage, "proof_head": head}


def test_operating_service_gate_requires_lease_v1():
    assert bd.operating_service_accepted(_driver_operating_service("az03-clock-v1")) is False
    # ROUND14 Task 5: a summary lease-v1 head alone no longer passes;
    # certification requires a bound store and retained lineages (the
    # real-store pass lives in
    # test_az03_native_operating_certification.py).
    assert bd.operating_service_accepted(
        _driver_operating_service(CLOCK_LEASE_SOURCE_VERSION)) is False


def _operating_runtime_setup():
    binding = {"server": "fixture", "login": "1", "symbol": "NAS100", "magic": "9713"}
    now = [500000]
    runtime = ClockRuntime(monotonic=lambda: now[0])
    challenge = runtime.init(binding, 1)
    frame = {"service_instance": "svc-1",
             "consumer_instance": challenge["consumer_instance"],
             "challenge_nonce": challenge["nonce"],
             "produced_uptime_msc": 500000, "pair_uptime_msc": 500000,
             "proof_head": {"last_sequence": 1, "last_digest": "a" * 64}}
    marker = {"binding": dict(binding), "service_instance": "svc-1",
              "started_uptime_msc": 499000}
    runtime.accept(frame, marker)
    policy = lease_policy(binding=binding, policy_id="policy-1", config_id="cfg-1",
                          config_version="v1", build_hash="a" * 64,
                          reference_hash="b" * 64, historical_digest="c" * 64,
                          generation=1, offset_seconds=10800, confirmed=True)
    lease = {"binding": dict(binding), "id": "az03-clock-lease-1699989200-policy-1",
             "policy_id": "policy-1", "historical_digest": "c" * 64,
             "source_id": CLOCK_SOURCE_ID, "source_version": CLOCK_LEASE_SOURCE_VERSION,
             "previous_digest": "",
             "cloudflare_sample_digest": "c" * 64, "google_sample_digest": "d" * 64,
             "quote_sample_digest": "e" * 64,
             "service_instance": "svc-1",
             "consumer_instance": challenge["consumer_instance"],
             "challenge_nonce": challenge["nonce"],
             "policy_generation": 1, "sequence": 1,
             "observed_server": 1700000001, "observed_utc": 1699989200,
             "expires_server": 1700000601, "expires_utc": 1699989800,
             "pair_uptime_msc": 500000, "offset_seconds": 10800}
    service = {"binding": dict(binding), "config_id": "cfg-1", "config_version": "v1",
               "clock_status": "ready", "clock_source_id": CLOCK_SOURCE_ID,
               "clock_source_version": CLOCK_LEASE_SOURCE_VERSION, "sequence": 7,
               "lease": lease,
               "coverage": {"rows": [], "row_proof_records": [], "proof_chain_digests": []}}
    configuration = {"confirmed": True, "binding": dict(binding),
                     "id": "cfg-1", "version": "v1", "clock": {}}
    checkpoint = {"accepted_service_sequence": 7, "policy": policy, "coverage": {}}
    quote = {"server_epoch": 1700000001, "bid": 100, "ask": 100.01}
    return service, configuration, checkpoint, runtime, quote, marker


def test_service_clock_operating_accepts_lease_v1_and_refuses_old_source():
    service, configuration, checkpoint, runtime, quote, marker = _operating_runtime_setup()
    assert service_clock_operating(service, configuration, checkpoint, runtime, quote,
                                   marker) == 1699989200000
    old = dict(service)
    old["clock_source_version"] = "az03-clock-v1"
    with pytest.raises(ValueError, match="operating_service_source"):
        service_clock_operating(old, configuration, checkpoint, runtime, quote, marker)


def test_g3_native_case_count_matches_suites_json():
    """Pin the broker_sessions registry count, including ROUND13 Task 3.

    Writer cases (34) + driver cases (77 pre-Task 3 + 22 G3 fixtures
    H/I, including the ROUND20 Item 5 retained Wednesday-bound
    refusal in Fixture H) + 1 harness ``actual_native_version`` assert,
    which runs once per suite binary. Straight-line asserts only in
    the new fixtures, so the static count equals the runtime count
    for the additions.
    """
    import json
    from pathlib import Path

    root = Path(__file__).parents[1]
    writer = (root / "mt5/Tests/AZ03/BrokerSessionsCases.mqh").read_text()
    driver = (root / "mt5/Tests/AZ03/BrokerSessionsDriverCases.mqh").read_text()
    total = writer.count("AZAssert(") + driver.count("AZAssert(") + 1
    assert total == 134
    suites = json.loads((root / "mt5/Tests/AZ03/suites.json").read_text())
    assert suites["broker_sessions"]["case_count"] == total
