"""Opportunity cohorts for comparing tier labels without overlap censorship."""

from indicators.research_search import simulate_episodes


def opportunity_rows(episodes, spec, start, end, margin_rate=0.04, *, return_skipped=False):
    """Each opportunity gets its own10000-unit account; do not sum account equity.

    Lot/margin/entry-RR rejection and unresolved outcomes are retained as limitations.
    This is a diagnostic cohort, not a concurrently executable portfolio.
    """
    rows, seen, skipped = [], set(), []
    for episode in episodes:
        identity = episode["setup"].setup_id
        if identity in seen:
            raise ValueError("duplicate setup opportunity")
        seen.add(identity)
        result = simulate_episodes([episode], spec, start=start, end=end, margin_rate=margin_rate)
        rows.extend(result["trades"])
        if not result["trades"]:
            skipped.append(
                dict(
                    setup_id=identity,
                    cost_scenario=episode["cost_scenario"],
                    reason="margin_insufficient"
                    if result["skipped_margin"]
                    else "declared_boundary_or_lot_rule",
                    boundary_unresolved=result["boundary_unresolved"],
                )
            )
    ordered = sorted(rows, key=lambda row: (row["exit_time"], row["setup_id"]))
    return (ordered, skipped) if return_skipped else ordered
