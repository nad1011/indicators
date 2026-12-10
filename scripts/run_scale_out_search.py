"""Retrospective partial-exit search at original cost-reserved 1% account risk."""

import hashlib
import itertools
import json
import pickle
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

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
from indicators.scale_out import ScaleOutRule, scale_out_episode
from indicators.storage import Store


def main():
    start = datetime(2021, 10, 6, 17, 20, tzinfo=UTC)
    end = datetime(2026, 10, 6, 17, 20, tzinfo=UTC)
    cache = Path("data/processed/nas100-five-year.sqlite")
    out = Path("reports/nas100/scale-out")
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
    coverage = json.loads(
        Path("reports/nas100/adaptive-exits-reviewed/data_quality.json").read_text()
    )
    assert coverage["passed"]
    assert (
        json.loads(Path("reports/nas100/adaptive-exits-reviewed/search_space.json").read_text())[
            "source_hash"
        ]
        == source_hash
    )
    signals = [s for s in cached["families"]["sweep_mss_ifvg"] if start <= s.inversion_time < end]
    with Store(cache) as store:
        series = CandleSeries(store.load_candles("NAS100", "M5"))
        spec = SymbolSpec(**store.metadata("NAS100"))
    snapshot = json.loads(cache.with_suffix(".acquisition.json").read_text())["swap_snapshot"]
    swap = dict(
        long=max(0, -snapshot["swap_long"] * spec.point),
        short=max(0, -snapshot["swap_short"] * spec.point),
        triple_weekday=(snapshot["swap_rollover3days"] + 6) % 7,
    )
    costs = [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
    ]
    candidates = [
        Candidate(threshold=t, session="NY_cash", h1="aligned", smt="no_bonus")
        for t in [60, 62, 63, 64, 65]
    ]
    profiles = [ExitRule(hours=24, flat_hour=16, breakeven_r=0.5)] + [
        ExitRule(
            hours=24,
            flat_hour=16,
            breakeven_r=0.5,
            trail_mode="bars",
            trail_activation_r=1,
            trail_lookback=n,
            trail_distance=buffer,
        )
        for n, buffer in [(5, 0.1), (7, 0.05)]
    ]
    partials = [
        ScaleOutRule(r, f) for r, f in itertools.product([0.5, 1, 1.5, 2], [0.25, 0.5, 0.75])
    ]
    members = [{s.setup_id for s in signals if matches(s, c)} for c in candidates]
    universe = set.union(*members)
    chosen = [s for s in signals if s.setup_id in universe]
    declaration = dict(
        count=len(candidates) * len(profiles) * 4 * len(partials),
        source_hash=source_hash,
        implementation_hash=hashlib.sha256(
            b"".join(p.read_bytes() for p in sorted(Path("src/indicators").glob("*.py")))
            + Path(__file__).read_bytes()
        ).hexdigest(),
        retrospective=True,
        independently_validated=False,
        start=start,
        end=end,
        risk_fraction=0.01,
        max_drawdown_pct=10,
        filters=[asdict(c) for c in candidates],
        profiles=[asdict(p) for p in profiles],
        targets=[3, 4, 5, 6],
        partials=[asdict(p) for p in partials],
        costs=costs,
        swap=swap,
        limitations=[
            "Five-year data already viewed",
            "margin/swap historical snapshot proxies",
            "conservative OHLC floating DD bounds; no guaranteed live loss ceiling",
        ],
    )
    write("search_space.json", declaration)
    board = []
    episodes_by_config = {}
    for target, profile in itertools.product([3, 4, 5, 6], profiles):
        episodes = {
            cost.name: [
                ep
                for s in chosen
                if (
                    ep := build_episode(
                        retarget(s, target, spec), series, spec, cost, profile, swap
                    )
                )
            ]
            for cost in costs
        }
        for (candidate, ids), partial in itertools.product(
            zip(candidates, members, strict=True), partials
        ):
            conf = dict(
                filter=asdict(candidate),
                target_r=target,
                exit_rule=asdict(profile),
                partial=asdict(partial),
            )
            row = dict(candidate_id=stable_id("scale-out-v1", canonical_json(conf)), config=conf)
            for cost in costs:
                selected = [ep for ep in episodes[cost.name] if ep["setup"].setup_id in ids]
                result = simulate_episodes(
                    selected,
                    spec,
                    start=start,
                    end=end,
                    margin_rate=0.04,
                    episode_transform=lambda ep, lots, cost=cost, partial=partial: (
                        scale_out_episode(ep, series, spec, cost, partial, lots, swap)
                    ),
                )
                trades = result.pop("trades")
                row[cost.name] = result
                row[cost.name]["partial_fills_count"] = sum(len(t["partial_fills"]) for t in trades)
                episodes_by_config[(row["candidate_id"], cost.name)] = (result, trades)
            row["historical_passed"] = all(
                acceptance(row[c.name], 160, require_positive_r=True)["passed"] for c in costs
            )
            board.append(row)
        print(
            "SCALE_BATCH",
            target,
            profile.trail_mode,
            profile.trail_lookback,
            len(board),
            flush=True,
        )
    write("scoreboard.json", board)
    eligible = sorted(
        [r for r in board if r["historical_passed"]],
        key=lambda r: r["stress"]["total_r"],
        reverse=True,
    )
    write("eligible.json", eligible)
    seen = set()
    audited = []
    for row in eligible:
        sig = row["stress"]["execution_signature"]
        if sig in seen:
            continue
        seen.add(sig)
        for cost in costs:
            _, trades = episodes_by_config[(row["candidate_id"], cost.name)]
            row[cost.name]["stability"] = measure(trades, start, end)
        audited.append(row)
        if len(audited) >= 100:
            break
    write("top100_stability.json", audited)
    if eligible:
        best = eligible[0]
        write(
            "selected_method.json",
            dict(retrospective=True, independently_validated=False, selected=best),
        )
        trades = []
        for cost in costs:
            _, ts = episodes_by_config[(best["candidate_id"], cost.name)]
            for t in ts:
                t.update(
                    candidate_id=best["candidate_id"],
                    trade_id=stable_id(best["candidate_id"], cost.name, t["setup_id"]),
                )
            trades.extend(ts)
        write("selected_trades.json", trades)
    print("SCALE_COMPLETE", len(board), "eligible", len(eligible), flush=True)


if __name__ == "__main__":
    main()
