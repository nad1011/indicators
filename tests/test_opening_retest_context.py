from dataclasses import replace
from datetime import timedelta

import pytest
from test_shared_source_confirmation import example

from indicators.domain import canonical_json


def fixture(short=False):
    source, bar = example(short, family="opening")
    source = replace(
        source,
        details=source.details | dict(opening_range=dict(id="range"), source_kind="opening_range"),
    )
    broken = source.inversion_time - timedelta(minutes=5)
    journals = [
        dict(
            known_at=broken,
            stage="formation",
            reason="first_break_waiting_retest",
            range_id="range",
            allowed=True,
        ),
        dict(
            known_at=source.inversion_time,
            stage="entry",
            reason="completed_session_range_confirmation",
            range_id="range",
            setup_id=source.setup_id,
            allowed=True,
        ),
    ]
    hour = broken.replace(minute=0, second=0, microsecond=0)
    context = dict(observed_at=hour, slope_direction=source.direction)
    return source, journals, [context]


@pytest.mark.parametrize("short", [False, True])
def test_completed_source_and_original_break_context_are_separate(short):
    from indicators.opening_retest_context import RetestRule, select_retests

    source, journal, contexts = fixture(short)
    source = replace(source, inversion_time=contexts[0]["observed_at"] + timedelta(hours=1))
    journal[-1]["known_at"] = source.inversion_time
    new = dict(observed_at=source.inversion_time, slope_direction=source.direction)
    opposing = dict(contexts[0], slope_direction="long" if short else "short")
    result = select_retests([source], journal, [opposing, new], RetestRule(mode="source"))
    assert result["setups"]
    child = result["setups"][0]
    assert child.setup_id == source.setup_id and child.stop_loss == source.stop_loss
    assert child.details["atr_inversion"] == source.details["atr_inversion"]
    assert child.details["h1_structure"] == new
    assert not select_retests(
        [source], journal, [opposing, new], RetestRule(mode="break_and_source")
    )["setups"]
    assert select_retests(
        [source], journal, [contexts[0], new], RetestRule(mode="break_and_source")
    )["setups"]
    assert not select_retests([source], journal, contexts, RetestRule(mode="source"))["setups"]


def test_disabled_control_same_objects_prefix_and_original_journals():
    from indicators.opening_retest_context import RetestRule, select_retests

    source, journal, contexts = fixture()
    original = canonical_json(source)
    out = select_retests([source], journal, contexts, RetestRule())
    assert out["setups"][0] is source
    future = dict(observed_at=source.inversion_time + timedelta(hours=1), slope_direction="short")
    assert canonical_json(out) == canonical_json(
        select_retests([source], journal, contexts + [future], RetestRule())
    )
    assert canonical_json(source) == original


@pytest.mark.parametrize(
    "case", ["missing_break", "duplicate_break", "missing_entry", "same_close"]
)
def test_malformed_break_or_entry_journal_rejected(case):
    from indicators.opening_retest_context import RetestRule, select_retests

    source, journals, contexts = fixture()
    if case == "missing_break":
        journals = journals[1:]
    elif case == "duplicate_break":
        journals = [journals[0]] + journals
    elif case == "missing_entry":
        journals = journals[:1]
    else:
        journals[0]["known_at"] = source.inversion_time
    with pytest.raises(ValueError):
        select_retests([source], journals, contexts, RetestRule())


def test_declared_policy_and_context_order_validation():
    from indicators.opening_retest_context import RetestRule, select_retests

    assert RetestRule().target_r == 2.25 and RetestRule().cash_only is False
    with pytest.raises(ValueError):
        RetestRule(mode="other")
    source, journals, contexts = fixture()
    with pytest.raises(ValueError):
        select_retests([source], journals, contexts * 2, RetestRule())
