"""Base-only ordinary continuation FVG additions to frozen H1 IFVG/block source."""

import gzip
import hashlib
import itertools
import json
import math
import shutil
from bisect import bisect_left
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from build_trade_journal_report import csv_file
from h1_continuity_execution_report import report_html
from run_h1_m5_capacity import write
from run_h1_m5_daily_three_search import SWAP, restore
from run_h1_session_continuity_study import summarize

from indicators.continuity_reclaim import month_statistics
from indicators.domain import Setup, canonical_json, stable_id
from indicators.h1_continuation_fvg_body import FvgRule
from indicators.h1_fvg_continuity_journal import cycle_journal as original_cycle_journal
from indicators.h1_fvg_delivery import DeliveryRule
from indicators.h1_m5_margin_audit import correct
from indicators.h1_session_continuity import SignalRule
from indicators.monthly_consistency import consistency
from indicators.monthly_reset import month_windows
from indicators.order_block import BlockRule
from indicators.recent_ict_capacity import simulate
from indicators.recent_input_quality import (
    DATABASE,
    DATABASE_HASH,
    QUALITY,
    QUALITY_HASH,
    SOURCE,
    SOURCE_HASH,
    load_recent,
)
from indicators.research import Costs
from indicators.research_search import CandleSeries

START = datetime(2025, 1, 1, 5, tzinfo=UTC)
END = datetime(2026, 10, 6, 17, 20, tzinfo=UTC)
OUT = Path("reports/nas100/final-two-rounds-monthly")
COSTS = [Costs("the5ers_historical_spread", use_historical_spread=True)]


def filter_source(setups, bars, mode):
    if mode not in ("all", "ny_day", "strong_confirmation"):
        raise ValueError("declared causal source filter required")
    by_close = {b.close_time: b for b in bars}
    selected, decisions = [], []
    for setup in setups:
        bar = by_close[setup.inversion_time]
        local = setup.inversion_time.astimezone(ZoneInfo("America/New_York"))
        sign = 1 if setup.direction == "long" else -1
        body = sign * (bar.close - bar.open) / setup.details["atr_inversion"]
        width = bar.high - bar.low
        location = (
            (bar.close - bar.low if sign == 1 else bar.high - bar.close) / width if width else 0.5
        )
        allowed = (
            mode == "all"
            or mode == "ny_day"
            and local.weekday() < 5
            and 8 <= local.hour < 17
            or mode == "strong_confirmation"
            and body >= 0.5
            and location >= 0.75
        )
        decisions.append(
            dict(
                setup_id=setup.setup_id,
                decision_time=setup.inversion_time,
                mode=mode,
                allowed=bool(allowed),
                body_atr=body,
                close_location=location,
            )
        )
        if allowed:
            selected.append(setup)
    return selected, decisions


def configurations():
    return [
        dict(
            source=source + "_" + mode,
            physical_source=source,
            filter_mode=mode,
            round_number=2 if mode == "all" else 3,
            context_model="continuity",
            entry_policy=source,
            entry_depth=source,
            sweep_policy="required",
            entry_mode="direct",
            addition_policy="control",
            maximum_positions=capacity,
            regional_mode="union",
            stop_mode="regional",
            lookback=6,
            buffer_atr=0.25,
            target_r=2.25,
            support_mode="none",
            trailing=False,
            minimum_extension_r=1,
            be_mode="liquidity",
            spread_floor_points=1.52,
        )
        for source, mode, capacity in itertools.product(
            ("control", "combined_near", "combined_midpoint"),
            ("all", "ny_day", "strong_confirmation"),
            (3, 6),
        )
    ]


def monthly_account(setups, series, spec, costs, window, config, swap=SWAP):
    left = max(0, bisect_left(series.bars, window["start"], key=lambda b: b.open_time) - 12)
    right = bisect_left(series.bars, window["end"], key=lambda b: b.open_time)
    while right > left and series.bars[right - 1].close_time > window["end"]:
        right -= 1
    view = CandleSeries([])
    view.bars = series.bars[left:right]
    view.by_close = {b.close_time: i for i, b in enumerate(view.bars)}
    view.unresolved = series.unresolved[left:right]
    view.schedules = series.schedules[left:right]
    selected = [s for s in setups if window["start"] <= s.inversion_time < window["end"]]
    result = simulate(
        selected,
        view,
        spec,
        costs,
        swap,
        start=window["start"],
        end=window["end"],
        initial_equity=10000,
        **{
            k: config[k]
            for k in (
                "target_r",
                "stop_mode",
                "maximum_positions",
                "support_mode",
                "trailing",
                "minimum_extension_r",
                "be_mode",
                "addition_policy",
            )
        },
    )
    return correct(result, view, spec)


