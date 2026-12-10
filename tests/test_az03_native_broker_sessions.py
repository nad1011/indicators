"""Task 15 (broker_trading_days): broker session evidence adapter tests.

Every evidence set built here is an explicitly labelled TEST FIXTURE.
Nothing in this file is real broker session evidence, and no fixture set
is presented as a real trading day. Real broker session evidence can
only come from the native writer running in a real MT5/Windows lane
against the bound broker account.
"""

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from az03_native import broker_sessions as bs
from az03_native.certificate import certify
from az03_native.observe import ObserveProducer

BINDING = {"server": "fixture-broker", "login": "123", "symbol": "NAS100", "magic": "9713"}
BUILD = "a" * 64
REFERENCE = "b" * 64
MIGRATION = {"receipt_sha256": "c" * 64, "commit_sequence": 2, "commit_generation": 1}
CONFIG_ID = "cfg-1"
CONFIG_VERSION = "1"
BASE = 20000 * 86400  # server-epoch day boundary; observe fixture spans 2 days
NOW = datetime(2026, 10, 28, 10, tzinfo=UTC)


def expected(identity=None):
    identity = identity or {}
    return {
        "binding": identity.get("binding", BINDING),
        "build_hash": identity.get("build_hash", BUILD),
        "config_id": identity.get("config_id", CONFIG_ID),
        "config_version": identity.get("config_version", CONFIG_VERSION),
        "reference_hash": identity.get("reference_hash", REFERENCE),
        "migration": identity.get("migration", MIGRATION),
    }


def clock(epoch):
    return {"proof_id": f"clock-{epoch}", "map_id": "map-1", "expires_server": epoch + 600}


def complete_observe(root):
    """TEST FIXTURE: 2 complete server days, 1 rollover, 1 accepted setup."""
    prod = ObserveProducer.create(root, **expected(), heartbeat_interval_seconds=900)
    prod.start(BASE, clock(BASE))
    for step in range(1, 193):
        epoch = BASE + step * 900
        prod.heartbeat(epoch, clock(epoch))
        if epoch == BASE + 86400:
            prod.record_rollover(epoch, clock(epoch))
        if epoch == BASE + 86400 + 3600:
            prod.record_accepted_setup(epoch, clock(epoch), "setup-fixture-1")
    prod.stop(BASE + 192 * 900, clock(BASE + 192 * 900))
    return root


def sparse_observe(root):
    """TEST FIXTURE: heartbeats skip a 7200 s hole inside day 1's session."""
    prod = ObserveProducer.create(root, **expected(), heartbeat_interval_seconds=900)
    prod.start(BASE, clock(BASE))
    for step in range(1, 193):
        epoch = BASE + step * 900
        if BASE + 36000 < epoch < BASE + 43200:
            continue
        prod.heartbeat(epoch, clock(epoch))
        if epoch == BASE + 86400:
            prod.record_rollover(epoch, clock(epoch))
        if epoch == BASE + 86400 + 3600:
            prod.record_accepted_setup(epoch, clock(epoch), "setup-fixture-1")
    prod.stop(BASE + 192 * 900, clock(BASE + 192 * 900))
    return root


def gapped_observe(root):
    """TEST FIXTURE: an Observe gap record overlaps day 1's session window."""
    prod = ObserveProducer.create(root, **expected(), heartbeat_interval_seconds=900)
    prod.start(BASE, clock(BASE))
    for step in range(1, 193):
        epoch = BASE + step * 900
        if epoch == BASE + 43200:
            prod.record_gap(BASE + 42300, epoch, "fixture-outage", clock(epoch))
        prod.heartbeat(epoch, clock(epoch))
        if epoch == BASE + 86400:
            prod.record_rollover(epoch, clock(epoch))
        if epoch == BASE + 86400 + 3600:
            prod.record_accepted_setup(epoch, clock(epoch), "setup-fixture-1")
    prod.stop(BASE + 192 * 900, clock(BASE + 192 * 900))
    return root


