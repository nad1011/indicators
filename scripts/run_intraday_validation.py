"""Frozen intraday candidates: cost/delay, five-year heuristic replay, DD resampling."""

import hashlib
import json
import pickle
from dataclasses import asdict, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

from indicators.domain import SymbolSpec, json_safe, stable_id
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


def main():
    out = Path("reports/nas100/intraday-context")
    space = json.loads((out / "search_space.json").read_text())
    start, end = map(datetime.fromisoformat, [space["start"], space["end"]])
    study_start = datetime(2021, 10, 6, 17, 20, tzinfo=UTC)
    shortlist = json.loads((out / "shortlist.json").read_text())
    top = shortlist[0]
    neighbor = next(
        r
        for r in shortlist
        if r["config"].get("threshold") == 65
        and r["config"]["h1"] == "aligned"
        and r["config"]["window"] == "extended"
        and r["config"]["hours"] == 4
    )
    best_model = next(r for r in shortlist if "schema" in r["config"])
    original = json.loads((out / "original_control.json").read_text())
    original["candidate_id"] = "original_score65_cash_tp5_bar7"
    cases = [top, neighbor, best_model, original]
    prior = Path("reports/nas100/context-tiers")
    assert (
        hashlib.sha256((prior / "forecasts.json").read_bytes()).hexdigest()
        == space["source_forecasts_hash"]
    )
    forecasts = json.loads((prior / "forecasts.json").read_text())
    cache = Path("data/processed/nas100-five-year.sqlite")
    assert hashlib.sha256(cache.read_bytes()).hexdigest() == space["source_hash"]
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
    assert saved["key"] == space["source_hash"] + signal_hash
    signals = saved["families"]["sweep_mss_ifvg"]
    with Store(cache) as store:
        series = CandleSeries(store.load_candles("NAS100", "M5"))
        spec = SymbolSpec(**store.metadata("NAS100"))
    costs = [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
        Costs("double_stress", 4, 2, use_historical_spread=True),
    ]
    trials, block, seed = 2000, 10, 71026

    def write(name, value):
        (out / name).write_text(
            json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
            encoding="utf-8",
        )

    declaration = dict(
        declared_at=datetime.now(UTC),
        source_hash=space["source_hash"],
        source_forecasts_hash=space["source_forecasts_hash"],
        search_implementation_hash=space["implementation_hash"],
        implementation_hash=hashlib.sha256(
            b"".join(p.read_bytes() for p in sorted(Path("src/indicators").glob("*.py")))
            + Path(__file__).read_bytes()
        ).hexdigest(),
        candidates=[dict(candidate_id=r["candidate_id"], config=r["config"]) for r in cases],
        start=start,
        end=end,
        five_year_start=study_start,
        costs=[asdict(c) for c in costs],
        risk_fraction=0.01,
        execution_delays_bars=[0, 1],
        bootstrap_trials=trials,
        block_length=block,
        seed=seed,
        retrospective=True,
        independently_validated=False,
        limitations=[
            "Same history reused for all candidate selection and five-year replay",
            "Rankers/selection remain fixed under costs/delay",
            "Window gate applies at original entry decision; delay changes actual fill",
            "Bootstrap fixed prices/forecasts/exits, hypothetical weekdays/arrivals",
            "Different universes are not paired; block sampling is not a forecast probability",
            "Source-policy R forecasts not recalibrated for shortened exits",
        ],
    )
    write("validation_space.json", declaration)
    scenarios, full, five_trades, trades, bootstrap = {}, {}, [], [], {}
    ny = ZoneInfo("America/New_York")
    for row in cases:
        identity, config = row["candidate_id"], row["config"]
        original_case = "filter" in config
        filt = (
            Candidate(**config["filter"])
            if original_case
            else Candidate(
                h1=config["h1"], threshold=config.get("threshold", 0), smt=config.get("smt", "any")
            )
        )
        predictions = {
            f["setup_id"]: f
            for f in forecasts
            if "schema" in config
            and all(f[k] == config[k] for k in ["schema", "policy", "training_months", "penalty"])
        }

        def qualifies(
            s, config=config, filt=filt, predictions=predictions, original_case=original_case
        ):
            if not matches(s, filt):
                return False
            if not original_case and not in_window(
                s.inversion_time, space["windows"][config["window"]]
            ):
                return False
            if "schema" in config:
                f = predictions.get(s.setup_id)
                return f is not None and (
                    f["predicted_r"] >= 0
                    if config["selection_rule"] == "r0"
                    else f["calibrated_tier"] in ["A", "S"]
                )
            return True

        selected = [s for s in signals if study_start <= s.inversion_time < end and qualifies(s)]
        rule = ExitRule(**config["exit_rule"])
        primary = {}
        baseline = None
        for cost in costs:
            for delay in [0, 1]:
                eps = [
                    ep
                    for s in selected
                    if (
                        ep := build_episode(
                            replace(
                                retarget(s, config["target_r"], spec),
                                inversion_time=s.inversion_time + timedelta(minutes=5 * delay),
                            ),
                            series,
                            spec,
                            cost,
                            rule,
                            space["swap"],
                        )
                    )
                ]
                result = simulate_episodes(eps, spec, start=start, end=end, margin_rate=0.04)
                ts = result.pop("trades")
                result["stability"] = measure(ts, start, end)
                result["acceptance"] = acceptance(result, 160, require_positive_r=True)
                primary[f"{cost.name}_delay{delay}"] = result
                trades.extend(
                    t
                    | dict(
                        candidate_id=identity,
                        execution_delay_bars=delay,
                        scenario=f"{cost.name}_delay{delay}",
                        trade_id=stable_id(identity, cost.name, delay, t["setup_id"]),
                    )
                    for t in ts
                )
                if delay == 0 and cost.name in ["historical_spread", "stress"]:
                    assert result["execution_signature"] == row[cost.name]["execution_signature"]
                if delay == 0 and cost.name == "stress":
                    baseline = [
                        ep for ep in eps if start <= ep["entry_time"] < end and ep["deadline"] < end
                    ]
                if "schema" not in config:
                    full_result = simulate_episodes(
                        eps, spec, start=study_start, end=end, margin_rate=0.04
                    )
                    ft = full_result.pop("trades")
                    full_result["stability"] = measure(ft, study_start, end)
                    full_result["acceptance"] = acceptance(
                        full_result, 160, require_positive_r=True
                    )
                    full.setdefault(identity, {})[f"{cost.name}_delay{delay}"] = full_result
                    five_trades.extend(
                        t
                        | dict(
                            candidate_id=identity,
                            execution_delay_bars=delay,
                            scenario=f"{cost.name}_delay{delay}",
                            trade_id=stable_id(
                                "fiveyear", identity, cost.name, delay, t["setup_id"]
                            ),
                        )
                        for t in ft
                    )
                print(
                    "INTRADAY_STRESS",
                    identity,
                    cost.name,
                    delay,
                    result["trade_count"],
                    result["total_r"],
                    result["max_equity_drawdown_pct_upper"],
                    flush=True,
                )
        scenarios[identity] = primary
        assert baseline
        n = len(baseline)
        rng = np.random.default_rng(seed)
        begins = rng.integers(0, n, size=(trials, (n + block - 1) // block))
        indices = ((begins[..., None] + np.arange(block)) % n).reshape(trials, -1)[:, :n]
        times = [ep["entry_time"].astimezone(ny) for ep in baseline]
        gaps = [(times[k].date() - times[k - 1].date()).days for k in range(1, n)]
        gaps = [int(np.median([g for g in gaps if g > 0])), *gaps]
        dd, returns, counts = [], [], []
        for sample in indices:
            path, previous = [], None
            for k in sample:
                k = int(k)
                ep, clock = baseline[k], times[k]
                day = (
                    times[0].date()
                    if previous is None
                    else previous.date() + timedelta(days=gaps[k])
                )
                entry = datetime.combine(day, clock.time().replace(tzinfo=None), ny)
                if previous is not None and entry < previous:
                    entry += timedelta(days=1)
                previous = entry
                entry = entry.astimezone(UTC)
                path.append(
                    ep
                    | dict(
                        entry_time=entry,
                        exit_time=entry + (ep["exit_time"] - ep["entry_time"]),
                        deadline=entry + (ep["deadline"] - ep["entry_time"]),
                    )
                )
            result = simulate_episodes(path, spec, margin_rate=0.04, keep_trades=False)
            dd.append(result["max_equity_drawdown_pct_upper"])
            returns.append(result["return_pct"])
            counts.append(result["trade_count"])
        bootstrap[identity] = dict(
            opportunities=n,
            drawdown_quantiles_pct={
                str(q): float(np.quantile(dd, q)) for q in [0.5, 0.9, 0.95, 0.99]
            },
            return_quantiles_pct={
                str(q): float(np.quantile(returns, q)) for q in [0.05, 0.5, 0.95]
            },
            fraction_paths_above10pct=float(np.mean(np.asarray(dd) > 10)),
            median_trades=float(np.median(counts)),
            source_uncertain_opportunities=sum(ep["uncertain"] for ep in baseline),
            source_financing_opportunities=sum(ep["financing_points"] > 0 for ep in baseline),
        )
        print("INTRADAY_BOOT", identity, json.dumps(bootstrap[identity]), flush=True)
    write("robustness.json", declaration | dict(results=scenarios))
    write("robustness_trades.json", trades)
    write("five_year_results.json", declaration | dict(results=full))
    write("five_year_trades.json", five_trades)
    write("bootstrap_results.json", declaration | dict(results=bootstrap))
    print("INTRADAY_VALIDATION_COMPLETE", len(scenarios), len(trades), len(five_trades), flush=True)


if __name__ == "__main__":
    main()
