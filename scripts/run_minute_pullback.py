"""Predeclared four pullback sources with original and native-resolution controls."""

import gzip
import json
import math
from bisect import bisect_left
from collections import defaultdict
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path

from run_structure_campaign import (
    END,
    ORIGINAL,
    START,
    SWAP,
    csv_file,
    digest,
    dump,
    month_account,
    render,
    save_source_evidence,
    summarize,
)

from indicators.domain import canonical_json
from indicators.minute_pullback import GapRule, gap_sources, load_minutes
from indicators.minute_pullback_account import simulate
from indicators.monthly_reset import month_windows
from indicators.new_zone_structure import annotate
from indicators.recent_input_quality import DATABASE, DATABASE_HASH, QUALITY_HASH, load_recent
from indicators.research import Costs
from indicators.research_search import CandleSeries
from indicators.s04 import sources
from indicators.s04_refinement import protect_setup
from indicators.structure_campaign import StructureCampaignLedger
from indicators.trend_structure import trend_timeline

OUT = Path("reports/nas100/minute-pullback-corrected-20261009")
LABELS = dict(
    S04="S04 gốc · M5",
    M01="S04 đối chứng · open M1",
    L01="IFVG/OB · hồi giữa vùng · SL toàn sweep",
    L02="FVG thuận H1 · hồi giữa gap",
    L03="FVG không lọc H1 · hồi giữa gap",
    L04="FVG thuận H1 · chỉ BUY · hồi giữa gap",
)