def _session_dicts(day_start, windows):
    out = []
    for index, (raw_from, raw_to) in enumerate(windows):
        start, end = bs._canonical_session(day_start, raw_from, raw_to)
        out.append({
            "index": index, "raw_from": raw_from, "raw_to": raw_to,
            "start_server": start, "end_server": end,
        })
    return out


def day_kwargs(*, day_start, weekday, date, trade, quote, tick_first, tick_last,
               tick_count, captured, identity=None):
    identity = expected(identity)
    return {
        "day_start": day_start, "weekday": weekday, "date": date,
        "trade": _session_dicts(day_start, trade),
        "quote": _session_dicts(day_start, quote),
        "tick_first": tick_first, "tick_last": tick_last, "tick_count": tick_count,
        "captured": captured, "identity": identity,
    }


def two_trading_days():
    """TEST FIXTURE: two days with broker sessions, quotes, and ticks.

    Weekday/date labels are fixture labels only: the adapter's verdict
    never uses them (see test_weekday_label_never_decides).
    """
    return [
        day_kwargs(
            day_start=BASE, weekday=5, date="2024-10-04",
            trade=[(3600, 79200)], quote=[(0, 86399)],
            tick_first=BASE + 3600, tick_last=BASE + 79200, tick_count=500,
            captured=BASE + 90000,
        ),
        day_kwargs(
            day_start=BASE + 86400, weekday=6, date="2024-10-05",
            trade=[(3600, 79200)], quote=[(0, 86399)],
            tick_first=BASE + 90000, tick_last=BASE + 165600, tick_count=600,
            captured=BASE + 173400,
        ),
    ]


def write_sessions(root, days):
    """TEST FIXTURE writer: chained session bundle in the native format."""
    root.mkdir(parents=True, exist_ok=True)
    identity = days[0]["identity"]
    manifest = {
        "schema": bs.SCHEMA, "producer_version": bs.PRODUCER_VERSION,
        "binding": identity["binding"], "build_hash": identity["build_hash"],
        "config_id": identity["config_id"], "config_version": identity["config_version"],
        "reference_hash": identity["reference_hash"], "migration": identity["migration"],
    }
    raw = bs._canonical(manifest)
    (root / "manifest.json").write_bytes(raw)
    (root / "manifest.commit.json").write_bytes(
        bs._canonical({"schema": 1, "sha256": bs._digest(raw)}),
    )
    lines = []
    prev = "0" * 64
    for position, day in enumerate(days):
        identity = day["identity"]
        record = {
            "schema": bs.SCHEMA, "sequence": position + 1,
            "day_start_server": day["day_start"], "weekday": day["weekday"],
            "date": day["date"], "binding": identity["binding"],
            "build_hash": identity["build_hash"], "config_id": identity["config_id"],
            "config_version": identity["config_version"],
            "reference_hash": identity["reference_hash"],
            "migration": identity["migration"], "captured_server": day["captured"],
            "trade_sessions": day["trade"], "quote_sessions": day["quote"],
            "tick_first_server": day["tick_first"],
            "tick_last_server": day["tick_last"], "tick_count": day["tick_count"],
            "clock_proof_id": f"clock-{day['captured']}", "clock_map_id": "map-1",
            "clock_expires_server": day["captured"] + 600, "prev_sha256": prev,
        }
        record["sha256"] = bs._digest(bs._canonical(record))
        prev = record["sha256"]
        lines.append(bs._canonical(record))
    (root / "records.jsonl").write_bytes(b"\n".join(lines) + b"\n")
    return root


def rewrite_sessions(root, mutate):
    """TEST FIXTURE tamper helper: mutate records, then recompute the chain."""
    lines = (root / "records.jsonl").read_bytes().splitlines()
    records = [json.loads(line) for line in lines]
    mutate(records)
    prev = "0" * 64
    out = []
    for position, record in enumerate(records):
        record["sequence"] = position + 1
        record["prev_sha256"] = prev
        record.pop("sha256", None)
        record["sha256"] = bs._digest(bs._canonical(record))
        prev = record["sha256"]
        out.append(bs._canonical(record))
    (root / "records.jsonl").write_bytes(b"\n".join(out) + b"\n")


