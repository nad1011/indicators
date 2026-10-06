"""Declared initial-stop geometry comparison, preserving full account risk."""

import hashlib
import itertools
import json
import pickle
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from run_adaptive_exit_search import stable_gate

from indicators.domain import SymbolSpec, canonical_json, json_safe, stable_id
from indicators.intraday_gate import in_window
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
from indicators.stop_architecture import StopRule, transform
from indicators.storage import Store

OUT = Path("reports/nas100/stop-architecture")


def write(name, value):
    (OUT / name).write_text(
        json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )


def load_context():
    source = json.loads(Path("reports/nas100/entry-economics/search_space.json").read_text())
    start, end = map(datetime.fromisoformat, [source["start"], source["end"]])
    cache = Path("data/processed/nas100-five-year.sqlite")
    assert hashlib.sha256(cache.read_bytes()).hexdigest() == source["source_hash"]
    saved = pickle.loads(cache.with_suffix(".search-setups.pkl").read_bytes())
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
    assert saved["key"] == source["source_hash"] + signal_hash
    signals = [s for s in saved["families"]["sweep_mss_ifvg"] if start <= s.inversion_time < end]
    with Store(cache) as store:
        series = CandleSeries(store.load_candles("NAS100", "M5"))
        spec = SymbolSpec(**store.metadata("NAS100"))
    return source, start, end, signals, series, spec


def definitions():
    return (
        [StopRule("structural", m) for m in [0.75, 1, 1.25, 1.5, 2]]
        + [StopRule("atr", m) for m in [0.5, 0.75, 1, 1.5, 2, 3]]
        + [
            StopRule(mode, buffer_atr=b)
            for mode, b in itertools.product(["zone", "sweep"], [0, 0.1, 0.25, 0.5])
        ]
        + [
            StopRule("bars", lookback=n, buffer_atr=b)
            for n, b in itertools.product([3, 6, 12], [0, 0.1, 0.25])
        ]
    )


def episode_population(config, signals, series, spec, cost, source):
    rule = StopRule(**config["stop_rule"])
    filt = Candidate(**config["filter"])
    eps = []
    for s in signals:
        if not matches(s, filt) or not in_window(
            s.inversion_time, source["windows"][config["window"]]
        ):
            continue
        try:
            shaped = transform(s, series, spec, rule)
        except ValueError:
            continue
        ep = build_episode(
            retarget(shaped, config["target_r"], spec),
            series,
            spec,
            cost,
            ExitRule(**config["exit_rule"]),
            source["swap"],
        )
        if ep:
            eps.append(ep)
    return eps


