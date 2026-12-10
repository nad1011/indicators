"""Five-year entry-only friction/ATR gate, full accepted1%risk and floating DD."""

import hashlib
import itertools
import json
import pickle
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from run_adaptive_exit_search import stable_gate

from indicators.domain import SymbolSpec, canonical_json, json_safe, stable_id
from indicators.entry_economics import EconomicsGate, snapshot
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
from indicators.storage import Store


def write(out, name, value):
    (out / name).write_text(
        json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )


def main():
    out = Path("reports/nas100/entry-economics")
    out.mkdir(exist_ok=True)
    start = datetime(2021, 10, 6, 17, 20, tzinfo=UTC)
    end = datetime(2026, 10, 6, 17, 20, tzinfo=UTC)
    cache = Path("data/processed/nas100-five-year.sqlite")
    source_hash = hashlib.sha256(cache.read_bytes()).hexdigest()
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
    assert saved["key"] == source_hash + signal_hash
    old = Path("reports/nas100/adaptive-exits-reviewed")
    assert json.loads((old / "search_space.json").read_text())["source_hash"] == source_hash
    assert json.loads((old / "data_quality.json").read_text())["passed"]
    with Store(cache) as store:
        series = CandleSeries(store.load_candles("NAS100", "M5"))
        spec = SymbolSpec(**store.metadata("NAS100"))
    signals = [s for s in saved["families"]["sweep_mss_ifvg"] if start <= s.inversion_time < end]
    acquisition = json.loads(cache.with_suffix(".acquisition.json").read_text())["swap_snapshot"]
    swap = dict(
        long=max(0, -acquisition["swap_long"] * spec.point),
        short=max(0, -acquisition["swap_short"] * spec.point),
        triple_weekday=(acquisition["swap_rollover3days"] + 6) % 7,
    )
    costs = [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
    ]
    policies = dict(
        tp3_be=dict(
            target_r=3, exit_rule=asdict(ExitRule(hours=24, flat_hour=16, breakeven_r=0.5))
        ),
        tp4_bar5=dict(
            target_r=4,
            exit_rule=asdict(
                ExitRule(
                    hours=24,
                    flat_hour=16,
                    breakeven_r=0.5,
                    trail_mode="bars",
                    trail_activation_r=1,
                    trail_lookback=5,
                    trail_distance=0.1,
                )
            ),
        ),
        tp5_bar7=dict(
            target_r=5,
            exit_rule=asdict(
                ExitRule(
                    hours=24,
                    flat_hour=16,
                    breakeven_r=0.5,
                    trail_mode="bars",
                    trail_activation_r=1,
                    trail_lookback=7,
                    trail_distance=0.05,
                )
            ),
        ),
    )
    windows = dict(cash=(570, 960), extended=(360, 960))
    gates = [
        EconomicsGate(
            minimum_risk_atr=lo,
            maximum_risk_atr=hi,
            maximum_friction_r=friction,
            minimum_volatility_ratio=vol,
        )
        for lo, hi, friction, vol in itertools.product(
            [None, 0.5, 1], [None, 2.5, 5], [None, 0.05, 0.1, 0.15], [None, 0.75, 1.25]
        )
    ]
    declaration = dict(
        declared_at=datetime.now(UTC),
        source_hash=source_hash,
        implementation_hash=hashlib.sha256(
            b"".join(p.read_bytes() for p in sorted(Path("src/indicators").glob("*.py")))
            + Path(__file__).read_bytes()
            + Path("scripts/run_adaptive_exit_search.py").read_bytes()
        ).hexdigest(),
        start=start,
        end=end,
        risk_fraction=0.01,
        maximum_drawdown_pct=10,
        minimum_trades=160,
        count=len(gates) * 4 * 2 * 3,
        unfiltered_control_count=6,
        policies=policies,
        windows=windows,
        scores=[0, 55, 60, 65],
        gates=[asdict(g) for g in gates],
        costs=[asdict(c) for c in costs],
        swap=swap,
        estimated_added_spread_points=2,
        estimated_slippage_points_per_fill=1,
        retrospective=True,
        independently_validated=False,
        limitations=[
            "Already-viewed history; research selection is retrospective",
            "Lagged spread is not guaranteed actual next-opening spread",
            "Cost estimate fixed for selection under all execution cost scenarios",
            "Signed opening bid-stop distance excludes future candle OHLC/spread",
            "Actual execution uses historical opening-bar spread as cost proxy",
            "Observed72bar volatility context can span market closures",
            "Current broker economics/margin/swap proxy",
        ],
    )
    write(out, "search_space.json", declaration)
    features, rejected = {}, []
    for s in signals:
        try:
            features[s.setup_id] = snapshot(retarget(s, None, spec), series, spec)
        except ValueError as error:
            rejected.append(
                dict(setup_id=s.setup_id, signal_time=s.inversion_time, reason=str(error))
            )
    write(out, "features.json", features)
    write(out, "feature_rejections.json", rejected)
    signal_ledger = [
        dict(
            setup_id=s.setup_id,
            signal_time=s.inversion_time,
            quality=s.quality,
            h1_status=s.h1_status,
            no_smt_score=(s.total or 0) - (20 if s.smt_status == "divergent" else 0),
            windows={n: in_window(s.inversion_time, w) for n, w in windows.items()},
        )
        for s in signals
    ]
    write(out, "signal_decisions.json", signal_ledger)
    gate_ids = [stable_id("economics-gate-v1", canonical_json(asdict(g))) for g in gates]
    gate_ledger = []
    memberships = {}
    for gate, identity in zip(gates, gate_ids, strict=True):
        allowed = set()
        for s in signals:
            decision = (
                gate.allow(features[s.setup_id])
                if s.setup_id in features
                else dict(allowed=False, reasons=["feature_unavailable"])
            )
            gate_ledger.append(dict(gate_id=identity, setup_id=s.setup_id, **decision))
            if decision["allowed"]:
                allowed.add(s.setup_id)
        memberships[identity] = allowed
    write(out, "gate_decisions.json", gate_ledger)
    episodes, execution_ledger = {}, []
    for policy, cost in itertools.product(policies, costs):
        config = policies[policy]
        eps = []
        for s in signals:
            ep = build_episode(
                retarget(s, config["target_r"], spec),
                series,
                spec,
                cost,
                ExitRule(**config["exit_rule"]),
                swap,
            )
            execution_ledger.append(
                dict(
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
        episodes[(policy, cost.name)] = eps
    write(out, "execution_decisions.json", execution_ledger)
    filters = {
        (score, window): Candidate(threshold=score, h1="aligned", smt="no_bonus")
        for score, window in itertools.product(declaration["scores"], windows)
    }
    base_members = {
        (score, window): {
            s.setup_id
            for s in signals
            if matches(s, c) and in_window(s.inversion_time, windows[window])
        }
        for (score, window), c in filters.items()
    }
    board, archives = [], {}
    for n, (policy, (key, base), gate_id) in enumerate(
        itertools.product(policies, base_members.items(), gate_ids), 1
    ):
        score, window = key
        members = base & memberships[gate_id]
        policy_config = policies[policy]
        gate = asdict(gates[gate_ids.index(gate_id)])
        config = dict(
            policy=policy,
            filter=asdict(filters[key]),
            window=window,
            gate=gate,
            gate_id=gate_id,
            target_r=policy_config["target_r"],
            exit_rule=policy_config["exit_rule"],
        )
        row = dict(
            candidate_id=stable_id("entry-economics-v1", canonical_json(config)), config=config
        )
        eps = {
            c.name: [ep for ep in episodes[(policy, c.name)] if ep["setup"].setup_id in members]
            for c in costs
        }
        for c in costs:
            result = simulate_episodes(
                eps[c.name], spec, start=start, end=end, margin_rate=0.04, keep_trades=False
            )
            row[c.name] = result | dict(acceptance=acceptance(result, 160, require_positive_r=True))
        row["historical_passed"] = all(row[c.name]["acceptance"]["passed"] for c in costs)
        board.append(row)
        archives[row["candidate_id"]] = eps
        if n % 500 == 0:
            print("ECONOMICS_BATCH", n, declaration["count"], flush=True)
    controls = []
    for policy, score in itertools.product(["tp3_be", "tp5_bar7"], [0, 55, 65]):
        p = policies[policy]
        config = dict(
            policy=policy,
            filter=asdict(filters[(score, "cash")]),
            window="cash",
            gate=None,
            target_r=p["target_r"],
            exit_rule=p["exit_rule"],
        )
        row = dict(
            candidate_id=stable_id("entry-economics-control-v1", canonical_json(config)),
            config=config,
        )
        eps = {
            c.name: [
                ep
                for ep in episodes[(policy, c.name)]
                if ep["setup"].setup_id in base_members[(score, "cash")]
            ]
            for c in costs
        }
        for c in costs:
            result = simulate_episodes(eps[c.name], spec, start=start, end=end, margin_rate=0.04)
            ts = result.pop("trades")
            detail = measure(ts, start, end)
            row[c.name] = result | dict(
                stability=detail, stability_gate=stable_gate(result, detail)
            )
        row["historical_passed"] = all(
            acceptance(row[c.name], 160, require_positive_r=True)["passed"] for c in costs
        )
        controls.append(row)
        archives[row["candidate_id"]] = eps
    write(out, "controls.json", controls)
    write(out, "scoreboard.json", board)
    eligible = sorted(
        [r for r in board if r["historical_passed"]],
        key=lambda r: r["stress"]["total_r"],
        reverse=True,
    )
    write(out, "eligible.json", eligible)
    detailed = []
    for row in eligible:
        item = dict(candidate_id=row["candidate_id"], config=row["config"], historical_passed=True)
        for c in costs:
            result = simulate_episodes(
                archives[row["candidate_id"]][c.name], spec, start=start, end=end, margin_rate=0.04
            )
            ts = result.pop("trades")
            detail = measure(ts, start, end)
            assert result["execution_signature"] == row[c.name]["execution_signature"]
            item[c.name] = result | dict(
                stability=detail, stability_gate=stable_gate(result, detail)
            )
        item["provisional_stability_passed"] = all(
            item[c.name]["stability_gate"]["passed"] for c in costs
        )
        detailed.append(item)
    write(out, "eligible_stability.json", detailed)
    chosen = detailed[:15] + [r for r in detailed if r["provisional_stability_passed"]] + controls
    if not detailed:
        chosen = sorted(board, key=lambda r: r["stress"]["total_r"], reverse=True)[:5] + controls
    shortlist, seen, trades = [], set(), []
    for row in chosen:
        signature = tuple(row[c.name]["execution_signature"] for c in costs)
        if signature in seen and row not in controls:
            continue
        seen.add(signature)
        item = dict(
            candidate_id=row["candidate_id"],
            config=row["config"],
            historical_passed=row["historical_passed"],
        )
        for c in costs:
            result = simulate_episodes(
                archives[row["candidate_id"]][c.name], spec, start=start, end=end, margin_rate=0.04
            )
            ts = result.pop("trades")
            detail = measure(ts, start, end)
            item[c.name] = result | dict(
                stability=detail, stability_gate=stable_gate(result, detail)
            )
            trades.extend(
                t
                | dict(
                    candidate_id=row["candidate_id"],
                    trade_id=stable_id(row["candidate_id"], c.name, t["setup_id"]),
                    entry_features=features.get(t["setup_id"]),
                )
                for t in ts
            )
        item["provisional_stability_passed"] = all(
            item[c.name]["stability_gate"]["passed"] for c in costs
        )
        shortlist.append(item)
    write(out, "shortlist.json", shortlist)
    write(out, "shortlist_trades.json", trades)
    write(
        out,
        "selected_method.json",
        dict(
            retrospective=True,
            independently_validated=False,
            selected=shortlist[0] if eligible else None,
        ),
    )
    print(
        "ECONOMICS_COMPLETE",
        len(board),
        "eligible",
        len(eligible),
        "stable",
        sum(r["provisional_stability_passed"] for r in detailed),
        "shortlist",
        len(shortlist),
        flush=True,
    )


if __name__ == "__main__":
    main()
