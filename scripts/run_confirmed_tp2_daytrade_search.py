"""Declared confirmed IFVG TP2 daytrade grid with expanded daily capacity."""

import hashlib
import itertools
import json
import pickle
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from run_daytrade_frequency import NY, frequency, market_days
from run_direct_ifvg_risk_search import COSTS
from run_stop_architecture_search import load_context
from run_supported_tp2_search import flags, line, stability_gate

from indicators.confirmed_tp2 import funded_population
from indicators.daytrade_capacity import account_goals
from indicators.direct_ifvg_confirmation import prepare, selection
from indicators.direct_ifvg_context import features
from indicators.domain import canonical_json, json_safe, stable_id
from indicators.entry_confirmation import EntryRule
from indicators.r_stability import measure
from indicators.research_search import simulate_episodes
from indicators.sessions import session_labels
from indicators.stop_architecture import StopRule
from indicators.supported_tp2 import ManagementRule

OUT = Path("reports/nas100/confirmed-tp2-daytrade")
BASE = Path("reports/nas100/direct-ifvg-daytrade")
WINDOWS = dict(cash=(570, 960), broad=(0, 960), morning=(0, 720))
BODY = ("none", "body0.5", "body1")
HOURS = (1, 2, 24)


def write(name, value):
    (OUT / name).write_text(
        json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )


def definitions():
    entries = [EntryRule("immediate")]
    entries += [EntryRule("progress", t, 2) for t in (0, 0.25, 0.5)]
    entries += [EntryRule("breakout", t, 2) for t in (0, 0.1)]
    entries += [
        EntryRule(mode, t, 3) for mode, t in itertools.product(("pullback", "zone"), (0, 0.1))
    ]
    routes = [ManagementRule()]
    routes += [
        ManagementRule(mode=mode, extended_target_r=4, lease_bars=12, defensive_be=True)
        for mode in ("breakout", "continuation_fvg", "either")
    ]
    return entries, routes


def observed_days(series, start, end):
    return sorted(
        {
            b.open_time.astimezone(NY).date().isoformat()
            for b in series.bars
            if start <= b.open_time < end
            and b.open_time.astimezone(NY).weekday() < 5
            and b.open_time.astimezone(NY).hour < 16
        }
    )


def session_diagnostics(trades, days):
    counts = {}
    overlaps = 0
    for t in trades:
        labels = session_labels(t["entry_time"])
        overlaps += len(labels) > 1
        for label in labels:
            counts[label] = counts.get(label, 0) + 1
    return dict(
        accepted_trades=len(trades),
        trades_in_overlapping_sessions=overlaps,
        membership_counts=counts,
        membership_average_per_observed_day={k: v / len(days) for k, v in counts.items()},
        limitation="session memberships overlap; do not sum counts; no mandatory session quota",
    )


def load():
    source, start, end, _, series, spec = load_context()
    base = json.loads((BASE / "search_space.json").read_text(encoding="utf-8"))
    for folder in (BASE, Path("reports/nas100/supported-tp2-fixed-floor")):
        declared = json.loads((folder / "search_space.json").read_text(encoding="utf-8"))
        assert declared["source_hash"] == source["source_hash"]
        for name, expected in declared["implementation_files_sha256"].items():
            assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == expected, name
    cached = pickle.loads((BASE / "annotated_setups.pkl").read_bytes())
    assert cached["key"] == stable_id(
        base["source_hash"],
        base["implementation_hash"],
        base["source_setups_sha256"],
        datetime.fromisoformat(base["prefix_cutoff"]),
    )
    signals = cached["signals"]
    assert canonical_json(signals) == canonical_json(
        json.loads((BASE / "annotated_setups.json").read_text(encoding="utf-8"))
    )
    original = {s.setup_id: features(s, series) for s in signals}
    assert original == json.loads((BASE / "features.json").read_text(encoding="utf-8"))
    return source, start, end, series, spec, signals, original