def evaluate(tmp_path, days, observe_builder=complete_observe, now_server=None):
    observe_root = observe_builder(tmp_path / "observe")
    sessions_root = write_sessions(tmp_path / "sessions", days)
    if now_server is None:
        now_server = BASE + 176400
    return bs.evaluate_broker_sessions(
        sessions_root, observe_root, expected(), now_server=now_server,
    )


def test_positive_two_trading_days_pass(tmp_path):
    result = evaluate(tmp_path, two_trading_days())
    assert result["status"] == "passed"
    assert result["details"]["trading_day_count"] == 2
    assert result["details"]["trading_days"] == [BASE, BASE + 86400]
    assert result["details"]["accepted_setup_in_trading_day_count"] == 1
    assert all(day["verified"] for day in result["details"]["days"])


def test_weekend_without_sessions_is_not_a_trading_day(tmp_path):
    days = []
    for day in two_trading_days():
        day = dict(day, trade=[], quote=[], tick_first=None, tick_last=None,
                   tick_count=0)
        days.append(day)
    result = evaluate(tmp_path, days)
    assert result["status"] == "failed"
    assert result["details"]["trading_day_count"] == 0
    assert all(not day["verified"] for day in result["details"]["days"])
    assert any("no trade session" in reason
               for day in result["details"]["days"] for reason in day["reasons"])


def test_holiday_without_ticks_fails(tmp_path):
    days = []
    for day in two_trading_days():
        day = dict(day, tick_first=None, tick_last=None, tick_count=0)
        days.append(day)
    result = evaluate(tmp_path, days)
    assert result["status"] == "failed"
    assert result["details"]["trading_day_count"] == 0
    assert any("tick span" in reason
               for day in result["details"]["days"] for reason in day["reasons"])


def test_sparse_heartbeat_hole_inside_session_fails(tmp_path):
    result = evaluate(tmp_path, two_trading_days(), observe_builder=sparse_observe)
    assert result["status"] == "failed"
    assert result["details"]["trading_day_count"] == 1
    assert result["details"]["days"][0]["verified"] is False
    assert any("coverage gap" in reason
               for reason in result["details"]["days"][0]["reasons"])


def test_observe_gap_overlapping_session_fails(tmp_path):
    result = evaluate(tmp_path, two_trading_days(), observe_builder=gapped_observe)
    assert result["status"] == "failed"
    assert result["details"]["trading_day_count"] == 1
    assert result["details"]["days"][0]["verified"] is False
    assert any("gap overlaps" in reason
               for reason in result["details"]["days"][0]["reasons"])


def test_trade_session_outside_quote_sessions_fails(tmp_path):
    days = two_trading_days()
    days[0] = dict(days[0], quote=_session_dicts(BASE, [(3600, 7200)]))
    result = evaluate(tmp_path, days)
    assert result["status"] == "failed"
    assert result["details"]["trading_day_count"] == 1
    assert any("quote sessions" in reason
               for reason in result["details"]["days"][0]["reasons"])


def test_tampered_session_window_fails_even_with_recomputed_hashes(tmp_path):
    observe_root = complete_observe(tmp_path / "observe")
    sessions_root = write_sessions(tmp_path / "sessions", two_trading_days())

    def tamper(records):
        records[0]["trade_sessions"][0]["end_server"] += 3600

    rewrite_sessions(sessions_root, tamper)
    result = bs.evaluate_broker_sessions(
        sessions_root, observe_root, expected(), now_server=BASE + 176400,
    )
    assert result["status"] == "failed"
    assert any("canonical epochs" in reason for reason in result["reasons"])


