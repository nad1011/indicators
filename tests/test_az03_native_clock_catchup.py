"""Moving-publication adoption; synthetic clock, real producer/proof replay."""
import copy

import pytest
from test_az03_native_clock_adoption import (
    MARKER,
    _adoptable,
    _advance_producer,
    _runtime_and_frame,
    _runtime_quote,
)
from test_az03_native_clock_producer import _booted_producer
from test_az03_native_sectionB import _drive

from az03_native.clock_adoption import BoundedAdoption, OperatingJournal, empty_state


@pytest.mark.parametrize("populated", [False, True])
def test_moving_publications_converge_without_committing_old_target(populated):
    producer, writer, store = _booted_producer()
    journal, state = OperatingJournal(), empty_state()
    if populated:
        _, initial = _adoptable(producer, writer, store)
        clock = [initial["produced_uptime_msc"]]
        runtime, _, initial = _runtime_and_frame(producer, initial, clock)
        result, _, _ = _drive(
            BoundedAdoption(state, journal), initial, store=store,
            lineages=producer.lineages(), runtime=runtime, marker_now=MARKER,
            quote=_runtime_quote(initial["lease"], clock[0]), clock=clock)
        assert result["status"] == "ready"
        state = result["state"]
    _advance_producer(producer, 60)
    _, frame = _adoptable(producer, writer, store, sequence=2 if populated else 1)
    clock = [frame["produced_uptime_msc"]]
    runtime, challenge, frame = _runtime_and_frame(producer, frame, clock)
    driver = BoundedAdoption(state, journal)
    sequence, publications = frame["sequence"], 0
    next_publication = clock[0] + 1000
    commits_before = journal.commit_count
    result = None
    for _ in range(150):
        if clock[0] >= next_publication:
            _advance_producer(producer, 1)
            sequence += 1
            _, frame = _adoptable(producer, writer, store, sequence=sequence)
            frame = copy.deepcopy(frame)
            for key, value in (("consumer_instance", challenge["consumer_instance"]),
                               ("challenge_nonce", challenge["nonce"])):
                frame[key] = frame["lease"][key] = value
            publications += 1
            next_publication += 1000
        result = driver.timer_step(
            frame, store=store, lineages=producer.lineages(), runtime=runtime,
            marker_before=MARKER, marker_now=MARKER,
            quote=_runtime_quote(frame["lease"], clock[0]), clock_now=clock[0])
        assert result["status"] in ("pending", "ready"), result
        assert result["decoded_delta"] <= 256
        if result["status"] == "ready":
            break
        assert result["state"] is None
        assert journal.commit_count == commits_before
        clock[0] += 100
    assert result["status"] == "ready"
    assert publications >= 2
    assert journal.commit_count == commits_before + 1
    checkpoint = result["state"]["checkpoint"]
    assert checkpoint["accepted_service_sequence"] == sequence
    assert checkpoint["proof_head"] == frame["head"]
    assert checkpoint["coverage"] == frame["coverage"]
    assert clock[0] - frame["produced_uptime_msc"] <= 3000
