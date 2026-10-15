"""Unchanged AZ03 on BTCUSD, two explicit unverified clock hypotheses, no tuning."""

import csv
import gzip
import hashlib
import json
import sqlite3
import statistics
import subprocess
import sys
from bisect import bisect_left
from collections import Counter, defaultdict
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from indicators.domain import Candle, SymbolSpec, canonical_json, json_safe
from indicators.fixed_structure_account import simulate
from indicators.h1_m5_management import target
from indicators.h1_m5_margin_audit import correct
from indicators.monthly_reset import month_windows
from indicators.recent_input_quality import QualityIndex
from indicators.research import Costs
from indicators.research_search import CandleSeries
from indicators.storage import Store
from indicators.structure_campaign import StructureCampaignLedger

INPUT = Path("reports/btcusd/az03-validation-20261013")
OUT = Path("reports/btcusd/az03-transfer-test-20261013")
RAW_DB = Path("data/processed/btcusd-native-unverified-20261013.sqlite")
MODES = ("FIXED2", "FIXED3")
START = datetime(2025, 1, 1, tzinfo=ZoneInfo("America/New_York")).astimezone(UTC)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(path, value):
    Path(path).write_text(canonical_json(value), encoding="utf-8")


def zipped(path, value):
    with gzip.open(path, "wt", encoding="utf-8") as stream:
        stream.write(canonical_json(value))


def assumed_utc(raw, mode):
    """Fixed offsets are diagnostics, not historical UTC or NY-session certification."""
    if mode not in MODES:
        raise ValueError("Only predeclared fixed-offset diagnostic hypotheses allowed")
    return raw.astimezone(UTC) - timedelta(hours={"FIXED2": 2, "FIXED3": 3}[mode])


def btc_financing_points(start, end, direction, swap):
    """Explicit proxy: one charge per UTC midnight, seven days, no guessed triple."""
    if not swap:
        return 0.0
    day = datetime.combine(start.date() + timedelta(days=1), datetime.min.time(), UTC)
    charge = 0.0
    while day <= end:
        charge += swap[direction]
        day += timedelta(days=1)
    return charge


@contextmanager
def btc_financing_scope():
    # Runtime scope is isolated to this standalone BTC process; frozen files stay exact.
    from indicators import fixed_structure_account, h1_m5_management, research_search

    modules = (research_search, h1_m5_management, fixed_structure_account)
    originals = [module.financing_points for module in modules]
    try:
        for module in modules:
            module.financing_points = btc_financing_points
        yield
    finally:
        for module, original in zip(modules, originals, strict=True):
            module.financing_points = original


def broker_entry_audit(trades, money_per_point, margin_rate, quotes=None):
    failures = []
    for trade in trades:
        live = [
            p
            for p in trades
            if p["entry_time"] < trade["entry_time"]
            and (p["exit_time"] is None or p["exit_time"] > trade["entry_time"])
        ]
        if quotes:
            bid, spread = quotes[trade["entry_time"]]
            required = (
                sum(p["lots"] * (bid + (spread if p["sign"] == 1 else 0)) for p in [*live, trade])
                * money_per_point
                * margin_rate
            )
        else:
            required = (
                (trade["lots"] + sum(p["lots"] for p in live))
                * trade["entry_price"]
                * money_per_point
                * margin_rate
            )
        if required > trade["entry_equity"] + 1e-8:
            failures.append(
                dict(
                    time=trade["entry_time"],
                    required_margin=required,
                    equity=trade["entry_equity"],
                    deficit=required - trade["entry_equity"],
                )
            )
    return failures


def derive_bar(bar, mode):
    opened = assumed_utc(bar.open_time, mode)
    assert assumed_utc(bar.close_time, mode) - opened == bar.close_time - bar.open_time
    return replace(bar, open_time=opened)


def derive_quality(row, mode):
    result = deepcopy(row)
    result["raw_time"] = row["time"]
    result["time"] = int(assumed_utc(datetime.fromtimestamp(row["time"], UTC), mode).timestamp())
    result["raw_flag_id"] = f"{row['timeframe']}:{row['time']}"
    result["reconciliation"]["raw_missing_times"] = row["reconciliation"]["missing_times"]
    result["reconciliation"]["missing_times"] = [
        int(assumed_utc(datetime.fromtimestamp(t, UTC), mode).timestamp())
        for t in row["reconciliation"]["missing_times"]
    ]
    return result


