"""Transfer boundaries: real journal bytes, retained lifecycle and atomic refusal."""

import copy
import hashlib
import json
import os
import struct
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

import pytest

from az03_native import simple_profile as sp
from az03_native.migration import binding_directory_hash
from az03_native.replay_codec import save_closure

BINDING = dict(server="AZ03-Simple-Fixture", login="10001", symbol="NAS100", magic="93401")
NOW = 1700000000


def blank(kind, layout):
    if kind in ("string", "bool", "int", "long", "double"):
        return {"string": "", "bool": False, "int": 0, "long": 0, "double": 0.0}[kind]
    return {
        name: ([] if size == "" else [blank(child, layout) for _ in range(int(size))])
        if size is not None
        else blank(child, layout)
        for child, name, size in layout[kind]
    }


def journal_bytes(state, checkpoint=None):
    payload = sp.encode_legacy(state)
    if checkpoint is not None:
        from az03_native.state_codec import encode_state_with_trailer

        payload = encode_state_with_trailer(payload, checkpoint)
    return (
        struct.pack("<qqqi", 0x415A30334A4E4C31, 1, 7, len(payload))
        + hashlib.sha256(payload).hexdigest().encode()
        + payload
        + struct.pack("<qq", 0x415A3033434F4D31, 1)
    )


@pytest.fixture
def source(tmp_path):
    pack = tmp_path / "pack"
    sp.write_interop_fixture(pack)
    profile = sp.decode_profile((pack / "simple-profile.bin").read_bytes(), BINDING)
    simple = sp.decode_state((pack / "simple-state.bin").read_bytes(), BINDING)
    types = Path(__file__).resolve().parents[1] / "mt5/Include/AZ03/Types.mqh"
    state = blank("AZState", save_closure(types.read_text(), roots=("AZState",)))
    state.update(copy.deepcopy(simple["engine"]))
    state["controls"]["pause_entries"] = False
    state["journal"] = dict(schema=2, sequence=1, owner_generation=7)
    state["controls"]["requested_mode"] = "Live"
    state["controls"]["configuration"] = dict(
        binding=BINDING,
        id=profile["id"],
        version=profile["version"],
        source_id=profile["source_id"],
        build_hash="b" * 64,
        reference_hash="c" * 64,
        clock=profile["clock"],
        economics=profile["economics"],
        anchor=profile["anchor"],
        be_policy=profile["be_policy"],
        confirmed=True,
    )
    state["controller"].update(
        pending_m5=simple["pending_m5"],
        pending_h1=simple["pending_h1"],
        startup_server=1700000000,
        last_strategy_close=1699999800,
    )
    # Legacy Controller saves broker close; Opening consumes mapped UTC close.
    state["strategy"]["opening"]["last_close"] = 1699992600
    for name, seconds, start in (("pending_m5", 300, 1699999800), ("pending_h1", 3600, 1699999200)):
        for i, bar in enumerate(state["controller"][name]):
            bar.update(server_open=start + i * seconds, server_close=start + (i + 1) * seconds)
            for edge in ("open", "close"):
                bar["utc_" + edge] = dict(
                    present=True,
                    value=datetime.fromtimestamp(bar["server_" + edge] - 7200, UTC).strftime(
                        "%Y-%m-%dT%H:%M:%SZ"
                    ),
                )
    home = tmp_path / binding_directory_hash(BINDING)
    home.mkdir()
    (home / "owner.bin").write_bytes(b"original-owner-marker")
    (home / "journal.bin").write_bytes(journal_bytes(state))
    return home, state