def test_tampered_tick_span_fails(tmp_path):
    observe_root = complete_observe(tmp_path / "observe")
    sessions_root = write_sessions(tmp_path / "sessions", two_trading_days())

    def tamper(records):
        records[0]["tick_last_server"] = BASE + 36000

    rewrite_sessions(sessions_root, tamper)
    result = bs.evaluate_broker_sessions(
        sessions_root, observe_root, expected(), now_server=BASE + 176400,
    )
    assert result["status"] == "failed"
    assert result["details"]["trading_day_count"] == 1
    assert any("tick span" in reason
               for reason in result["details"]["days"][0]["reasons"])


def test_stale_future_and_unbounded_evidence_fail(tmp_path):
    days = two_trading_days()
    stale = evaluate(tmp_path / "stale", days, now_server=BASE + 173400 + 91 * 86400)
    assert stale["status"] == "failed"
    assert any("stale" in reason for reason in stale["reasons"])
    future = evaluate(tmp_path / "future", days, now_server=BASE + 90000)
    assert future["status"] == "failed"
    assert any("after certification" in reason for reason in future["reasons"])
    many_days = [
        day_kwargs(
            day_start=BASE + index * 86400, weekday=index % 7, date="2024-10-04",
            trade=[(3600, 7200)], quote=[(0, 86399)],
            tick_first=BASE + index * 86400 + 3600,
            tick_last=BASE + index * 86400 + 7200, tick_count=10,
            captured=BASE + index * 86400 + 90000,
        )
        for index in range(32)
    ]
    too_many = evaluate(
        tmp_path / "many", many_days, now_server=BASE + 31 * 86400 + 93600,
    )
    assert too_many["status"] == "failed"
    assert any("31 day records" in reason for reason in too_many["reasons"])
    many_sessions = two_trading_days()
    many_sessions[0] = dict(
        many_sessions[0],
        trade=_session_dicts(BASE, [(hour * 3600, (hour + 1) * 3600) for hour in range(9)]),
    )
    oversize_sessions = evaluate(tmp_path / "sessions9", many_sessions)
    assert oversize_sessions["status"] == "failed"
    assert any("at most 8" in reason for reason in oversize_sessions["reasons"])
    far_apart = [
        day_kwargs(
            day_start=BASE, weekday=5, date="2024-10-04",
            trade=[(3600, 7200)], quote=[(0, 86399)],
            tick_first=BASE + 3600, tick_last=BASE + 7200, tick_count=10,
            captured=BASE + 90000,
        ),
        day_kwargs(
            day_start=BASE + 40 * 86400, weekday=5, date="2024-11-13",
            trade=[(3600, 7200)], quote=[(0, 86399)],
            tick_first=BASE + 40 * 86400 + 3600,
            tick_last=BASE + 40 * 86400 + 7200, tick_count=10,
            captured=BASE + 40 * 86400 + 90000,
        ),
    ]
    span = evaluate(tmp_path / "span", far_apart, now_server=BASE + 40 * 86400 + 93600)
    assert span["status"] == "failed"
    assert any("32 days" in reason for reason in span["reasons"])
    sessions_root = write_sessions(tmp_path / "big" / "sessions", two_trading_days())
    (sessions_root / "records.jsonl").write_bytes(b"x" * 300000)
    observe_root = complete_observe(tmp_path / "big" / "observe")
    big = bs.evaluate_broker_sessions(
        sessions_root, observe_root, expected(), now_server=BASE + 176400,
    )
    assert big["status"] == "failed"
    assert any("256 KiB" in reason for reason in big["reasons"])