def month_view(series, window):
    left = max(0, bisect_left(series.bars, window["start"], key=lambda b: b.open_time) - 12)
    right = bisect_left(series.bars, window["end"], key=lambda b: b.open_time)
    while right > left and series.bars[right - 1].close_time > window["end"]:
        right -= 1
    view = CandleSeries([])
    view.bars = series.bars[left:right]
    view.by_close = {b.close_time: i for i, b in enumerate(view.bars)}
    view.unresolved = series.unresolved[left:right]
    view.schedules = series.schedules[left:right]
    return view


def aggregate(months, trades):
    full = [m for m in months if not m["partial_month"]]
    closed = [t for t in trades if not t["partial_month"] and t["exit_time"] is not None]
    profits = [m["net_account_r"] for m in full]
    realized_days = defaultdict(float)
    for trade in closed:
        stamp = trade["exit_time"]
        date = stamp.date().isoformat() if isinstance(stamp, datetime) else stamp[:10]
        realized_days[date] += trade["pnl_money"]
    return dict(
        full_months=len(full),
        mean_monthly_r=statistics.mean(profits),
        median_monthly_r=statistics.median(profits),
        monthly_std_r=statistics.pstdev(profits),
        worst_month_r=min(profits),
        positive_months=sum(p > 0 for p in profits),
        mean_monthly_entries=sum(m["entries"] for m in full) / len(full),
        closed_trades=len(closed),
        net_win_rate=sum(t["pnl_money"] > 1e-8 for t in closed) / len(closed) if closed else None,
        total_entries=sum(m["entries"] for m in full),
        observed_weekdays=sum(m["observed_weekdays"] for m in full),
        zero_entry_days=sum(m["zero_entry_days"] for m in full),
        winning_realized_days_utc=sum(p > 1e-8 for p in realized_days.values()),
        losing_realized_days_utc=sum(p < -1e-8 for p in realized_days.values()),
        unresolved_positions=sum(m.get("unresolved_positions", 0) for m in full),
        floor_bound_months=sum(m.get("floor_bound_breach", False) for m in full),
        observed_floor_months=sum(m.get("observed_floor_breach", False) for m in full),
        actual_close_margin_bars=sum(m.get("actual_close_margin_bars", 0) for m in full),
        broker_entry_margin_failures=sum(m.get("broker_entry_margin_failures", 0) for m in full),
        broker_close_margin_failures=sum(m.get("broker_close_margin_failures", 0) for m in full),
        broker_max_entry_margin_deficit=max(
            (m.get("broker_max_entry_margin_deficit", 0) for m in full), default=0
        ),
        conservative_margin_bars=sum(m.get("conservative_margin_bars", 0) for m in full),
        risk_violations=sum(m.get("risk_violations", 0) for m in full),
        region_violations=sum(m.get("region_violations", 0) for m in full),
        losses_exceeding_budget=sum(
            t["pnl_money"] < -t.get("risk_budget_money", float("inf")) - 1e-8 for t in closed
        ),
        yearly={
            year: dict(
                mean_monthly_r=statistics.mean(
                    m["net_account_r"] for m in full if m["month"].startswith(year)
                ),
                entries=sum(m["entries"] for m in full if m["month"].startswith(year)),
            )
            for year in sorted({m["month"][:4] for m in full})
        },
        by_source={
            source: dict(
                entries=sum(
                    t.get("source_family") == source and not t["partial_month"] for t in trades
                ),
                closed=sum(t.get("source_family") == source for t in closed),
                net_win_rate=(
                    sum(t["pnl_money"] > 1e-8 for t in closed if t.get("source_family") == source)
                    / sum(t.get("source_family") == source for t in closed)
                )
                if any(t.get("source_family") == source for t in closed)
                else None,
            )
            for source in ("s04", "opening")
        },
    )