def test_interop_bytes_decode_exactly_with_full_request_and_caches(tmp_path):
    result = sp.write_interop_fixture(tmp_path / "interop")
    p = (tmp_path / "interop/simple-profile.bin").read_bytes()
    s = (tmp_path / "interop/simple-state.bin").read_bytes()
    profile, state = sp.decode_profile(p, BINDING), sp.decode_state(s, BINDING)
    assert sp.encode_profile(profile) == p
    assert sp.encode_state(state) == s
    assert profile["economics"][0]["commission_per_lot"] == 3.5
    assert profile["be_policy"]["reserve_per_lot"] == dict(present=True, value=6.5)
    assert state["engine"]["strategy"]["opening"]["windows"][1]["phase"] == 3
    assert state["engine"]["consumed_regions"][0]["region_id"] == "used-region"
    assert state["requests"][0]["request"] == dict(
        action=1,
        magic=93401,
        order=9223372036854775807,
        symbol="NAS100",
        volume=0.25,
        price=100.25,
        stoplimit=99.75,
        sl=99.0,
        tp=103.0625,
        deviation=37,
        type=0,
        type_filling=0,
        type_time=2,
        expiration=1700003600,
        comment="fixture-intent",
        position=7654321,
        position_by=-1,
    )
    assert len(state["pending_m5"]) == 2 and state["m5_cursor"] == 1
    assert len(state["pending_h1"]) == 1
    assert state["current_checked_server"] == 1700000000
    assert state["utc_source_b"] == "fixture-b"
    assert result["files"]["simple-state.bin"]["sha256"] == hashlib.sha256(s).hexdigest()
    manifest = json.loads((tmp_path / "interop/manifest.json").read_text())
    assert manifest["files"] == result["files"]


@pytest.mark.parametrize("name", ["simple-profile.bin", "simple-state.bin"])
def test_compact_codec_refuses_trailing_corrupt_and_foreign_binding(tmp_path, name):
    sp.write_interop_fixture(tmp_path)
    raw = (tmp_path / name).read_bytes()
    decode = sp.decode_profile if name == "simple-profile.bin" else sp.decode_state
    for damaged in (raw + b"x", raw[:-1], raw[:-1] + b"x"):
        with pytest.raises(ValueError):
            decode(damaged, BINDING)
    with pytest.raises(ValueError, match="binding"):
        decode(raw, dict(BINDING, login="10002"))


def test_export_preserves_unknown_intent_and_original_bytes_without_requests(source):
    home, state = source
    original = {p.name: p.read_bytes() for p in home.iterdir()}
    result = sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    out = sp.decode_state((home / "simple/state.bin").read_bytes(), BINDING)
    profile = sp.decode_profile((home / "simple/profile.bin").read_bytes(), BINDING)
    assert out["engine"]["intents"] == state["intents"]
    assert out["engine"]["intents"][0]["status"] == "unknown"
    assert out["requests"] == [] and out["reconciliation_phase"] == "unknown"
    assert out["pending_m5"] == state["controller"]["pending_m5"]
    assert out["engine"]["strategy"] == state["strategy"]
    assert profile["clock"] == state["controls"]["configuration"]["clock"]
    assert profile["economics"] == state["controls"]["configuration"]["economics"]
    assert "requested_mode" not in out["engine"]["controls"]
    assert result["status"] == "exported"
    assert all((home / name).read_bytes() == raw for name, raw in original.items())


def test_repeat_preserves_newer_compatible_checkpoint(source):
    home, _ = source
    sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    path = home / "simple/state.bin"
    state = sp.decode_state(path.read_bytes(), BINDING)
    state["generation"] = 9
    state["engine"]["liquidity"]["index"] = 999
    path.write_bytes(sp.encode_state(state))
    before = path.read_bytes()
    assert (
        sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)["status"]
        == "preserved"
    )
    assert path.read_bytes() == before


