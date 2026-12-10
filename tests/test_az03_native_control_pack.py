"""One-time local proposals must preserve native bytes and grant no permission."""

import hashlib
import json
import os
import struct
import subprocess
import sys
from pathlib import Path

import pytest

from az03_native.control_pack import (
    LIMIT,
    encode_control_proposal,
    write_control_proposal,
)

TYPES = (Path(__file__).parents[1] / "mt5/Include/AZ03/Types.mqh").read_text(encoding="utf-8-sig")
BINDING = {"server": "fixture", "login": "9007199254740993", "symbol": "NAS100", "magic": "9713"}


def proposal():
    return {"schema": "az03.input.proposal.v1", "binding": BINDING,
            "action": "release", "value": "consent-77"}


def text(value):
    raw = value.encode()
    return struct.pack("<i", len(raw)) + raw


def test_release_matches_hand_derived_native_primitive_order():
    payload = (text("fixture") + text("9007199254740993") + text("NAS100") + text("9713")
               + text("release") + text("consent-77"))
    expected = (text("az03-control-v1") + struct.pack("<i", len(payload))
                + text(payload.hex()) + text(hashlib.sha256(payload).hexdigest())
                + text("COMMITTED"))
    assert encode_control_proposal(proposal(), TYPES) == expected


@pytest.mark.parametrize("change", [
    {"action": "Live"}, {"schema": "other"}, {"confirmed": True},
    {"binding": {**BINDING, "login": 9007199254740993}}, {"value": ""},
])
def test_unsupported_permission_unknown_fields_and_numeric_ids_refuse(change):
    with pytest.raises(ValueError):
        encode_control_proposal({**proposal(), **change}, TYPES)


def test_configuration_cannot_fill_missing_evidence_or_confirm_itself():
    source = {**proposal(), "action": "configuration", "value": {"confirmed": True}}
    with pytest.raises(ValueError):
        encode_control_proposal(source, TYPES)
    source["value"] = {"confirmed": False}
    with pytest.raises(ValueError):
        encode_control_proposal(source, TYPES)


def configuration_value():
    from az03_native.replay_codec import save_closure

    layout = save_closure(TYPES, roots=("AZLocalConfiguration",))

    def sample(kind):
        if kind == "AZBinding":
            return dict(BINDING)
        if kind in ("string", "bool", "int", "long", "double"):
            return {"string": "fixture", "bool": False, "int": 0,
                    "long": 0, "double": 0.0}[kind]
        return {name: sample(child) if size is None else []
                for child, name, size in layout[kind]}

    value = sample("AZLocalConfiguration")
    value.update(build_hash="a" * 64, reference_hash="b" * 64)
    return value


def test_clock_extension_has_exact_configuration_payload_and_cannot_confirm():
    value = configuration_value()
    doc = {**proposal(), "action": "clock_extension", "value": value}
    encoded = encode_control_proposal(doc, TYPES)
    # Decode the wrapper independently; the consumer sees an explicit new action
    # and the exact same configuration body, not a forged configuration action.
    size = struct.unpack_from("<i", encoded)[0]
    declared = struct.unpack_from("<i", encoded, 4 + size)[0]
    start = 4 + size + 4
    hex_size = struct.unpack_from("<i", encoded, start)[0]
    payload = bytes.fromhex(encoded[start + 4:start + 4 + hex_size].decode())
    header = b"".join(text(BINDING[key]) for key in ("server", "login", "symbol", "magic"))
    assert len(payload) == declared
    assert payload.startswith(header + text("clock_extension"))
    value["confirmed"] = True
    with pytest.raises(ValueError, match="cannot confirm"):
        encode_control_proposal(doc, TYPES)


def test_preview_writes_nothing_and_explicit_write_never_overwrites(tmp_path):
    path = tmp_path / "release.bin"
    result = write_control_proposal(proposal(), TYPES, path)
    assert not path.exists() and result["written"] is False
    result = write_control_proposal(proposal(), TYPES, path, write=True)
    original = path.read_bytes()
    assert result["written"] is True and result["sha256"] == hashlib.sha256(original).hexdigest()
    with pytest.raises(ValueError):
        write_control_proposal(proposal(), TYPES, path, write=True)
    assert path.read_bytes() == original