def load_inputs():
    summary = json.loads((INPUT / "validation-summary.json").read_text())
    audit = json.loads((INPUT / "publication-audit.json").read_text())
    assert digest(RAW_DB) == summary["database_sha256"] == audit["database_sha256"]
    assert summary["mismatches"] == 0 and audit["raw_files_verified"] == 69
    manifest = json.loads((INPUT / "raw-manifest.json").read_text())["records"]
    assert all(digest(item["file"]) == item["sha256"] for item in manifest)
    with sqlite3.connect(RAW_DB.resolve().as_uri() + "?mode=ro&immutable=1", uri=True) as db:
        spec = SymbolSpec(
            **json.loads(
                db.execute("SELECT payload FROM metadata WHERE symbol='BTCUSD'").fetchone()[0]
            )
        )
        bars = {
            tf: [
                Candle(**json.loads(payload))
                for (payload,) in db.execute(
                    "SELECT payload FROM candles WHERE symbol=? AND timeframe=? ORDER BY open_time",
                    ("BTCUSD", tf),
                )
            ]
            for tf in ("M5", "H1")
        }
    with gzip.open(INPUT / "bar-quality.jsonl.gz", "rt", encoding="utf-8") as f:
        flags = [json.loads(line) for line in f]
    assert len(flags) == sum(
        v for k, v in summary["reconciliation"].items() if "missing_minutes" in k
    )
    assert digest(INPUT / "bar-quality.jsonl.gz") == summary["quality_sha256"]
    return bars, spec, flags, summary


def build_inputs(raw, spec, flags, raw_end, mode):
    destination = OUT / mode
    destination.mkdir()
    converted = {tf: [derive_bar(b, mode) for b in stream] for tf, stream in raw.items()}
    for tf, bars in converted.items():
        assert [b.open_time for b in bars] == sorted({b.open_time for b in bars})
        assert all(b.open_time.minute % (5 if tf == "M5" else 60) == 0 for b in bars)
    quality = [derive_quality(row, mode) for row in flags]
    zipped(destination / "derived-quality.json.gz", quality)
    db = Path(f"data/processed/btcusd-az03-{mode.lower()}-assumption-20261013.sqlite")
    if db.exists():
        raise FileExistsError(db)
    with Store(db) as store:
        store.save_metadata(spec)
        for bars in converted.values():
            store.upsert_candles(bars)
        store.connection.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    end = assumed_utc(raw_end, mode)
    mapping = {f"{row['timeframe']}:{row['time']}": row["raw_flag_id"] for row in quality}
    dump(
        destination / "input-binding.json",
        dict(
            hypothesis=mode,
            certified_utc=False,
            database=str(db),
            database_sha256=digest(db),
            raw_database_sha256=digest(RAW_DB),
            counts={tf: len(v) for tf, v in converted.items()},
            quality_flags=len(quality),
            end=end,
            preserved_ohlc_spread_volume=True,
            rules=f"raw epoch minus {mode[-1]} hours throughout; "
            "diagnostic only, ignores seasonal DST",
        ),
    )
    warmup_start = min(stream[0].open_time for stream in converted.values())
    return converted, QualityIndex(quality, warmup_start), mapping, end


def generate_sources(bars, h1, spec, destination):
    # Reuse the exact AZ03 transformations; do not execute NAS100 runner main().
    from run_av02_final_enhancements import EnhancementRule, apply_enhancement

    from indicators.opening_range import RangeRule
    from indicators.opening_range import scan as opening_scan
    from indicators.s04 import sources
    from indicators.shared_source_book import BookRule, prepare_source
    from indicators.shared_source_m5_protection import timeline as protection_timeline
    from indicators.trend_structure import trend_timeline

    original = sources(bars, h1, spec)
    zipped(destination / "s04-original-sources.json.gz", original)
    contexts = trend_timeline(h1, spec)
    protection = protection_timeline(bars, spec)
    zipped(destination / "h1-trend-context.json.gz", contexts)
    zipped(destination / "m5-protection-context.json.gz", protection)
    opening = opening_scan(bars, contexts, spec, RangeRule(trend_filter=True))
    zipped(destination / "opening-parent-sources.json.gz", opening)
    candidates = [
        prepare_source(parent, bars, spec, BookRule(), family)
        for family, result in (("s04", original), ("opening", opening))
        for parent in result["setups"]
    ]
    zipped(destination / "prepared-unmerged-parents.json.gz", candidates)
    result = apply_enhancement(
        candidates,
        bars,
        protection["context_events"],
        contexts,
        spec,
        EnhancementRule("opening_trend"),
    )
    zipped(destination / "AZ03-sources-and-journals.json.gz", result)
    dump(
        destination / "source-counts.json",
        dict(
            s04=len(original["setups"]),
            opening=len(opening["setups"]),
            final=len(result["setups"]),
            by_family=dict(Counter(s.details["source_family"] for s in result["setups"])),
        ),
    )
    return result["setups"]