@pytest.mark.parametrize(
    "case",
    [
        "tail",
        "checksum",
        "manual",
        "unconfirmed",
        "action",
        "status",
        "cost",
        "expired",
        "map",
        "proof",
        "amendment",
    ],
)
def test_invalid_transfer_refuses_without_writing_destination(source, case):
    home, state = source
    if case == "manual":
        state["manual"] = [{}]  # replaced below with complete typed object
        layout = save_closure(
            (Path(__file__).resolve().parents[1] / "mt5/Include/AZ03/Types.mqh").read_text(),
            roots=("AZState",),
        )
        state["manual"] = [blank("AZManualRecord", layout)]
    elif case == "unconfirmed":
        state["controls"]["configuration"]["confirmed"] = False
    elif case in ("action", "status"):
        state["intents"][0][case] = "unsupported"
    elif case == "cost":
        state["controls"]["configuration"]["economics"][0]["source_id"] = ""
    elif case == "expired":
        state["controls"]["configuration"]["economics"][0]["valid_until"] = NOW - 1
    elif case == "map":
        state["strategy"]["map"]["rows"][0]["offset_seconds"] = 10800
    elif case == "proof":
        state["intents"][0]["plan"]["proof_digest"] = "f" * 64
    elif case == "amendment":
        state["intents"][0]["action"] = "sltp"
    raw = journal_bytes(state)
    if case == "tail":
        raw += b"incomplete"
    if case == "checksum":
        raw = raw[:-1] + b"x"
    (home / "journal.bin").write_bytes(raw)
    with pytest.raises(ValueError):
        sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    assert not (home / "simple").exists()
    assert (home / "journal.bin").read_bytes() == raw


def test_conflicting_existing_checkpoint_is_preserved(source):
    home, _ = source
    sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    path = home / "simple/state.bin"
    old = path.read_bytes()
    path.write_bytes(old + b"corrupt")
    with pytest.raises(ValueError):
        sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    assert path.read_bytes() == old + b"corrupt"


def test_legacy_overlapping_destination_and_foreign_source_leaf_refused(source):
    home, _ = source
    with pytest.raises(ValueError, match="destination"):
        sp.export_simple_profile(home, home, BINDING, now_utc=NOW)
    with pytest.raises(ValueError, match="binding"):
        sp.export_simple_profile(home, home / "simple", dict(BINDING, login="10002"), now_utc=NOW)


def test_explicit_staging_preserves_compatible_state_without_lock_file(source, tmp_path):
    home, _ = source
    stage = tmp_path / "installer-stage/simple"
    sp.export_simple_profile(home, stage, BINDING, now_utc=NOW)
    (stage / "owner.lock").unlink()
    state = sp.decode_state((stage / "state.bin").read_bytes(), BINDING)
    state["generation"] = 15
    raw = sp.encode_state(state)
    (stage / "state.bin").write_bytes(raw)
    assert sp.export_simple_profile(home, stage, BINDING, now_utc=NOW)["status"] == "preserved"
    assert (stage / "state.bin").read_bytes() == raw


def test_source_owner_conflict_refuses_without_reset(source):
    home, _ = source
    with sp._exclusive_marker(home / "owner.bin"):
        with pytest.raises(ValueError, match="owner"):
            sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    assert not (home / "simple").exists()


def test_interrupted_publish_preserves_source_and_removes_stage(source, monkeypatch):
    home, _ = source
    original = (home / "journal.bin").read_bytes()

    def interrupt(*_):
        raise OSError("simulated replace failure")

    monkeypatch.setattr(sp.os, "rename", interrupt)
    with pytest.raises(OSError):
        sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    assert not (home / "simple").exists()
    assert not list(home.glob(".simple-transfer-*"))
    assert (home / "journal.bin").read_bytes() == original


def test_source_mutation_before_commit_refuses_without_destination(source, monkeypatch):
    home, _ = source
    read = sp._read
    calls = 0

    def changed(path, **kwargs):
        nonlocal calls
        raw = read(path, **kwargs)
        if Path(path).name == "journal.bin":
            calls += 1
            if calls > 1:
                return raw + b"changed"
        return raw

    monkeypatch.setattr(sp, "_read", changed)
    with pytest.raises(ValueError, match="mutation"):
        sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    assert not (home / "simple").exists()


def test_unrelated_destination_files_are_not_adopted(source, tmp_path):
    home, _ = source
    target = tmp_path / "unrelated"
    target.mkdir()
    (target / "keep.txt").write_bytes(b"precious")
    with pytest.raises(ValueError):
        sp.export_simple_profile(home, target, BINDING, now_utc=NOW)
    assert (target / "keep.txt").read_bytes() == b"precious"
    assert list(target.iterdir()) == [target / "keep.txt"]


