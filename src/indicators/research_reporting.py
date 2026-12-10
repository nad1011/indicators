"""Reproducible research artifacts and exhaustive rule-based trade explanations."""

from __future__ import annotations

import csv
import hashlib
import html
import json
import subprocess
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import plotly.graph_objects as go

from indicators.domain import canonical_json, json_safe, stable_id
from indicators.market_data import quality_report


def analyze_trade(trade, lookup):
    setup = lookup.get((trade["variant"], trade["setup_id"])) or lookup.get(trade["setup_id"])
    if setup is None or setup.setup_id != trade["setup_id"]:
        raise ValueError(f"missing exact setup identity for trade {trade['trade_id']}")
    legacy = trade["tier"] is None
    condition = (
        "Sweep/MSS/tier không áp dụng cho IFVG đối chứng."
        if legacy
        else (
            f"Tier {trade['tier']}, tổng {trade['total']}/100; "
            f"điểm {canonical_json(trade['score'])}. "
            f"Nguồn thanh khoản: {', '.join(trade['level_sources'])}; "
            f"SMT: {trade['smt_status']}; H1: {trade['h1_status']}."
        )
    )
    uncertainty = (
        f"MFE {trade['mfe_lower_r']:.3f}–{trade['mfe_upper_r']:.3f}R; "
        f"MAE {trade['mae_lower_r']:.3f}–{trade['mae_upper_r']:.3f}R. "
        "OHLC không xác định thứ tự intrabar trên nến thoát; dùng khoảng giới hạn."
        if trade["excursion_precision"] == "exit_bar_bounds"
        else f"MFE {trade['mfe_lower_r']:.3f}R; MAE {trade['mae_lower_r']:.3f}R "
        "(giới hạn quan sát OHLC đến thời điểm đóng/thoát tại open)."
    )
    text = (
        f"{condition} Entry tham chiếu {trade['reference_entry']:.5f}; "
        f"khớp mô phỏng {trade['entry_price']:.5f}, SL {trade['reference_sl']:.5f}, "
        f"TP {trade['reference_tp']:.5f}; RR sau khớp {trade['actual_rr']:.3f}. "
        f"Thoát {trade['exit_reason']} tại {trade['exit_price']:.5f}; "
        f"gross {trade['gross_r']:.3f}R, chi phí {trade['cost_r']:.3f}R, "
        f"net {trade['net_r']:.3f}R; giữ {trade['holding_minutes']:.1f} phút. "
        f"{uncertainty} "
        + (
            "Kết quả không chắc chắn do khoảng trống dữ liệu; loại khỏi thống kê hiệu suất. "
            if trade.get("outcome_uncertain")
            else ""
        )
        + ("Cùng nến chạm SL/TP: mô hình bảo thủ SL trước. " if trade["ambiguous_intrabar"] else "")
        + "Đây là giải thích theo quy tắc và dữ liệu, "
        "không phải xác suất thắng hoặc lịch sử tài khoản thật."
    )
    return json_safe(dict(trade, commentary_vi=text))


def _write_json(path, value):
    path.write_text(
        json.dumps(json_safe(value), ensure_ascii=False, indent=2, allow_nan=False),
        encoding="utf-8",
    )


def _csv(path, rows, default_fields=()):
    fields = list(dict.fromkeys(k for row in rows for k in row)) or list(default_fields)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            safe = json_safe(row)
            writer.writerow(
                {
                    key: canonical_json(v) if isinstance(v, (dict, list)) else v
                    for key, v in safe.items()
                    if key in fields
                }
            )


def _chart(data, trades):
    fig = go.Figure()
    fig.add_trace(
        go.Candlestick(
            x=[b.close_time for b in data],
            open=[b.open for b in data],
            high=[b.high for b in data],
            low=[b.low for b in data],
            close=[b.close for b in data],
            name="NAS100 M5",
        )
    )
    # Avoid presenting duplicate scenario fills as independent market signals.
    selected = [
        t
        for t in trades
        if t["variant"] == "new_as"
        and t["execution"] == "reference_close"
        and t["cost_scenario"] == "zero"
    ]
    for direction, color in [("long", "#18b69a"), ("short", "#ed6975")]:
        rows = [t for t in selected if t["direction"] == direction]
        fig.add_trace(
            go.Scatter(
                x=[t["entry_time"] for t in rows],
                y=[t["entry_price"] for t in rows],
                mode="markers",
                name=f"A/S {direction}",
                marker=dict(size=10, color=color),
                text=[t["setup_id"] for t in rows],
            )
        )
    fig.update_layout(
        template="plotly_dark",
        height=480,
        margin=dict(l=30, r=20, t=35, b=30),
        xaxis_rangeslider_visible=False,
        title="NAS100 · M5 · A/S reference close / zero",
    )
    return fig.to_html(full_html=False, include_plotlyjs=True, div_id="chart")