def test_clock_window_and_wrong_identity_fail(tmp_path):
    observe_root = complete_observe(tmp_path / "observe")
    sessions_root = write_sessions(tmp_path / "sessions", two_trading_days())

    def tamper(records):
        records[0]["clock_expires_server"] = records[0]["captured_server"] + 601

    rewrite_sessions(sessions_root, tamper)
    result = bs.evaluate_broker_sessions(
        sessions_root, observe_root, expected(), now_server=BASE + 176400,
    )
    assert result["status"] == "failed"
    assert any("600s" in reason for reason in result["reasons"])
    wrong_identity = {"binding": {**BINDING, "login": "999"}}
    wrong_days = [
        day_kwargs(
            day_start=day["day_start"], weekday=day["weekday"], date=day["date"],
            trade=[(3600, 79200)], quote=[(0, 86399)],
            tick_first=day["tick_first"], tick_last=day["tick_last"],
            tick_count=day["tick_count"], captured=day["captured"],
            identity=wrong_identity,
        )
        for day in two_trading_days()
    ]
    wrong = evaluate(tmp_path / "wrong", wrong_days)
    assert wrong["status"] == "failed"
    assert any("identity" in reason for reason in wrong["reasons"])


def test_weekday_label_never_decides(tmp_path):
    days = two_trading_days()
    days = [dict(day, weekday=0) for day in days]
    result = evaluate(tmp_path, days)
    assert result["status"] == "passed"
    assert result["details"]["trading_day_count"] == 2


def test_overnight_session_canonicalization_passes(tmp_path):
    days = [
        day_kwargs(
            day_start=BASE, weekday=5, date="2024-10-04",
            trade=[(79200, 7200)], quote=[(72000, 14400)],
            tick_first=BASE + 79200, tick_last=BASE + 86399, tick_count=300,
            captured=BASE + 104400,
        ),
        day_kwargs(
            day_start=BASE + 86400, weekday=6, date="2024-10-05",
            trade=[(3600, 79200)], quote=[(0, 86399)],
            tick_first=BASE + 90000, tick_last=BASE + 165600, tick_count=600,
            captured=BASE + 173400,
        ),
    ]
    result = evaluate(tmp_path, days)
    assert result["status"] == "passed"
    assert result["details"]["trading_day_count"] == 2


def test_calendar_only_and_caller_flag_fail_at_adapter(tmp_path):
    observe_root = complete_observe(tmp_path / "observe")
    missing = bs.evaluate_broker_sessions(
        None, observe_root, expected(), now_server=BASE + 176400,
    )
    assert missing["status"] == "failed"
    flag_dir = tmp_path / "flag"
    flag_dir.mkdir()
    (flag_dir / "manifest.json").write_text(
        json.dumps({"verified": True, "trading_days": [BASE, BASE + 86400]}),
        encoding="utf-8",
    )
    flagged = bs.evaluate_broker_sessions(
        flag_dir, observe_root, expected(), now_server=BASE + 176400,
    )
    assert flagged["status"] == "failed"


def _certify_bundle(tmp_path, sessions_root=None, extra=None):
    observe_root = complete_observe(tmp_path / "observe")
    bundle = {
        "schema": "az03-observe-v1", "observe_root": str(observe_root),
        "expected": expected(), "now_server": BASE + 176400,
    }
    if sessions_root is not None:
        bundle["broker_sessions_root"] = str(sessions_root)
    if extra:
        bundle.update(extra)
    return bundle


def test_certify_broker_gate_passes_independently_but_overall_still_fails(tmp_path):
    sessions_root = write_sessions(tmp_path / "sessions", two_trading_days())
    bundle = _certify_bundle(tmp_path, sessions_root)
    certificate = certify({}, [], bundle, now=NOW)
    assert certificate["coverage"]["broker_trading_days"]["status"] == "passed"
    assert certificate["status"] == "failed"
    assert certificate["live_activation_allowed"] is False


def test_certify_caller_flag_leaves_broker_pending(tmp_path):
    bundle = _certify_bundle(
        tmp_path, None,
        extra={"broker_trading_days": {"verified": True, "trading_days": [BASE]}},
    )
    certificate = certify({}, [], bundle, now=NOW)
    assert certificate["coverage"]["broker_trading_days"]["status"] == "pending"
    assert "broker_trading_days" not in certificate["artifact_bindings"]["observation"]["adapters"]
    assert certificate["live_activation_allowed"] is False


