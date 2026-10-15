"""Predeclared structure campaign and retest study, base costs only."""

import gzip
import html
import json
import math
from bisect import bisect_left
from collections import Counter, defaultdict
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path

from run_h1_continuity_stop_region_monthly import END, START, SWAP
from run_s04_refinement import ORIGINAL, csv_file, digest, dump, summarize

from indicators.breakout_retest import RetestRule, scan
from indicators.domain import canonical_json, json_safe
from indicators.h1_m5_margin_audit import correct
from indicators.monthly_reset import month_windows
from indicators.recent_input_quality import DATABASE, DATABASE_HASH, QUALITY_HASH, load_recent
from indicators.research import Costs
from indicators.research_search import CandleSeries
from indicators.s04 import configuration, sources
from indicators.s04_refinement import protect_setup
from indicators.structure_campaign import (
    StructureCampaignLedger,
    annotate,
    merge_dispositions,
    prepare_retest,
    structure_events,
)
from indicators.structure_campaign_account import simulate

OUT = Path("reports/nas100/structure-campaign-20261009")
LABELS = dict(
    S04="S04 gốc",
    N01="S04 + cấu trúc M5 mới + SL toàn nhịp",
    N02="N01 + retest range 6",
    N03="N01 + held retest range 12",
    N04="Retest range 6 riêng",
)


def month_account(
    setups, series, spec, costs, window, campaign, *, account_function=simulate, target_r=2.25
):
    left = max(0, bisect_left(series.bars, window["start"], key=lambda b: b.open_time) - 12)
    right = bisect_left(series.bars, window["end"], key=lambda b: b.open_time)
    while right > left and series.bars[right - 1].close_time > window["end"]:
        right -= 1
    view = CandleSeries([])
    view.bars, view.unresolved, view.schedules = (
        series.bars[left:right],
        series.unresolved[left:right],
        series.schedules[left:right],
    )
    view.by_close = {b.close_time: i for i, b in enumerate(view.bars)}
    selected = [s for s in setups if window["start"] <= s.inversion_time < window["end"]]
    config = configuration()
    result = account_function(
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
            k: config[k]
            for k in (
                "stop_mode",
                "maximum_positions",
                "support_mode",
                "trailing",
                "minimum_extension_r",
                "be_mode",
                "addition_policy",
            )
        },
        target_r=target_r,
    )
    return correct(result, view, spec)