def verify_account(result, view, spec):
    assert (
        abs(10000 + sum(t.get("pnl_money", 0) for t in result["trades"]) - result["balance"]) < 1e-7
    )
    assert sum(result["daily_counts"].values()) == len(result["trades"])
    ledger = StructureCampaignLedger()
    regional_violations = 0
    for trade in result["trades"]:
        setup = trade["setup"]
        regional_violations += bool(ledger.check(setup))
        live = [
            p
            for p in result["trades"]
            if p["entry_time"] < trade["entry_time"]
            and (p["exit_time"] is None or p["exit_time"] > trade["entry_time"])
        ]
        regional_violations += bool(ledger.check_live(setup, live))
        ledger.consume(setup)
        assert abs(trade["entry_risk_budget_money"] - 0.01 * trade["entry_equity"]) < 1e-8
        assert trade["planned_risk_money"] <= trade["entry_risk_budget_money"] + 1e-8
        region = trade["stop_region"]
        assert (
            trade["sign"]
            * (trade["initial_stop"] - (region["low"] if trade["sign"] == 1 else region["high"]))
            < 0
        )
        assert trade["initial_target"] == target(
            trade["entry_price"], trade["initial_stop"], 2.25, spec.tick_size, trade["sign"]
        )
        assert trade["active_target"] == trade["initial_target"] and not trade["partial_fills"]
        for update in trade["management_updates"]:
            assert update["kind"] == "breakeven_stop"
            assert update["evidence"]["liquidity_rejection"] and update["evidence"]["be_allowed"]
    actual_margin = []
    actual_floor = []
    broker_margin = []
    for book in result["equity_book"]:
        if book["equity"] < 9000 - 1e-8:
            actual_floor.append(
                dict(
                    time=book["time"],
                    equity=book["equity"],
                    open_positions=book["open_positions"],
                    kind=book.get("kind", "close"),
                )
            )
        if book.get("kind") == "open_gap_exit":
            continue
        bar = view.bars[view.by_close[book["time"]]]
        live = [
            t
            for t in result["trades"]
            if t["entry_time"] < book["time"]
            and (t["exit_time"] is None or t["exit_time"] > book["time"])
        ]
        margin = sum(t["lots"] for t in live) * bar.close * spec.money_per_point * 0.04
        broker_required = (
            sum(
                t["lots"] * (bar.close + (bar.spread * spec.point if t["sign"] == 1 else 0))
                for t in live
            )
            * spec.money_per_point
            * 0.5
        )
        if broker_required > book["equity"] + 1e-8:
            broker_margin.append(
                dict(
                    time=book["time"],
                    required_margin=broker_required,
                    equity=book["equity"],
                    deficit=broker_required - book["equity"],
                )
            )
        if margin > book["equity"] + 1e-8:
            actual_margin.append(
                dict(time=book["time"], margin=margin, equity=book["equity"], positions=len(live))
            )
    return dict(
        region_violations=regional_violations,
        actual_close_margin=actual_margin,
        observed_floor=actual_floor,
        broker_close_margin=broker_margin,
        broker_entry_margin=broker_entry_audit(
            result["trades"],
            spec.money_per_point,
            0.5,
            {bar.open_time: (bar.open, bar.spread * spec.point) for bar in view.bars},
        ),
    )


def csv_rows(path, rows):
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with Path(path).open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(json_safe(rows))