def test_certify_tampered_sessions_fail_broker_gate(tmp_path):
    sessions_root = write_sessions(tmp_path / "sessions", two_trading_days())

    def tamper(records):
        records[1]["trade_sessions"][0]["end_server"] += 3600

    rewrite_sessions(sessions_root, tamper)
    bundle = _certify_bundle(tmp_path, sessions_root)
    certificate = certify({}, [], bundle, now=NOW)
    assert certificate["coverage"]["broker_trading_days"]["status"] == "failed"
    assert certificate["live_activation_allowed"] is False


def test_native_record_template_matches_python_canonical():
    """Mirror of BrokerSessions.mqh Record() concatenation order.

    The native writer builds canonical JSON by concatenation, so its
    key order must equal Python's sorted-key canonical form, and its
    AZObserveString escaping must equal ensure_ascii escaping. Any
    divergence here means the native bytes would fail the adapter.
    """
    day_start = BASE
    record = {
        "schema": bs.SCHEMA, "sequence": 1, "day_start_server": day_start,
        "weekday": 5, "date": "2024-10-04", "binding": BINDING,
        "build_hash": BUILD, "config_id": "cfg-ệ\n", "config_version": "1",
        "reference_hash": REFERENCE, "migration": MIGRATION,
        "captured_server": BASE + 90000,
        "trade_sessions": _session_dicts(day_start, [(3600, 79200)]),
        "quote_sessions": _session_dicts(day_start, [(0, 86399)]),
        "tick_first_server": BASE + 3600, "tick_last_server": BASE + 79200,
        "tick_count": 500, "clock_proof_id": "clock-1", "clock_map_id": "map-1",
        "clock_expires_server": BASE + 90600, "prev_sha256": "0" * 64,
    }
    canonical = bs._canonical(record).decode("utf-8")
    # Template below follows BrokerSessions.mqh Record() field order.
    binding = (
        '{"login":"123","magic":"9713","server":"fixture-broker","symbol":"NAS100"}'
    )
    migration = '{"commit_generation":1,"commit_sequence":2,"receipt_sha256":"' + "c" * 64 + '"}'
    template = (
        '{"binding":' + binding + ',"build_hash":"' + "a" * 64 + '"'
        ',"captured_server":' + str(BASE + 90000)
        + ',"clock_expires_server":' + str(BASE + 90600)
        + ',"clock_map_id":"map-1","clock_proof_id":"clock-1"'
        ',"config_id":"cfg-\\u1ec7\\n","config_version":"1"'
        ',"date":"2024-10-04","day_start_server":' + str(BASE)
        + ',"migration":' + migration + ',"prev_sha256":"' + "0" * 64 + '"'
        ',"quote_sessions":[{"end_server":' + str(BASE + 86399)
        + ',"index":0,"raw_from":0,"raw_to":86399,"start_server":' + str(BASE) + '}]'
        ',"reference_hash":"' + "b" * 64 + '","schema":"az03-broker-sessions-v1"'
        ',"sequence":1,"tick_count":500'
        ',"tick_first_server":' + str(BASE + 3600)
        + ',"tick_last_server":' + str(BASE + 79200)
        + ',"trade_sessions":[{"end_server":' + str(BASE + 79200)
        + ',"index":0,"raw_from":3600,"raw_to":79200,"start_server":' + str(BASE + 3600)
        + '}],"weekday":5}'
    )
    assert template == canonical


def test_certify_calendar_coverage_alone_cannot_pass_observation(tmp_path):
    bundle = _certify_bundle(tmp_path, None)
    certificate = certify({}, [], bundle, now=NOW)
    assert certificate["coverage"]["observation"]["status"] == "failed"
    assert certificate["coverage"]["broker_trading_days"]["status"] == "pending"


