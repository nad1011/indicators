"""Deterministic shadow counts; no chronological funded account claims."""

from indicators.h1_m5_capacity import NY


def select(episodes):
    """Union of touched intervals, open fills first, then earlier known placement.

    Intrabar ordering between triggers is unknown. This is an explicit proxy,
    not a claim about which pending order a broker would execute first.
    """
    chosen, suppressed, used = [], set(), set()
    for ep in sorted(
        (e for e in episodes if e["status"] == "filled"),
        key=lambda e: (e["entry_time"], not e["entry_at_open"], e["placed_at"], e["setup_id"]),
    ):
        if ep["entry_time"] in used:
            suppressed.add(ep["setup_id"])
        else:
            used.add(ep["entry_time"])
            chosen.append(ep)
    return chosen, suppressed


def summarize(episodes, dates):
    daily = dict.fromkeys(dates, 0)
    for ep in episodes:
        day = ep["entry_time"].astimezone(NY).date().isoformat()
        if day not in daily:
            raise ValueError("fill outside declared observed dates")
        daily[day] += 1
    closed = [e for e in episodes if e["exit_time"] is not None]
    rs = [e["pnl_points"] / e["budget_points"] for e in closed]
    positive, negative = sum(r for r in rs if r > 0), -sum(r for r in rs if r < 0)
    return dict(
        shadow_entries=len(episodes),
        closed_episodes=len(closed),
        unresolved_open_episodes=len(episodes) - len(closed),
        total_shadow_r=sum(rs),
        mean_net_r=sum(rs) / len(rs) if rs else None,
        shadow_profit_factor=positive / negative if negative else None,
        positive_r_fraction=sum(r > 0 for r in rs) / len(rs) if rs else None,
        uncertain_episodes=sum(e["uncertain"] for e in episodes),
        entry_target_ambiguous_episodes=sum(e["entry_target_order_ambiguous"] for e in episodes),
        intrabar_fills=sum(not e["entry_at_open"] for e in episodes),
        reserve_breach_episodes=sum(
            e["financing_points"] > e["financing_reserve_points"] + 1e-8 for e in episodes
        ),
        daily_opportunity_counts=daily,
        average_executable_opportunities=len(episodes) / len(dates),
        fraction_days_at_least_three=sum(n >= 3 for n in daily.values()) / len(dates),
        deficient_days={d: n for d, n in daily.items() if n < 3},
        funded_result_claim=False,
    )
