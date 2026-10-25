"""Task 3: wire extensions and fresh observations from the genuine native feed."""

import copy
import json
import os
from pathlib import Path

import pytest
from test_az03_native_contracts import broker_bar, event

ROOT = Path(__file__).parents[1]


def clock_record():
    return {**{k: v for k, v in event().items() if k in
               ("version", "kind", "binding", "utc", "time_basis")},
            "kind": "clock_map", "id": "fixture-clock", "server_from": 1767225600,
            "server_until": 1798761600, "offset_seconds": 0, "verified": True,
            "evidence_id": "fixture-only", "map_version": "fixture-v1",
            "rows": [{"server_from": 1767225600, "server_until": 1798761600,
                      "utc_from": "2026-01-01T00:00:00Z",
                      "utc_until": "2027-01-01T00:00:00Z", "offset_seconds": 0,
                      "provenance": "deterministic fixture; no broker policy",
                      "version": "fixture-v1"}],
            "ny_rows": [{"utc_from": "2026-03-08T07:00:00Z",
                         "utc_until": "2026-11-01T06:00:00Z",
                         "offset_seconds": -14400, "provenance": "dated NY fixture",
                         "version": "ny-2026"}]}


def test_clock_interval_wire_roundtrip_requires_explicit_provenance_and_utc():
    from az03_native.contracts import validate_record

    record = clock_record()
    assert validate_record(record, "clock_map") == record
    for field in ("provenance", "version", "utc_from", "utc_until"):
        changed = copy.deepcopy(record)
        changed["rows"][0].pop(field)
        with pytest.raises(ValueError):
            validate_record(changed, "clock_map")
    record["rows"][0]["utc_from"] = "2026-01-01T00:00:00-00:00"
    with pytest.raises(ValueError):
        validate_record(record, "clock_map")


def test_feed_checkpoint_wire_preserves_original_flags_and_volume_journal():
    from az03_native.contracts import validate_record

    record = {**{k: v for k, v in event().items() if k in
                 ("version", "kind", "binding", "utc", "time_basis")},
              "kind": "state", "id": "s1", "positions": [], "consumed_regions": [],
              "attempts": [], "intents": [], "last_event_id": None,
              "feed": {"map_id": "fixture-clock", "map_version": "fixture-v1",
                       "symbol": "NAS100", "last_server_epoch": 1767225900,
                       "blocked_reason": None, "m5": [broker_bar()], "h1": [],
                       "next_revision_sequence": 2, "last_acknowledged_revision": 0,
                       "volume_fingerprints": [{"bar_id": "raw-row-1", "observed_volume": 21}],
                       "volume_revisions": [{"sequence": 1, "bar_id": "raw-row-1",
                                             "original_volume": 20,
                                             "observed_volume": 21,
                                             "server_epoch": 1767225900}]}}
    record["feed"]["m5"][0]["quality_flags"] = ["missing_minutes"]
    assert validate_record(record, "state")["feed"]["m5"][0]["volume"] == 20
    record["feed"]["volume_revisions"][0]["observed_volume"] = float("nan")
    with pytest.raises(ValueError):
        validate_record(record, "state")


@pytest.mark.skipif(os.environ.get("AZ03_NATIVE_INTEGRATION") != "1",
                    reason="opt-in fresh native feed gate")
def test_native_closed_feed_and_explicit_clock_observations():
    from test_az03_native_runner import _run_fresh_native

    _run_fresh_native("feed")
    evidence = json.loads((ROOT / ".tmp/az03-native-tests/latest-feed.json").read_text(
        encoding="utf-8-sig"))
    cases = json.loads(Path(evidence["artifacts"]["summary"]["path"]).read_text())["cases"]
    assert cases["h1_boundary"]["h1_observed_close"] == cases["h1_boundary"]["m5_close"]
    assert cases["unknown_dst_map"]["accepted"] is False
    assert cases["empty_rates_recovered"]["durable_halt"] is None
    assert cases["closed_only"] == {"m5": 200, "h1": 100, "future_h1": False}
    assert cases["revisions"] == {"original_volume": 4, "journal_count": 1,
                                   "price_blocked": True, "spread_blocked": True}
    assert cases["actual_copyrates"]["h1_count"] < 100
    assert cases["actual_copyrates"]["ready"] is False
    assert cases["actual_copyrates"]["reason"] == "warmup"
    assert cases["tester_clock"]["gmt_equals_server"] is True
    assert cases["tester_clock"]["unverified_accepted"] is False
    assert cases["clock_fixtures"]["ny_spring_before"] == -18000
    assert cases["clock_fixtures"]["ny_spring_after"] == -14400
    assert cases["clock_fixtures"]["ny_autumn_before"] == -14400
    assert cases["clock_fixtures"]["ny_autumn_after"] == -18000
    assert cases["observed_gaps"]["startup_m5"] == 200
    assert cases["observed_gaps"]["startup_h1"] == 100
    assert cases["observed_gaps"]["gap_seconds"] == 194400
    assert cases["observed_gaps"]["reopening_m5_close"] > cases[
        "observed_gaps"]["last_observed_h1_close"]
    assert cases["observed_gaps"]["restored"] is True
    assert cases["observed_gaps"]["reconnect_m5"] == 2
    assert cases["observed_gaps"]["reconnect_h1"] == 1
    assert cases["observed_gaps"]["future_successor_held"] is True
    assert cases["nonpositive_prices"] == {
        "zero_observation_rejected": True, "negative_observation_rejected": True,
        "zero_restore_rejected": True, "negative_restore_rejected": True,
    }