def test_proposal_write_refuses_symlink_parent(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    link = tmp_path / "link"
    try:
        link.symlink_to(real, target_is_directory=True)
    except OSError:
        pytest.skip("OS does not permit symlinks")
    with pytest.raises(ValueError):
        write_control_proposal(proposal(), TYPES, link / "input.bin", write=True)
    assert list(real.iterdir()) == []


def baseline():
    return {
        "envelope": {"version": "az03-native-v1", "kind": "daily_evidence",
                     "time_basis": "utc", "binding": BINDING,
                     "utc": {"present": False, "value": None}},
        "id": "official-1", "day": "2026-10-28", "source_id": "The5ers",
        "starting_equity": 100000.0, "daily_fraction": 0.03,
        "operational_buffer": 200.0, "total_floor": 90000.0, "verified": True,
        "method": "the5ers_official", "history_id": "ledger-1", "ledger_digest": "a" * 64,
        "boundary_server": 1793145600, "valid_until_server": 1793232000,
        "starting_balance": 100000.0, "current_ledger_balance": 99900.0, "official": True,
    }


def test_baseline_preserves_exact_native_optional_bool_double_and_long_bytes():
    value = baseline()
    body = b"".join(text(s) for s in ["fixture", "9007199254740993", "NAS100", "9713"])
    body += text("baseline")
    body += b"".join(text(s) for s in ["az03-native-v1", "daily_evidence", "utc",
                                      "fixture", "9007199254740993", "NAS100", "9713"])
    body += struct.pack("<ii", 0, -1)  # absent UTC, explicit NULL payload
    body += text("official-1") + text("2026-10-28") + text("The5ers")
    body += struct.pack("<ddddi", 100000.0, 0.03, 200.0, 90000.0, 1)
    body += text("the5ers_official") + text("ledger-1") + text("a" * 64)
    body += struct.pack("<qqddi", 1793145600, 1793232000, 100000.0, 99900.0, 1)
    expected = (text("az03-control-v1") + struct.pack("<i", len(body)) + text(body.hex())
                + text(hashlib.sha256(body).hexdigest()) + text("COMMITTED"))
    doc = {**proposal(), "action": "baseline", "value": value}
    assert encode_control_proposal(doc, TYPES) == expected


@pytest.mark.parametrize("value", [float("nan"), float("inf"), False])
def test_nonfinite_and_boolean_money_refuse(value):
    doc = {**proposal(), "action": "baseline", "value": {**baseline(), "starting_equity": value}}
    with pytest.raises(ValueError):
        encode_control_proposal(doc, TYPES)


def test_nested_wrong_account_and_unhashable_action_refuse_cleanly():
    value = baseline()
    value["envelope"]["binding"] = {**BINDING, "login": "2"}
    with pytest.raises(ValueError):
        encode_control_proposal(
            {**proposal(), "action": "baseline", "value": value}, TYPES)
    with pytest.raises(ValueError):
        encode_control_proposal({**proposal(), "action": []}, TYPES)


@pytest.mark.parametrize("action", [[], {}, 1, None, b"release"])
def test_unhashable_and_nonstring_action_refuse_as_value_error(action):
    with pytest.raises(ValueError):
        encode_control_proposal({**proposal(), "action": action}, TYPES)


@pytest.mark.parametrize("schema", [[], {}, 1, None])
def test_nonstring_schema_refuses_as_value_error(schema):
    with pytest.raises(ValueError):
        encode_control_proposal({**proposal(), "schema": schema}, TYPES)


@pytest.mark.parametrize("bad_hash", [123, [], {}, None, True, "XYZ"])
def test_nonstring_and_malformed_hash_refuse_as_value_error(bad_hash):
    value = {"confirmed": False, "build_hash": "a" * 64, "reference_hash": "b" * 64}
    value["build_hash"] = bad_hash
    with pytest.raises(ValueError):
        encode_control_proposal(
            {**proposal(), "action": "configuration", "value": value}, TYPES)


def test_memory_bound_rejects_oversized_total_before_wrapped_expansion():
    # Each string is under 1MiB, so only a total bound checked before
    # encoding (not a single-text check) refuses this proposal.
    value = baseline()
    value["id"] = "x" * 600000
    value["source_id"] = "y" * 600000
    with pytest.raises(ValueError):
        encode_control_proposal(
            {**proposal(), "action": "baseline", "value": value}, TYPES)


def test_single_oversized_string_refuses():
    with pytest.raises(ValueError):
        encode_control_proposal({**proposal(), "value": "x" * (LIMIT + 1)}, TYPES)


def test_nonstring_types_source_refuses_as_value_error():
    with pytest.raises(ValueError):
        encode_control_proposal(proposal(), 123)


@pytest.mark.parametrize("output", [
    "//server/share/input.bin", "\\\\server\\share\\input.bin"])
def test_unc_and_network_output_paths_refuse_before_write(tmp_path, output):
    with pytest.raises(ValueError, match="UNC/network"):
        write_control_proposal(proposal(), TYPES, output, write=True)
    assert not (tmp_path / "input.bin").exists()


def cli(tmp_path, *args):
    root = Path(__file__).parents[1]
    return subprocess.run(
        [sys.executable, str(root / "scripts/prepare_az03_native_input.py"), *args],
        capture_output=True, text=True, timeout=20,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )


def test_cli_preview_is_default_and_write_is_explicit(tmp_path):
    source = tmp_path / "proposal.json"
    source.write_text(json.dumps(proposal()))
    output = tmp_path / "release.bin"
    result = cli(tmp_path, "--input", str(source), "--output", str(output))
    assert result.returncode == 0, result.stderr
    assert not output.exists()
    assert json.loads(result.stdout)["written"] is False
    result = cli(tmp_path, "--input", str(source), "--output", str(output), "--write")
    assert result.returncode == 0, result.stderr
    assert output.exists() and json.loads(result.stdout)["written"] is True


@pytest.mark.parametrize("raw", [
    '{"schema":"az03.input.proposal.v1","schema":"other"}',
    '{"value": NaN}',
    '{"value": Infinity}',
])
def test_cli_duplicate_and_nonfinite_json_refuse_cleanly(tmp_path, raw):
    source = tmp_path / "proposal.json"
    source.write_text(raw)
    output = tmp_path / "release.bin"
    result = cli(tmp_path, "--input", str(source), "--output", str(output), "--write")
    assert result.returncode != 0
    assert "Traceback" not in result.stderr and "refused:" in result.stderr
    assert not output.exists()


def test_cli_unc_output_refuses_cleanly(tmp_path):
    source = tmp_path / "proposal.json"
    source.write_text(json.dumps(proposal()))
    result = cli(
        tmp_path, "--input", str(source), "--output", "//server/share/input.bin")
    assert result.returncode != 0
    assert "Traceback" not in result.stderr and "UNC/network" in result.stderr


# --- AZ03 operating clock proposals (Task A/C) ---
# RED first: local imports only.

def _oc_policy_value():
    from az03_native.replay_codec import save_closure
    layout = save_closure(TYPES, roots=("AZClockLeasePolicy",))

    def sample(kind):
        if kind == "AZBinding":
            return dict(BINDING)
        if kind in ("string", "bool", "int", "long", "double"):
            return {"string": "fixture", "bool": False, "int": 0,
                    "long": 0, "double": 0.0}[kind]
        return {name: sample(child) if size is None else []
                for child, name, size in layout[kind]}

    value = sample("AZClockLeasePolicy")
    value.update(id="pol-1", config_id="cfg-1", config_version="1",
                 build_hash="a" * 64, reference_hash="b" * 64,
                 historical_digest="c" * 64, generation=1, offset_seconds=10800,
                 max_lease_seconds=600, renew_seconds=300,
                 max_observation_gap_msc=3000, confirmed=False)
    return value


def test_clock_lease_policy_proposal_cannot_confirm_itself():
    import pytest

    from az03_native.control_pack import encode_control_proposal
    doc = {"schema": "az03.input.proposal.v1", "binding": BINDING,
           "action": "clock_lease_policy", "value": _oc_policy_value()}
    raw = encode_control_proposal(doc, TYPES)
    assert isinstance(raw, bytes) and len(raw) > 0
    confirmed = {"schema": "az03.input.proposal.v1", "binding": BINDING,
                 "action": "clock_lease_policy",
                 "value": {**_oc_policy_value(), "confirmed": True}}
    with pytest.raises(ValueError):
        encode_control_proposal(confirmed, TYPES)


def test_clock_recovery_proposal_cannot_confirm_itself():
    from az03_native.control_pack import encode_control_proposal
    from az03_native.replay_codec import save_closure
    layout = save_closure(TYPES, roots=("AZClockRecoveryProposal",))

    def sample(kind):
        if kind == "AZBinding":
            return dict(BINDING)
        if kind in ("string", "bool", "int", "long", "double"):
            return {"string": "fixture", "bool": False, "int": 0,
                    "long": 0, "double": 0.0}[kind]
        return {name: sample(child) if size is None else []
                for child, name, size in layout[kind]}

    value = sample("AZClockRecoveryProposal")
    value["policy"].update(id="pol-2", config_id="cfg-1", config_version="1",
                           build_hash="a" * 64, reference_hash="b" * 64,
                           historical_digest="c" * 64, generation=2,
                           offset_seconds=10800, max_lease_seconds=600,
                           renew_seconds=300, max_observation_gap_msc=3000,
                           confirmed=False)
    doc = {"schema": "az03.input.proposal.v1", "binding": BINDING,
           "action": "clock_recovery", "value": value}
    raw = encode_control_proposal(doc, TYPES)
    assert isinstance(raw, bytes) and len(raw) > 0


def test_bare_clock_extension_with_operating_history_refuses_recovery():
    import pytest

    from az03_native.control_pack import require_clock_extension_or_recovery
    with pytest.raises(ValueError, match="clock_recovery_required"):
        require_clock_extension_or_recovery("clock_extension", operating_present=True)
    # Historical-only extension is unaffected by the new refusal.
    require_clock_extension_or_recovery("clock_extension", operating_present=False)
    require_clock_extension_or_recovery("clock_recovery", operating_present=True)



# --- ROUND14 Task A / C1b: thin provisioning entrypoints only ---
# These delegate to the service_contracts codecs. They add no proposal
# action and no authority: ACTIONS is unchanged by C1b.

def _c1b_binding():
    return {"server": "fixture", "login": "1", "symbol": "NAS100", "magic": "9713"}


def _c1b_map():
    from az03_native.service_contracts import _enc_clock_map  # noqa: F401 (shape check)
    binding = _c1b_binding()
    rows = [{"server_from": s, "server_until": s + 3600,
             "utc_from": s - 10800, "utc_until": s + 3600 - 10800,
             "offset_seconds": 10800, "provenance": "broker", "version": "v1"}
            for s in (1699996400, 1700000000)]
    return {"envelope": {"version": "az03-native-v1", "kind": "clock_map",
                         "time_basis": "broker", "binding": dict(binding),
                         "utc": (True, "2026-01-01T00:00:00+00:00")},
            "id": "clock-1", "server_from": rows[0]["server_from"],
            "server_until": rows[-1]["server_until"], "offset_seconds": 10800,
            "verified": True, "evidence_id": (True, "ev-1"), "map_version": "1",
            "rows": rows, "ny_rows": []}


def _c1b_lease():
    binding = _c1b_binding()
    return {"binding": dict(binding), "id": "lease-1", "policy_id": "pol-1",
            "historical_digest": "a" * 64,
            "source_id": "cloudflare_trace+google_generate_204",
            "source_version": "az03-clock-lease-v1", "previous_digest": "",
            "service_instance": "svc-1", "consumer_instance": "ea-1",
            "challenge_nonce": "nonce-1", "policy_generation": 1, "sequence": 1,
            "observed_server": 1700000000, "observed_utc": 1699989200,
            "expires_server": 1700000600, "expires_utc": 1699989800,
            "pair_uptime_msc": 500000, "offset_seconds": 10800,
            "cloudflare_sample_digest": "a" * 64,
            "google_sample_digest": "b" * 64, "quote_sample_digest": "c" * 64}


def test_c1b_control_pack_provisioning_delegates_without_new_action():
    from az03_native.control_pack import (
        ACTIONS,
        encode_provisioning_candidate_request,
        encode_provisioning_candidate_result,
        encode_provisioning_policy_authority,
        encode_provisioning_transition_descriptor,
    )
    from az03_native.service_contracts import (
        candidate_request_digest,
        clock_map_digest,
        encode_candidate_request_file,
        lease_digest,
        lease_policy,
        policy_digest,
        service_snapshot_v2_fields,
    )
    assert "clock_candidate" not in ACTIONS
    assert set(ACTIONS) == {"configuration", "clock_extension", "baseline",
                            "adopt", "release", "clock_lease_policy",
                            "clock_recovery"}
    binding = _c1b_binding()
    hist = _c1b_map()
    hist_digest = clock_map_digest(hist)
    policy = lease_policy(binding=binding, policy_id="pol-1", config_id="cfg-1",
                          config_version="1", build_hash="a" * 64,
                          reference_hash="b" * 64, historical_digest=hist_digest,
                          generation=1, offset_seconds=10800, confirmed=False)
    req = {"binding": dict(binding), "request_id": "req-1",
           "action": "clock_lease_policy",
           "challenge": {"binding": dict(binding), "owner_generation": 7,
                         "consumer_instance": "ea-1", "nonce": "nonce-1",
                         "issued_uptime_msc": 500000},
           "staged_journal_sequence": 42, "staged_owner_generation": 7,
           "expires_uptime_msc": 560000, "staged_state_digest": "c" * 64,
           "historical": hist, "policy": policy}
    assert encode_provisioning_candidate_request(req) == encode_candidate_request_file(req)
    snapshot = {"binding": dict(binding), "id": "svc-snap-1", "sequence": 1,
                "produced_server": 1700000000, "expires_server": 1700043200,
                "clock_status": "candidate", "calendar_status": "ready",
                "clock": hist,
                "calendar": {"binding": dict(binding), "id": "cal-1",
                             "source_id": "ff", "from_utc": 1699989200,
                             "until_utc": 1700594000, "events": []},
                "clock_proof_id": "proof-1",
                "clock_source_id": "cloudflare_trace+google_generate_204",
                "clock_source_version": "az03-clock-lease-v1",
                "config_id": "cfg-1", "config_version": "1",
                "clock_observed_server": 1700000000,
                "clock_expires_server": 1700000600}
    frame = service_snapshot_v2_fields(snapshot, lease=_c1b_lease(), coverage=None,
                                       proof_head=None, service_instance="svc-1",
                                       consumer_instance="ea-1",
                                       challenge_nonce="nonce-1",
                                       produced_uptime_msc=500100,
                                       pair_uptime_msc=500000)
    result = {"binding": dict(binding), "request_id": "req-1",
              "request_digest": candidate_request_digest(req), "frame": frame}
    assert len(encode_provisioning_candidate_result(result)) > 0
    confirmed = lease_policy(binding=binding, policy_id="pol-1", config_id="cfg-1",
                             config_version="1", build_hash="a" * 64,
                             reference_hash="b" * 64, historical_digest=hist_digest,
                             generation=1, offset_seconds=10800, confirmed=True)
    authority = {"binding": dict(binding), "authorization_sequence": 42,
                 "authorization_owner_generation": 7,
                 "authorization_record_digest": "e" * 64,
                 "policy_digest": policy_digest(confirmed)}
    assert len(encode_provisioning_policy_authority(authority)) > 0
    lease = _c1b_lease()
    head = {"binding": dict(binding), "first_sequence": 1, "last_sequence": 1,
            "last_digest": "f" * 64, "last_batch_name": "v2-" + "f" * 64 + ".bin",
            "last_batch_sha256": "f" * 64, "retained_record_count": 1,
            "retained_byte_count": 100, "manifest_digest": "0" * 64}
    descriptor = {"binding": dict(binding), "request_digest": "b" * 64,
                  "old_authorization_sequence": 41,
                  "old_authorization_record_digest": "e" * 64,
                  "proposal": {"historical": hist, "policy": policy,
                               "candidate_lease": lease, "proof_head": head},
                  "transition": {"binding": dict(binding),
                                 "old_lineage_root": "lineage-0",
                                 "new_lineage_root": "lineage-1",
                                 "old_historical_digest": "a" * 64,
                                 "new_historical_digest": hist_digest,
                                 "old_policy_generation": 0,
                                 "new_policy_generation": 1,
                                 "old_proof_sequence": 1,
                                 "old_proof_digest": "f" * 64,
                                 "new_policy_digest": policy_digest(policy),
                                 "candidate_lease_digest": lease_digest(lease),
                                 "preserved_state_digest": "c" * 64,
                                 "consumed_mapping_digest": "d" * 64}}
    raw = encode_provisioning_transition_descriptor(descriptor)
    assert isinstance(raw, bytes) and len(raw) > 0
