"""Frozen conditional management routes under costs, latency and sequencing."""

import hashlib
import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from run_adaptive_exit_search import stable_gate
from run_regime_management_search import OUT, population, write
from run_stop_architecture_search import episode_population, load_context
from run_stop_architecture_validation import opportunity_paths

from indicators.domain import canonical_json, stable_id
from indicators.r_stability import measure
from indicators.research import Costs
from indicators.research_search import acceptance, simulate_episodes


def main():
    source, start, end, signals, series, spec = load_context()
    search = json.loads((OUT / "search_space.json").read_text())
    for filename, expected in search["implementation_files_sha256"].items():
        assert hashlib.sha256(Path(filename).read_bytes()).hexdigest() == expected, filename
    features = json.loads((OUT / "features.json").read_text())
    rows = json.loads((OUT / "shortlist.json").read_text())
    identities = [
        "1a441eec66fa6a0571c4359c",
        "2a0483fd5e4e719b4c242f53",
        "5483cbd7a7d4373e29e4d48f",
        "d3ad27ccddbe23c6dea775db",
        "b8d690932c16c8426ea41f17",
        "8c9eed219185a425443ad39f",
        "85fa18c29fe8a795eb44ff95",
    ]
    cases = [next(r for r in rows if r["candidate_id"] == identity) for identity in identities]
    costs = [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
        Costs("double_stress", 4, 2, use_historical_spread=True),
    ]
    neighbors = [1.05, 1.1, 1.15, 1.2, 1.25, 1.3, 1.4, 1.5]
    files = sorted(Path("src/indicators").glob("*.py")) + [
        Path(__file__),
        Path("scripts/run_regime_management_search.py"),
        Path("scripts/run_stop_architecture_search.py"),
        Path("scripts/run_stop_architecture_validation.py"),
        Path("scripts/run_adaptive_exit_search.py"),
    ]
    declaration = dict(
        declared_at=datetime.now(UTC),
        start=start,
        end=end,
        source_hash=source["source_hash"],
        search_implementation_hash=search["implementation_hash"],
        features_hash=hashlib.sha256((OUT / "features.json").read_bytes()).hexdigest(),
        implementation_hash=hashlib.sha256(b"".join(p.read_bytes() for p in files)).hexdigest(),
        implementation_files_sha256={
            p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files
        },
        cases=[dict(candidate_id=r["candidate_id"], config=r["config"]) for r in cases],
        costs=[asdict(c) for c in costs],
        delays_bars=[0, 1],
        volatility_neighbors=neighbors,
        bootstrap_trials_per_design=2000,
        new_bootstrap_paths=10000,
        reused_control_paths=4000,
        block_length=10,
        seed=71026,
        risk_fraction=0.01,
        retrospective=True,
        independently_validated=False,
        limitations=[
            "Allsourcehistory viewed; rules selected retrospectively",
            "Entrycontext and managementroute fixed at originalsignal under costs/delay",
            "NYcashdecisionclockoriginal,additionaldelaydoesnotreselectwindow",
            "Fixed sourceprices/exits/NYclock/sourcegap synthetic opportunityblocks; "
            "not future probabilities",
            "Two original controls reuse prior reviewed paths after full "
            "sourceepisode SHA256 agreement; no new controlpaths",
            "Currenteconomics/margin/swap/OHLCspreadproxies;sourceuniversesdifferunpaired",
        ],
    )
    write("validation_space.json", declaration)
    scenarios, trades, boot = {}, [], {}
    for row in cases:
        identity = row["candidate_id"]
        results, baseline = {}, None
        for cost in costs:
            for delay in [0, 1]:
                eps = population(
                    row["config"],
                    signals,
                    series,
                    spec,
                    cost,
                    source,
                    search["policies"],
                    features,
                    delay,
                )
                result = simulate_episodes(eps, spec, start=start, end=end, margin_rate=0.04)
                ts = result.pop("trades")
                detail = measure(ts, start, end)
                result |= dict(
                    stability=detail,
                    stability_gate=stable_gate(result, detail),
                    acceptance=acceptance(result, 160, require_positive_r=True),
                )
                scenario = f"{cost.name}_delay{delay}"
                results[scenario] = result
                trades.extend(
                    t
                    | dict(
                        candidate_id=identity,
                        scenario=scenario,
                        execution_delay_bars=delay,
                        trade_id=stable_id(identity, scenario, t["setup_id"]),
                    )
                    for t in ts
                )
                if delay == 0 and cost.name in ["historical_spread", "stress"]:
                    assert result["execution_signature"] == row[cost.name]["execution_signature"]
                if delay == 0 and cost.name == "stress":
                    baseline = [ep for ep in eps if ep["deadline"] < end]
                print(
                    "REGIME_STRESS",
                    identity,
                    scenario,
                    result["trade_count"],
                    result["total_r"],
                    result["max_equity_drawdown_pct_upper"],
                    flush=True,
                )
        scenarios[identity] = results
        assert baseline
        if row["config"]["condition"] is None:
            folder = Path("reports/nas100/stop-architecture")
            structural = row["config"]["stop_rule"]["mode"] == "structural"
            if structural:
                prior = json.loads((folder / "control.json").read_text())
                old_boot = json.loads((folder / "bootstrap_results.json").read_text())["results"][
                    prior["candidate_id"]
                ]
                paths = folder / f"bootstrap_paths_{prior['candidate_id']}.json"
            else:
                prior = json.loads((folder / "neighbor_followup.json").read_text())
                old_boot = prior["bootstrap"]
                paths = folder / "neighbor_followup_paths.json"
            prior_eps = episode_population(
                prior["config"],
                signals,
                series,
                spec,
                Costs("stress", 2, 1, use_historical_spread=True),
                source,
            )
            prior_eps = [ep for ep in prior_eps if ep["deadline"] < end]
            fingerprint = hashlib.sha256(canonical_json(baseline).encode()).hexdigest()
            assert fingerprint == hashlib.sha256(canonical_json(prior_eps).encode()).hexdigest()
            assert len(baseline) == old_boot["opportunities"]
            boot[identity] = old_boot | dict(
                reused=True,
                source_episode_fingerprint=fingerprint,
                reused_paths_file=paths.as_posix(),
                reused_paths_sha256=hashlib.sha256(paths.read_bytes()).hexdigest(),
            )
        else:
            detail = opportunity_paths(baseline, spec)
            write(f"bootstrap_paths_{identity}.json", detail.pop("paths"))
            boot[identity] = detail | dict(reused=False)
        print("REGIME_BOOT", identity, json.dumps(boot[identity]), flush=True)
    neighbor_rows = []
    for threshold in neighbors:
        cfg = cases[0]["config"] | dict(
            condition=dict(feature="volatility_ratio", threshold=threshold)
        )
        cfg["condition_id"] = stable_id("regime-condition-v1", canonical_json(cfg["condition"]))
        item = dict(volatility_threshold=threshold, config=cfg)
        for cost in costs:
            result = simulate_episodes(
                population(cfg, signals, series, spec, cost, source, search["policies"], features),
                spec,
                start=start,
                end=end,
                margin_rate=0.04,
            )
            ts = result.pop("trades")
            detail = measure(ts, start, end)
            item[cost.name] = result | dict(
                stability=detail,
                stability_gate=stable_gate(result, detail),
                acceptance=acceptance(result, 160, require_positive_r=True),
            )
        neighbor_rows.append(item)
    write("robustness.json", declaration | dict(results=scenarios))
    write("robustness_trades.json", trades)
    write("bootstrap_results.json", declaration | dict(results=boot))
    write("volatility_neighbors.json", declaration | dict(results=neighbor_rows))
    assert len(trades) == len({t["trade_id"] for t in trades})
    print("REGIME_VALIDATION_COMPLETE", len(cases), len(trades), flush=True)


if __name__ == "__main__":
    main()