def main():
    OUT.mkdir(exist_ok=True)
    assert not (OUT / "scoreboard.json").exists(), (
        "completed research output must not be overwritten"
    )
    source, start, end, series, spec, signals, original = load()
    entries, routes = definitions()
    stops = [StopRule("structural", multiple) for multiple in (1, 1.5, 2)]
    days = observed_days(series, start, end)
    cash_days = market_days(series.bars, start, end)
    files = (
        sorted(Path("src/indicators").glob("*.py"))
        + [Path(__file__)]
        + [
            Path("scripts", name)
            for name in (
                "run_daytrade_frequency.py",
                "run_adaptive_exit_search.py",
                "run_direct_ifvg_risk_search.py",
                "run_stop_architecture_search.py",
                "run_supported_tp2_search.py",
                "run_regime_management_search.py",
            )
        ]
    )
    hashes = {p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    write(
        "search_space.json",
        dict(
            declared_at=datetime.now(UTC),
            source_hash=source["source_hash"],
            start=start,
            end=end,
            months=60,
            observed_market_days=days,
            observed_cash_days=cash_days,
            denominator="all observed weekday NY00–16 dates, including zero-entry and partial days",
            source_annotation_sha256=hashlib.sha256(canonical_json(signals).encode()).hexdigest(),
            annotation_reference=str(BASE),
            source_family="ifvg_observation",
            source_setups=len(signals),
            implementation_files_sha256=hashes,
            implementation_hash=hashlib.sha256(canonical_json(hashes).encode()).hexdigest(),
            entries=[asdict(e) for e in entries],
            stops=[asdict(s) for s in stops],
            management_routes=[asdict(r) for r in routes],
            body_rules=BODY,
            windows=WINDOWS,
            holding_hours=HOURS,
            flat_hours=dict(cash=16, broad=16, morning=12),
            count=3240,
            initial_equity=10000,
            risk_fraction=0.01,
            margin_rate=0.04,
            floor_fraction_initial_equity=0.9,
            peak_drawdown_diagnostic_only=True,
            minimum_average_trades_per_day=1,
            maximum_average_trades_per_day=6,
            minimum_average_net_r_per_month=3,
            desired_average_net_r_per_month=5,
            costs=[asdict(c) for c in COSTS],
            swap=source["swap"],
            retrospective=True,
            independently_validated=False,
            selection_contract=(
                "frozen original metadata; both clocks inwindow; stop/gapcancel whilewaiting"
            ),
            entry_order="actual executed time with stable original source-order ties",
            limitations=[
                "Previously viewed five-year source; not fresh independent validation",
                "10k research capital, current economics/margin/swap/OHLCspread proxies",
                "Holding/window limits declared hypotheses; not inferred broker holiday schedules",
                "Unknown execution gaps and financing overruns remain counted and ineligible",
                "Session memberships overlap; 1–2/session is diagnostic, no forced quota",
                "Old fill signature not full floating-path identity; candidates not deduplicated",
            ],
        ),
    )
    board = []
    with (
        (OUT / "confirmation_decisions.jsonl").open("w", encoding="utf-8") as confirmation,
        (OUT / "execution_decisions.jsonl").open("w", encoding="utf-8") as execution,
        (OUT / "management_decisions.jsonl").open("w", encoding="utf-8") as management,
    ):
        for stop, entry in itertools.product(stops, entries):
            geometry_id = stable_id("confirmed-tp2-geometry-v1", asdict(stop), asdict(entry))
            decisions = [prepare(s, series, spec, stop, entry) for s in signals]
            members = {(body, window): set() for body, window in itertools.product(BODY, WINDOWS)}
            for ordinal, (s, d) in enumerate(zip(signals, decisions, strict=True)):
                assert d["original_features"] == original[s.setup_id]
                stamp = d["decision_time"].astimezone(NY)
                known_day = stamp.weekday() < 5 and stamp.date().isoformat() in days
                permissions = {}
                for body, window in members:
                    permission = selection(s, d, body, WINDOWS[window])
                    if not known_day:
                        permission = dict(
                            allowed=False,
                            reasons=permission["reasons"] + ["outside_observed_weekday"],
                        )
                    permissions[f"{body}:{window}"] = permission
                    if permission["allowed"]:
                        members[body, window].add(s.setup_id)
                line(
                    confirmation,
                    dict(
                        geometry_id=geometry_id,
                        source_ordinal=ordinal,
                        setup_id=s.setup_id,
                        **{k: v for k, v in d.items() if k != "setup"},
                        confirmed_entry=d["setup"].entry if d["allowed"] else None,
                        permissions=permissions,
                    ),
                )
            for hours, flat_hour, route in itertools.product(HOURS, (12, 16), routes):
                selected_windows = [
                    w for w in WINDOWS if (12 if w == "morning" else 16) == flat_hour
                ]
                keys = [key for key in members if key[1] in selected_windows]
                ids = set().union(*(members[k] for k in keys))
                rows = {}
                route_id = stable_id(
                    "confirmed-tp2-route-v1", geometry_id, hours, flat_hour, asdict(route)
                )
                for body, window in keys:
                    cfg = dict(
                        stop_rule=asdict(stop),
                        entry_rule=asdict(entry),
                        body_rule=body,
                        window=window,
                        hours=hours,
                        flat_hour=flat_hour,
                        management_rule=asdict(route),
                        h1="any",
                    )
                    rows[body, window] = dict(
                        candidate_id=stable_id("confirmed-tp2-candidate-v1", cfg), config=cfg
                    )
                for cost in COSTS:
                    rejected = []
                    eps = funded_population(
                        decisions,
                        ids,
                        series,
                        spec,
                        cost,
                        route,
                        source["swap"],
                        hours=hours,
                        flat_hour=flat_hour,
                        rejected=rejected,
                    )
                    for item in rejected:
                        line(execution, item | dict(route_id=route_id, cost_scenario=cost.name))
                    for ep in eps:
                        line(
                            management,
                            dict(
                                route_id=route_id,
                                cost_scenario=cost.name,
                                setup_id=ep["setup"].setup_id,
                                entry_time=ep["entry_time"],
                                exit_time=ep["exit_time"],
                                deadline=ep["deadline"],
                                initial_target=ep["initial_target"],
                                final_target=ep["final_target"],
                                stop_updates=ep["stop_updates"],
                                management_updates=ep["management_updates"],
                            ),
                        )
                    for key, row in rows.items():
                        selected = [ep for ep in eps if ep["setup"].setup_id in members[key]]
                        result = simulate_episodes(
                            selected,
                            spec,
                            start=start,
                            end=end,
                            margin_rate=0.04,
                            keep_trades=False,
                        )
                        row[cost.name] = result | account_goals(result, len(days), 60)
                for row in rows.values():
                    flags(row)
                    board.append(row)
            write("scoreboard_partial.json", board)
            print("CONFIRMED_TP2_BATCH", len(board), 3240, flush=True)
    assert len(board) == 3240
    write("scoreboard.json", board)
    ranked = sorted(board, key=lambda r: r["stress"]["total_r"], reverse=True)
    enough = [r for r in ranked if r["both_cost_frequency_passed"]]
    basic = [r for r in ranked if r["historical_passed"]]
    combined = [r for r in ranked if r["combined_historical_passed"]]
    controls = [r for r in board if r["config"]["entry_rule"]["mode"] == "immediate"]
    write("controls.json", controls)
    proposed = ranked[:3] + enough[:3] + basic + combined
    proposed += sorted(enough, key=lambda r: r["stress"]["max_loss_from_initial_pct"])[:2]
    proposed += [max(controls, key=lambda r: r["stress"]["total_r"])]
    proposed = list({r["candidate_id"]: r for r in proposed}.values())
    shortlist, trades = [], []
    for row in proposed:
        cfg = row["config"]
        stop, entry = StopRule(**cfg["stop_rule"]), EntryRule(**cfg["entry_rule"])
        route = ManagementRule(**cfg["management_rule"])
        decisions = [prepare(s, series, spec, stop, entry) for s in signals]
        ids = {
            s.setup_id
            for s, d in zip(signals, decisions, strict=True)
            if selection(s, d, cfg["body_rule"], WINDOWS[cfg["window"]])["allowed"]
            and d["decision_time"].astimezone(NY).weekday() < 5
            and d["decision_time"].astimezone(NY).date().isoformat() in days
        }
        item = {k: v for k, v in row.items() if k not in ("historical_spread", "stress")}
        for cost in COSTS:
            eps = funded_population(
                decisions,
                ids,
                series,
                spec,
                cost,
                route,
                source["swap"],
                hours=cfg["hours"],
                flat_hour=cfg["flat_hour"],
            )
            result = simulate_episodes(eps, spec, start=start, end=end, margin_rate=0.04)
            ts = result.pop("trades")
            assert result == {
                k: v
                for k, v in row[cost.name].items()
                if k
                not in (
                    "trades",
                    "acceptance",
                    "monthly_goal",
                    "frequency_gate",
                    "combined_historical_gate",
                )
            }
            detail = measure(ts, start, end)
            endpoint_trades = [
                t for t in ts if t["entry_time"].astimezone(NY).date().isoformat() in days[1:-1]
            ]
            item[cost.name] = (
                result
                | account_goals(result, len(days), 60)
                | dict(
                    stability=detail,
                    stability_gate=stability_gate(result, detail),
                    frequency=frequency(ts, days),
                    endpoint_exclusion_frequency=frequency(endpoint_trades, days[1:-1]),
                    sessions=session_diagnostics(ts, days),
                )
            )
            episodes_by_id = {ep["setup"].setup_id: ep for ep in eps}
            trades.extend(
                t
                | dict(
                    candidate_id=row["candidate_id"],
                    management_updates=episodes_by_id[t["setup_id"]]["management_updates"],
                    initial_target=episodes_by_id[t["setup_id"]]["initial_target"],
                    final_target=episodes_by_id[t["setup_id"]]["final_target"],
                    trade_id=stable_id(row["candidate_id"], cost.name, t["setup_id"]),
                )
                for t in ts
            )
        item["provisional_stability_passed"] = all(
            item[c.name]["stability_gate"]["passed"] for c in COSTS
        )
        shortlist.append(item)
    assert len(trades) == len({t["trade_id"] for t in trades})
    write("shortlist.json", shortlist)
    write("shortlist_trades.json", trades)
    write(
        "goal_review.json",
        dict(
            configs=len(board),
            immediate_entry_controls=len(controls),
            observed_market_days=len(days),
            both_cost_frequency_passers=len(enough),
            historical_passers=len(basic),
            combined_historical_passers=len(combined),
            combined_and_stable_configs=sum(
                r["combined_historical_passed"] and r["provisional_stability_passed"]
                for r in shortlist
            ),
            maximum_stress_r_per_month=ranked[0]["stress"]["total_r"] / 60,
            shortlist_accounts=len(shortlist),
            shortlist_trades=len(trades),
            risk_measure="fixed_initial_equity_floor",
            minimum_average_trades_per_day=1,
            maximum_average_trades_per_day=6,
            retrospective=True,
            independently_validated=False,
        ),
    )
    print("CONFIRMED_TP2_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
