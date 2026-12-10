"""Base-only structurally wider SL study on fixed recent H1/IFVG/block signals."""

import gzip
import hashlib
import itertools
import json
import math
import shutil
from bisect import bisect_left, bisect_right
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

from build_trade_journal_report import csv_file
from h1_continuity_execution_report import report_html
from run_h1_m5_capacity import write
from run_h1_m5_daily_three_search import SWAP, restore
from run_h1_session_continuity_study import summarize

from indicators.continuity_reclaim import month_statistics
from indicators.domain import Setup, canonical_json, stable_id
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
OUT = Path("reports/nas100/h1-continuity-stop-region-monthly")
COSTS = [Costs("the5ers_historical_spread", use_historical_spread=True)]


def geometry_key(mode, buffer):
    return f"{mode}_{buffer:g}"


def configurations():
    return [
        dict(
            source="continuity_combined",
            context_model="continuity",
            entry_policy="combined",
            entry_depth="combined",
            sweep_policy="required",
            entry_mode="direct",
            addition_policy="control",
            maximum_positions=capacity,
            regional_mode=mode,
            geometry_key=geometry_key(mode, buffer),
            stop_mode="regional",
            lookback=6 if mode != "union_m5_12" else 12,
            buffer_atr=buffer,
            target_r=2.25,
            support_mode="none",
            trailing=False,
            minimum_extension_r=1,
            be_mode="liquidity",
            spread_floor_points=1.52,
        )
        for mode, buffer, capacity in itertools.product(
            ("union", "union_m5_6", "union_m5_12"), (0.05, 0.25, 0.5), (3, 6)
        )
    ]


def region_child(setup, bars, spec, mode, buffer):
    if mode not in ("union", "union_m5_6", "union_m5_12"):
        raise ValueError("declared stop region required")
    if buffer not in (0.05, 0.25, 0.5):
        raise ValueError("declared region buffer required")
    if mode == "union" and buffer == 0.05:
        return setup
    old = setup.details["stop_regions"]["regional"]
    if old["known_at"] > setup.inversion_time:
        raise ValueError("future original region")
    components = list(setup.details["regional_evidence"]["components"])
    if any(c["known_at"] > setup.inversion_time for c in components):
        raise ValueError("future original component")
    low, high = old["low"], old["high"]
    lookback = 12 if mode == "union_m5_12" else 6
    if mode != "union":
        i = bisect_right(bars, setup.inversion_time, key=lambda b: b.close_time) - 1
        if i < 0 or bars[i].close_time != setup.inversion_time:
            raise ValueError("observed signal close required")
        prior = bars[max(0, i - lookback + 1) : i + 1]
        if len(prior) != lookback or any(
            a.close_time != b.open_time for a, b in zip(prior, prior[1:], strict=False)
        ):
            raise ValueError("contiguous completed lookback required")
        region = dict(
            name=f"m5_extremes_{lookback}",
            low=min(b.low for b in prior),
            high=max(b.high for b in prior),
            known_at=setup.inversion_time,
            first_open=prior[0].open_time,
        )
        components.append(region)
        low, high = min(low, region["low"]), max(high, region["high"])
    identity = stable_id("h1-continuity-wider-stop-v1", setup.setup_id, mode, buffer)
    evidence = setup.details["regional_evidence"] | dict(
        mode=mode,
        lookback=lookback,
        buffer_atr=buffer,
        components=components,
        original_regional_setup_id=setup.setup_id,
    )
    return replace(
        setup,
        setup_id=identity,
        details=setup.details
        | dict(
            region_buffer_atr=buffer,
            regional_evidence=evidence,
            stop_regions=setup.details["stop_regions"]
            | dict(
                regional=dict(
                    id=stable_id("h1-continuity-wider-region-v1", identity),
                    low=low,
                    high=high,
                    known_at=setup.inversion_time,
                )
            ),
        ),
    )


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
    source_root = Path("reports/nas100/h1-continuity-stop-region-source")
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
        description = (
            f"SL ngoài vùng {config['regional_mode']}, "
            f"buffer max(tick, {config['buffer_atr']}ATR gốc)."
        )
        trade["entry_reason"] = trade["entry_reason"].replace(
            "SL ngoài union vùng giá đã biết và nến sweep; buffer .05ATR/tick.", description
        )
        trade["sl_reason"] += " " + description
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
        Path("scripts/run_h1_continuity_execution_monthly.py"),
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
                regions=(
                    "original union",
                    "union plus6completedM5extremes",
                    "union plus12completedM5extremes",
                ),
                buffers_atr=(0.05, 0.25, 0.5),
                context=("protected respected H1 FVG continuity",),
                continuity=(
                    "same-direction pending preservesactive; "
                    "replaceafterfirstrespect; oppositecancel"
                ),
                sources=(
                    "frozen protected-continuity H1 sources",
                    "pivot OR PDH/PDL IFVG",
                    "pivot OR PDH/PDL order block near reclaim",
                    "deduplicated IFVG+block union",
                ),
                h1_fvg_body_prior_atr=0.5,
                h1_fvg_respect_hours=12,
                h1_fvg_formation_hours=24,
                formation_bars=3,
                maximum_ifvg_retest_bars=None,
                maximum_sweep_age_bars=12,
                maximum_ifvg_zone_age_bars=30,
                context_maximum_age_hours=24,
                entry=("IFVG inversion, deduplicated IFVG+block union"),
                entry_policies=("combined",),
                sweep_policies=("required pivot OR observed previous17NY trading day extreme",),
                stop=(
                    "known IFVG/block/sweep/origin union; optionally widen to completed6/12M5 "
                    "extremes; buffer max(tick,.05/.25/.5 originalATR)"
                ),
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
        name = (
            f"{config['regional_mode']} / buffer{config['buffer_atr']}ATR / "
            f"max{config['maximum_positions']} / {target}"
        )
        group = dict(
            id=stable_id("h1-continuity-stop-region-profile-v1", config),
            code=f"S{len(groups) + 1:02d}",
            name=name,
            rules=(
                f"H1 FVG {config['context_model']}; nguồn M5 {config['entry_policy']}; "
                f"sweep={config['sweep_policy']}; {target}. "
                "Entry open M5 sau xác nhận; SL ngoài union IFVG hoặc block/liquidity/origin. "
                f"SL={config['regional_mode']} +buffer{config['buffer_atr']}ATR; "
                f"Risk 1% equity gồm fill cost; BE={config['be_mode']} sau nến trước >1R. "
                f"Không partial/trailing/time exit; control/max{config['maximum_positions']}; "
                "reset $10000/floor $9000."
            ),
            accounts={},
        )
        selected = cache[config["geometry_key"]]
        for costs in COSTS:
            aid = stable_id("h1-continuity-stop-region-account-v1", config, costs)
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
                geometry_selection=geometry_manifest[config["geometry_key"]],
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
                    region=config["regional_mode"],
                    buffer_atr=config["buffer_atr"],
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
    print("DONE base-only H1 continuity stop-region study", flush=True)


if __name__ == "__main__":
    main()