def snapshot():
    paths = {
        Path(__file__),
        Path("scripts/run_structure_campaign.py"),
        Path("scripts/run_s04_refinement.py"),
    }
    # Bind every imported indicator module, including unchanged cost/management helpers.
    paths.update(Path("src/indicators").glob("*.py"))
    implementation = {}
    for p in paths:
        relative = p.resolve().relative_to(Path.cwd().resolve())
        target = OUT / "implementation" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(p.read_bytes())
        implementation[str(relative)] = dict(snapshot=str(target), sha256=digest(target))
    dump(OUT / "implementation-snapshots.json", implementation)
    return implementation


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / "summary.json").exists():
        raise ValueError("completed study cannot be overwritten")
    assert (
        json.loads((OUT / "input-integrity.json").read_text())["database_sha256"] == DATABASE_HASH
    )
    native = Path("reports/nas100/s04-refinement-20261009/native-resolution-recheck.json")
    assert not json.loads(native.read_text())["mismatches"]
    preserved = {
        str(p): digest(p)
        for p in (
            DATABASE,
            ORIGINAL,
            Path("src/indicators/s04.py"),
            Path("tradingview/s04_entry_planner.pine"),
            Path("src/indicators/s04_refinement_account.py"),
        )
    }
    implementation = snapshot()
    dump(
        OUT / "declaration.json",
        dict(
            profiles=LABELS,
            start=START,
            end=END,
            input_hash=DATABASE_HASH,
            quality_hash=QUALITY_HASH,
            original_files=preserved,
            spec_hash=digest(Path("docs/superpowers/specs/2026-10-09-minute-pullback-design.md")),
            native_resolution_recheck=dict(path=str(native), sha256=digest(native)),
            independent_venue=False,
            stress_run=False,
            no_untouched_holdout=True,
            monthly_campaign_reset=True,
            h1_admission_at_source_close=True,
        ),
    )
    print("Load hash-bound recent M5/H1 and observed native M1", flush=True)
    bars, h1, spec, _, quality = load_recent()
    minutes, bindings = load_minutes(spec, START, END)
    dump(OUT / "native-bindings.json", bindings)
    original = sources(bars, h1, spec)
    save_source_evidence(OUT, original)
    base = [s for s in original["setups"] if START <= s.inversion_time < END]
    profiles = dict(S04=base, M01=base, L01=[])
    for s in base:
        child = annotate(protect_setup(s, bars, spec, include_pivot=False), bars, spec)
        child = replace(
            child,
            details=child.details | dict(pullback_price=(child.zone_low + child.zone_high) / 2),
        )
        profiles["L01"].append(child)
    contexts = trend_timeline(h1, spec)
    checks = []
    for name, rule in (
        ("L02", GapRule()),
        ("L03", GapRule("none")),
        ("L04", GapRule(long_only=True)),
    ):
        result = gap_sources(bars, contexts, spec, rule)
        full = result["setups"]
        dump(OUT / f"{name}-source-decisions.json", result["decisions"])
        for index in (len(bars) // 3, len(bars) * 2 // 3):
            cutoff = bars[index].close_time
            prefix = gap_sources(bars[: index + 1], contexts, spec, rule)["setups"]
            assert canonical_json(prefix) == canonical_json(
                [s for s in full if s.inversion_time <= cutoff]
            )
            checks.append(dict(profile=name, cutoff=cutoff, prefix_exact=True, count=len(prefix)))
        profiles[name] = [s for s in full if START <= s.inversion_time < END]
    for index in (len(bars) // 3, len(bars) * 2 // 3):
        cutoff = bars[index].close_time
        for s in profiles["L01"]:
            if s.inversion_time <= cutoff:
                assert annotate(s, bars[: index + 1], spec) == s
        checks.append(dict(profile="L01", cutoff=cutoff, prefix_exact=True))
    dump(OUT / "source-checks.json", checks)
    with gzip.open(OUT / "sources.json.gz", "wt", encoding="utf-8") as f:
        f.write(canonical_json(profiles))
    series = CandleSeries(bars)
    series.bars = [replace(b, spread=max(b.spread, math.ceil(1.52 / spec.point))) for b in bars]
    costs = Costs("the5ers_historical_spread", use_historical_spread=True)
    archive = json.loads(ORIGINAL.read_text())
    with gzip.open(archive["source"], "rt", encoding="utf-8") as f:
        baseline = [json.loads(line) for line in f]
    windows = month_windows(START, END)
    months, trades, daily, decisions, summaries = [], [], [], [], []
    for profile, candidates in profiles.items():
        pm, pt = [], []
        with gzip.open(OUT / f"{profile}-cycles.jsonl.gz", "wt", encoding="utf-8") as f:
            for window, previous in zip(windows, baseline, strict=True):
                if profile == "S04":
                    result = month_account(candidates, series, spec, costs, window, False)
                else:
                    left = bisect_left(minutes, window["start"], key=lambda b: b.open_time)
                    right = bisect_left(minutes, window["end"], key=lambda b: b.open_time)
                    selected = [
                        s for s in candidates if window["start"] <= s.inversion_time < window["end"]
                    ]
                    result = simulate(
                        selected,
                        minutes[left:right],
                        series,
                        spec,
                        costs,
                        SWAP,
                        start=window["start"],
                        end=window["end"],
                        mode="market" if profile == "M01" else "pullback",
                        campaign=profile != "M01",
                    )
                ledger, violations = StructureCampaignLedger(), 0
                for t in result["trades"]:
                    holding_end = t["exit_time"] or result["equity_book"][-1]["time"]
                    t["minute_quality"] = quality.exposure(t["setup"], t["entry_time"], holding_end)
                    if profile.startswith("L"):
                        violations += bool(ledger.check(t["setup"]))
                        earlier_live = [
                            p
                            for p in result["trades"]
                            if p["entry_time"] < t["entry_time"]
                            and (p["exit_time"] is None or p["exit_time"] > t["entry_time"])
                        ]
                        violations += bool(ledger.check_live(t["setup"], earlier_live))
                        ledger.consume(t["setup"], entered_at=t["entry_time"])
                    assert abs(t["entry_risk_budget_money"] - t["entry_equity"] * 0.01) < 1e-8
                    assert t["planned_risk_money"] <= t["entry_risk_budget_money"] + 1e-8
                    d = t["setup"].details
                    pt.append(
                        dict(
                            profile=profile,
                            month=window["month"],
                            partial_month=window["partial_month"],
                            setup_id=t["setup"].setup_id,
                            source=d.get("source_kind", "IFVG"),
                            direction=t["setup"].direction,
                            source_close=t["setup"].inversion_time,
                            entry_time=t["entry_time"],
                            entry=t["entry_price"],
                            initial_stop=t["initial_stop"],
                            final_stop=t["active_stop"],
                            target=t["initial_target"],
                            lots=t["lots"],
                            exit_time=t["exit_time"],
                            exit_reason=t["exit_reason"],
                            pnl_money=t.get("pnl_money"),
                            risk_budget_money=t["entry_risk_budget_money"],
                            planned_risk_money=t["planned_risk_money"],
                            structure_id=(d.get("m5_structure") or {}).get("id"),
                            quality_setup_flags=t["minute_quality"]["setup_m5_flags"]
                            + t["minute_quality"]["setup_h1_flags"],
                            quality_holding_flags=t["minute_quality"]["holding_m5_flags"],
                        )
                    )
                if profile == "S04":
                    assert canonical_json(dict(window=window, result=result)) == canonical_json(
                        previous
                    )
                assert sum(result["daily_counts"].values()) == len(result["trades"])
                assert (
                    abs(
                        10000
                        + sum(t.get("pnl_money", 0) for t in result["trades"])
                        - result["balance"]
                    )
                    < 1e-7
                )
                pm.append(
                    dict(
                        profile=profile,
                        month=window["month"],
                        partial_month=window["partial_month"],
                        entries=len(result["trades"]),
                        net_account_r=(result["equity"] - 10000) / 100,
                        ending_equity=result["equity"],
                        observed_weekdays=len(result["daily_counts"]),
                        zero_entry_days=sum(n == 0 for n in result["daily_counts"].values()),
                        floor_breach=result["minimum_equity_bound"] < 9000 - 1e-8,
                        risk_violations=result["risk_budget_violations"],
                        campaign_violations=violations,
                        margin_breach_bars=result["margin_breach_bars"],
                    )
                )
                daily.extend(
                    dict(
                        profile=profile,
                        month=window["month"],
                        date=day,
                        entries=n,
                        partial_month=window["partial_month"],
                    )
                    for day, n in result["daily_counts"].items()
                )
                seen = set()
                for d in result["entry_decisions"]:
                    seen.add(d["setup_id"])
                    decisions.append(
                        dict(
                            profile=profile,
                            month=window["month"],
                            setup_id=d["setup_id"],
                            decision_time=d["decision_time"],
                            allowed=d["allowed"],
                            reason=d["reason"] or "accepted",
                        )
                    )
                if profile == "S04":
                    for s in candidates:
                        if (
                            window["start"] <= s.inversion_time < window["end"]
                            and s.setup_id not in seen
                        ):
                            decisions.append(
                                dict(
                                    profile=profile,
                                    month=window["month"],
                                    setup_id=s.setup_id,
                                    decision_time=s.inversion_time,
                                    allowed=False,
                                    reason="no_contiguous_next_open",
                                )
                            )
                f.write(canonical_json(dict(window=window, result=result)) + "\n")
                print(
                    f"{profile} {window['month']}: {len(result['trades'])} entries, "
                    f"{(result['equity'] - 10000) / 100:.2f}R",
                    flush=True,
                )
        row = summarize("S04", pm, pt) | dict(profile=profile, label=LABELS[profile])
        summaries.append(row)
        months.extend(pm)
        trades.extend(pt)
    controls = summaries[:2]
    for r in summaries:
        r["promotion_eligible"] = r["profile"].startswith("L") and all(
            (
                r["mean_monthly_r"] >= max(c["mean_monthly_r"] for c in controls),
                r["net_win_rate"] >= max(c["net_win_rate"] for c in controls),
                r["median_monthly_r"] >= 0,
                r["positive_months"] >= max(c["positive_months"] for c in controls),
                r["monthly_std_r"] < summaries[0]["monthly_std_r"],
                r["zero_entry_days"] < summaries[0]["zero_entry_days"],
                r["floor_breach_months"]
                == r["risk_budget_violations"]
                == r["repeated_region_violations"]
                == 0,
            )
        )
    eligible = [r for r in summaries if r["promotion_eligible"]]
    summary = dict(
        status="CANDIDATE_REQUIRES_REVIEW"
        if eligible
        else "RESEARCH_BATCH_COMPLETE_GOAL_CONTINUES",
        profiles=summaries,
        selected=max(eligible, key=lambda r: r["mean_monthly_r"])["profile"] if eligible else "S04",
        original_accounts_exact=True,
        no_untouched_holdout=True,
        input_quality=dict(M5=40, H1=958),
        native_minutes=len(minutes),
        native_files_hash_checked=len(bindings),
        original_files_preserved=all(digest(Path(p)) == h for p, h in preserved.items()),
    )
    grouped = defaultdict(list)
    for d in daily:
        day = date.fromisoformat(d["date"])
        grouped[
            (d["profile"], d["month"], (day - timedelta(days=day.weekday())).isoformat())
        ].append(d)
    weekly = [
        dict(
            profile=p,
            month=m,
            week_start=w,
            entries=sum(d["entries"] for d in ds),
            zero_entry_days=sum(d["entries"] == 0 for d in ds),
            observed_weekdays=len(ds),
            partial_month=ds[0]["partial_month"],
        )
        for (p, m, w), ds in grouped.items()
    ]
    for name, rows in (
        ("monthly", months),
        ("trades", trades),
        ("daily", daily),
        ("weekly", weekly),
        ("decisions", decisions),
    ):
        csv_file(OUT / f"{name}.csv", rows)
    assert summary["original_files_preserved"]
    dump(OUT / "summary.json", summary)
    page = render(summary, months, trades, daily, weekly, decisions, LABELS)
    page = page.replace("Cấu trúc mới và retest", "Entry hồi vùng tại open M1")
    page = page.replace(
        "Một lệnh mỗi vùng: cấu trúc M5 mới và retest", "Entry hồi vùng tại open M1"
    )
    page = page.replace(
        "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
        "và hai pivot hình thành sau entry trước.",
        "Các bộ L khóa vùng sau thoát; cả hai cực trị cấu trúc mới phải hình thành "
        "sau entry thực tế trước. Chạm bằng râu M1 không tạo entry; chỉ vào market "
        "tại open có giá thực thi hồi về giữa vùng. M01 dùng nguồn S04 và khớp M1 "
        "để tách ảnh hưởng độ phân giải. H1 được lọc khi nguồn xác nhận. "
        "Khóa vùng reset theo chu kỳ nghiên cứu tháng. Pending hết hạn sau 30 phút; "
        "thiếu phút hủy pending.",
    )
    page = page.replace("r.profile==='S04'", "['S04','M01'].includes(r.profile)")
    (OUT / "report.html").write_text(page, encoding="utf-8")
    dump(
        OUT / "manifest.json",
        dict(
            files={
                str(p.relative_to(OUT)): digest(p)
                for p in OUT.rglob("*")
                if p.is_file() and p.name != "manifest.json"
            },
            implementation_snapshots=implementation,
        ),
    )
    print(canonical_json(summary), flush=True)


if __name__ == "__main__":
    main()