def freeze(path, value):
    with gzip.open(path, "wt", encoding="utf-8") as f:
        f.write(canonical_json(value))
    return dict(file=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def prepare_sources(bars, h1, spec, base):
    source_root = Path("reports/nas100/final-two-rounds-source")
    assert (
        json.loads((source_root / "independent-source-review.json").read_text())["status"] == "PASS"
    )
    manifest = json.loads((source_root / "source-manifest.json").read_text())
    geometry = json.loads((source_root / "geometry-manifest.json").read_text())
    cache = {}
    for family, record in geometry.items():
        path = source_root / record["file"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record["sha256"], family
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            value = restore(json.load(stream))
        selected = []
        for setup in value["setups"]:
            if "ordinary_fvg" in setup["details"]:
                ev = setup["details"]["ordinary_fvg"]
                ev["rule"] = FvgRule(**ev["rule"])
            if "ifvg_signal_rule" in setup["details"]:
                setup["details"]["ifvg_signal_rule"] = SignalRule(
                    **setup["details"]["ifvg_signal_rule"]
                )
            if "order_block" in setup["details"]:
                ev = setup["details"]["order_block"]
                ev["rule"] = BlockRule(**ev["rule"])
            h1_fvg = setup["details"]["h1_structure"]["h1_fvg"]
            h1_fvg["rule"] = DeliveryRule(**h1_fvg["rule"])
            pending = setup["details"]["h1_structure"].get("h1_pending_fvg")
            if pending:
                pending["rule"] = DeliveryRule(**pending["rule"])
            selected.append(Setup(**setup))
        cache[family] = selected
    for record in manifest.values():
        assert (
            hashlib.sha256((source_root / record["file"]).read_bytes()).hexdigest()
            == record["sha256"]
        )
    aliases = {
        "declaration.json": "source-declaration.json",
        "report.html": "source-report.html",
        "browser-check.json": "source-browser-check.json",
    }
    copies = {}
    for path in source_root.iterdir():
        if path.is_file() and path.name != "research-binding.json":
            name = aliases.get(path.name, path.name)
            shutil.copyfile(path, OUT / name)
            copies[path.name] = dict(
                file=name, sha256=hashlib.sha256(path.read_bytes()).hexdigest()
            )
    write(OUT / "source-copy-manifest.json", dict(files=copies))
    return cache, manifest, geometry


def cycle_journal(result, config, window):
    month, trades = original_cycle_journal(result, config, window)
    labels = {
        "liquidity": "quét liquidity rồi đóng từ chối",
        "fvg_pullback": "hồi mạnh vào FVG",
        "either": "quét liquidity rồi đóng từ chối HOẶC hồi mạnh vào FVG",
    }
    for trade in trades:
        trade["management_rule"] = (
            "BE cần nến trước riêng đã đóng trên 1R, sau đó "
            + labels[config["be_mode"]]
            + "; chỉ có hiệu lực từ nến sau."
        )
        trade["outcome_reason"] += " " + trade["management_rule"]
    for raw, trade in zip(result["trades"], trades, strict=True):
        setup = raw["setup"]
        if setup.details.get("source_kind") == "ordinary_fvg":
            ev = setup.details["ordinary_fvg"]
            sweep = ev["sweep"]
            h1 = setup.details["h1_structure"]["h1_fvg"]
            trade["signal_source"] = "ordinary_fvg"
            trade["entry_reason"] = (
                f"FVG thuận hướng M5 {setup.zone_low:g}–{setup.zone_high:g}, "
                f"hình thành {setup.fvg_time.isoformat()}. "
                f"Sweep {sweep['level'].get('source', 'confirmed_M5_pivot')} "
                f"{sweep['level']['price']:g} biết trước displacement "
                f"{ev['displacement_known_at'].isoformat()}, "
                f"displacement body>=.5ATR; range6 tham khảo {ev['break_level']['price']:g}. "
                f"Hồi {ev['rule'].edge} "
                f"{ev['entry_level']:g} rồi đóng cùng hướng "
                f"lúc {setup.inversion_time.isoformat()}. "
                f"H1 FVG giữ hướng {h1['low']:g}–{h1['high']:g} đã respect "
                f"{h1['respect_known_at'].isoformat()}. "
                f"Entry open M5 kế tiếp {raw['entry_price']:g}; "
                "SL ngoài union FVG/sweep/nguồn displacement, buffer .25ATR/tick."
            )
        trade["entry_reason"] = trade["entry_reason"].replace(
            "buffer .05ATR/tick", "buffer .25ATR/tick"
        )
    return month, trades


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / "declaration.json").exists():
        raise ValueError("declared recent study cannot be overwritten")
    research_binding = json.loads((OUT / "research-binding.json").read_text())
    for path, digest in research_binding["files"].items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest, path
    windows, configs = month_windows(START, END), configurations()
    code_paths = [
        Path(__file__),
        Path("scripts/h1_continuity_execution_report.py"),
        Path("scripts/run_h1_fvg_continuity_monthly.py"),
        *Path("src/indicators").glob("*.py"),
        *Path("src/indicators/ui").glob("*"),
        *[
            Path("scripts") / f"{n}.py"
            for n in (
                "build_trade_journal_report",
                "run_continuity_reclaim_monthly",
                "run_h1_m5_capacity",
                "run_h1_m5_daily_three_search",
                "run_h1_session_continuity_study",
                "run_monthly_reset_journal",
            )
        ],
    ]
    hashes = {
        p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in code_paths if p.is_file()
    }
    write(
        OUT / "declaration.json",
        dict(
            created_at=datetime.now(UTC),
            database_sha256=DATABASE_HASH,
            source_sha256=SOURCE_HASH,
            quality_sha256=QUALITY_HASH,
            code_sha256=hashes,
            configurations=configs,
            account_count=18,
            cycle_count=396,
            windows=windows,
            costs=COSTS,
            swap=SWAP,
            margin_rate=0.04,
            floor=9000,
            initial_equity=10000,
            risk_fraction=0.01,
            source_rules=dict(
                context=("protected respected H1 FVG continuity",),
                continuity=(
                    "same-direction pending preservesactive; "
                    "replaceafterfirstrespect; oppositecancel"
                ),
                sources=(
                    "frozen protected H1 IFVG+OB control",
                    "ordinary FVG near/midpoint after prior sweep and .5ATR body; "
                    "range6 descriptive",
                    "oneperdirectionclock source unions; base thennear priority",
                ),
                h1_fvg_body_prior_atr=0.5,
                h1_fvg_respect_hours=12,
                h1_fvg_formation_hours=24,
                formation_bars=3,
                maximum_ifvg_retest_bars=None,
                maximum_sweep_age_bars=12,
                maximum_ifvg_zone_age_bars=30,
                context_maximum_age_hours=24,
                entry=("IFVG/OB control; ordinary FVG near/midpoint completed reclaim; unions"),
                entry_policies=tuple(dict.fromkeys(c["source"] for c in configs)),
                ordinary_fvg=dict(
                    wait_bars=12,
                    original_sweep_age_bars=12,
                    middle_body_prior_atr=0.5,
                    range_break_required=False,
                    range_break_lookback=6,
                    entries=("near", "midpoint"),
                    formation_bars=3,
                ),
                sweep_policies=("required pivot OR observed previous17NY trading day extreme",),
                stop="known zone/sweep/formation origin union plus max(tick,.25originalATR)",
                ob_body_prior_atr=0.5,
                ob_break_lookback=6,
                ob_retest_bars=12,
                union_deduplication="one signal per direction/confirmation; IFVG priority",
                previous_day=(
                    "completed17NYweekdayextrema; observedbars;96hmax;replacementatnextpublication"
                ),
            ),
            target=(
                "full2.25R gross; no early partial; BE after separate earlier "
                "quoted close>1R then liquidity rejection only"
            ),
            month_end="mark_to_market_no_carry_no_fake_exit",
            current_objective=dict(
                mean_monthly_r_above=4,
                median_monthly_r_at_least=0,
                desired_monthly_trades=50,
                frequency_comparison_band=(40, 60),
                frequency_band_is_reference=True,
            ),
            quality_policy=(
                "keep998flags; conservative setup window/holding M5 and possible H1 lineage"
            ),
            limitations=[
                "same-provider M1 consistency, not independent market certification",
                "reused exploratory history, no untouched holdout",
                "fill/swap/margin/zero commission proxies unverified live",
                "gaps/financing may exceed budget/floor; never clipped",
                "OHLC equity bounds; intrabar event sequence unverified",
            ],
        ),
    )
    bars, h1, spec, base, quality = load_recent()
    shutil.copyfile(QUALITY, OUT / QUALITY.name)
    cache, source_manifest, geometry_manifest = prepare_sources(bars, h1, spec, base)
    series = CandleSeries(bars)
    series.bars = [replace(b, spread=max(b.spread, math.ceil(1.52 / spec.point))) for b in bars]
    groups, rows, averages = [], [], []
    for config in configs:
        family = config["source"]
        target = "TP2.25R" if config["support_mode"] == "none" else "TP4R khi có xác nhận"
        name = f"{family} / max{config['maximum_positions']} / BE {config['be_mode']} / {target}"
        group = dict(
            id=stable_id("final-two-rounds-profile-v1", config),
            code=f"L{len(groups) + 1:02d}",
            name=name,
            rules=(
                f"Đợt {config['round_number']}; lọc {config['filter_mode']}. "
                f"H1 FVG {config['context_model']}; nguồn M5 {config['entry_policy']}; "
                f"sweep={config['sweep_policy']}; {target}. "
                "Entry open M5 sau xác nhận; SL ngoài union IFVG hoặc block/liquidity/origin. "
                f"Risk 1% equity gồm fill cost; BE={config['be_mode']} sau nến trước >1R. "
                f"Không partial/trailing/time exit; control/max{config['maximum_positions']}; "
                "reset $10000/floor $9000."
            ),
            accounts={},
        )
        selected = cache[family]
        for costs in COSTS:
            aid = stable_id("final-two-rounds-account-v1", config, costs)
            months, trades, daily = [], [], {}
            raw_path = OUT / f"{aid}-cycles.jsonl.gz"
            with gzip.open(raw_path, "wt", encoding="utf-8") as raw_file:
                for window in windows:
                    result = monthly_account(selected, series, spec, costs, window, config)
                    month, public = cycle_journal(result, config, window)
                    for raw, trade in zip(result["trades"], public, strict=True):
                        end = raw["exit_time"] or month["equity_observed_at"] or window["end"]
                        exposure = quality.exposure(raw["setup"], raw["entry_time"], end)
                        raw["minute_quality"] = exposure
                        trade.update(
                            minute_quality=exposure,
                            setup_missing_minute_flags=len(exposure["setup_flag_ids"]),
                            holding_missing_minute_flags=len(exposure["holding_flag_ids"]),
                            possible_h1_lineage_flags=exposure["h1_lineage_flags"],
                            parent_setup_id=raw["setup"].details["parent_setup_id"],
                            execution_priority=raw["setup"].details["execution_priority"],
                        )
                        trade["entry_reason"] += (
                            " Admission control; risk1%/margin/floatingfloor trước entry."
                        )
                        note = (
                            f" Chất lượng phút: {trade['setup_missing_minute_flags']} flags trong "
                            f"cửa sổ setup, {trade['holding_missing_minute_flags']} trong khi giữ; "
                            f"{trade['possible_h1_lineage_flags']} H1 trước đó có thể ảnh hưởng "
                            "trạng thái tích lũy. Không chứng minh trực tiếp ảnh hưởng đến kết quả."
                        )
                        trade["outcome_reason"] += note
                    month.update(
                        risk_budget_violations=result["risk_budget_violations"],
                        quality_setup_exposed_trades=sum(
                            t["setup_missing_minute_flags"] > 0 for t in public
                        ),
                        quality_holding_exposed_trades=sum(
                            t["holding_missing_minute_flags"] > 0 for t in public
                        ),
                    )
                    months.append(month)
                    trades.extend(public)
                    daily.update(result["daily_counts"])
                    raw_file.write(canonical_json(dict(window=window, result=result)) + "\n")
            summary = (
                summarize(months, trades, daily)
                | month_statistics(months)
                | consistency(months, trades)
            )
            summary.update(
                quality_setup_exposed_trades=sum(m["quality_setup_exposed_trades"] for m in months),
                quality_holding_exposed_trades=sum(
                    m["quality_holding_exposed_trades"] for m in months
                ),
                risk_budget_violations=sum(m["risk_budget_violations"] for m in months),
                yearly={
                    year: dict(
                        months=sum(
                            m["month"].startswith(year) and not m["partial_month"] for m in months
                        ),
                        mean_r=sum(
                            m["equity_profit_r"]
                            for m in months
                            if m["month"].startswith(year) and not m["partial_month"]
                        )
                        / (12 if year == "2025" else 9),
                    )
                    for year in ("2025", "2026")
                },
            )
            data = dict(
                account_id=aid,
                account_mode="monthly_reset",
                config=config,
                strategy=name,
                cost=costs.name,
                currency="USD",
                timezone="America/New_York",
                months=months,
                trades=trades,
                summary=summary,
                daily_counts=daily,
                source=raw_path.as_posix(),
                source_sha256=hashlib.sha256(raw_path.read_bytes()).hexdigest(),
                selection=source_manifest[family],
                geometry_selection=geometry_manifest[family],
            )
            write(OUT / f"{aid}.json", data)
            csv_file(
                OUT / f"{aid}-months.csv", months, [k for k in months[0] if k != "entry_rejections"]
            )
            csv_file(
                OUT / f"{aid}-trades.csv",
                trades,
                [k for k in trades[0] if k not in ("management", "minute_quality")]
                if trades
                else ["id", "cycle_month", "profit_money"],
            )
            group["accounts"][costs.name] = dict(
                id=aid,
                file=f"{aid}.json",
                monthly_csv=f"{aid}-months.csv",
                trade_csv=f"{aid}-trades.csv",
                summary=summary,
            )
            row = dict(code=group["code"], id=aid, config=config, cost=costs.name, summary=summary)
            rows.append(row)
            averages.append(
                dict(
                    code=group["code"],
                    source=family,
                    policy=config["addition_policy"],
                    capacity=config["maximum_positions"],
                    be_mode=config["be_mode"],
                    context_model=config["context_model"],
                    entry_depth=config["entry_depth"],
                    sweep_policy=config["sweep_policy"],
                    support=config["support_mode"],
                    cost=costs.name,
                    **{
                        k: summary[k]
                        for k in (
                            "average_monthly_r",
                            "median_monthly_r",
                            "monthly_r_std",
                            "positive_full_months",
                            "full_months",
                            "average_monthly_trades",
                            "full_month_net_win_rate",
                            "fraction_days_at_least_three",
                            "floor_breach_months",
                            "losses_exceeding_budget",
                            "quality_holding_exposed_trades",
                        )
                    },
                    mean_2025_r=summary["yearly"]["2025"]["mean_r"],
                    mean_2026_r=summary["yearly"]["2026"]["mean_r"],
                )
            )
            write(OUT / "progress.json", dict(completed=len(rows), accounts=18, latest=row))
            print(
                f"{len(rows)}/18 {group['code']}/{costs.name}: {len(trades)} entries; "
                f"mean {summary['average_monthly_r']:+.3f}R; "
                f"days>=3 {summary['fraction_days_at_least_three']:.1%}; "
                f"floor {summary['floor_breach_months']}",
                flush=True,
            )
        groups.append(group)
    write(
        OUT / "index.json",
        dict(
            created_at=datetime.now(UTC),
            account_mode="monthly_reset",
            currency="USD",
            strategies=groups,
            strategy_count=18,
            accounts=18,
        ),
    )
    write(OUT / "scoreboard.json", dict(rows=rows))
    csv_file(OUT / "monthly-averages.csv", averages, list(averages[0]))
    (OUT / "report.html").write_text(
        report_html().replace("12 cấu hình", "18 cấu hình"), encoding="utf-8"
    )
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items())
    assert hashlib.sha256(DATABASE.read_bytes()).hexdigest() == DATABASE_HASH
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == SOURCE_HASH
    assert hashlib.sha256(QUALITY.read_bytes()).hexdigest() == QUALITY_HASH
    write(
        OUT / "manifest.json",
        dict(
            status="COMPLETE_RESEARCH_COMPARISON",
            accounts=18,
            cycles=396,
            start=START,
            end=END,
            requirements_met=False,
        ),
    )
    print("DONE final two capped rounds", flush=True)


if __name__ == "__main__":
    main()