def setup_outside_sessions_observe(root):
    """TEST FIXTURE: 2 complete server days, but the only accepted setup
    falls between the two sessions: after day 1's session end
    (BASE + 79200) and before day 2's session start (BASE + 90000),
    so it is inside no verified broker trading day."""
    prod = ObserveProducer.create(root, **expected(), heartbeat_interval_seconds=900)
    prod.start(BASE, clock(BASE))
    for step in range(1, 193):
        epoch = BASE + step * 900
        prod.heartbeat(epoch, clock(epoch))
        if epoch == BASE + 86400:
            prod.record_rollover(epoch, clock(epoch))
        if epoch == BASE + 80100:
            prod.record_accepted_setup(epoch, clock(epoch), "setup-fixture-outside")
    prod.stop(BASE + 192 * 900, clock(BASE + 192 * 900))
    return root


def test_accepted_setup_outside_both_sessions_fails(tmp_path):
    result = evaluate(
        tmp_path, two_trading_days(), observe_builder=setup_outside_sessions_observe,
    )
    assert result["status"] == "failed"
    assert result["details"]["trading_day_count"] == 2
    assert result["details"]["accepted_setup_in_trading_day_count"] == 0
    assert any(
        "accepted setup is not inside a verified broker trading day" in reason
        for reason in result["reasons"]
    )


def test_certify_observe_passed_broker_absent_is_pending_with_valid_manifest(
    tmp_path, monkeypatch,
):
    """TEST FIXTURE: observe passed + broker absent -> observation pending,
    exercised through the pending branch with a VALID release manifest.

    The earlier broker-file certify tests use an empty manifest, so their
    observation outcome is failed via the common-identity refusal, not
    pending via this branch. This test instead builds the full matching
    bundle (valid sources, frozen reference, Observe/migration/monitor
    identity agreement) and supplies no broker_sessions_root at all, so
    the only reason observation is pending is the missing broker
    evidence. Nothing here is real Observe evidence.

    The checked-out contracts schema and provisioned frozen reference are
    required. No sibling checkout or schema-path override is used.
    """
    from test_az03_native_migration_strict import BINDING as migration_binding
    from test_az03_native_observe import (
        CLOCK_MAP,
        calendar_evidence_for_now,
        clock_samples,
        complete_fixture,
        migration_fixture,
        monitor_fixture,
        release_fixture,
    )

    from az03_native.migration import REFERENCE_SHA256

    snapshot = Path(__file__).resolve().parents[1]
    schema_path = snapshot / "contracts" / "az03-native-v1.schema.json"
    reference_path = snapshot / ".tmp" / "az03-native-reference-final" / "manifest.json"
    assert schema_path.is_file() and reference_path.is_file(), (
        "checkout files missing: contracts schema and frozen "
        "reference are required for the valid-manifest pending branch"
    )

    def descriptor(path):
        return {
            "path": str(path.resolve()),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "size": path.stat().st_size,
        }

    manifest, results, _files = release_fixture(tmp_path)
    manifest["binding"] = {k: migration_binding[k] for k in ("server", "login", "symbol")}
    manifest["binding"]["currency"] = "USD"
    manifest.update(
        reference_manifest=descriptor(reference_path), reference_hash=REFERENCE_SHA256,
    )
    target = {
        "schema": "az03-certification-identity-v1",
        "binding": dict(migration_binding),
        "build_hash": manifest["build_hash"],
        "reference_hash": REFERENCE_SHA256,
        "config_id": CONFIG_ID,
        "config_version": CONFIG_VERSION,
    }
    target_path = tmp_path / "identity.json"
    target_path.write_text(json.dumps(target), encoding="utf-8")
    manifest["observation_identity"] = descriptor(target_path)
    migration_root, artifact, _receipt = migration_fixture(
        tmp_path / "mig", build_hash=manifest["build_hash"],
    )
    raw = (migration_root / "migration.commit.json").read_bytes()
    identity = {k: v for k, v in target.items() if k != "schema"}
    identity["migration"] = {
        "receipt_sha256": hashlib.sha256(raw).hexdigest(),
        "commit_sequence": 2,
        "commit_generation": 1,
    }
    observe_root = complete_fixture(tmp_path / "obs", identity)
    (observe_root / "migration.receipt.json").write_bytes(raw)
    (observe_root / "migration.receipt.commit.json").write_text(
        json.dumps({"schema": 1, "sha256": identity["migration"]["receipt_sha256"]}),
        encoding="utf-8",
    )
    monitor_fixture(tmp_path / "mon", identity, root=migration_root)
    samples = clock_samples()
    for sample in samples:
        sample.update(
            server_epoch=int(NOW.timestamp()) + 7200,
            reference_utc=int(NOW.timestamp()),
            local_msc=int(NOW.timestamp()) * 1000,
            reference_msc=int(NOW.timestamp()) * 1000,
        )
    bundle = {
        "schema": "az03-observe-v1",
        "observe_root": str(observe_root),
        "expected": identity,
        "clock": {"samples": samples, "clock_map": CLOCK_MAP},
        "now_server": int(NOW.timestamp()) + 7200,
        "now_utc": int(NOW.timestamp()),
        "calendar": calendar_evidence_for_now(),
        "migration": {"root": str(migration_root), "artifact": artifact},
        "monitor": {"root": str(migration_root), "binding": dict(migration_binding)},
        # Deliberately no broker_sessions_root and no broker_trading_days flag.
    }
    certificate = certify(manifest, results, bundle, now=NOW)
    adapters = certificate["artifact_bindings"]["observation"]["adapters"]
    assert adapters["observation"]["status"] == "passed"
    assert certificate["coverage"]["observation"]["status"] == "pending"
    assert certificate["coverage"]["broker_trading_days"]["status"] == "pending"
    assert "broker_trading_days" not in adapters
    assert certificate["live_activation_allowed"] is False