def test_unmapped_economics_expiry_uses_only_conservative_bound(source):
    home, state = source
    state["controls"]["configuration"]["economics"][0]["valid_until"] = 1700300000
    (home / "journal.bin").write_bytes(journal_bytes(state))
    result = sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    assert result["expiry_methods"] == ["conservative_economics_bound"]
    assert result["expires_utc"] == 1700213600


def test_cli_returns_paths_hashes_without_account_payloads(source, tmp_path, capsys):
    home, _ = source
    binding = tmp_path / "binding.private.json"
    binding.write_text(json.dumps(BINDING))
    assert (
        sp.main(
            [
                "--source-home",
                str(home),
                "--destination",
                str(home / "simple"),
                "--binding",
                str(binding),
                "--now-utc",
                str(NOW),
            ]
        )
        == 0
    )
    output = capsys.readouterr().out
    assert json.loads(output)["status"] == "exported"
    assert "AZ03-Simple-Fixture" not in output and "fixture-intent" not in output


def test_embedded_strategy_bar_outside_evidence_is_not_silently_dropped(source):
    home, state = source
    bar = copy.deepcopy(state["controller"]["pending_m5"][0])
    bar.update(server_open=1699800000, server_close=1699800300)
    state["order_block"]["previous"] = [bar]
    (home / "journal.bin").write_bytes(journal_bytes(state))
    with pytest.raises(ValueError, match="mapping"):
        sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    assert not (home / "simple").exists()


def operating_checkpoint(state):
    from az03_native import service_contracts as sc

    clock = sc.decode_clock_map(
        sp._encode("AZClockMap", state["controls"]["configuration"]["clock"])
    )
    digest = sc.clock_map_digest(clock)
    policy = sc.lease_policy(
        binding=BINDING,
        policy_id="fixture-policy",
        config_id="fixture-profile",
        config_version="1",
        build_hash="b" * 64,
        reference_hash="c" * 64,
        historical_digest=digest,
        generation=1,
        offset_seconds=7200,
        confirmed=True,
    )
    lineage = dict(
        id="legacy-lineage",
        historical_digest=digest,
        historical=clock,
        policy=policy,
        coverage=sc._empty_coverage(),
        proof_head=sc._empty_proof_head(),
        transition_digest="",
    )
    return dict(
        policy=policy,
        lease=sc._empty_lease(),
        coverage=sc._empty_coverage(),
        proof_head=sc._empty_proof_head(),
        lineages=[lineage],
        lineage_root="legacy-lineage",
        last_server=0,
        last_utc=0,
        accepted_service_sequence=0,
    )


def test_empty_operating_lineage_does_not_block_exact_historical_transfer(source):
    from az03_native.service_contracts import encode_checkpoint

    home, state = source
    checkpoint = encode_checkpoint(operating_checkpoint(state))
    original = journal_bytes(state, checkpoint)
    (home / "journal.bin").write_bytes(original)
    sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    assert (home / "journal.bin").read_bytes() == original
    out = sp.decode_state((home / "simple/state.bin").read_bytes(), BINDING)
    assert out["clock"] == state["strategy"]["map"]


def test_approved_build_upgrade_transfers_evidence_without_rewriting_old_policy(source):
    from az03_native.service_contracts import encode_checkpoint

    home, state = source
    checkpoint = operating_checkpoint(state)
    state["controls"]["configuration"]["build_hash"] = "d" * 64
    original = journal_bytes(state, encode_checkpoint(checkpoint))
    (home / "journal.bin").write_bytes(original)
    sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    assert (home / "journal.bin").read_bytes() == original
    out = sp.decode_state((home / "simple/state.bin").read_bytes(), BINDING)
    assert out["clock"] == state["strategy"]["map"]
    assert out["engine"]["intents"] == state["intents"]
    assert "policy" not in out and "build_hash" not in out
    assert checkpoint["policy"]["build_hash"] == "b" * 64


