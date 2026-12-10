"""Frozen original IFVG context with causal closed-bar entry confirmation."""

from indicators.direct_ifvg_context import features, permits
from indicators.entry_confirmation import confirm
from indicators.intraday_gate import in_window
from indicators.research_search import Candidate, build_episode, matches, retarget
from indicators.stop_architecture import transform


def funded_population(
    decisions, selected_ids, series, spec, cost, target_r, exit_rule, swap, rejected=None
):
    """Build episodes after permissions; chronological entries retain source-order ties."""
    episodes = []
    for decision in decisions:
        signal = decision["setup"]
        if not decision["allowed"] or signal.setup_id not in selected_ids:
            continue
        try:
            episode = build_episode(
                retarget(signal, target_r, spec), series, spec, cost, exit_rule, swap
            )
            reason = None if episode is not None else "entry_RR_or_deadline_not_executable"
        except ValueError as error:
            episode, reason = None, str(error)
        if rejected is not None:
            rejected.append(
                dict(
                    setup_id=signal.setup_id,
                    decision_time=decision["decision_time"],
                    executable=episode is not None,
                    reason=reason,
                )
            )
        if episode is not None:
            episodes.append(episode)
    return sorted(episodes, key=lambda episode: episode["entry_time"])


def prepare(signal, series, spec, stop_rule, entry_rule):
    original_features = features(signal, series)
    try:
        shaped = transform(signal, series, spec, stop_rule)
    except ValueError as error:
        return dict(
            allowed=False,
            reason="stop_unavailable:" + str(error),
            setup=None,
            original_signal_time=signal.inversion_time,
            decision_time=signal.inversion_time,
            wait_bars=0,
            retraced=False,
            original_features=original_features,
            transformed_stop=None,
        )
    return confirm(shaped, series, entry_rule) | dict(
        original_features=original_features,
        transformed_stop=shaped.stop_loss,
    )


def selection(signal, decision, body_rule, window):
    reasons = []
    if not decision["allowed"]:
        reasons.append(decision["reason"])
    if not matches(signal, Candidate(h1="any")):
        reasons.append("invalid_original_setup")
    if not permits(body_rule, decision["original_features"]):
        reasons.append("original_body_filter")
    if not in_window(signal.inversion_time, window):
        reasons.append("original_signal_outside_window")
    if not in_window(decision["decision_time"], window):
        reasons.append("confirmation_outside_window")
    return dict(allowed=not reasons, reasons=reasons)