def test_shifted_day_cannot_count_same_calendar_day_twice(tmp_path):
    """A valid SHA chain must not turn minute-offset copies into trading days."""
    root = write_sessions(tmp_path / "sessions", two_trading_days())

    def shift(records):
        day = records[1]
        shift = -86400 + 60
        for key in ("day_start_server", "captured_server", "clock_expires_server",
                    "tick_first_server", "tick_last_server"):
            day[key] += shift
        for kind in ("trade_sessions", "quote_sessions"):
            for session in day[kind]:
                session["start_server"] += shift
                session["end_server"] += shift
        day["date"] = records[0]["date"]

    rewrite_sessions(root, shift)
    with pytest.raises(ValueError, match="midnight"):
        bs._verify_sessions_chain(root)


# --- Task 2 Task C operating-coverage evidence (broker-day shape) ---

def test_session_operating_coverage_gate():
    coverage = {"rows": [{"server_from": 1700000000, "server_until": 1700000001}],
                "row_proof_records": [2]}
    old = {"source_version": "az03-clock-v1"}
    accepted, _reasons = bs.session_operating_coverage_accepted(coverage, old)
    assert accepted is False
    lease = {"source_version": "az03-clock-lease-v1",
             "proof_head": {"last_sequence": 4, "last_digest": "a" * 64}}
    # ROUND14 Task 5: a summary lease-v1 head alone no longer passes;
    # the real-store pass lives in
    # test_az03_native_operating_certification.py.
    accepted, _reasons = bs.session_operating_coverage_accepted(coverage, lease)
    assert accepted is False


def test_session_covered_gap_overlaps_session_disqualifies():
    start, end = 1700000000, 1700003600
    points = [start + step * 900 for step in range(5)]
    assert bs._session_covered(start, end, points, [], 1860) is None
    reason = bs._session_covered(start, end, points, [(start + 100, start + 200)], 1860)
    assert reason == "Observe gap overlaps trade session"