@pytest.mark.parametrize("case", ["reference", "version", "top_digest", "bad_build", "coverage"])
def test_old_policy_build_does_not_relax_other_evidence_checks(source, case):
    from az03_native.service_contracts import encode_checkpoint

    home, state = source
    checkpoint = operating_checkpoint(state)
    state["controls"]["configuration"]["build_hash"] = "d" * 64
    if case == "reference":
        checkpoint["policy"]["reference_hash"] = "f" * 64
    elif case == "version":
        checkpoint["policy"]["config_version"] = "foreign"
    elif case == "top_digest":
        checkpoint["policy"]["historical_digest"] = "f" * 64
    elif case == "bad_build":
        checkpoint["policy"]["build_hash"] = "unvalidated"
    else:
        checkpoint["coverage"]["rows"] = [state["strategy"]["map"]["rows"][0]]
    original = journal_bytes(state, encode_checkpoint(checkpoint))
    (home / "journal.bin").write_bytes(original)
    with pytest.raises(ValueError):
        sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    assert not (home / "simple").exists()
    assert (home / "journal.bin").read_bytes() == original


@pytest.mark.parametrize("case", ["coverage", "foreign", "digest", "identity"])
def test_unsupported_operating_evidence_refused_intact(source, case):
    from az03_native.service_contracts import encode_checkpoint

    home, state = source
    checkpoint = operating_checkpoint(state)
    if case == "coverage":
        checkpoint["lineages"][0]["coverage"]["rows"] = [state["strategy"]["map"]["rows"][0]]
    elif case == "foreign":
        checkpoint["policy"]["binding"] = dict(BINDING, login="10002")
    elif case == "digest":
        checkpoint["lineages"][0]["historical_digest"] = "f" * 64
    else:
        checkpoint["policy"]["config_id"] = "foreign-profile"
    original = journal_bytes(state, encode_checkpoint(checkpoint))
    (home / "journal.bin").write_bytes(original)
    with pytest.raises(ValueError):
        sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    assert not (home / "simple").exists()
    assert (home / "journal.bin").read_bytes() == original


@pytest.mark.parametrize("case", ["same_generation", "replaced_map"])
def test_conflicting_repeat_does_not_overwrite_newer_state(source, case):
    home, _ = source
    sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    path = home / "simple/state.bin"
    state = sp.decode_state(path.read_bytes(), BINDING)
    if case == "same_generation":
        state["engine"]["liquidity"]["index"] = 888
    else:
        state["generation"] = 10
        for clock in (state["clock"], state["engine"]["strategy"]["map"]):
            row = clock["rows"][0]
            row["offset_seconds"] = 10800
            row["utc_from"] -= 3600
            row["utc_until"] -= 3600
    raw = sp.encode_state(state)
    path.write_bytes(raw)
    with pytest.raises(ValueError):
        sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    assert path.read_bytes() == raw


def test_input_size_budget_is_enforced_for_each_opened_read(tmp_path):
    path = tmp_path / "journal.bin"
    path.write_bytes(b"bounded reader sentinel")
    with pytest.raises(ValueError, match="oversized|changed"):
        sp._read(path, maximum=8)
    assert sp._read(path, maximum=512 * 1024 * 1024) == b"bounded reader sentinel"
    with pytest.raises(ValueError, match="oversized"):
        sp._read(path, maximum=22)


def test_growth_during_read_is_bounded_and_refused_without_changing_files(tmp_path, monkeypatch):
    path = tmp_path / "input.bin"
    checkpoint = tmp_path / "state.bin"
    path.write_bytes(b"data")
    checkpoint.write_bytes(b"existing checkpoint")

    class GrowingRead:
        def __init__(self, stream):
            self.stream = stream

        def fileno(self):
            return self.stream.fileno()

        def read(self, maximum=-1):
            # A changing reader must never turn a small checked input into an
            # accepted oversized result. Keep this seam physically tiny.
            raw = self.stream.read() + b"growth beyond the approved budget"
            return raw if maximum < 0 else raw[:maximum]

    @contextmanager
    def growing_input(path, **kwargs):
        with Path(path).open("rb") as stream:
            yield GrowingRead(stream)

    monkeypatch.setattr(sp, "_open_input", growing_input, raising=False)
    with pytest.raises(ValueError, match="oversized|changed"):
        sp._read(path, maximum=8)
    assert path.read_bytes() == b"data"
    assert checkpoint.read_bytes() == b"existing checkpoint"