def main():
    OUT.mkdir(exist_ok=True)
    source, start, end, signals, series, spec = load_context()
    stops = definitions()
    scores = [0, 55, 60, 65]
    policies, windows = source["policies"], source["windows"]
    costs = [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
    ]
    declaration = dict(
        declared_at=datetime.now(UTC),
        start=start,
        end=end,
        source_hash=source["source_hash"],
        implementation_hash=hashlib.sha256(
            b"".join(p.read_bytes() for p in sorted(Path("src/indicators").glob("*.py")))
            + Path(__file__).read_bytes()
            + Path("scripts/run_adaptive_exit_search.py").read_bytes()
        ).hexdigest(),
        stop_rules=[asdict(s) for s in stops],
        policies=policies,
        windows=windows,
        scores=scores,
        costs=[asdict(c) for c in costs],
        swap=source["swap"],
        count=len(stops) * len(scores) * len(windows) * len(policies),
        risk_fraction=0.01,
        maximum_drawdown_pct=10,
        minimum_trades=160,
        retrospective=True,
        independently_validated=False,
        limitations=[
            "Previously viewed history; many comparisons",
            "Signal universe already constrained by original core geometry/RR",
            "Current economics/margin/swap and OHLC spread proxies",
            "Stop/target redefined at original signal close, including under later execution delay",
        ],
    )
    write("search_space.json", declaration)
    base_members = {
        (score, window): {
            s.setup_id
            for s in signals
            if matches(s, Candidate(threshold=score, h1="aligned", smt="no_bonus"))
            and in_window(s.inversion_time, window_range)
        }
        for score, (window, window_range) in itertools.product(scores, windows.items())
    }
    union = set().union(*base_members.values())
    write(
        "signal_decisions.json",
        [
            dict(
                setup_id=s.setup_id,
                signal_time=s.inversion_time,
                quality=s.quality,
                h1=s.h1_status,
                no_smt_score=(s.total or 0) - (20 if s.smt_status == "divergent" else 0),
                allowed_filters=[
                    f"{score}:{window}"
                    for (score, window), members in base_members.items()
                    if s.setup_id in members
                ],
            )
            for s in signals
        ],
    )
    board, detailed, stop_ledger, execution_ledger = [], [], [], []
    for n, stop in enumerate(stops, 1):
        stop_id = stable_id("stop-geometry-v1", canonical_json(asdict(stop)))
        shaped = []
        for s in signals:
            try:
                candidate = transform(s, series, spec, stop)
            except ValueError as error:
                stop_ledger.append(
                    dict(stop_id=stop_id, setup_id=s.setup_id, allowed=False, reason=str(error))
                )
                continue
            stop_ledger.append(
                dict(
                    stop_id=stop_id,
                    setup_id=s.setup_id,
                    allowed=True,
                    stop_loss=candidate.stop_loss,
                    risk_points=(1 if s.direction == "long" else -1)
                    * (s.entry - candidate.stop_loss),
                    reason=None,
                )
            )
            if s.setup_id in union:
                shaped.append(candidate)
        for policy, p in policies.items():
            episodes = {}
            for cost in costs:
                eps = []
                for s in shaped:
                    ep = build_episode(
                        retarget(s, p["target_r"], spec),
                        series,
                        spec,
                        cost,
                        ExitRule(**p["exit_rule"]),
                        source["swap"],
                    )
                    execution_ledger.append(
                        dict(
                            stop_id=stop_id,
                            policy=policy,
                            cost_scenario=cost.name,
                            setup_id=s.setup_id,
                            executable=ep is not None,
                            deadline=ep["deadline"] if ep else None,
                            reason=None if ep else "entry_RR_or_deadline_not_executable",
                        )
                    )
                    if ep:
                        eps.append(ep)
                episodes[cost.name] = eps
            for (score, window), members in base_members.items():
                config = dict(
                    stop_rule=asdict(stop),
                    stop_id=stop_id,
                    policy=policy,
                    filter=asdict(Candidate(threshold=score, h1="aligned", smt="no_bonus")),
                    window=window,
                    **p,
                )
                row = dict(
                    candidate_id=stable_id("stop-architecture-v1", canonical_json(config)),
                    config=config,
                )
                for cost in costs:
                    result = simulate_episodes(
                        [ep for ep in episodes[cost.name] if ep["setup"].setup_id in members],
                        spec,
                        start=start,
                        end=end,
                        margin_rate=0.04,
                        keep_trades=False,
                    )
                    row[cost.name] = result | dict(
                        acceptance=acceptance(result, 160, require_positive_r=True)
                    )
                row["historical_passed"] = all(row[c.name]["acceptance"]["passed"] for c in costs)
                board.append(row)
                if row["historical_passed"]:
                    item = dict(
                        candidate_id=row["candidate_id"], config=config, historical_passed=True
                    )
                    for cost in costs:
                        result = simulate_episodes(
                            [ep for ep in episodes[cost.name] if ep["setup"].setup_id in members],
                            spec,
                            start=start,
                            end=end,
                            margin_rate=0.04,
                        )
                        ts = result.pop("trades")
                        detail = measure(ts, start, end)
                        assert (
                            result["execution_signature"] == row[cost.name]["execution_signature"]
                        )
                        item[cost.name] = result | dict(
                            stability=detail, stability_gate=stable_gate(result, detail)
                        )
                    item["provisional_stability_passed"] = all(
                        item[c.name]["stability_gate"]["passed"] for c in costs
                    )
                    detailed.append(item)
        print("STOP_BATCH", n, len(stops), len(board), "passers", len(detailed), flush=True)
    write("stop_decisions.json", stop_ledger)
    write("execution_decisions.json", execution_ledger)
    write("scoreboard.json", board)
    detailed.sort(key=lambda r: r["stress"]["total_r"], reverse=True)
    write("eligible_stability.json", detailed)
    control = next(
        r
        for r in board
        if r["config"]["stop_rule"] == asdict(StopRule("structural"))
        and r["config"]["filter"]["threshold"] == 65
        and r["config"]["window"] == "cash"
        and r["config"]["policy"] == "tp5_bar7"
    )
    original = next(
        r
        for r in json.loads(Path("reports/nas100/entry-economics/controls.json").read_text())
        if r["config"]["filter"]["threshold"] == 65 and r["config"]["policy"] == "tp5_bar7"
    )
    for cost in costs:
        assert (
            control[cost.name]["execution_signature"] == original[cost.name]["execution_signature"]
        )
    chosen = detailed[:8] + [r for r in detailed if r["provisional_stability_passed"]] + [control]
    if not detailed:
        chosen = sorted(board, key=lambda r: r["stress"]["total_r"], reverse=True)[:5] + [control]
    shortlist, trades, seen, seen_ids = [], [], set(), set()
    for row in chosen:
        if row["candidate_id"] in seen_ids:
            continue
        signature = tuple(row[c.name]["execution_signature"] for c in costs)
        if signature in seen and row["candidate_id"] != control["candidate_id"]:
            continue
        seen.add(signature)
        seen_ids.add(row["candidate_id"])
        item = dict(
            candidate_id=row["candidate_id"],
            config=row["config"],
            historical_passed=row["historical_passed"],
        )
        for cost in costs:
            eps = episode_population(row["config"], signals, series, spec, cost, source)
            result = simulate_episodes(eps, spec, start=start, end=end, margin_rate=0.04)
            ts = result.pop("trades")
            detail = measure(ts, start, end)
            assert result["execution_signature"] == row[cost.name]["execution_signature"]
            item[cost.name] = result | dict(
                stability=detail, stability_gate=stable_gate(result, detail)
            )
            trades.extend(
                t
                | dict(
                    candidate_id=row["candidate_id"],
                    trade_id=stable_id(row["candidate_id"], cost.name, t["setup_id"]),
                )
                for t in ts
            )
        item["provisional_stability_passed"] = all(
            item[c.name]["stability_gate"]["passed"] for c in costs
        )
        shortlist.append(item)
    write("control.json", control)
    write("shortlist.json", shortlist)
    write("shortlist_trades.json", trades)
    print(
        "STOP_COMPLETE",
        len(board),
        len(detailed),
        sum(r["provisional_stability_passed"] for r in detailed),
        len(shortlist),
        flush=True,
    )


if __name__ == "__main__":
    main()
