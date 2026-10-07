"""Declared confirmation/stop/account factorial without future outcome selection."""

import hashlib
import itertools
import json
from dataclasses import asdict, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

from run_adaptive_exit_search import stable_gate
from run_stop_architecture_search import load_context

from indicators.domain import canonical_json, json_safe, stable_id
from indicators.entry_confirmation import EntryRule, confirm
from indicators.intraday_gate import in_window
from indicators.r_stability import measure
from indicators.research import Costs
from indicators.research_search import (
    Candidate,
    ExitRule,
    acceptance,
    build_episode,
    matches,
    retarget,
    simulate_episodes,
)
from indicators.stop_architecture import StopRule, transform

OUT = Path("reports/nas100/entry-confirmation")


def write(name, value):
    (OUT / name).write_text(
        json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )


def definitions():
    return (
        [EntryRule("immediate")]
        + [EntryRule("progress", t, n) for t, n in itertools.product([0, 0.25, 0.5, 1], [2, 6, 12])]
        + [
            EntryRule(mode, t, n)
            for mode, t, n in itertools.product(
                ["breakout", "pullback"], [0, 0.1, 0.25], [2, 6, 12]
            )
        ]
        + [EntryRule("zone", t, n) for t, n in itertools.product([0, 0.1, 0.25], [3, 6, 12])]
    )


def population(config, signals, series, spec, cost, source, delay=0):
    filt = Candidate(**config["filter"])
    stop = StopRule(**config["stop_rule"])
    entry = EntryRule(**config["entry_rule"])
    window = source["windows"][config["window"]]
    eps = []
    for s in signals:
        if not matches(s, filt) or not in_window(s.inversion_time, window):
            continue
        try:
            shaped = transform(s, series, spec, stop)
        except ValueError:
            continue
        decision = confirm(shaped, series, entry)
        if not decision["allowed"] or not in_window(decision["decision_time"], window):
            continue
        confirmed = retarget(decision["setup"], config["target_r"], spec)
        ep = build_episode(
            replace(
                confirmed, inversion_time=confirmed.inversion_time + timedelta(minutes=5 * delay)
            ),
            series,
            spec,
            cost,
            ExitRule(**config["exit_rule"]),
            source["swap"],
        )
        if ep:
            eps.append(ep)
    # Python stable sort retains original source signal order for simultaneous triggers.
    return sorted(eps, key=lambda ep: ep["entry_time"])