def test_replaced_journal_handle_refuses_before_publication(source, monkeypatch):
    home, _ = source
    original = (home / "journal.bin").read_bytes()
    native_open = getattr(sp, "_native_open", None)
    replaced = False

    @contextmanager
    def replacing_open(path, **kwargs):
        nonlocal replaced
        if Path(path) == home / "journal.bin" and not replaced:
            replaced = True
            (home / "journal.bin").rename(home / "journal.original")
            (home / "journal.bin").write_bytes(original)
        with native_open(path, **kwargs) as stream:
            yield stream

    monkeypatch.setattr(sp, "_native_open", replacing_open, raising=False)
    with pytest.raises(ValueError, match="identity|changed"):
        sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    assert not (home / "simple").exists()
    assert (home / "journal.bin").read_bytes() == original
    assert (home / "journal.original").read_bytes() == original


@pytest.mark.skipif(os.name != "nt", reason="Windows directory denied-delete sharing")
def test_input_ancestor_cannot_be_replaced_during_open(source, monkeypatch):
    home, _ = source
    original = (home / "journal.bin").read_bytes()
    native_open = getattr(sp, "_native_open", None)
    moved = home.with_name(home.name + "-moved")

    @contextmanager
    def swapping_ancestor(path, **kwargs):
        if Path(path) == home / "journal.bin":
            home.rename(moved)
        with native_open(path, **kwargs) as stream:
            yield stream

    monkeypatch.setattr(sp, "_native_open", swapping_ancestor, raising=False)
    with pytest.raises((OSError, ValueError)):
        sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    assert not moved.exists()
    assert not (home / "simple").exists()
    assert (home / "journal.bin").read_bytes() == original


@pytest.mark.skipif(os.name != "nt", reason="Windows directory denied-delete sharing")
def test_destination_ancestor_stays_pinned_through_publication(source, tmp_path, monkeypatch):
    home, _ = source
    original = (home / "journal.bin").read_bytes()
    parent = tmp_path / "installer-stage"
    parent.mkdir()
    (parent / "keep.txt").write_bytes(b"original neighboring bytes")
    moved = tmp_path / "installer-stage-moved"
    target = parent / "simple"
    rename = sp.os.rename

    def replace_parent_before_publish(source_path, destination_path):
        if Path(destination_path) == target:
            rename(parent, moved)
        return rename(source_path, destination_path)

    monkeypatch.setattr(sp.os, "rename", replace_parent_before_publish)
    with pytest.raises((OSError, ValueError)):
        sp.export_simple_profile(home, target, BINDING, now_utc=NOW)
    assert not moved.exists()
    assert not target.exists()
    assert (parent / "keep.txt").read_bytes() == b"original neighboring bytes"
    assert (home / "journal.bin").read_bytes() == original


@pytest.mark.parametrize("unset", [None, ""])
def test_legacy_symbol_only_embedded_bars_retain_original_envelopes(source, unset):
    home, state = source
    bar = copy.deepcopy(state["controller"]["pending_m5"][0])
    bar["envelope"]["binding"] = dict(server=unset, login=unset, symbol="NAS100", magic=unset)
    state["feed"]["m5"] = [copy.deepcopy(bar)]
    state["strategy"]["history"] = [copy.deepcopy(bar)]
    state["liquidity"]["previous"] = [copy.deepcopy(bar)]
    state["ifvg"]["previous"] = [copy.deepcopy(bar)]
    state["order_block"]["previous"] = [copy.deepcopy(bar)]
    state["h1"]["context"]["active"]["formation_bars"][0] = copy.deepcopy(bar)
    original = journal_bytes(state)
    (home / "journal.bin").write_bytes(original)
    sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    out = sp.decode_state((home / "simple/state.bin").read_bytes(), BINDING)
    for component in ("feed", "strategy", "liquidity", "ifvg", "order_block", "h1"):
        assert out["engine"][component] == state[component]
    assert out["pending_m5"] == state["controller"]["pending_m5"]
    assert (home / "journal.bin").read_bytes() == original
    # Repeat transfer must preserve the same imported symbol-only originals.
    assert (
        sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)["status"]
        == "preserved"
    )


