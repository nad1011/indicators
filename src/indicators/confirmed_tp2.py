"""Fund already-authorized closed confirmations under default supported TP2."""

from indicators.supported_tp2 import build_episode


def funded_population(
    decisions,
    selected_ids,
    series,
    spec,
    cost,
    management,
    swap,
    *,
    hours,
    flat_hour,
    rejected=None,
):
    episodes = []
    for decision in decisions:
        signal = decision["setup"]
        if not decision["allowed"] or signal.setup_id not in selected_ids:
            continue
        episode = build_episode(
            signal, series, spec, cost, management, swap, hours=hours, flat_hour=flat_hour
        )
        if rejected is not None:
            rejected.append(
                dict(
                    setup_id=signal.setup_id,
                    decision_time=decision["decision_time"],
                    executable=episode is not None,
                    reason=None if episode is not None else "entry_or_deadline_not_executable",
                )
            )
        if episode is not None:
            episodes.append(episode)
    return sorted(episodes, key=lambda episode: episode["entry_time"])
