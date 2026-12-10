"""Declared completed H1 extreme reclaim monthly comparison."""

import gzip
import hashlib
import itertools
import json
import math
import shutil
from bisect import bisect_left
from collections import Counter
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

from build_trade_journal_report import csv_file
from run_breaker_monthly import configurations as prior_configurations
from run_breaker_monthly import cycle_journal as archived_cycle_journal
from run_continuity_reclaim_monthly import report_html as original_report_html
from run_h1_m5_capacity import END, SOURCE_HASH, START, load, write
from run_h1_m5_daily_three_search import COSTS, SWAP, restore
from run_h1_session_continuity_study import summarize

from indicators.breaker import BreakerRule
from indicators.breaker import regionalize as archived_regionalize
from indicators.breaker_execution_priority import prioritize
from indicators.continuity_reclaim import month_statistics
from indicators.domain import Setup, canonical_json, stable_id
from indicators.h1_extreme_reclaim import ExtremeRule, entry_reason, scan
from indicators.h1_extreme_trade_journal import cycle_journal as original_cycle_journal
from indicators.h1_m5_margin_audit import correct
from indicators.ict_pattern_journal import regionalize
from indicators.monthly_consistency import consistency
from indicators.monthly_reset import month_windows
from indicators.physical_priority_account import simulate
from indicators.regional_stop import RegionalRule, transform
from indicators.research_search import CandleSeries

OUT = Path("reports/nas100/h1-extreme-monthly")
FROZEN = Path("reports/nas100/breaker-confirmation-monthly")
SOURCE = Path("reports/nas100/h1-session-continuity/continuity-signals.json.gz")
DATABASE = Path("data/processed/nas100-five-year.sqlite")