@pytest.mark.parametrize("field", ["server", "login", "symbol", "magic"])
def test_symbol_only_compatibility_refuses_each_nonempty_foreign_field(source, field):
    home, state = source
    bar = copy.deepcopy(state["controller"]["pending_m5"][0])
    bar["envelope"]["binding"] = dict(server=None, login=None, symbol="NAS100", magic=None)
    bar["envelope"]["binding"][field] = "FOREIGN"
    state["strategy"]["history"] = [bar]
    original = journal_bytes(state)
    (home / "journal.bin").write_bytes(original)
    with pytest.raises(ValueError, match="binding"):
        sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    assert not (home / "simple").exists()
    assert (home / "journal.bin").read_bytes() == original


@pytest.mark.parametrize("case", ["mixed", "missing_symbol", "pending", "unmapped"])
def test_symbol_only_compatibility_keeps_identity_and_mapping_limits(source, case):
    home, state = source
    bar = copy.deepcopy(state["controller"]["pending_m5"][0])
    bar["envelope"]["binding"] = dict(server=None, login=None, symbol="NAS100", magic=None)
    if case == "mixed":
        bar["envelope"]["binding"]["server"] = BINDING["server"]
    elif case == "missing_symbol":
        bar["envelope"]["binding"]["symbol"] = None
    elif case == "unmapped":
        bar.update(server_open=1699800000, server_close=1699800300)
    if case == "pending":
        state["controller"]["pending_m5"] = [bar]
    else:
        state["strategy"]["history"] = [bar]
    original = journal_bytes(state)
    (home / "journal.bin").write_bytes(original)
    with pytest.raises(ValueError, match="mapping" if case == "unmapped" else "binding"):
        sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    assert not (home / "simple").exists()
    assert (home / "journal.bin").read_bytes() == original


@pytest.mark.parametrize("offset", [7200, 10800])
def test_export_maps_original_broker_watermark_and_preserves_remaining_batches(source, offset):
    home, state = source
    clocks = (state["controls"]["configuration"]["clock"], state["strategy"]["map"])
    for clock in clocks:
        for row in clock["rows"]:
            row["offset_seconds"] = offset
            row["utc_from"] = row["server_from"] - offset
            row["utc_until"] = row["server_until"] - offset
    state["strategy"]["opening"]["last_close"] = 1699999800 - offset
    for name in ("pending_m5", "pending_h1"):
        for bar in state["controller"][name]:
            for edge in ("open", "close"):
                bar["utc_" + edge]["value"] = datetime.fromtimestamp(
                    bar["server_" + edge] - offset, UTC
                ).strftime("%Y-%m-%dT%H:%M:%SZ")
    original = journal_bytes(state)
    (home / "journal.bin").write_bytes(original)
    sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    out = sp.decode_state((home / "simple/state.bin").read_bytes(), BINDING)
    assert out["last_strategy_close"] == state["strategy"]["opening"]["last_close"]
    assert out["last_strategy_close"] == state["controller"]["last_strategy_close"] - offset
    assert out["startup_cutoff"] == state["controller"]["startup_server"]
    assert out["m5_cursor"] == out["h1_cursor"] == 0
    assert out["engine"]["strategy"] == state["strategy"]
    for name in ("pending_m5", "pending_h1"):
        assert out[name] == state["controller"][name]
    assert (home / "journal.bin").read_bytes() == original


