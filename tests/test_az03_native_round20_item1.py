"""ROUND20 Item 1 (Python mirror): producer candidate mode end to end.

Native cases with the same names live in
mt5/Tests/AZ03/ServiceRuntimeCases.mqh (Loop candidate Steps and
negatives) and mt5/Tests/AZ03/ClockIntegrationCases.mqh (Loop
candidate -> controller Confirm) and are NOT RUN on this machine.
Python mirrors are not native execution evidence. No Live, MT5,
Telegram, production attach, migration commit, or private-state
handling occurs here. All bindings/values are synthetic fixtures.

Run (from the tree root): PYTHONPATH=src:tests python3 -m pytest -q
tests/test_az03_native_round20_item1.py
"""

import copy

import pytest
from test_az03_native_clock_producer import (
    BINDING,
    CHALLENGE,
    ScriptedChallenge,
    ScriptedHttp,
    ScriptedSource,
    _history,
    _pair_fixture,
)

from az03_native import clock_producer as cp
from az03_native.clock_adoption import (
    AdoptionError,
    OperatingJournal,
    acquire_candidate_request,
    confirm_policy,
    empty_state,
    produce_candidate_result,
    publish_candidate_request_checked,
    publish_candidate_result_checked,
    stage_candidate,
    validate_candidate_proof,
)
from az03_native.service_contracts import MemoryProofStore, lease_policy

HOME = "C:\\r20\\"
CONFIG = {"config_id": "cfg-cand", "config_version": "1"}
MARKER = {"binding": dict(BINDING), "service_instance": "svc-1",
          "started_uptime_msc": 0}


def _candidate_policy(hist_digest, *, confirmed=False):
    return lease_policy(binding=BINDING, policy_id="pol-cand",
                        config_id="cfg-cand", config_version="1",
                        build_hash="a" * 64, reference_hash="b" * 64,
                        historical_digest=hist_digest, generation=1,
                        offset_seconds=10800, confirmed=confirmed)


def _setup(*, policy=None, request_overrides=None):
    """Files home with a published candidate request plus a pair
    fixture. Returns a dict of everything the tests need."""
    history = _history(1_700_000_000 + 10800 + 100000)
    hist_digest = cp.history_digest(history, BINDING)
    policy = policy or _candidate_policy(hist_digest)
    hist_map = {"binding": dict(BINDING), "rows": copy.deepcopy(history)}
    request = {"binding": dict(BINDING), "request_id": "req-cand-1",
               "action": "clock_lease_policy",
               "challenge": dict(CHALLENGE),
               "staged_journal_sequence": 0, "staged_owner_generation": 1,
               "expires_uptime_msc": 70000,
               "staged_state_digest": "d" * 64,
               "historical": copy.deepcopy(hist_map),
               "policy": copy.deepcopy(policy)}
    if request_overrides:
        request.update(request_overrides)
    files = {}
    digest = publish_candidate_request_checked(request, files, home=HOME)
    acquired = acquire_candidate_request(files, home=HOME, binding=dict(BINDING))
    assert acquired[1] == digest
    quotes, replies = _pair_fixture()
    return {"files": files, "digest": digest, "acquired": acquired,
            "request": request, "policy": policy, "history": history,
            "hist_map": hist_map, "quotes": quotes, "replies": replies,
            "store": MemoryProofStore(), "made": []}


def _factory(ctx):
    """make_producer for produce_candidate_result: builds a real
    candidate producer over the test store with the pair fixture,
    and records it so the test can read its head/lineage."""
    def make(policy, rows, challenge):
        writer = cp.ProofWriter(ctx["store"], binding=BINDING)
        producer = cp.ClockProducer(
            binding=BINDING, policy=policy, historical_rows=rows,
            challenge=ScriptedChallenge([challenge]), writer=writer,
            source=ScriptedSource(list(ctx["quotes"])),
            http=ScriptedHttp(list(ctx["replies"])), candidate=True)
        ctx["made"].append(producer)
        return producer
    return make


def _produce(ctx, **kw):
    args = {"files": ctx["files"], "home": HOME, "config": dict(CONFIG),
            "current_challenge": dict(CHALLENGE), "marker": dict(MARKER),
            "service_instance": "svc-1",
            "clockmap": copy.deepcopy(ctx["hist_map"]),
            "now_uptime_msc": 13000, "make_producer": _factory(ctx)}
    args.update(kw)
    return produce_candidate_result(ctx["acquired"], **args)


# ---------------- candidate producer ----------------

