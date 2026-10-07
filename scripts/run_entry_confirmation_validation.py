"""Frozen confirmation designs, cost/latency tests and new opportunity paths."""

import hashlib
import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from run_adaptive_exit_search import stable_gate
from run_entry_confirmation_search import OUT, population, write
from run_stop_architecture_search import load_context
from run_stop_architecture_validation import opportunity_paths

from indicators.domain import canonical_json, stable_id
from indicators.r_stability import measure
from indicators.research import Costs
from indicators.research_search import acceptance, simulate_episodes


def main():
    source, start, end, signals, series, spec = load_context()
    search = json.loads((OUT / "search_space.json").read_text())
    rows = json.loads((OUT / "shortlist.json").read_text())
    identities = [
        "66e2089590b57eeb16a5ee0d",
        "1fc1813c294c3be3f870f5ec",
        "3c86c7b302147a08afbc3ebb",
        "2253c45e93d4325f3f807763",
        "883aa2c2131b4dee74ccf6cb",
    ]
    cases = [next(r for r in rows if r["candidate_id"] == identity) for identity in identities]
    costs = [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
        Costs("double_stress", 4, 2, use_historical_spread=True),
    ]
    reused = {
        identities[0]: dict(
            folder="stop-architecture",
            result="bootstrap_results.json",
            candidate_id="1c02534e7b35a9dd30944baa",
            paths="bootstrap_paths_1c02534e7b35a9dd30944baa.json",
        ),
        identities[1]: dict(
            folder="stop-architecture",
            result="neighbor_followup.json",
            candidate_id="5d73a94851b4f740e521b985",
            paths="neighbor_followup_paths.json",
        ),
    }
    # Originalsignal gate/confirmation/stop/TP fixed in population before delay.
    declaration = dict(
        declared_at=datetime.now(UTC),
        start=start,
        end=end,
        source_hash=source["source_hash"],
        search_implementation_hash=search["implementation_hash"],
        implementation_hash=hashlib.sha256(
            b"".join(p.read_bytes() for p in sorted(Path("src/indicators").glob("*.py")))
            + Path(__file__).read_bytes()
            + Path("scripts/run_entry_confirmation_search.py").read_bytes()
            + Path("scripts/run_stop_architecture_search.py").read_bytes()
            + Path("scripts/run_stop_architecture_validation.py").read_bytes()
            + Path("scripts/run_adaptive_exit_search.py").read_bytes()
        ).hexdigest(),
        cases=[dict(candidate_id=r["candidate_id"], config=r["config"]) for r in cases],
        costs=[asdict(c) for c in costs],
        delays_bars=[0, 1],
        reused_bootstrap=reused,
        bootstrap_trials_per_design=2000,
        new_bootstrap_paths=6000,
        block_length=10,
        seed=71026,
        risk_fraction=0.01,
        retrospective=True,
        independently_validated=False,
        limitations=[
            "Allhistoryalreadyviewed; newconfirmedmethods currently fail minimumsamplegate",
            "Score/H1/ATR/stop and confirmation selection frozen under executiondelay",
            "Original and confirmed selection clocks frozen; "
            "extra executiondelay does not reselect window",
            "Fixed episodeprices/exits in synthetic NYclock/sourcegap opportunitypaths; "
            "calendar hypothetical,not future probabilities",
            "Old controls reuse prior reviewed2kpath artifacts after exact "
            "sourceepisode fingerprint agreement; no new controlbootstrap",
            "Current economics/margin/swap/openingbarspread proxies",
        ],
    )
    write("validation_space.json", declaration)
    results, trades, boot = {}, [], {}
    source_times = {s.setup_id: s.inversion_time for s in signals}
    for row in cases:
        identity = row["candidate_id"]
        scenarios, baseline = {}, None
        for cost in costs:
            for delay in [0, 1]:
                eps = population(row["config"], signals, series, spec, cost, source, delay)
                result = simulate_episodes(eps, spec, start=start, end=end, margin_rate=0.04)
                ts = result.pop("trades")
                detail = measure(ts, start, end)
                result |= dict(
                    stability=detail,
                    stability_gate=stable_gate(result, detail),
                    acceptance=acceptance(result, 160, require_positive_r=True),
                )
                scenario = f"{cost.name}_delay{delay}"
                scenarios[scenario] = result
                trades.extend(
                    t
                    | dict(
                        candidate_id=identity,
                        scenario=scenario,
                        execution_delay_bars=delay,
                        trade_id=stable_id(identity, scenario, t["setup_id"]),
                        original_signal_time=source_times[t["setup_id"]],
                    )
                    for t in ts
                )
                if delay == 0 and cost.name in ["historical_spread", "stress"]:
                    assert result["execution_signature"] == row[cost.name]["execution_signature"]
                if delay == 0 and cost.name == "stress":
                    baseline = [ep for ep in eps if ep["deadline"] < end]
                print(
                    "CONFIRM_STRESS",
                    identity,
                    scenario,
                    result["trade_count"],
                    result["total_r"],
                    result["max_equity_drawdown_pct_upper"],
                    flush=True,
                )
        results[identity] = scenarios
        assert baseline
        if identity in reused:
            reference = reused[identity]
            folder = Path("reports/nas100") / reference["folder"]
            if identity == identities[0]:
                baseline_row = json.loads((folder / "control.json").read_text())
                old_boot = json.loads((folder / reference["result"]).read_text())["results"][
                    reference["candidate_id"]
                ]
            else:
                followup = json.loads((folder / reference["result"]).read_text())
                baseline_row = {
                    cost.name: followup["results"][f"{cost.name}_delay0"] for cost in costs
                }
                old_boot = followup["bootstrap"]
            # Pair all frozen original population episodes with same stop/TP prior population.
            from run_stop_architecture_search import episode_population

            prior_eps = episode_population(
                baseline_row.get("config", row["config"]),
                signals,
                series,
                spec,
                Costs("stress", 2, 1, use_historical_spread=True),
                source,
            )
            prior_eps = [ep for ep in prior_eps if ep["deadline"] < end]

            def fingerprint(eps):
                return hashlib.sha256(canonical_json(eps).encode()).hexdigest()

            assert fingerprint(baseline) == fingerprint(prior_eps)
            assert len(baseline) == old_boot["opportunities"]
            assert (
                scenarios["stress_delay0"]["execution_signature"]
                == baseline_row["stress"]["execution_signature"]
            )
            paths = folder / reference["paths"]
            boot[identity] = old_boot | dict(
                reused=True,
                source_episode_fingerprint=fingerprint(baseline),
                reused_paths_file=paths.as_posix(),
                reused_paths_sha256=hashlib.sha256(paths.read_bytes()).hexdigest(),
            )
        else:
            detail = opportunity_paths(baseline, spec)
            write(f"bootstrap_paths_{identity}.json", detail.pop("paths"))
            boot[identity] = detail | dict(reused=False)
        print("CONFIRM_BOOT", identity, json.dumps(boot[identity]), flush=True)
    write("robustness.json", declaration | dict(results=results))
    write("robustness_trades.json", trades)
    write("bootstrap_results.json", declaration | dict(results=boot))
    assert len(trades) == len({t["trade_id"] for t in trades})
    print("CONFIRM_VALIDATION_COMPLETE", len(cases), len(trades), flush=True)


if __name__ == "__main__":
    main()