def render(summary, months, trades, daily, weekly, decisions, labels=LABELS):
    data = json.dumps(
        json_safe(
            dict(monthly=months, trades=trades, daily=daily, weekly=weekly, decisions=decisions)
        ),
        ensure_ascii=False,
    ).replace("<", "\\u003c")
    rows = "".join(
        "<tr>"
        + "".join(
            f"<td>{html.escape(str(v))}</td>"
            for v in (
                p["profile"],
                p["label"],
                f"{p['mean_monthly_r']:.2f}",
                f"{p['net_win_rate'] * 100:.2f}%",
                f"{p['mean_monthly_entries']:.2f}",
                p["positive_months"],
                p["zero_entry_days"],
                f"{p['monthly_std_r']:.2f}",
                "Đạt" if p["promotion_eligible"] else "Chưa đạt",
            )
        )
        + "</tr>"
        for p in summary["profiles"]
    )
    return (
        """<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Cấu trúc mới và retest</title>
<style>body{font:15px/1.5 system-ui;background:#f5f7fa;color:#243246;margin:24px}
table{border-collapse:collapse;font-size:13px;width:100%;background:white}
td,th{padding:8px;border-bottom:1px solid #ccd4dd;text-align:left}
.scroll{overflow:auto}select{padding:8px}a{color:#165796}h1{font-size:24px}</style>
<h1>Một lệnh mỗi vùng: cấu trúc M5 mới và retest</h1>
<p>21 tháng đủ 01/2025–09/2026; tháng 10 thiếu giữ riêng. Phí cơ sở, risk 1%, sàn 90%, TP 2,25R.
Lịch sử đã nghiên cứu nhiều lần; không có holdout mới. Giữ 40 M5/958 H1 cờ thiếu phút.
Đối chiếu M1 cùng nhà cung cấp không xác minh giá thị trường độc lập.</p>
<p>Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận
và hai pivot hình thành sau entry trước.
Vùng còn lệnh đang chạy luôn bị khóa. SL bao toàn nhịp đã biết, buffer 0,25 ATR gốc.</p>
<div class="scroll"><table><tr><th>Bộ</th><th>Quy tắc</th><th>R/tháng</th><th>Win ròng</th>
<th>Entry/tháng</th><th>Tháng dương /21</th><th>Ngày trống /455</th><th>Std R</th>
<th>Đủ tiêu chí</th></tr>"""
        + rows
        + """</table></div>
<p>Win ròng dùng PnL &gt;10⁻⁸ USD trên lệnh đã đóng. Ngày trống gồm ngày lễ/phiên ngắn có dữ liệu.
Các bộ dùng chung cơ hội; không cộng lợi nhuận giữa các bộ.</p>
<select id="profile">"""
        + "".join(f"<option>{k}</option>" for k in labels)
        + """</select>
<select id="month"><option value="">Tất cả tháng</option>"""
        + "".join(f"<option>{m}</option>" for m in sorted({r["month"] for r in months}))
        + """</select>
<p>Tải CSV: <a href="monthly.csv">tháng</a>, <a href="trades.csv">lệnh</a>,
<a href="daily.csv">ngày</a>,
<a href="weekly.csv">tuần</a>, <a href="decisions.csv">entry/từ chối</a>.</p>
<div id="tables"></div><script>const data="""
        + data
        + """;
const p=document.getElementById('profile'),m=document.getElementById('month');
const esc=v=>String(v??'—').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const labels={monthly:'Theo tháng',trades:'Từng lệnh',daily:'Theo ngày',weekly:'Theo tuần',
decisions:'Entry và từ chối',
month:'Tháng',entries:'Entry',net_account_r:'R ròng',zero_entry_days:'Ngày trống',
floor_breach:'Thủng sàn',
entry_time:'Giờ entry',direction:'Hướng',source:'Nguồn',entry:'Entry',initial_stop:'SL gốc',
final_stop:'SL sau quản lý',target:'TP',
exit_time:'Giờ thoát',exit_reason:'Lý do thoát',pnl_money:'PnL USD',date:'Ngày',
week_start:'Đầu tuần',
decision_time:'Giờ đánh giá',allowed:'Nhận entry',reason:'Lý do',setup_id:'Mã setup'};
Object.assign(labels,{campaign_violations:'Vi phạm khóa vùng',risk_violations:'Vi phạm risk',
structure_id:'Mã cấu trúc',quality_setup_flags:'Cờ dữ liệu setup',
quality_holding_flags:'Cờ dữ liệu khi giữ lệnh'});
const cols={monthly:['month','entries','net_account_r','zero_entry_days','floor_breach',
'campaign_violations','risk_violations'],
trades:['month','entry_time','direction','source','entry','initial_stop','final_stop',
'target','exit_time','exit_reason','pnl_money','structure_id',
'quality_setup_flags','quality_holding_flags'],
daily:['date','entries'],weekly:['week_start','month','entries','zero_entry_days'],
decisions:['decision_time','allowed','reason','setup_id']};
function draw(){document.getElementById('tables').innerHTML=Object.entries(cols).map(([key,cs])=>{
const rows=data[key].filter(r=>r.profile===p.value&&(!m.value||r.month===m.value));
return '<h2>'+labels[key]+'</h2><div class="scroll"><table id="'+key+'"><tr>'+
cs.map(c=>'<th>'+esc(labels[c]??c)+'</th>').join('')+'</tr>'+rows.map(r=>'<tr>'+
cs.map(c=>'<td>'+esc(c==='campaign_violations'&&r.profile==='S04'?'Chưa áp dụng':
typeof r[c]==='number'&&!Number.isInteger(r[c])?
r[c].toFixed(2):r[c])+'</td>').join('')+'</tr>').join('')+'</table></div>'}).join('')}
p.onchange=m.onchange=draw;draw();</script></html>"""
    )


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / "summary.json").exists():
        raise ValueError("completed study cannot be overwritten")
    integrity = json.loads((OUT / "input-integrity.json").read_text())
    assert integrity["database_sha256"] == DATABASE_HASH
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
    native = Path("reports/nas100/s04-refinement-20261009/native-resolution-recheck.json")
    assert not json.loads(native.read_text())["mismatches"]
    raw = json.loads(Path("reports/nas100/recent-minute-validation/raw-manifest.json").read_text())
    assert all(digest(Path(r["file"])) == r["sha256"] for r in raw["records"])
    dump(
        OUT / "declaration.json",
        dict(
            profiles=LABELS,
            start=START,
            end=END,
            input_hash=DATABASE_HASH,
            quality_hash=QUALITY_HASH,
            original_files=preserved,
            stress_run=False,
            native_evidence=dict(
                path=str(native),
                sha256=digest(native),
                raw_files_hash_checked=len(raw["records"]),
                independent_venue=False,
            ),
            spec_hash=digest(
                Path("docs/superpowers/specs/2026-10-09-structure-campaign-design.md")
            ),
        ),
    )
    print("Load recent, regenerate S04 and completed M5 structure", flush=True)
    bars, h1, spec, _, quality = load_recent()
    original = sources(bars, h1, spec)
    save_source_evidence(OUT, original)
    setups = [s for s in original["setups"] if START <= s.inversion_time < END]
    events = structure_events(bars, spec)
    protected = annotate(
        [protect_setup(s, bars, spec, include_pivot=False) for s in setups], bars, events
    )
    profiles = dict(S04=setups, N01=protected)
    source_checks, excluded = [], []
    for lookback, confirmation, name in ((6, "retest", "r6"), (12, "held_retest", "r12h")):
        rule = RetestRule(lookback, confirmation)
        result = scan(bars, original["contexts"], spec, rule)
        extra = result["setups"]
        with gzip.open(OUT / f"{name}-source-decisions.jsonl.gz", "wt", encoding="utf-8") as stream:
            for row in result["decisions"]:
                stream.write(canonical_json(row) + "\n")
        source_checks.append(
            dict(
                rule=name,
                setups=len(extra),
                reasons=dict(Counter(d["reason"] for d in result["decisions"])),
            )
        )
        del result
        for checkpoint in (len(bars) // 3, len(bars) * 2 // 3):
            cutoff = bars[checkpoint].close_time
            prefix = scan(bars[: checkpoint + 1], original["contexts"], spec, rule)["setups"]
            assert canonical_json(prefix) == canonical_json(
                [s for s in extra if s.inversion_time <= cutoff]
            )
            assert structure_events(bars[: checkpoint + 1], spec) == events[: checkpoint + 1]
            source_checks.append(
                dict(rule=name, cutoff=cutoff, prefix_exact=True, setups=len(prefix))
            )
        extra = annotate(
            [prepare_retest(s, bars, spec) for s in extra if START <= s.inversion_time < END],
            bars,
            events,
        )
        if name == "r6":
            profiles["N02"], dropped = merge_dispositions(protected, extra, "N02")
            profiles["N04"] = extra
        else:
            profiles["N03"], dropped = merge_dispositions(protected, extra, "N03")
        excluded.extend(dropped)
    profiles = {name: profiles[name] for name in LABELS}
    dump(OUT / "source-checks.json", source_checks)
    with gzip.open(OUT / "sources.json.gz", "wt", encoding="utf-8") as stream:
        stream.write(canonical_json(profiles))
    print("Sources " + str({k: len(v) for k, v in profiles.items()}), flush=True)
    evaluate_profiles(
        profiles,
        bars,
        spec,
        quality,
        out=OUT,
        labels=LABELS,
        excluded=excluded,
        preserved=preserved,
    )


def save_source_evidence(out, source):
    for name in ("context_decisions", "ifvg_decisions", "block_decisions"):
        with gzip.open(out / f"s04-{name}.jsonl.gz", "wt", encoding="utf-8") as stream:
            for row in source[name]:
                stream.write(canonical_json(row) + "\n")


def evaluate_profiles(
    profiles,
    bars,
    spec,
    quality,
    *,
    out,
    labels,
    excluded=(),
    preserved=None,
    account_function=simulate,
    targets=None,
):
    series = CandleSeries(bars)
    series.bars = [replace(b, spread=max(b.spread, math.ceil(1.52 / spec.point))) for b in bars]
    costs = Costs("the5ers_historical_spread", use_historical_spread=True)
    archive = json.loads(ORIGINAL.read_text())
    with gzip.open(archive["source"], "rt", encoding="utf-8") as stream:
        baseline = [json.loads(line) for line in stream]
    windows = month_windows(START, END)
    months, trades, daily, decisions, summaries = [], [], [], [], []
    for d in excluded:
        window = next(w for w in windows if w["start"] <= d["decision_time"] < w["end"])
        decisions.append(d | dict(month=window["month"]))
    audits = {}
    for profile, candidates in profiles.items():
        pm, pt = [], []
        with gzip.open(out / f"{profile}-cycles.jsonl.gz", "wt", encoding="utf-8") as stream:
            for window, previous in zip(windows, baseline, strict=True):
                result = month_account(
                    candidates,
                    series,
                    spec,
                    costs,
                    window,
                    profile != "S04",
                    account_function=account_function,
                    target_r=(targets or {}).get(profile, 2.25),
                )
                ledger = StructureCampaignLedger()
                violations = 0
                for t in result["trades"]:
                    end = t["exit_time"] or result["equity_book"][-1]["time"]
                    t["minute_quality"] = quality.exposure(t["setup"], t["entry_time"], end)
                    if profile != "S04":
                        violations += bool(ledger.check(t["setup"]))
                        live = [
                            p
                            for p in result["trades"]
                            if p["entry_time"] < t["entry_time"]
                            and (p["exit_time"] is None or p["exit_time"] > t["entry_time"])
                        ]
                        violations += bool(ledger.check_live(t["setup"], live))
                        ledger.consume(t["setup"])
                        region = t["setup"].details["stop_regions"]["regional"]
                        sign = t["sign"]
                        assert (
                            sign
                            * (t["initial_stop"] - (region["low"] if sign == 1 else region["high"]))
                            < 0
                        )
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
                            entry_time=t["entry_time"],
                            entry=t["entry_price"],
                            initial_stop=t["initial_stop"],
                            final_stop=t["active_stop"],
                            target=t["initial_target"],
                            lots=t["lots"],
                            exit_time=t["exit_time"],
                            exit_reason=t["exit_reason"],
                            pnl_money=t.get("pnl_money") if t["exit_time"] else None,
                            risk_budget_money=t["entry_risk_budget_money"],
                            planned_risk_money=t["planned_risk_money"],
                            sweep_time=(d.get("sweep") or {}).get("known_at"),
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
                        date=date_,
                        entries=n,
                        partial_month=window["partial_month"],
                    )
                    for date_, n in result["daily_counts"].items()
                )
                seen = set()
                for decision in result["entry_decisions"]:
                    seen.add(decision["setup_id"])
                    decisions.append(
                        dict(
                            profile=profile,
                            month=window["month"],
                            setup_id=decision["setup_id"],
                            decision_time=decision["decision_time"],
                            allowed=decision["allowed"],
                            reason=decision["reason"] or "accepted",
                        )
                    )
                for s in candidates:
                    if (
                        window["start"] <= s.inversion_time < window["end"]
                        and s.setup_id not in seen
                    ):
                        i = series.by_close.get(s.inversion_time)
                        continuous = (
                            i is not None
                            and i + 1 < len(bars)
                            and bars[i + 1].open_time == s.inversion_time
                        )
                        reason = (
                            "outside_trading_weekday" if continuous else "no_contiguous_next_open"
                        )
                        decisions.append(
                            dict(
                                profile=profile,
                                month=window["month"],
                                setup_id=s.setup_id,
                                decision_time=s.inversion_time,
                                allowed=False,
                                reason=reason,
                            )
                        )
                stream.write(canonical_json(dict(window=window, result=result)) + "\n")
                print(
                    f"{profile} {window['month']}: {len(result['trades'])} entries, "
                    f"{(result['equity'] - 10000) / 100:.2f}R",
                    flush=True,
                )
        row = summarize("S04", pm, pt) | dict(profile=profile, label=labels[profile])
        summaries.append(row)
        months.extend(pm)
        trades.extend(pt)
        audits[profile] = dict(
            months=len(pm),
            trades=len(pt),
            campaign_violations=sum(m["campaign_violations"] for m in pm),
        )
        print(json.dumps(json_safe(row)), flush=True)
    baseline_row = summaries[0]
    for row in summaries:
        row["promotion_eligible"] = row["profile"] != "S04" and all(
            (
                row["mean_monthly_r"] >= baseline_row["mean_monthly_r"],
                row["net_win_rate"] >= baseline_row["net_win_rate"],
                row["median_monthly_r"] >= 0,
                row["positive_months"] >= baseline_row["positive_months"],
                row["monthly_std_r"] < baseline_row["monthly_std_r"],
                row["zero_entry_days"] < baseline_row["zero_entry_days"],
                row["floor_breach_months"]
                == row["risk_budget_violations"]
                == row["repeated_region_violations"]
                == 0,
            )
        )
    eligible = [r for r in summaries if r["promotion_eligible"]]
    summary = dict(
        status="RESEARCH_BATCH_COMPLETE_GOAL_CONTINUES"
        if not eligible
        else "CANDIDATE_REQUIRES_REVIEW",
        profiles=summaries,
        selected=max(eligible, key=lambda r: r["mean_monthly_r"])["profile"] if eligible else "S04",
        original_accounts_exact=True,
        no_untouched_holdout=True,
        input_quality=dict(M5=40, H1=958),
        original_files_preserved=all(digest(Path(p)) == h for p, h in (preserved or {}).items()),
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
        csv_file(out / f"{name}.csv", rows)
    assert summary["original_files_preserved"]
    dump(out / "summary.json", summary)
    dump(out / "account-audits.json", audits)
    (out / "report.html").write_text(
        render(summary, months, trades, daily, weekly, decisions, labels), encoding="utf-8"
    )
    dump(
        out / "manifest.json",
        dict(
            files={p.name: digest(p) for p in out.iterdir() if p.is_file()},
            implementation={
                str(p): digest(p)
                for p in (
                    Path(__file__),
                    Path("src/indicators/structure_campaign.py"),
                    Path("src/indicators/structure_campaign_account.py"),
                )
            },
        ),
    )
    print("DONE structure campaign batch; " + summary["status"], flush=True)


if __name__ == "__main__":
    main()
