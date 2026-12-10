"""Retrospective completed-account loss cooldowns at unchanged 1% accepted risk."""

import hashlib
import itertools
import json
import pickle
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from indicators.account_guard import AccountGuard, GuardRule
from indicators.domain import SymbolSpec, canonical_json, json_safe, stable_id
from indicators.r_stability import measure
from indicators.research import Costs
from indicators.research_search import (
    Candidate,
    CandleSeries,
    ExitRule,
    acceptance,
    build_episode,
    matches,
    retarget,
    simulate_episodes,
)
from indicators.storage import Store


def main():
    start = datetime(2021, 10, 6, 17, 20, tzinfo=UTC)
    end = datetime(2026, 10, 6, 17, 20, tzinfo=UTC)
    cache = Path("data/processed/nas100-five-year.sqlite")
    out = Path("reports/nas100/account-guards")
    out.mkdir(exist_ok=True)

    def write(name, value):
        (out / name).write_text(
            json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
            encoding="utf-8",
        )

    source_hash = hashlib.sha256(cache.read_bytes()).hexdigest()
    signal_hash = hashlib.sha256(
        b"".join(
            Path("src/indicators", f).read_bytes()
            for f in [
                "strategy_core.py",
                "scoring.py",
                "sessions.py",
                "calendar.py",
                "research.py",
                "domain.py",
            ]
        )
    ).hexdigest()
    cached = pickle.loads(cache.with_suffix(".search-setups.pkl").read_bytes())
    assert cached["key"] == source_hash + signal_hash
    prior = Path("reports/nas100/adaptive-exits-reviewed")
    assert json.loads((prior / "search_space.json").read_text())["source_hash"] == source_hash
    assert json.loads((prior / "data_quality.json").read_text())["passed"]
    with Store(cache) as store:
        series = CandleSeries(store.load_candles("NAS100", "M5"))
        spec = SymbolSpec(**store.metadata("NAS100"))
    signals = [s for s in cached["families"]["sweep_mss_ifvg"] if start <= s.inversion_time < end]
    snapshot = json.loads(cache.with_suffix(".acquisition.json").read_text())["swap_snapshot"]
    swap = dict(
        long=max(0, -snapshot["swap_long"] * spec.point),
        short=max(0, -snapshot["swap_short"] * spec.point),
        triple_weekday=(snapshot["swap_rollover3days"] + 6) % 7,
    )
    candidates = [
        Candidate(threshold=t, session="NY_cash", h1="aligned", smt="no_bonus")
        for t in [60, 62, 63, 64, 65]
    ]
    profile = ExitRule(
        hours=24,
        flat_hour=16,
        breakeven_r=0.5,
        trail_mode="bars",
        trail_activation_r=1,
        trail_lookback=7,
        trail_distance=0.05,
    )
    streaks = [(None, 24)] + list(itertools.product([2, 3], [24, 72, 168, 336]))
    rules = [
        GuardRule(
            daily_loss_pct=d,
            weekly_loss_pct=w,
            monthly_loss_pct=m,
            losing_streak=s,
            cooldown_hours=h,
        )
        for (s, h), m, w, d in itertools.product(
            streaks, [None, 2, 3, 4, 5, 6], [None, 2, 3, 4], [None, 1, 2]
        )
    ]
    write(
        "search_space.json",
        dict(
            count=len(rules) * len(candidates),
            retrospective=True,
            independently_validated=False,
            risk_fraction=0.01,
            max_drawdown_pct=10,
            start=start,
            end=end,
            source_hash=source_hash,
            implementation_hash=hashlib.sha256(
                b"".join(p.read_bytes() for p in sorted(Path("src/indicators").glob("*.py")))
                + Path(__file__).read_bytes()
            ).hexdigest(),
            filters=[asdict(c) for c in candidates],
            exit_rule=asdict(profile),
            target_r=5,
            guards=[asdict(r) for r in rules],
            costs=[dict(name="historical_spread"), dict(name="stress")],
            limitation=(
                "Already-viewed five-year history; NY realized-period caps are entry pauses, "
                "not guaranteed loss ceilings. Accepted trades retain full1% risk."
            ),
        ),
    )
    costs = [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
    ]
    ids = [{s.setup_id for s in signals if matches(s, c)} for c in candidates]
    universe = set.union(*ids)
    episodes = {
        cost.name: [
            ep
            for s in signals
            if s.setup_id in universe
            and (ep := build_episode(retarget(s, 5, spec), series, spec, cost, profile, swap))
        ]
        for cost in costs
    }
    eps_by_filter = {
        c.candidate_id: {
            cost.name: [ep for ep in episodes[cost.name] if ep["setup"].setup_id in members]
            for cost in costs
        }
        for c, members in zip(candidates, ids, strict=True)
    }
    board = []
    all_blocked = []
    for n, rule in enumerate(rules, 1):
        for c in candidates:
            conf = dict(filter=asdict(c), exit_rule=asdict(profile), target_r=5, guard=asdict(rule))
            row = dict(
                candidate_id=stable_id("account-guard-v1", canonical_json(conf)), config=conf
            )
            for cost in costs:
                result = simulate_episodes(
                    eps_by_filter[c.candidate_id][cost.name],
                    spec,
                    start=start,
                    end=end,
                    margin_rate=0.04,
                    keep_trades=False,
                    account_guard=AccountGuard(rule),
                )
                all_blocked.extend(
                    t
                    | dict(
                        candidate_id=row["candidate_id"],
                        cost_scenario=cost.name,
                        rejection_id=stable_id(
                            row["candidate_id"], cost.name, t["setup_id"], t["entry_time"]
                        ),
                    )
                    for t in result.pop("guard_rejections")
                )
                row[cost.name] = result
            row["historical_passed"] = all(
                acceptance(row[c.name], 160, require_positive_r=True)["passed"] for c in costs
            )
            board.append(row)
        if n % 50 == 0:
            print("GUARD_BATCH", n, len(rules), len(board), flush=True)
    write("scoreboard.json", board)
    write("all_blocked_entries.json", all_blocked)
    eligible = sorted(
        [r for r in board if r["historical_passed"]],
        key=lambda r: r["stress"]["total_r"],
        reverse=True,
    )
    write("eligible.json", eligible)
    # Include all distinct paths within2R of the best return, plus lowest-DD candidate
    # to inspect the cost of maximizing protection instead of profit.
    shortlist = []
    seen = set()
    selections = (
        [r for r in eligible if r["stress"]["total_r"] >= eligible[0]["stress"]["total_r"] - 2]
        if eligible
        else []
    )
    selections += sorted(eligible, key=lambda r: r["stress"]["max_equity_drawdown_pct_upper"])[:20]
    for r in selections:
        signature = tuple(r[c]["execution_signature"] for c in ["stress", "historical_spread"])
        if signature in seen:
            continue
        seen.add(signature)
        shortlist.append(r)
    detailed = []
    trades = []
    blocked = []
    for row in shortlist:
        c = Candidate(**row["config"]["filter"])
        rule = GuardRule(**row["config"]["guard"])
        item = dict(candidate_id=row["candidate_id"], config=row["config"], historical_passed=True)
        for cost in costs:
            result = simulate_episodes(
                eps_by_filter[c.candidate_id][cost.name],
                spec,
                start=start,
                end=end,
                margin_rate=0.04,
                account_guard=AccountGuard(rule),
            )
            ts = result.pop("trades")
            rejected = result.pop("guard_rejections")
            result["stability"] = measure(ts, start, end)
            item[cost.name] = result
            for t in ts:
                t.update(
                    candidate_id=row["candidate_id"],
                    trade_id=stable_id(row["candidate_id"], cost.name, t["setup_id"]),
                )
            trades.extend(ts)
            blocked.extend(
                t | dict(candidate_id=row["candidate_id"], cost_scenario=cost.name)
                for t in rejected
            )
        detailed.append(item)
    write("shortlist.json", detailed)
    write("shortlist_trades.json", trades)
    write("blocked_entries.json", blocked)
    write(
        "selected_method.json",
        dict(
            retrospective=True,
            independently_validated=False,
            selected=detailed[0] if detailed else None,
        ),
    )
    print(
        "GUARD_COMPLETE",
        len(board),
        "passers",
        len(eligible),
        "shortlist",
        len(shortlist),
        flush=True,
    )


if __name__ == "__main__":
    main()
