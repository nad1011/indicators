"""Retrospective robustness diagnostics for an explicitly identified candidate."""

import hashlib
import json
import pickle
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np

from indicators.domain import SymbolSpec, json_safe, stable_id
from indicators.r_stability import measure
from indicators.research import Costs
from indicators.research_search import (
    Candidate,
    CandleSeries,
    ExitRule,
    build_episode,
    matches,
    retarget,
    simulate_episodes,
)
from indicators.storage import Store


def main():
    out = Path("reports/nas100/adaptive-extended")
    candidates = json.loads((out / "top100_stability.json").read_text())
    # Preserve entry threshold65; prefer smaller floatingDD among totalR near-ties.
    chosen = max(
        (r for r in candidates if r["config"]["filter"]["threshold"] == 65),
        key=lambda r: r["stress"]["total_r"],
    )
    conf = chosen["config"]
    candidate = Candidate(**conf["filter"])
    rule = ExitRule(**conf["exit_rule"])
    start = datetime(2021, 10, 6, 17, 20, tzinfo=UTC)
    end = datetime(2026, 10, 6, 17, 20, tzinfo=UTC)
    cache = Path("data/processed/nas100-five-year.sqlite")
    source_hash = hashlib.sha256(cache.read_bytes()).hexdigest()
    cached = pickle.loads(cache.with_suffix(".search-setups.pkl").read_bytes())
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
    assert cached["key"] == source_hash + signal_hash
    signals = [
        s
        for s in cached["families"]["sweep_mss_ifvg"]
        if start <= s.inversion_time < end and matches(s, candidate)
    ]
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
        Costs("double_stress", 4, 2, use_historical_spread=True),
    ]
    provenance = dict(
        candidate_id=chosen["candidate_id"],
        config=conf,
        source_hash=source_hash,
        implementation_hash=hashlib.sha256(
            b"".join(p.read_bytes() for p in sorted(Path("src/indicators").glob("*.py")))
            + Path(__file__).read_bytes()
        ).hexdigest(),
        retrospective=True,
        independently_validated=False,
        risk_fraction=0.01,
    )

    def write(name, value):
        (out / name).write_text(
            json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
            encoding="utf-8",
        )

    trades = []
    all_scenario_trades = []
    original_times = {s.setup_id: s.inversion_time for s in signals}
    results = {}
    baseline_eps = None
    cuts = [
        start,
        datetime(2024, 10, 6, 17, 20, tzinfo=UTC),
        datetime(2025, 10, 6, 17, 20, tzinfo=UTC),
        end,
    ]
    for cost in costs:
        for delay in [0, 1]:
            eps = [
                ep
                for s in signals
                if (
                    ep := build_episode(
                        replace(
                            retarget(s, conf["target_r"], spec),
                            inversion_time=s.inversion_time + timedelta(minutes=5 * delay),
                        ),
                        series,
                        spec,
                        cost,
                        rule,
                        swap,
                    )
                )
            ]
            result = simulate_episodes(eps, spec, start=start, end=end, margin_rate=0.04)
            ts = result.pop("trades")
            for t in ts:
                t.update(
                    candidate_id=chosen["candidate_id"],
                    execution_delay_bars=delay,
                    scenario=f"{cost.name}_delay{delay}",
                    original_signal_time=original_times[t["setup_id"]],
                    trade_id=stable_id(chosen["candidate_id"], cost.name, delay, t["setup_id"]),
                )
            all_scenario_trades.extend(ts)
            result["stability"] = measure(ts, start, end)
            result["splits"] = {}
            for label, left, right in zip(
                ["first3years", "year4", "year5"], cuts, cuts[1:], strict=False
            ):
                split = simulate_episodes(
                    eps, spec, start=left, end=right, margin_rate=0.04, keep_trades=False
                )
                result["splits"][label] = split
            results[f"{cost.name}_delay{delay}"] = result
            if delay == 0 and cost.name in ["historical_spread", "stress"]:
                assert result["execution_signature"] == chosen[cost.name]["execution_signature"]
                for t in ts:
                    t.update(candidate_id=chosen["candidate_id"])
                trades.extend(ts)
            if delay == 0 and cost.name == "stress":
                used = {t["setup_id"] for t in ts}
                baseline_eps = [ep for ep in eps if ep["setup"].setup_id in used]
            print(
                "ROBUSTNESS",
                cost.name,
                delay,
                result["trade_count"],
                result["total_r"],
                result["max_equity_drawdown_pct_upper"],
                flush=True,
            )
    write("selected_method.json", provenance | dict(selected=chosen))
    write("selected_trades.json", trades)
    write("robustness_trades.json", all_scenario_trades)
    write("robustness.json", provenance | dict(scenarios=results))
    n = len(baseline_eps)
    rng = np.random.default_rng(71026)
    trials = 2000
    block = 10
    starts = rng.integers(0, n, size=(trials, (n + block - 1) // block))
    indices = ((starts[..., None] + np.arange(block)) % n).reshape(trials, -1)[:, :n]
    returns = []
    drawdowns = []
    initial_losses = []
    # Rebasing enforces one completed position at a time in the shared account engine.
    # It does not rebuild costs or swap: those remain each sampled historical episode.
    for sample in indices:
        path = []
        for j, k in enumerate(sample):
            ep = baseline_eps[int(k)]
            entry = start + timedelta(days=2 * j)
            path.append(
                ep
                | dict(
                    entry_time=entry,
                    exit_time=entry + (ep["exit_time"] - ep["entry_time"]),
                    deadline=entry + (ep["deadline"] - ep["entry_time"]),
                )
            )
        sim = simulate_episodes(path, spec, margin_rate=0.04, keep_trades=False)
        assert sim["trade_count"] == n and not sim["skipped_overlap"]
        returns.append(sim["return_pct"])
        drawdowns.append(sim["max_equity_drawdown_pct_upper"])
        initial_losses.append(sim["max_loss_from_initial_pct"])
    boot = provenance | dict(
        seed=71026,
        trials=trials,
        block_length=block,
        trades_per_path=n,
        execution_signature=results["stress_delay0"]["execution_signature"],
        drawdown_quantiles_pct={
            str(q): float(np.quantile(drawdowns, q)) for q in [0.5, 0.9, 0.95, 0.99]
        },
        return_quantiles_pct={str(q): float(np.quantile(returns, q)) for q in [0.05, 0.5, 0.95]},
        fraction_paths_above10pct=float(np.mean(np.asarray(drawdowns) > 10)),
        fraction_paths_initial_loss_above10pct=float(np.mean(np.asarray(initial_losses) > 10)),
        limitation=(
            "Retrospective resampling of selected observed episodes; "
            "ignores opportunity arrival/overlap changes; "
            "not independent validation or a forecast probability"
        ),
    )
    write("bootstrap_drawdown.json", boot)
    print("BOOTSTRAP", json.dumps(boot), flush=True)


if __name__ == "__main__":
    main()