def verify_frozen_sources(root, database_sha256):
    manifest_path = root / "source-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    proof = json.loads((root / "independent-source-review.json").read_text(encoding="utf-8"))
    if hashlib.sha256(manifest_path.read_bytes()).hexdigest() != proof["source_manifest_sha256"]:
        raise ValueError("reviewed source manifest mismatch")
    if database_sha256 != proof["database_sha256"]:
        raise ValueError("reviewed database mismatch")
    if set(manifest) != set(proof["verified_sources"]):
        raise ValueError("reviewed source membership mismatch")
    hashes = {manifest_path.as_posix(): hashlib.sha256(manifest_path.read_bytes()).hexdigest()}
    for key, record in manifest.items():
        path = root / record["file"]
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != record["sha256"] or digest != proof["verified_sources"][key]["sha256"]:
            raise ValueError("reviewed source hash mismatch")
        hashes[path.as_posix()] = digest
    audits = {}
    for name in ("source_evidence_audit.json", "independent-source-review.json"):
        path = root / name
        if json.loads(path.read_text(encoding="utf-8"))["status"] != "PASS":
            raise ValueError("source audit did not pass")
        audits[path.as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes, audits


def frozen_source(key):
    manifest = json.loads((FROZEN / "source-manifest.json").read_text(encoding="utf-8"))
    record = manifest[key]
    path = FROZEN / record["file"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
        raise ValueError("frozen source hash mismatch")
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        saved = restore(json.load(stream))
    parents = []
    for raw in saved["setups"]:
        ev = raw["details"]["breaker"]
        ev["rule"] = BreakerRule(**ev["rule"])
        parents.append(Setup(**raw))
    saved["setups"] = parents
    return saved


def report_html():
    supplement = Path("src/indicators/ui/monthly_consistency.js").read_text(encoding="utf-8")
    return original_report_html().replace("</body>", f"<script>{supplement}</script></body>")


def configurations():
    controls = prior_configurations()[4:6]
    return controls + [
        controls[0]
        | dict(
            source=f"h1extreme_{span}_{confirmation}",
            entry_policy=f"h1extreme_{span}_{confirmation}",
            pattern_rule=ExtremeRule(span, confirmation),
            regional_mode="sweep",
            support_mode=support,
        )
        for span, confirmation, support in itertools.product(
            (1, 3, 6), ("reclaim", "breakout"), ("none", "breakout")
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
    selected = [p for p in setups if window["start"] <= p.inversion_time < window["end"]]
    result = simulate(
        selected,
        view,
        spec,
        costs,
        swap,
        start=window["start"],
        end=window["end"],
        initial_equity=10000,
        minimum_extension_r=config["minimum_extension_r"],
        be_mode=config["be_mode"],
        addition_policy=config["addition_policy"],
        **{
            k: config[k]
            for k in ("target_r", "stop_mode", "maximum_positions", "support_mode", "trailing")
        },
    )
    return correct(result, view, spec)


def cycle_journal(result, config, window):
    month, public = (
        original_cycle_journal(result, config, window)
        if config["source"].startswith("h1extreme_")
        else archived_cycle_journal(result, config, window)
    )
    if config["source"].startswith("h1extreme_"):
        for raw, trade in zip(result["trades"], public, strict=True):
            trade["entry_reason"] = entry_reason(raw["setup"], raw["entry_price"])
    return month, public


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / "declaration.json").exists():
        raise ValueError("declared run cannot be overwritten")
    windows, configs = month_windows(START, END), configurations()
    paths = [
        Path(__file__),
        *[
            Path(f"scripts/{name}.py")
            for name in (
                "run_breaker_monthly",
                "run_breaker_confirmation_monthly",
                "run_breaker_priority_monthly",
                "run_earned_target_monthly",
                "run_local_invalidation_monthly",
                "run_ict_sweep_fvg_monthly",
                "run_fvg_continuation_monthly",
                "run_h1_motion_monthly",
                "build_trade_journal_report",
                "run_h1_session_continuity_study",
                "run_continuity_reclaim_monthly",
                "run_monthly_reset_journal",
                "run_h1_m5_capacity",
                "run_h1_m5_daily_three_search",
            )
        ],
        *[
            Path(f"src/indicators/{name}.py")
            for name in (
                "pre_entry_sweep",
                "ict_sweep_fvg",
                "fvg_continuation",
                "liquidity_reclaim",
                "breaker",
                "breaker_confirmation",
                "h1_extreme_reclaim",
                "h1_extreme_trade_journal",
                "breaker_execution_priority",
                "physical_priority_account",
                "order_block",
                "h1_motion",
                "regional_stop",
                "liquidity_trade_journal",
                "breaker_trade_journal",
                "breaker_confirmation_trade_journal",
                "ict_pattern_journal",
                "local_invalidation",
                "monthly_consistency",
                "selective_be_account",
                "protected_additions_account",
                "protected_additions",
                "selective_be_management",
                "h1_session_continuity",
                "continuity_reclaim",
                "earned_account",
                "earned_management",
                "h1_m5_reclaim_confirmation",
                "h1_m5_limit_entry",
                "h1_m5_management",
                "h1_m5_margin_audit",
                "regional_account",
                "regional_stop",
                "trade_journal_report",
                "monthly_reset",
                "research_search",
                "research",
                "domain",
                "calendar",
            )
        ],
        Path("src/indicators/ui/trade_journal.html"),
        Path("src/indicators/ui/monthly_distribution.js"),
        Path("src/indicators/ui/monthly_consistency.js"),
    ]
    hashes = {p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    source_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    frozen_manifest = json.loads((FROZEN / "source-manifest.json").read_text(encoding="utf-8"))
    frozen_hashes, reused_audits = verify_frozen_sources(FROZEN, SOURCE_HASH)
    write(
        OUT / "declaration.json",
        dict(
            created_at=datetime.now(UTC),
            database_sha256=SOURCE_HASH,
            signal_source_sha256={SOURCE.as_posix(): source_hash} | frozen_hashes,
            reused_source_audits=reused_audits,
            code_sha256=hashes,
            configurations=configs,
            account_count=len(configs) * len(COSTS),
            windows=windows,
            cost_levels=COSTS,
            swap_proxy=SWAP,
            spread_floor_points=1.52,
            initial_equity=10000,
            floor=9000,
            sizing="1% entry equity for SL and modeled fill fees; no future financing reserve",
            selection=(
                "controls original near breaker; H1 extreme over1/3/6completed contiguous bars; "
                "M5 directional supporting-half reclaim or later displacement; sweep SL"
            ),
            same_clock_order=(
                "(inversion_time, execution_priority); physical source extreme/sweep/confirmation "
                "clock independent of rule; original near breaker priority for controls"
            ),
            research_sources=json.loads(
                Path("reports/nas100/session-liquidity-research/sources.json").read_text(
                    encoding="utf-8"
                )
            ),
            scanner_review=json.loads(
                Path("reports/nas100/session-liquidity-research/scanner_review.json").read_text(
                    encoding="utf-8"
                )
            ),
            hypothesis=(
                "Sweeps of completed H1 extremes with M5 recovery may improve "
                "positive month-to-month consistency across volatility regimes"
            ),
            threshold_arithmetic=(
                "exact Decimal sweep/body/tick thresholds; frozen sweep priorATR14; "
                "archived buffer and account arithmetic retained"
            ),
            open_end_policy="mark_to_market_no_carry_no_fake_exit",
            objective="actual net win rate and consistent positive monthly profits",
            quantiles="linear interpolation at (n-1)*p; population std; equal month weights",
            limitations=[
                "Reused exploratory history; no unused holdout or fitted tiers",
                "1.52-point floor sensitivity assumption, not verified historical broker spread",
                "Gap/financing losses may exceed risk/floor; no loss clipping",
                "Observed NY weekdays including zero and deficient days",
                "Commission zero and swap/margin proxies unvalidated live",
            ],
        ),
    )
    bars, h1, spec = load(DATABASE)
    series = CandleSeries(bars)
    series.bars = [replace(b, spread=max(b.spread, math.ceil(1.52 / spec.point))) for b in bars]
    with gzip.open(SOURCE, "rt", encoding="utf-8") as stream:
        contexts = restore(json.load(stream))["context_events"]
    control_path = OUT / SOURCE.name
    shutil.copyfile(SOURCE, control_path)
    control_key = configs[0]["entry_policy"]
    control_source = frozen_source(control_key)
    source_hashes = {control_key: control_source}
    cache, geometry_files, region_skips = {}, {}, []
    decision_files = {}
    scans = [(control_key, control_source)] + [
        (f"h1extreme_{rule.h1_bars}_{rule.confirmation}", scan(bars, h1, contexts, spec, rule))
        for rule in dict.fromkeys(c["pattern_rule"] for c in configs[2:])
    ]
    for key, scanned in scans:
        path = OUT / f"{key}-signals.json.gz"
        if key == control_key:
            shutil.copyfile(FROZEN / frozen_manifest[key]["file"], path)
        else:
            with gzip.open(path, "wt", encoding="utf-8") as stream:
                stream.write(canonical_json(scanned))
        decision_files[key] = dict(
            file=path.name,
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            setups=len(scanned["setups"]),
            decisions=len(scanned["decisions"]),
        )
        source_hashes[key] = scanned
        print(f"SOURCE {key}: {len(scanned['setups'])} setups", flush=True)
    for cfg in configs[::2]:
        region = cfg["regional_mode"]
        key = f"{cfg['entry_policy']}-{region}"
        if key in cache:
            continue
        selected, records = [], []
        candidates = [
            (
                p,
                True,
                "breaker_reclaimed",
            )
            for p in source_hashes[cfg["entry_policy"]]["setups"]
            if START <= p.inversion_time < END
        ]
        for parent, allowed, reason in candidates:
            record = dict(
                parent_setup_id=parent.setup_id,
                decision_time=parent.inversion_time,
                region=region,
                allowed=False,
                reason=reason,
                evidence=None,
            )
            if allowed:
                try:
                    child = (
                        regionalize(parent, bars, spec, region)
                        if cfg["source"].startswith("h1extreme_")
                        else archived_regionalize(parent, bars, spec, region)
                        if region in ("block", "origin")
                        else transform(parent, bars, spec, RegionalRule("swing", 6, 0.05))
                    )
                    child = child if cfg["source"].startswith("h1extreme_") else prioritize(child)
                    selected.append(child)
                    record.update(
                        allowed=True,
                        reason="invalidation_qualified",
                        child_setup_id=child.setup_id,
                        evidence=child.details["regional_evidence"],
                        execution_priority=child.details["execution_priority"],
                    )
                except ValueError as exc:
                    record["reason"] = str(exc)
                    region_skips.append(dict(region=region, id=parent.setup_id, reason=str(exc)))
            records.append(record)
        path = OUT / f"{key}-geometry.jsonl.gz"
        with gzip.open(path, "wt", encoding="utf-8") as stream:
            for record in records:
                stream.write(canonical_json(record) + "\n")
        cache[key] = selected
        geometry_files[key] = dict(
            file=path.name,
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            selected=len(selected),
            reasons=dict(Counter(r["reason"] for r in records)),
        )
    write(OUT / "source-manifest.json", decision_files)
    write(OUT / "regional-skips.json", region_skips)
    write(OUT / "geometry-manifest.json", geometry_files)
    groups, rows = [], []
    for cfg in configs:
        ident = stable_id("h1-extreme-monthly-v1", cfg)
        support = (
            "TP cố định2.25R"
            if cfg["support_mode"] == "none"
            else "TP4R sau >1R + breakout"
            if cfg["support_mode"] == "breakout"
            else "TP4R sau >1R + support; trailing khóa >2R"
        )
        ordinary = cfg["source"].startswith("h1extreme_")
        name = (
            f"{cfg['entry_policy']} / SL {cfg['regional_mode']} / {support}"
            if ordinary
            else f"Breaker original origin control / {support}"
        )
        capacity_rule = (
            "Chỉ thêm cùng hướng khi mọi lệnh cùng hướng có SL bảo vệ net ≥0 tại open,"
            " sau phí/swap đã biết."
        )
        be_rule = "chỉ sweep/rejection liquidity"
        group = dict(
            id=ident,
            code=f"E{len(groups) + 1:02d}",
            name=name,
            rules=(
                (
                    "M5 quét extreme H1 đã hoàn tất trước open; "
                    "directional supporting-half reclaim "
                    "hoặc displacement sau sweep; mỗi extreme chỉ dùng một lần. "
                    "H1 cùng hướng tại entry; SL ngoài toàn vùng sweep với frozen priorATR. "
                    if ordinary
                    else "Đối chứng breaker near/origin Q05/Q06 đã kiểm thử. "
                )
                + f"Entry ở open M5 kế tiếp; SL ngoài vùng {cfg['regional_mode']}+.05ATR; "
                + support
                + ". "
                + capacity_rule
                + " Risk1% equity gồm SL/phí khớp; BE sau nến trước >1R rồi liquidity rejection. "
                "Không chốt một phần/hạn giữ lệnh; tối đa3vị thế. "
                "Reset tháng10,000USD/sàn9,000USD gồm floating; spreadfloor1.52điểm là giả định."
            ),
            accounts={},
        )
        for costs in COSTS:
            aid = stable_id("h1-extreme-account-v1", cfg, costs)
            months, trades, daily = [], [], {}
            raw_path = OUT / f"{aid}-cycles.jsonl.gz"
            with gzip.open(raw_path, "wt", encoding="utf-8") as stream:
                for window in windows:
                    result = monthly_account(
                        cache[f"{cfg['entry_policy']}-{cfg['regional_mode']}"],
                        series,
                        spec,
                        costs,
                        window,
                        cfg,
                    )
                    month, public = cycle_journal(result, cfg, window)
                    for raw, trade in zip(result["trades"], public, strict=True):
                        if cfg["addition_policy"] != "control":
                            admission = raw["addition_admission"]
                            assert admission["allowed"]
                            trade["entry_reason"] += " " + capacity_rule
                            trade["entry_reason"] += (
                                f" Khi entry có {len(admission['live_evidence'])} vị thế liên quan "
                                "được kiểm tra; điều kiện capacity mới đã đạt."
                            )
                        for update, note in zip(
                            raw["management_updates"],
                            trade["management"],
                            strict=True,
                        ):
                            ev = update["evidence"]
                            if update["kind"] == "breakeven_stop" and cfg["be_mode"] != "either":
                                note["note"] += f" BE profile: {be_rule}."
                            if "minimum_extension_r" in ev:
                                note["note"] += (
                                    f" Nến đóng đạt {ev['extension_close_r']:.3f}R gross."
                                )
                    months.append(month)
                    trades.extend(public)
                    daily.update(result["daily_counts"])
                    stream.write(canonical_json(dict(window=window, result=result)) + "\n")
            summary = (
                summarize(months, trades, daily)
                | month_statistics(months)
                | consistency(months, trades)
            )
            data = dict(
                account_id=aid,
                account_mode="monthly_reset",
                strategy=name,
                config=cfg,
                cost=costs.name,
                currency="USD",
                timezone="America/New_York",
                months=months,
                trades=trades,
                summary=summary,
                source=raw_path.as_posix(),
                source_sha256=hashlib.sha256(raw_path.read_bytes()).hexdigest(),
                selection=decision_files[cfg["entry_policy"]],
                geometry_selection=geometry_files[f"{cfg['entry_policy']}-{cfg['regional_mode']}"],
            )
            write(OUT / f"{aid}.json", data)
            csv_file(
                OUT / f"{aid}-months.csv", months, [k for k in months[0] if k != "entry_rejections"]
            )
            csv_file(
                OUT / f"{aid}-trades.csv",
                trades,
                [k for k in trades[0] if k not in ("management", "regional_evidence")]
                if trades
                else ["cycle_month", "id", "profit_money"],
            )
            group["accounts"][costs.name] = dict(
                id=aid,
                file=f"{aid}.json",
                monthly_csv=f"{aid}-months.csv",
                trade_csv=f"{aid}-trades.csv",
                summary=summary,
            )
            rows.append(
                dict(code=group["code"], id=aid, config=cfg, cost=costs.name, summary=summary)
            )
            write(OUT / "progress.json", dict(completed=len(rows), accounts=28, latest=rows[-1]))
            print(
                f"{len(rows)}/28 {group['code']}/{costs.name}: {len(trades)} entries; "
                f"mean {summary['average_monthly_r']:+.3f}R; "
                f"median {summary['median_monthly_r']:+.3f}R; "
                f"days>=3 {summary['fraction_days_at_least_three']:.1%}; "
                f"floor breaches {summary['floor_breach_months']}",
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
            strategy_count=14,
            accounts=28,
        ),
    )
    write(OUT / "scoreboard.json", dict(rows=rows))
    (OUT / "report.html").write_text(report_html(), encoding="utf-8")
    write(
        OUT / "manifest.json",
        dict(
            run_id="nas100-h1-extreme-monthly-2026-10-08",
            created_at=datetime.now(UTC),
            start=START,
            end=END,
            account_mode="monthly_reset",
            configurations=14,
            accounts=28,
            performance_status="research_comparison_not_viable_claim",
        ),
    )
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items())
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == source_hash
    assert hashlib.sha256(DATABASE.read_bytes()).hexdigest() == SOURCE_HASH
    for path, digest in (frozen_hashes | reused_audits).items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest
    print("DONE H1 extreme monthly study", flush=True)


if __name__ == "__main__":
    main()