@pytest.mark.parametrize(
    "case",
    [
        "watermark",
        "gap",
        "m5_past",
        "h1_past",
        "stamp",
        "missing_stamp",
        "close_gap",
        "utc_duration",
        "overlap",
        "unconfigured",
    ],
)
def test_invalid_legacy_watermark_or_pending_causality_refuses_before_publication(source, case):
    home, state = source
    if case == "watermark":
        state["controller"]["last_strategy_close"] += 300
    elif case == "gap":
        state["controller"]["last_strategy_close"] = 1699800000
    elif case in ("m5_past", "h1_past"):
        bar = state["controller"]["pending_" + case[:2]][0]
        state["strategy"]["opening"]["last_close"] = bar["server_close"] - 7200
        state["controller"]["last_strategy_close"] = bar["server_close"]
    elif case == "stamp":
        state["controller"]["pending_m5"][0]["utc_close"]["value"] = "2023-11-14T00:00:00Z"
    elif case == "missing_stamp":
        state["controller"]["pending_m5"][0]["utc_close"]["present"] = False
    elif case == "close_gap":
        end = state["controller"]["pending_h1"][0]["server_close"]
        for clock in (state["controls"]["configuration"]["clock"], state["strategy"]["map"]):
            clock["rows"][0]["server_until"] = end
            clock["rows"][0]["utc_until"] = end - 7200
    elif case == "utc_duration":
        # A mapped offset transition inside a retained bar changes UTC duration.
        for clock in (state["controls"]["configuration"]["clock"], state["strategy"]["map"]):
            row = clock["rows"][0]
            next_row = copy.deepcopy(row)
            edge = state["controller"]["pending_m5"][0]["server_close"]
            row.update(server_until=edge, utc_until=edge - 7200)
            next_row.update(server_from=edge, utc_from=edge - 3600, offset_seconds=3600)
            next_row["utc_until"] = next_row["server_until"] - 3600
            clock["rows"].append(next_row)
    elif case == "overlap":
        state["controller"]["pending_m5"][1] = copy.deepcopy(state["controller"]["pending_m5"][0])
        bar = state["controller"]["pending_m5"][1]
        bar["server_open"] += 1
        bar["server_close"] += 1
        for edge in ("open", "close"):
            bar["utc_" + edge]["value"] = datetime.fromtimestamp(
                bar["server_" + edge] - 7200, UTC
            ).strftime("%Y-%m-%dT%H:%M:%SZ")
    else:
        state["strategy"]["configured"] = False
    original = journal_bytes(state)
    (home / "journal.bin").write_bytes(original)
    with pytest.raises(ValueError, match="watermark|mapping|pending|unconfigured"):
        sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    assert not (home / "simple").exists()
    assert (home / "journal.bin").read_bytes() == original


@pytest.mark.parametrize("configured", [False, True])
def test_zero_legacy_watermark_stays_zero_without_guessing_clock(source, configured):
    home, state = source
    state["strategy"]["configured"] = configured
    state["strategy"]["opening"]["last_close"] = 0
    state["controller"]["last_strategy_close"] = 0
    if not configured:
        state["controller"]["pending_m5"] = []
        state["controller"]["pending_h1"] = []
    (home / "journal.bin").write_bytes(journal_bytes(state))
    sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    out = sp.decode_state((home / "simple/state.bin").read_bytes(), BINDING)
    assert out["last_strategy_close"] == 0
    assert out["startup_cutoff"] == 1700000000


def test_mapped_utc_watermark_is_never_reinterpreted_as_broker_time(source):
    home, state = source
    # Broker watermark is covered, its UTC result deliberately is not a server
    # instant in the map. Mapping the converted value again must never occur.
    for clock in (state["controls"]["configuration"]["clock"], state["strategy"]["map"]):
        clock["rows"][0]["server_from"] = 1699999800
        clock["rows"][0]["utc_from"] = 1699992600
    for economics in state["controls"]["configuration"]["economics"]:
        economics["valid_from"] = 1699999800
    state["controller"]["pending_m5"] = []
    state["controller"]["pending_h1"] = []
    (home / "journal.bin").write_bytes(journal_bytes(state))
    sp.export_simple_profile(home, home / "simple", BINDING, now_utc=NOW)
    out = sp.decode_state((home / "simple/state.bin").read_bytes(), BINDING)
    assert out["last_strategy_close"] == 1699992600