def test_round20_candidate_producer_accepts_unconfirmed():
    history = _history(1_700_000_000 + 10800 + 100000)
    policy = _candidate_policy(cp.history_digest(history, BINDING))
    store = MemoryProofStore()
    writer = cp.ProofWriter(store, binding=BINDING)
    producer = cp.ClockProducer(
        binding=BINDING, policy=policy, historical_rows=history,
        challenge=ScriptedChallenge([CHALLENGE]), writer=writer,
        source=ScriptedSource([]), http=ScriptedHttp([]), candidate=True)
    assert producer.candidate is True
    with pytest.raises(cp.ClockError):
        cp.ClockProducer(
            binding=BINDING, policy=policy, historical_rows=history,
            challenge=ScriptedChallenge([CHALLENGE]),
            writer=cp.ProofWriter(MemoryProofStore(), binding=BINDING),
            source=ScriptedSource([]), http=ScriptedHttp([]))


def test_round20_candidate_pair_produces_zero_coverage():
    ctx = _setup()
    producer = _factory(ctx)(ctx["policy"], ctx["history"], dict(CHALLENGE))
    lease = producer.acquire_pair()
    assert lease is not None and lease["offset_seconds"] == 10800
    assert producer.coverage_rows() == []
    head = dict(producer.writer.head)
    assert head["last_sequence"] >= 1 and len(head["last_digest"]) == 64


def test_round20_candidate_poll_refused():
    ctx = _setup()
    producer = _factory(ctx)(ctx["policy"], ctx["history"], dict(CHALLENGE))
    producer.acquire_pair()
    with pytest.raises(cp.ClockError, match="operating_candidate_coverage"):
        producer.poll()


def test_round20_candidate_renewal_refused():
    ctx = _setup()
    producer = _factory(ctx)(ctx["policy"], ctx["history"], dict(CHALLENGE))
    with pytest.raises(cp.ClockError, match="operating_candidate_renewal"):
        producer.acquire_pair(renewal=True)


# ---------------- produce -> validate -> Confirm ----------------

def test_round20_produce_publish_validate_confirm_end_to_end():
    ctx = _setup()
    result = _produce(ctx)
    assert ctx["files"][HOME + "clock-candidate-result.bin"] is not None
    frame = result["frame"]
    assert frame["clock_status"] == "candidate" and frame["sequence"] == 1
    assert frame["coverage_rows"] == []
    producer = ctx["made"][0]
    candidate = {"request_id": ctx["request"]["request_id"],
                 "challenge": dict(CHALLENGE),
                 "map": copy.deepcopy(ctx["hist_map"]),
                 "policy": copy.deepcopy(ctx["policy"]),
                 "produced_uptime_msc": frame["produced_uptime_msc"],
                 "pair_uptime_msc": frame["pair_uptime_msc"],
                 "lease": copy.deepcopy(frame["lease"]),
                 "candidate_lineage_id": producer.lineage_id}
    validate_candidate_proof(candidate, store=ctx["store"],
                             lineages=producer.lineages(),
                             proof_head=dict(producer.writer.head))
    staged = stage_candidate(ctx["hist_map"], ctx["policy"], dict(CHALLENGE),
                             10000, "req-cand-1")
    new_state = confirm_policy(
        staged, candidate, confirm_uptime=13000,
        account={"positions": [], "orders": [], "resolved": True,
                 "binding": dict(BINDING)},
        current_challenge=dict(CHALLENGE), consumed_digest="d" * 64,
        journal=OperatingJournal(), state=empty_state(),
        store=ctx["store"], lineages=producer.lineages(),
        proof_head=dict(producer.writer.head))
    assert new_state["checkpoint"]["policy"]["confirmed"] is True


def test_round20_ready_frame_refused():
    ctx = _setup()
    ready = {"binding": dict(BINDING),
             "request_id": ctx["request"]["request_id"],
             "request_digest": ctx["digest"],
             "frame": {"clock_status": "ready", "sequence": 7,
                       "coverage_rows": []}}
    with pytest.raises(AdoptionError):
        publish_candidate_result_checked(ctx["files"], home=HOME,
                                         acquired=ctx["acquired"],
                                         result=ready)
    assert HOME + "clock-candidate-result.bin" not in ctx["files"]


# ---------------- linkage negatives ----------------

def test_round20_stale_challenge_refused():
    ctx = _setup()
    tampered = dict(CHALLENGE, nonce="nonce-tampered")
    with pytest.raises(AdoptionError,
                       match="operating_candidate_challenge"):
        _produce(ctx, current_challenge=tampered)