@btc_financing_scope()
def run_accounts(setups, bars, spec, quality, quality_mapping, end, destination):
    series = CandleSeries(bars)
    costs = Costs("btcusd_native_historical_spread", use_historical_spread=True)
    contract = json.loads((INPUT / "contract-snapshot.json").read_text())
    calibration = contract["calibration"]
    swap = dict(
        long=calibration["long_points_per_day"],
        short=calibration["short_points_per_day"],
        triple_weekday=calibration["triple_weekday"],
    )
    months, trades, daily, decisions = [], [], [], []
    with gzip.open(destination / "AZ03-cycles.jsonl.gz", "wt", encoding="utf-8") as f:
        for window in month_windows(START, end):
            view = month_view(series, window)
            selected = [s for s in setups if window["start"] <= s.inversion_time < window["end"]]
            result = simulate(
                selected,
                view,
                spec,
                costs,
                swap,
                campaign=True,
                start=window["start"],
                end=window["end"],
                maximum_positions=6,
            )
            result = correct(result, view, spec)
            audit = verify_account(result, view, spec)
            for trade in result["trades"]:
                exposure = quality.exposure(
                    trade["setup"], trade["entry_time"], trade["exit_time"] or window["end"]
                )
                exposure["raw_setup_flag_ids"] = [
                    quality_mapping[key] for key in exposure["setup_flag_ids"]
                ]
                exposure["raw_holding_flag_ids"] = [
                    quality_mapping[key] for key in exposure["holding_flag_ids"]
                ]
                trade["minute_quality"] = exposure
                trades.append(
                    dict(
                        month=window["month"],
                        partial_month=window["partial_month"],
                        setup_id=trade["setup"].setup_id,
                        source_family=trade["setup"].details["source_family"],
                        source=trade["setup"].details.get("source_kind", "IFVG"),
                        direction=trade["setup"].direction,
                        entry_time=trade["entry_time"],
                        entry=trade["entry_price"],
                        initial_stop=trade["initial_stop"],
                        final_stop=trade["active_stop"],
                        target=trade["initial_target"],
                        lots=trade["lots"],
                        exit_time=trade["exit_time"],
                        exit_reason=trade["exit_reason"],
                        pnl_money=trade.get("pnl_money"),
                        risk_budget_money=trade["entry_risk_budget_money"],
                        planned_risk_money=trade["planned_risk_money"],
                        financing_points=trade["financing_points"],
                        be_updates=len(trade["management_updates"]),
                        setup_quality_flags=exposure["setup_m5_flags"] + exposure["setup_h1_flags"],
                        holding_quality_flags=exposure["holding_m5_flags"],
                        h1_lineage_flags=exposure["h1_lineage_flags"],
                        uncertain=trade["uncertain"],
                    )
                )
            row = dict(
                month=window["month"],
                partial_month=window["partial_month"],
                entries=len(result["trades"]),
                net_account_r=(result["equity"] - 10000) / 100,
                ending_equity=result["equity"],
                realized_balance=result["balance"],
                observed_weekdays=len(result["daily_counts"]),
                zero_entry_days=sum(n == 0 for n in result["daily_counts"].values()),
                unresolved_positions=result["unresolved_open_positions"],
                minimum_equity_bound=result["minimum_equity_bound"],
                max_drawdown_bound_pct=result["max_dd_pct"],
                floor_bound_breach=result["minimum_equity_bound"] < 9000 - 1e-8,
                observed_floor_breach=bool(audit["observed_floor"]),
                actual_close_margin_bars=len(audit["actual_close_margin"]),
                conservative_margin_bars=result["margin_breach_bars"],
                broker_entry_margin_failures=len(audit["broker_entry_margin"]),
                broker_close_margin_failures=len(audit["broker_close_margin"]),
                broker_max_entry_margin_deficit=max(
                    (v["deficit"] for v in audit["broker_entry_margin"]), default=0
                ),
                risk_violations=result["risk_budget_violations"],
                region_violations=audit["region_violations"],
            )
            months.append(row)
            decisions.extend(
                d | dict(month=window["month"], partial_month=window["partial_month"])
                for d in result["entry_decisions"]
            )
            daily.extend(
                dict(
                    month=window["month"],
                    partial_month=window["partial_month"],
                    date=date,
                    entries=count,
                )
                for date, count in result["daily_counts"].items()
            )
            f.write(canonical_json(dict(window=window, result=result, audit=audit)) + "\n")
            f.flush()
            print(
                f"{destination.name} {window['month']}: entries={row['entries']} "
                f"accountR={row['net_account_r']:.3f}",
                flush=True,
            )
    for name, rows in [
        ("monthly", months),
        ("trades", trades),
        ("daily", daily),
        ("decisions", decisions),
    ]:
        csv_rows(destination / f"{name}.csv", rows)
    summary = aggregate(months, trades)
    summary["partial_months"] = [m for m in months if m["partial_month"]]
    summary["quality_setup_exposed_trades"] = sum(
        t["setup_quality_flags"] > 0 for t in trades if not t["partial_month"]
    )
    summary["quality_holding_exposed_trades"] = sum(
        t["holding_quality_flags"] > 0 for t in trades if not t["partial_month"]
    )
    summary["h1_lineage_exposed_trades"] = sum(
        t["h1_lineage_flags"] > 0 for t in trades if not t["partial_month"]
    )
    dump(destination / "summary.json", summary)
    return summary


