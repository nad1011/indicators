"""Finite base-cost S04 campaign/SL/coverage study; originals never overwritten."""

import csv
import gzip
import hashlib
import html
import json
import math
import statistics
from bisect import bisect_left
from dataclasses import replace
from pathlib import Path

from run_h1_continuity_stop_region_monthly import END, START, SWAP

from indicators.domain import canonical_json, json_safe
from indicators.h1_m5_margin_audit import correct
from indicators.monthly_reset import month_windows
from indicators.recent_input_quality import DATABASE, DATABASE_HASH, QUALITY_HASH, load_recent
from indicators.research import Costs
from indicators.research_search import CandleSeries
from indicators.s04 import configuration, sources
from indicators.s04_refinement import (
    CampaignLedger,
    broader_context,
    merge_extra,
    protect_setup,
    range_break_sources,
)
from indicators.s04_refinement_account import simulate

OUT = Path("reports/nas100/s04-refinement-20261009")
ORIGINAL = Path("reports/nas100/h1-continuity-stop-region-monthly/c7d7630ed44c574493e48e3d.json")
LABELS = {
    "S04": "S04 gốc",
    "R01": "Một lệnh/vùng",
    "R02": "Một lệnh/vùng + SL toàn nhịp sweep",
    "R03": "R02 + swing M5 đã xác nhận",
    "R04": "R03 + sweep phá range theo H1 FVG",
    "R05": "R04 + H1 phá swing khi thiếu H1 FVG",
}