def render_html(run, analyses, manifest, data):
    payload = json.dumps(analyses, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
    stat_rows = "".join(
        "<tr>"
        + "".join(
            f"<td>{html.escape(str(row.get(k, '')))}</td>"
            for k in (
                "variant",
                "execution",
                "cost_scenario",
                "trades",
                "total_r",
                "win_rate",
                "profit_factor",
                "max_drawdown_r",
                "sample_warning",
            )
        )
        + "</tr>"
        for row in run.statistics
        if row["group"] == "all"
    )
    status = html.escape(manifest["performance_status"])
    warnings = html.escape(" | ".join(run.warnings))
    template = (Path(__file__).parent / "ui" / "report.html").read_text(encoding="utf-8")
    replacements = dict(
        status=status,
        warnings=warnings,
        stat_rows=stat_rows,
        chart=_chart(data, run.trades),
        payload=payload,
    )
    for key, value in replacements.items():
        template = template.replace("{{" + key + "}}", value)
    return template


def write_report(run, output, streams, source="csv", provenance=None):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    lookup = {(variant, s.setup_id): s for variant, values in run.setups.items() for s in values}
    analyses = [analyze_trade(t, lookup) for t in run.trades]
    trade_ids = [t["trade_id"] for t in run.trades]
    analysis_ids = [a["trade_id"] for a in analyses]
    exact = len(set(trade_ids)) == len(trade_ids) == len(analysis_ids) and set(trade_ids) == set(
        analysis_ids
    )
    if not exact:
        raise ValueError("trade analysis identity coverage mismatch")
    quality = {key: quality_report(bars, run.start, run.end) for key, bars in streams.items()}
    warmup = {key: sum(b.close_time <= run.start for b in bars) for key, bars in streams.items()}
    hashes = {
        key: hashlib.sha256(canonical_json(bars).encode()).hexdigest()
        for key, bars in streams.items()
    }
    complete = (
        all(q["coverage_complete"] for q in quality.values())
        and len(quality) == 4
        and all(warmup.get(key, 0) >= 100 for key in ("NAS100_H1", "SP500_H1"))
        and not any(q.get("unresolved_gaps", 0) for q in quality.values())
    )
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], capture_output=True, text=True
    ).stdout.strip()
    config_hash = hashlib.sha256(canonical_json(run.config).encode()).hexdigest()
    implementation_hash = hashlib.sha256(
        b"".join(path.read_bytes() for path in sorted(Path(__file__).parent.glob("*.py")))
    ).hexdigest()
    manifest = dict(
        run_id=stable_id(
            config_hash,
            canonical_json(hashes),
            canonical_json(run.costs),
            run.start,
            run.end,
            canonical_json(run.spec),
            implementation_hash,
        ),
        strategy_version=run.config.version,
        config=asdict(run.config),
        config_hash=config_hash,
        implementation_hash=implementation_hash,
        commit=commit or None,
        source=source,
        created_at=datetime.now(UTC).isoformat(),
        start=run.start,
        end=run.end,
        holdout_start=run.holdout_start,
        warmup_bars=warmup,
        data_hashes=hashes,
        symbol_metadata=asdict(run.spec),
        costs=[asdict(c) for c in run.costs],
        provenance=provenance or {},
        coverage=quality,
        performance_status="fixture_only"
        if source == "fixture"
        else "complete_data"
        if complete
        else "partial_or_unverified_data",
        warnings=run.warnings,
        assumptions=dict(
            executions=["reference_close", "next_open"],
            intrabar="SL-first",
            spread="adverse full spread at entry on bid-OHLC proxy; not historical ask OHLC",
            slippage="adverse at entry and exit",
            commission="round trip per lot in account currency",
            exit_time="OHLC exit bar close bound except known gap open",
            holdout="entry >= start + four calendar months",
            money_mode="R-only" if run.spec.money_per_point is None else run.spec.account_currency,
            financing="swap/overnight financing not modeled",
            warmup="downloaded counts; unresolved gaps reset context and may make H1 unavailable",
            uncertain_outcomes="retained in trade ledger, excluded from performance metrics",
        ),
        analysis_coverage=dict(
            trades=len(trade_ids), analyses=len(analysis_ids), exact_id_set=exact
        ),
    )
    _write_json(output / "manifest.json", manifest)
    _write_json(output / "data_quality.json", quality)
    _write_json(output / "lifecycle_events.json", run.lifecycle_events)
    _csv(
        output / "lifecycle_events.csv",
        [
            dict(item, variant=variant)
            for variant, rows in run.lifecycle_events.items()
            for item in rows
        ],
        ("variant", "time", "direction", "reason"),
    )
    setup_rows = [
        dict(asdict(s), variant=variant) for variant, values in run.setups.items() for s in values
    ]
    _csv(output / "setups.csv", setup_rows, ("setup_id", "variant"))
    _write_json(output / "setups.json", setup_rows)
    for name, rows in [
        ("trades", run.trades),
        ("stats", run.statistics),
        ("skipped", run.skipped),
        ("trade_analysis", analyses),
        ("sensitivity", run.sensitivity),
    ]:
        _csv(output / f"{name}.csv", rows, ("trade_id",) if name == "trades" else ("setup_id",))
        _write_json(output / f"{name}.json", rows)
    journal = [
        "# Sổ nhận xét mọi giao dịch mô phỏng",
        "",
        f"Nguồn: {source}. Không phải lịch sử tài khoản thật.",
        "",
    ]
    for analysis in analyses:
        journal.extend(
            [
                f"## {analysis['trade_id']}",
                "",
                f"Setup: {analysis['setup_id']} · {analysis['variant']} · "
                f"{analysis['execution']} · {analysis['cost_scenario']}",
                "",
                analysis["commentary_vi"],
                "",
            ]
        )
    (output / "trade_journal.md").write_text("\n".join(journal), encoding="utf-8")
    summary = [
        "# Tổng kết nghiên cứu NAS100",
        "",
        f"Trạng thái: {manifest['performance_status']}",
        f"Khoảng UTC: {run.start.isoformat()} → {run.end.isoformat()}",
        f"Holdout bắt đầu: {run.holdout_start.isoformat()}",
        "Giữ state warmup qua boundary; chỉ phân loại holdout theo entry.",
        "Không cộng lợi nhuận các variant/scenario vì chúng là đối chứng trên cùng mẫu.",
        "SMT ablation là biến thể scoring, không chứng minh quan hệ nhân quả.",
        f"Đã phân tích {len(analyses)} / {len(run.trades)} trade; tập ID khớp chính xác.",
        "Mẫu dưới 30 trade cần thận trọng; tier không bảo đảm lợi nhuận.",
        "Các chi phí chưa xác minh chỉ là giả định nghiên cứu.",
        "Lợi nhuận mô phỏng chưa trừ swap/financing qua đêm; không phải net thực tế tại broker.",
        "Warmup là số nến đã tải; không bảo đảm H1 luôn khả dụng "
        "sau khi reset tại gap chưa xác minh.",
        "Trade đi qua gap chưa xác minh vẫn có trong ledger nhưng bị loại khỏi thống kê hiệu suất.",
        "",
    ]
    for row in run.statistics:
        if row["group"] == "all":
            summary.append(
                f"- {row['variant']} / {row['execution']} / {row['cost_scenario']}: "
                f"{row['trades']} trades; {row['total_r']:.3f}R; "
                f"expectancy={row['expectancy_r']}; PF={row['profit_factor']} "
                f"({row['profit_factor_reason']}); max DD={row['max_drawdown_r']:.3f}R."
            )
    (output / "summary.md").write_text("\n".join(summary), encoding="utf-8")
    (output / "report.html").write_text(
        render_html(
            run,
            analyses,
            json_safe(manifest),
            [b for b in streams.get("NAS100_M5", []) if run.start <= b.close_time <= run.end],
        ),
        encoding="utf-8",
    )
    return json_safe(manifest)