def main():
    OUT.mkdir(exist_ok=True)
    source, start, end, signals, series, spec = load_context()
    entries = definitions()
    stops = [StopRule("structural"), StopRule("sweep", buffer_atr=0.2)]
    scores = [0, 55, 60, 65]
    costs = [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
    ]
    policies, windows = source["policies"], source["windows"]
    declaration = dict(
        declared_at=datetime.now(UTC),
        start=start,
        end=end,
        source_hash=source["source_hash"],
        implementation_hash=hashlib.sha256(
            b"".join(p.read_bytes() for p in sorted(Path("src/indicators").glob("*.py")))
            + Path(__file__).read_bytes()
            + Path("scripts/run_stop_architecture_search.py").read_bytes()
            + Path("scripts/run_adaptive_exit_search.py").read_bytes()
        ).hexdigest(),
        entries=[asdict(r) for r in entries],
        stops=[asdict(r) for r in stops],
        scores=scores,
        policies=policies,
        windows=windows,
        costs=[asdict(c) for c in costs],
        swap=source["swap"],
        count=len(entries) * len(stops) * len(scores) * len(windows) * len(policies),
        risk_fraction=0.01,
        maximum_drawdown_pct=10,
        minimum_trades=160,
        retrospective=True,
        independently_validated=False,
        limitations=[
            "Already viewed source history and previously selected sweep0.20 comparator",
            "Original core signal universe retains originalgeometry/RR restrictions",
            "Any missing/noncontiguous waiting interval cancels including known marketclosures",
            "Before confirmation signals are unfunded independent observations; "
            "one funded position account",
            "Score/H1/ATR/stop frozen at originalsignal; TP rebased to firstconfirmedclose",
            "Current economics/margin/swap/openingbarspread proxies",
            "Confirmed entry sort is stable by original sourceordinal for simultaneoustriggers",
        ],
    )
    write("search_space.json", declaration)
    bases = {
        (score, window): {
            s.setup_id
            for s in signals
            if matches(s, Candidate(threshold=score, h1="aligned", smt="no_bonus"))
            and in_window(s.inversion_time, w)
        }
        for score, (window, w) in itertools.product(scores, windows.items())
    }
    union = set().union(*bases.values())
    write(
        "signal_decisions.json",
        [
            dict(
                setup_id=s.setup_id,
                signal_time=s.inversion_time,
                source_ordinal=i,
                quality=s.quality,
                h1=s.h1_status,
                no_smt_score=(s.total or 0) - (20 if s.smt_status == "divergent" else 0),
                allowed_filters=[
                    f"{score}:{window}"
                    for (score, window), members in bases.items()
                    if s.setup_id in members
                ],
            )
            for i, s in enumerate(signals)
        ],
    )
    board, detailed, confirm_ledger, execution_ledger = [], [], [], []
    controls = []
    for n, (stop, entry) in enumerate(itertools.product(stops, entries), 1):
        geometry_id = stable_id(
            "confirmation-geometry-v1", canonical_json(asdict(stop)), canonical_json(asdict(entry))
        )
        confirmed = []
        for s in signals:
            try:
                decision = confirm(transform(s, series, spec, stop), series, entry)
            except ValueError as error:
                decision = dict(
                    allowed=False,
                    reason=str(error),
                    decision_time=s.inversion_time,
                    wait_bars=0,
                    retraced=False,
                    setup=None,
                )
            final_windows = {
                window: bool(decision["allowed"] and in_window(decision["decision_time"], w))
                for window, w in windows.items()
            }
            confirm_ledger.append(
                dict(
                    geometry_id=geometry_id,
                    setup_id=s.setup_id,
                    **{k: v for k, v in decision.items() if k != "setup"},
                    confirmed_close=decision["setup"].entry if decision["allowed"] else None,
                    stop_loss=decision["setup"].stop_loss if decision["allowed"] else None,
                    final_windows=final_windows,
                )
            )
            if decision["allowed"] and s.setup_id in union and any(final_windows.values()):
                confirmed.append(decision["setup"])
        for policy, p in policies.items():
            eps_by_cost = {}
            for cost in costs:
                eps = []
                for s in confirmed:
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
                            geometry_id=geometry_id,
                            policy=policy,
                            cost_scenario=cost.name,
                            setup_id=s.setup_id,
                            confirmation_time=s.inversion_time,
                            executable=ep is not None,
                            deadline=ep["deadline"] if ep else None,
                            reason=None if ep else "entry_RR_or_deadline_not_executable",
                        )
                    )
                    if ep:
                        eps.append(ep)
                eps_by_cost[cost.name] = sorted(eps, key=lambda ep: ep["entry_time"])
            for (score, window), members in bases.items():
                config = dict(
                    stop_rule=asdict(stop),
                    entry_rule=asdict(entry),
                    geometry_id=geometry_id,
                    policy=policy,
                    window=window,
                    filter=asdict(Candidate(threshold=score, h1="aligned", smt="no_bonus")),
                    **p,
                )
                row = dict(
                    candidate_id=stable_id("entry-confirmation-v1", canonical_json(config)),
                    config=config,
                )
                selected = {
                    c.name: [
                        ep
                        for ep in eps_by_cost[c.name]
                        if ep["setup"].setup_id in members
                        and in_window(ep["entry_time"], windows[window])
                    ]
                    for c in costs
                }
                for cost in costs:
                    result = simulate_episodes(
                        selected[cost.name],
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
                if (
                    entry.mode == "immediate"
                    and score == 65
                    and window == "cash"
                    and policy == "tp5_bar7"
                ):
                    controls.append(row)
                if row["historical_passed"]:
                    item = dict(
                        candidate_id=row["candidate_id"], config=config, historical_passed=True
                    )
                    for cost in costs:
                        result = simulate_episodes(
                            selected[cost.name], spec, start=start, end=end, margin_rate=0.04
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
        if n % 5 == 0:
            print(
                "CONFIRM_BATCH", n, len(stops) * len(entries), len(board), len(detailed), flush=True
            )
    assert len(board) == declaration["count"]
    write("confirmation_decisions.json", confirm_ledger)
    write("execution_decisions.json", execution_ledger)
    write("scoreboard.json", board)
    detailed.sort(key=lambda r: r["stress"]["total_r"], reverse=True)
    write("eligible_stability.json", detailed)
    prior = json.loads(Path("reports/nas100/stop-architecture/control.json").read_text())
    prior_sweep = json.loads(
        Path("reports/nas100/stop-architecture/neighbor_followup.json").read_text()
    )
    for row in controls:
        for cost in costs:
            reference = (
                prior[cost.name]
                if row["config"]["stop_rule"]["mode"] == "structural"
                else prior_sweep["results"][f"{cost.name}_delay0"]
            )
            assert row[cost.name]["execution_signature"] == reference["execution_signature"]
    write("controls.json", controls)
    new_best = sorted(
        [r for r in board if r["config"]["entry_rule"]["mode"] != "immediate"],
        key=lambda r: r["stress"]["total_r"],
        reverse=True,
    )[:4]
    chosen = (
        detailed[:8]
        + [r for r in detailed if r["provisional_stability_passed"]]
        + new_best
        + controls
    )
    shortlist, trades, seen_ids, seen_paths = [], [], set(), set()
    source_times = {s.setup_id: s.inversion_time for s in signals}
    for row in chosen:
        identity = row["candidate_id"]
        if identity in seen_ids:
            continue
        signature = tuple(row[c.name]["execution_signature"] for c in costs)
        if signature in seen_paths and row not in controls:
            continue
        seen_ids.add(identity)
        seen_paths.add(signature)
        item = dict(
            candidate_id=identity, config=row["config"], historical_passed=row["historical_passed"]
        )
        for cost in costs:
            result = simulate_episodes(
                population(row["config"], signals, series, spec, cost, source),
                spec,
                start=start,
                end=end,
                margin_rate=0.04,
            )
            ts = result.pop("trades")
            detail = measure(ts, start, end)
            assert result["execution_signature"] == row[cost.name]["execution_signature"]
            item[cost.name] = result | dict(
                stability=detail, stability_gate=stable_gate(result, detail)
            )
            trades.extend(
                t
                | dict(
                    candidate_id=identity,
                    trade_id=stable_id(identity, cost.name, t["setup_id"]),
                    original_signal_time=source_times[t["setup_id"]],
                )
                for t in ts
            )
        item["provisional_stability_passed"] = all(
            item[c.name]["stability_gate"]["passed"] for c in costs
        )
        shortlist.append(item)
    write("shortlist.json", shortlist)
    write("shortlist_trades.json", trades)
    assert len(trades) == len({t["trade_id"] for t in trades})
    print(
        "CONFIRM_COMPLETE",
        len(board),
        len(detailed),
        sum(r["provisional_stability_passed"] for r in detailed),
        len(shortlist),
        len(trades),
        flush=True,
    )


if __name__ == "__main__":
    main()