def test_round20_wrong_marker_refused():
    ctx = _setup()
    foreign = dict(MARKER, service_instance="svc-foreign")
    with pytest.raises(AdoptionError, match="operating_runtime_marker"):
        _produce(ctx, marker=foreign)


def test_round20_combined_challenge_marker_swap_refused():
    """ROUND20 Item 1 fix (review I1): a combined swap of the
    mirror-only challenge service_instance AND the marker to the
    same foreign value must still refuse with the marker code.
    Native semantics: the marker is compared against the Loop's own
    instance (svc-1), not against the challenge, and the native
    challenge has no service_instance field, so the swapped
    challenge alone does not change the challenge verdict. Under
    the old mirror code this passed the marker check (both sides
    read the swapped challenge value) and refused only with the
    challenge code, masking the binding gap."""
    ctx = _setup()
    foreign_challenge = dict(CHALLENGE, service_instance="svc-foreign")
    foreign_marker = dict(MARKER, service_instance="svc-foreign")
    with pytest.raises(AdoptionError, match="operating_runtime_marker"):
        _produce(ctx, current_challenge=foreign_challenge,
                 marker=foreign_marker)
    assert HOME + "clock-candidate-result.bin" not in ctx["files"]


def test_round20_substituted_clockmap_refused():
    """ROUND20 Item 1 fix (review I2): a loaded clockmap whose
    history digest differs from the policy historical_digest
    refuses, even though the request's own historical rows still
    match the policy (that is only the RequestValid internal
    check). Mirrors native ReloadClockMap + map-digest check."""
    ctx = _setup()
    other_history = _history(1_700_000_000 + 10800 + 200000)
    other_map = {"binding": dict(BINDING), "rows": other_history}
    with pytest.raises(AdoptionError,
                       match="operating_candidate_history"):
        _produce(ctx, clockmap=other_map)
    assert HOME + "clock-candidate-result.bin" not in ctx["files"]


def test_round20_candidate_repair_after_lease():
    """ROUND20 Item 1 fix (review I3): a candidate producer may
    re-pair over a completed lease, mirroring the native Loop
    stale-stored-result path (clear result_ready, PairStep again).
    Under the old mirror guard the second acquire_pair refused
    with operating_lease_present."""
    ctx = _setup()
    q1, r1 = ctx["quotes"], ctx["replies"]
    q2, r2 = _pair_fixture(uptimes=(20000, 20100, 21000, 21100, 22500))
    writer = cp.ProofWriter(ctx["store"], binding=BINDING)
    producer = cp.ClockProducer(
        binding=BINDING, policy=ctx["policy"], historical_rows=ctx["history"],
        challenge=ScriptedChallenge([dict(CHALLENGE)]), writer=writer,
        source=ScriptedSource(list(q1) + list(q2)),
        http=ScriptedHttp(list(r1) + list(r2)), candidate=True)
    lease1 = producer.acquire_pair()
    lease2 = producer.acquire_pair()
    assert lease2["pair_uptime_msc"] > lease1["pair_uptime_msc"]
    assert lease2["previous_digest"] == cp.ClockProducer._lease_digest(lease1)
    assert producer.coverage_rows() == []
    head = dict(producer.writer.head)
    assert head["last_sequence"] >= 1 and len(head["last_digest"]) == 64


def test_round20_substituted_digest_refused():
    ctx = _setup()
    substituted = copy.deepcopy(ctx["request"])
    substituted["request_id"] = "req-cand-sub"
    publish_candidate_request_checked(substituted, ctx["files"], home=HOME)
    with pytest.raises(AdoptionError, match="operating_candidate_digest"):
        _produce(ctx)


def test_round20_expired_refused():
    ctx = _setup(request_overrides={"expires_uptime_msc": 12000})
    with pytest.raises(AdoptionError, match="operating_candidate_stale"):
        _produce(ctx)


def test_round20_config_mismatch_refused():
    ctx = _setup()
    with pytest.raises(AdoptionError, match="operating_candidate_config"):
        _produce(ctx, config={"config_id": "cfg-other",
                              "config_version": "1"})


def test_round20_confirmed_policy_refused():
    history = _history(1_700_000_000 + 10800 + 100000)
    policy = _candidate_policy(cp.history_digest(history, BINDING),
                               confirmed=True)
    ctx = _setup(policy=policy)
    with pytest.raises(AdoptionError,
                       match="operating_candidate_unconfirmed"):
        _produce(ctx)


def test_round20_operating_home_transition_refused():
    ctx = _setup()
    with pytest.raises(AdoptionError,
                       match="operating_candidate_transition_required"):
        _produce(ctx, operating_loaded=True)