def dump(path, value):
    path.write_text(canonical_json(value), encoding="utf-8")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def csv_file(path, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(json_safe(rows))


def month_account(setups, series, spec, costs, window, campaign):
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
        SWAP,
        start=window["start"],
        end=window["end"],
        initial_equity=10000,
        campaign=campaign,
        **{
            k: configuration()[k]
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


def summarize(profile, monthly, trade_rows):
    full = [m for m in monthly if not m["partial_month"]]
    trades = [t for t in trade_rows if not t["partial_month"]]
    closed = [t for t in trades if t["exit_time"] is not None]
    profits = [m["net_account_r"] for m in full]
    days = sum(m["observed_weekdays"] for m in full)
    empty = sum(m["zero_entry_days"] for m in full)
    return dict(
        profile=profile,
        label=LABELS[profile],
        full_months=len(full),
        mean_monthly_r=statistics.mean(profits),
        median_monthly_r=statistics.median(profits),
        monthly_std_r=statistics.pstdev(profits),
        worst_month_r=min(profits),
        positive_months=sum(x > 0 for x in profits),
        mean_monthly_entries=sum(m["entries"] for m in full) / len(full),
        closed_trades=len(closed),
        net_win_rate=sum(t["pnl_money"] > 1e-8 for t in closed) / len(closed),
        observed_weekdays=days,
        zero_entry_days=empty,
        active_day_fraction=(days - empty) / days,
        floor_breach_months=sum(m["floor_breach"] for m in full),
        risk_budget_violations=sum(m["risk_violations"] for m in full),
        repeated_region_violations=sum(m["campaign_violations"] for m in full),
        margin_breach_bars=sum(m["margin_breach_bars"] for m in full),
        quality_setup_exposed_trades=sum(t["quality_setup_flags"] > 0 for t in trades),
        quality_holding_exposed_trades=sum(t["quality_holding_flags"] > 0 for t in trades),
        losses_exceeding_budget=sum(
            t["pnl_money"] < -t["risk_budget_money"] - 1e-8 for t in closed
        ),
        yearly={
            year: dict(
                mean_monthly_r=statistics.mean(
                    m["net_account_r"] for m in full if m["month"].startswith(year)
                ),
                entries=sum(m["entries"] for m in full if m["month"].startswith(year)),
            )
            for year in ("2025", "2026")
        },
    )


def render_report(summary, monthly, trades, daily=(), weekly=(), decisions=()):
    rows = "".join(
        "<tr>"
        + "".join(
            f"<td>{html.escape(str(v))}</td>"
            for v in (
                r["profile"],
                r["label"],
                f"{r['mean_monthly_r']:.2f}",
                f"{r['median_monthly_r']:.2f}",
                f"{100 * r['net_win_rate']:.2f}%",
                f"{r['mean_monthly_entries']:.2f}",
                f"{r['positive_months']}/{r['full_months']}",
                r["zero_entry_days"],
                f"{r['monthly_std_r']:.2f}",
                r["floor_breach_months"],
                "Đối chứng"
                if r["profile"] == "S04"
                else "Đạt"
                if r["promotion_eligible"]
                else "Chưa đạt",
            )
        )
        + "</tr>"
        for r in summary["profiles"]
    )
    data = json.dumps(
        json_safe(
            dict(monthly=monthly, trades=trades, daily=daily, weekly=weekly, decisions=decisions)
        ),
        ensure_ascii=False,
    ).replace("<", "\\u003c")
    return (
        """<!doctype html><html lang="vi"><meta charset="utf-8"><title>S04 refinement</title>
<style>body{font:15px/1.6 system-ui;background:#111925;color:#dae3ef;margin:30px}
table{border-collapse:collapse;width:100%;font-size:13px}
td,th{border-bottom:1px solid #344154;padding:9px;text-align:right}
td:nth-child(2){text-align:left}select{padding:8px;background:#243246;color:white}
h1{font-size:24px}.muted{color:#a5b3c7}.scroll{overflow:auto}
tr:hover{background:#203047}a{color:#8abbec}</style>
<h1>S04: vùng trùng, SL và ngày thiếu entry</h1>
<p>Giữ S04 gốc nếu không có bộ đạt toàn bộ tiêu chí.
Phí cơ sở, risk1%, sàn90%, TP2,25R. Không stress profit.</p>
<p class="muted">21 tháng đủ 01/2025–09/2026; October2026 giữ riêng.
Lịch sử đã nghiên cứu nhiều lần, không có holdout mới.
M1 cùng provider không chứng nhận thị trường độc lập; giữ40M5/958H1 flags.
Ngày quan sát có cả lễ/phiên ngắn. Win ròng: PnL &gt;10⁻⁸ USD / lệnh đã đóng.</p>
<div class="scroll"><table><thead><tr><th>Bộ</th><th>Rule</th><th>R TB/tháng</th>
<th>Trung vị</th><th>Win ròng</th><th>Entry/tháng</th><th>Tháng dương</th>
<th>Ngày trống</th><th>Std R</th><th>Thủng sàn</th><th>Đủ tiêu chí</th>
</tr></thead><tbody>"""
        + rows
        + """</tbody></table></div>
<p>SL toàn nhịp dùng cực trị đã biết từ sweep tới close entry,
thêm swing chỉ sau xác nhận. Khóa vùng tồn tại sau exit;
H1 mới và sweep mới mới cho dùng lại vùng giá.
BộR05 thay giả thuyết H1, không phải S04 gốc.</p>
<h2>Tháng và từng lệnh</h2><select id="profile">"""
        + "".join(f"<option>{p}</option>" for p in LABELS)
        + """</select> <select id="month"><option value="">Tất cả tháng</option>"""
        + "".join(f"<option>{m}</option>" for m in sorted({r["month"] for r in monthly}))
        + """</select>
<p>Tải CSV: <a href="monthly.csv">tháng</a>, <a href="trades.csv">lệnh</a>,
<a href="daily.csv">ngày</a>, <a href="weekly.csv">tuần</a>,
<a href="decisions.csv">entry và từ chối</a>.
Tuần được chia theo tháng để đối soát đúng chu kỳ reset.</p>
<h3>Tháng</h3><div class="scroll"><table id="months"></table></div>
<h3>Từng lệnh</h3><div class="scroll"><table id="trades"></table></div>
<h3>Theo ngày</h3><div class="scroll"><table id="daily"></table></div>
<h3>Theo tuần trong tháng</h3><div class="scroll"><table id="weekly"></table></div>
<h3>Entry và từ chối</h3><div class="scroll"><table id="decisions"></table></div><script>
const data="""
        + data
        + """;const p=document.getElementById('profile'),m=document.getElementById('month');
const esc=v=>String(v??'—').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const labels={month:'Tháng',partial_month:'Tháng thiếu',entries:'Entry',
net_account_r:'R ròng',zero_entry_days:'Ngày trống',floor_breach:'Thủng sàn',
risk_violations:'Vi phạm risk',campaign_violations:'Lặp vùng theo rule mới',
margin_breach_bars:'Nến vượt margin',entry_time:'Giờ entry',direction:'Hướng',
source:'Nguồn',entry:'Entry',initial_stop:'SL gốc',final_stop:'SL sau quản lý',
target:'TP',exit_time:'Giờ thoát',exit_reason:'Lý do thoát',pnl_money:'PnL USD',
sweep_time:'Giờ sweep',setup_id:'Mã setup',planned_risk_money:'Risk USD',
quality_setup_flags:'Cờ dữ liệu setup',quality_holding_flags:'Cờ khi giữ lệnh',
date:'Ngày',week_start:'Đầu tuần',observed_weekdays:'Ngày quan sát',
decision_time:'Giờ đánh giá',allowed:'Nhận entry',reason:'Lý do',
original_account_decision:'Trong account journal'};
const shown=v=>typeof v==='boolean'?(v?'Có':'Không'):
typeof v==='number'&&!Number.isInteger(v)?v.toFixed(2):v;
function table(id,rows,cols){document.getElementById(id).innerHTML=
'<tr>'+cols.map(c=>'<th>'+esc(labels[c]??c)+'</th>').join('')+'</tr>'+
rows.map(r=>'<tr>'+cols.map(c=>'<td>'+esc(shown(r[c]))+'</td>').join('')+'</tr>').join('')}
function draw(){const filter=r=>r.profile===p.value&&(!m.value||r.month===m.value);
table('months',data.monthly.filter(filter),['month','partial_month','entries',
'net_account_r','zero_entry_days','floor_breach','risk_violations',
'campaign_violations','margin_breach_bars']);
table('trades',data.trades.filter(filter),['month','entry_time','direction','source',
'entry','initial_stop','final_stop','target','exit_time','exit_reason','pnl_money',
'sweep_time','setup_id','planned_risk_money','quality_setup_flags','quality_holding_flags']);
table('daily',data.daily.filter(filter),['date','entries','partial_month']);
table('weekly',data.weekly.filter(filter),['week_start','month','observed_weekdays',
'entries','zero_entry_days','partial_month']);
table('decisions',data.decisions.filter(filter),['decision_time','allowed','reason',
'original_account_decision','setup_id'])}p.onchange=m.onchange=draw;draw();</script></html>"""
    )


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / "summary.json").exists():
        raise ValueError("finished study cannot be overwritten")
    integrity = json.loads((OUT / "input-integrity.json").read_text())
    assert integrity["database_sha256"] == DATABASE_HASH
    assert json.loads((OUT / "native-resolution-recheck.json").read_text())["mismatches"] == []
    preserved = {
        str(p): digest(p)
        for p in (
            ORIGINAL,
            DATABASE,
            Path("src/indicators/s04.py"),
            Path("tradingview/s04_entry_planner.pine"),
            Path("src/indicators/recent_ict_capacity.py"),
        )
    }
    dump(
        OUT / "declaration.json",
        dict(
            profiles=LABELS,
            start=START,
            end=END,
            input_hash=DATABASE_HASH,
            quality_hash=QUALITY_HASH,
            risks=dict(risk_fraction=0.01, floor=9000, reset_equity=10000, max_positions=6),
            promotion=(
                "mean and win >= S04, positive months >= S04, median>=0, "
                "fewer empty days, no campaign/risk/floor violations"
            ),
            stress_run=False,
            original_files=preserved,
            no_untouched_holdout=True,
        ),
    )
    print("Load recent input and regenerate original S04 source", flush=True)
    bars, h1, spec, _, quality = load_recent()
    source = sources(bars, h1, spec)
    original = [s for s in source["setups"] if START <= s.inversion_time < END]
    geometry_root = Path("reports/nas100/h1-continuity-stop-region-source")
    record = json.loads((geometry_root / "geometry-manifest.json").read_text())["union_0.25"]
    assert digest(geometry_root / record["file"]) == record["sha256"]
    with gzip.open(geometry_root / record["file"], "rt", encoding="utf-8") as f:
        assert canonical_json(dict(setups=original)) == canonical_json(json.load(f))
    print(f"Original source exact: {len(original)} setups", flush=True)
    extra = range_break_sources(bars, source["contexts"], spec, source["daily"]["levels"])
    fallback_contexts = broader_context(h1, source["contexts"], spec)
    expanded = range_break_sources(bars, fallback_contexts, spec, source["daily"]["levels"])
    # Prefix equality verifies an earlier entry cannot change with future observations.
    prefix_checks = []
    for checkpoint in (len(bars) // 3, len(bars) // 2, len(bars) * 2 // 3):
        cutoff = bars[checkpoint].close_time
        prefix = range_break_sources(
            bars[: checkpoint + 1], fallback_contexts, spec, source["daily"]["levels"]
        )
        assert canonical_json(prefix) == canonical_json(
            [s for s in expanded if s.inversion_time <= cutoff]
        )
        prefix_checks.append(dict(cutoff=cutoff, setups=len(prefix), exact=True))
    dump(OUT / "prefix-checks.json", prefix_checks)
    profiles = dict(
        S04=original,
        R01=original,
        R02=[protect_setup(s, bars, spec, include_pivot=False) for s in original],
        R03=[protect_setup(s, bars, spec) for s in original],
        R04=[
            protect_setup(s, bars, spec)
            for s in merge_extra(original, extra)
            if START <= s.inversion_time < END
        ],
        R05=[
            protect_setup(s, bars, spec)
            for s in merge_extra(original, expanded)
            if START <= s.inversion_time < END
        ],
    )
    with gzip.open(OUT / "sources.json.gz", "wt", encoding="utf-8") as f:
        f.write(canonical_json(profiles))
    print("Declared sources: " + str({k: len(v) for k, v in profiles.items()}), flush=True)
    series = CandleSeries(bars)
    series.bars = [replace(b, spread=max(b.spread, math.ceil(1.52 / spec.point))) for b in bars]
    costs = Costs("the5ers_historical_spread", use_historical_spread=True)
    account = json.loads(ORIGINAL.read_text())
    with gzip.open(account["source"], "rt", encoding="utf-8") as f:
        archived = [json.loads(line) for line in f]
    all_months, all_trades, summaries = [], [], []
    for profile, setups in profiles.items():
        monthly, trades = [], []
        with gzip.open(OUT / f"{profile}-cycles.jsonl.gz", "wt", encoding="utf-8") as stream:
            for window, previous in zip(month_windows(START, END), archived, strict=True):
                result = month_account(setups, series, spec, costs, window, profile != "S04")
                ledger = CampaignLedger()
                violations = 0
                for t in result["trades"]:
                    end = t["exit_time"] or (
                        result["equity_book"][-1]["time"]
                        if result["equity_book"]
                        else window["end"]
                    )
                    t["minute_quality"] = quality.exposure(t["setup"], t["entry_time"], end)
                    if ledger.check(t["setup"]):
                        violations += 1
                    else:
                        ledger.consume(t["setup"])
                    trades.append(
                        dict(
                            profile=profile,
                            month=window["month"],
                            partial_month=window["partial_month"],
                            setup_id=t["setup"].setup_id,
                            source=t["setup"].details.get("source_kind", "IFVG"),
                            direction=t["setup"].direction,
                            entry_time=t["entry_time"],
                            entry=t["entry_price"],
                            initial_stop=t["initial_stop"],
                            final_stop=t["active_stop"],
                            target=t["initial_target"],
                            lots=t["lots"],
                            exit_time=t["exit_time"],
                            exit_reason=t["exit_reason"],
                            pnl_money=t.get("pnl_money", 0),
                            risk_budget_money=t["entry_risk_budget_money"],
                            planned_risk_money=t["planned_risk_money"],
                            sweep_time=t["setup"].details["sweep"]["known_at"],
                            quality_setup_flags=t["minute_quality"]["setup_m5_flags"]
                            + t["minute_quality"]["setup_h1_flags"],
                            quality_holding_flags=t["minute_quality"]["holding_m5_flags"],
                        )
                    )
                if profile == "S04":
                    assert canonical_json(dict(window=window, result=result)) == canonical_json(
                        previous
                    ), window
                daily = result["daily_counts"]
                monthly.append(
                    dict(
                        profile=profile,
                        month=window["month"],
                        partial_month=window["partial_month"],
                        entries=len(result["trades"]),
                        net_account_r=(result["equity"] - 10000) / 100,
                        ending_equity=result["equity"],
                        observed_weekdays=len(daily),
                        zero_entry_days=sum(n == 0 for n in daily.values()),
                        floor_breach=result["minimum_equity_bound"] < 9000 - 1e-8,
                        risk_violations=result["risk_budget_violations"],
                        campaign_violations=violations,
                        margin_breach_bars=result["margin_breach_bars"],
                    )
                )
                stream.write(canonical_json(dict(window=window, result=result)) + "\n")
                print(
                    f"{profile} {window['month']}: {len(result['trades'])} entries, "
                    f"{(result['equity'] - 10000) / 100:.2f}R",
                    flush=True,
                )
        summary = summarize(profile, monthly, trades)
        summaries.append(summary)
        all_months.extend(monthly)
        all_trades.extend(trades)
        csv_file(OUT / f"{profile}-months.csv", monthly)
        csv_file(OUT / f"{profile}-trades.csv", trades)
        print(json.dumps(json_safe(summary)), flush=True)
    baseline = summaries[0]
    for row in summaries:
        row["promotion_eligible"] = row["profile"] != "S04" and all(
            (
                row["mean_monthly_r"] >= baseline["mean_monthly_r"],
                row["net_win_rate"] >= baseline["net_win_rate"],
                row["median_monthly_r"] >= 0,
                row["positive_months"] >= baseline["positive_months"],
                row["zero_entry_days"] < baseline["zero_entry_days"],
                row["floor_breach_months"] == 0,
                row["risk_budget_violations"] == 0,
                row["repeated_region_violations"] == 0,
            )
        )
    eligible = [r for r in summaries if r["promotion_eligible"]]
    summary = dict(
        status="FINITE_S04_REFINEMENT_COMPLETE",
        profiles=summaries,
        selected=max(eligible, key=lambda r: r["mean_monthly_r"])["profile"] if eligible else "S04",
        original_source_exact=True,
        original_accounts_exact=True,
        input_quality=dict(M5=40, H1=958),
        no_untouched_holdout=True,
        original_files_preserved=all(digest(Path(p)) == h for p, h in preserved.items()),
    )
    assert summary["original_files_preserved"]
    dump(OUT / "summary.json", summary)
    csv_file(OUT / "monthly.csv", all_months)
    csv_file(OUT / "trades.csv", all_trades)
    (OUT / "report.html").write_text(
        render_report(summary, all_months, all_trades), encoding="utf-8"
    )
    dump(
        OUT / "manifest.json",
        dict(
            summary=summary,
            files={p.name: digest(p) for p in OUT.iterdir() if p.is_file()},
            implementation={
                str(p): digest(p)
                for p in (
                    Path(__file__),
                    Path("src/indicators/s04_refinement.py"),
                    Path("src/indicators/s04_refinement_account.py"),
                )
            },
        ),
    )
    print("DONE finite S04 refinement; selected " + summary["selected"], flush=True)


if __name__ == "__main__":
    main()