def main():
    if (OUT / "declaration.json").exists():
        raise FileExistsError(
            "Predeclared transfer study cannot be overwritten or financially rerun"
        )
    OUT.mkdir(parents=True, exist_ok=True)
    raw, spec, flags, original_summary = load_inputs()
    raw_end = datetime.fromisoformat(original_summary["native_closed_end_literal"])
    paths = list(Path("src/indicators").glob("*.py")) + list(Path("scripts").glob("*.py"))
    snapshots = {}
    for source in paths:
        relative = source.resolve().relative_to(Path.cwd().resolve())
        snapshot = OUT / "implementation" / relative
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        snapshot.write_bytes(source.read_bytes())
        snapshots[str(relative)] = dict(snapshot=str(snapshot), sha256=digest(snapshot))
    preserved = {
        str(path): digest(path)
        for path in [
            RAW_DB,
            Path("tradingview/s04_entry_planner.pine"),
            Path("data/processed/nas100-recent-minute-checked.sqlite"),
            Path("data/processed/xauusd-native-unverified-20261013.sqlite"),
            Path("tradingview/archive/s04_entry_planner_v1.pine"),
        ]
    }
    dump(
        OUT / "declaration.json",
        dict(
            profile="AZ03 unchanged",
            clock_hypotheses=MODES,
            certified_utc=False,
            primary_hypothesis=None,
            clock_note="Neither fixed offset is correct year-round; diagnostic scenarios only",
            start=START,
            native_end=raw_end,
            fixed_tp=2.25,
            risk_fraction=0.01,
            capital=10000,
            floor=9000,
            max_positions=6,
            margin_rate=0.04,
            stop="original union and native M5 protection plus max(tick,.25 original ATR)",
            be="earlier executable close >1R plus known six-bar liquidity sweep/rejection; "
            "next-open effect",
            costs="native BTC spread*point, zero commission/slippage assumption; no NAS floor",
            financing="DepositUSD long68.8/short60 perlot/day snapshot; singlecharge7days "
            "at diagnosticUTCmidnight proxy; enum7 unresolved, no triple guessed",
            broker_margin_rate_snapshot=0.5,
            broker_margin_note="Research admission4% unchanged; separate50% audits, "
            "not executable broker simulation",
            weekend_entries=False,
            weekend_holding_management=True,
            strategy_optimization=False,
            stress_runs=False,
            historical_offset_certified=False,
            quality_flags_kept=len(flags),
            implementations=snapshots,
            original_files=preserved,
            input_validation_sha256=digest(INPUT / "publication-audit.json"),
        ),
    )
    results = {}
    for mode in MODES:
        print(f"Build derived BTC inputs under explicit {mode} assumption", flush=True)
        converted, quality, mapping, end = build_inputs(raw, spec, flags, raw_end, mode)
        destination = OUT / mode
        binding = json.loads((destination / "input-binding.json").read_text())
        subprocess.run(
            [
                sys.executable,
                "scripts/check_history_integrity.py",
                "--database",
                binding["database"],
                "--output",
                str(destination / "input-integrity.json"),
            ],
            check=True,
        )
        print(f"Generate unchanged AZ03 sources: {mode}", flush=True)
        setups = generate_sources(converted["M5"], converted["H1"], spec, destination)
        print(f"Run monthly AZ03 BTC accounts: {mode}, {len(setups)} source candidates", flush=True)
        results[mode] = run_accounts(
            setups, converted["M5"], spec, quality, mapping, end, destination
        )
    assert all(digest(path) == expected for path, expected in preserved.items())
    assert all(digest(path) == item["sha256"] for path, item in snapshots.items())
    dump(
        OUT / "summary.json",
        dict(
            status="DIAGNOSTIC_FIXED_CLOCK_COST_PROXY_TRANSFER_TEST",
            results=results,
            certified_utc=False,
            parameter_search=False,
            promotion_claimed=False,
        ),
    )
    files = {str(p.relative_to(OUT)): digest(p) for p in OUT.rglob("*") if p.is_file()}
    dump(OUT / "run-artifact-manifest.json", files)
    print(
        "DONE both predeclared clock interpretations; no verified-UTC or deployment claim",
        flush=True,
    )


if __name__ == "__main__":
    with btc_financing_scope():
        main()
