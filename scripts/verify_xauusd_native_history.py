"""Independent additive audit of raw XAUUSD acquisition; no financial simulation."""

import csv
import gzip
import hashlib
import html
import json
import sqlite3
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from indicators.domain import Candle
from indicators.minute_history_validation import compare_minutes, prices

OUT = Path("reports/xauusd/az03-validation-20261013")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if (OUT / "publication-audit.json").exists():
        raise FileExistsError("Completed audit cannot be overwritten")
    declaration = json.loads((OUT / "acquisition-declaration.json").read_text())
    summary = json.loads((OUT / "validation-summary.json").read_text())
    contract = json.loads((OUT / "contract-snapshot.json").read_text())
    integrity = json.loads((OUT / "input-integrity.json").read_text())
    end = int(datetime.fromisoformat(declaration["native_closed_end_literal"]).timestamp())
    database = Path(summary["database"])
    assert sha(database) == summary["database_sha256"] == integrity["database_sha256"]
    assert sha(OUT / "raw-manifest.json") == summary["raw_manifest_sha256"]
    assert sha(OUT / "bar-quality.jsonl.gz") == summary["quality_sha256"]
    original_implementation = {}
    for file, expected in declaration["implementation_sha256"].items():
        relative = Path(file).resolve().relative_to(Path.cwd().resolve())
        snapshot = OUT / "acquisition-implementation" / relative
        assert sha(snapshot) == expected
        original_implementation[str(relative)] = dict(
            declared_sha256=expected, snapshot=str(snapshot), current_sha256=sha(file)
        )
    manifest = json.loads((OUT / "raw-manifest.json").read_text())["records"]
    assert len(manifest) == 69
    streams = {tf: [] for tf in ("M1", "M5", "H1")}
    monthly = {}
    forming = []
    for item in manifest:
        path = Path(item["file"])
        assert sha(path) == item["sha256"] and item["error"] == [1, "Success"]
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            payload = json.load(stream)
        tf = item["timeframe"]
        duration = {"M1": 60, "M5": 300, "H1": 3600}[tf]
        rows = payload["rows"]
        assert len(rows) == item["count"]
        assert payload["symbol"] == "XAUUSD" and payload["timeframe"] == tf
        clocks = [r["time"] for r in rows]
        assert clocks == sorted(set(clocks))
        for bar in rows:
            prices(bar)
            assert bar["time"] % duration == 0
            assert bar["spread"] >= 0 and bar["tick_volume"] >= 0
            if bar["time"] + duration <= end:
                streams[tf].append(bar)
            else:
                forming.append((tf, bar["time"]))
        month = path.name[:7]
        monthly.setdefault(month, dict(month=month))[tf] = sum(
            bar["time"] + duration <= end for bar in rows
        )
    assert forming == [(r["timeframe"], r["bar"]["time"]) for r in summary["excluded_forming"]]
    assert {tf: len(rows) for tf, rows in streams.items()} == summary["counts"]
    index = {r["time"]: r for r in streams["M1"]}
    assert len(index) == len(streams["M1"])
    issues = []
    statuses = Counter()
    partial_conflicts = []
    for tf, duration in [("M5", 5), ("H1", 60)]:
        for bar in streams[tf]:
            observed = [
                index[t] for t in range(bar["time"], bar["time"] + 60 * duration, 60) if t in index
            ]
            check = compare_minutes(observed, bar, duration)
            statuses[f"{tf}_{check['status']}"] += 1
            if check["status"] != "matched":
                issues.append(
                    dict(
                        timeframe=tf, time=bar["time"], status=check["status"], reconciliation=check
                    )
                )
                # Missing minutes cannot validate extremes; all observed points
                # must at least lie inside the native bar's preserved bounds.
                conflicts = [
                    m["time"]
                    for m in observed
                    if m["high"] > bar["high"]
                    or m["low"] < bar["low"]
                    or (m["time"] == bar["time"] and m["open"] != bar["open"])
                    or (
                        m["time"] == bar["time"] + 60 * (duration - 1)
                        and m["close"] != bar["close"]
                    )
                ]
                if conflicts:
                    partial_conflicts.append(
                        dict(timeframe=tf, time=bar["time"], conflicts=conflicts)
                    )
                month = datetime.fromtimestamp(bar["time"], UTC).strftime("%Y-%m")
                key = tf + "_flags"
                monthly[month][key] = monthly[month].get(key, 0) + 1
        print(f"Independent {tf} audit done", flush=True)
    with gzip.open(OUT / "bar-quality.jsonl.gz", "rt", encoding="utf-8") as f:
        saved_issues = [json.loads(line) for line in f]
    assert issues == saved_issues and dict(statuses) == summary["reconciliation"]
    orphan_minutes = {}
    for tf, duration in [("M5", 300), ("H1", 3600)]:
        opens = {r["time"] for r in streams[tf]}
        orphan_minutes[tf] = [
            t
            for t in index
            if t // duration * duration + duration <= end and t // duration * duration not in opens
        ]
    with sqlite3.connect(database.resolve().as_uri() + "?mode=ro&immutable=1", uri=True) as db:
        assert (
            json.loads(
                db.execute("SELECT payload FROM metadata WHERE symbol='XAUUSD'").fetchone()[0]
            )
            == contract["spec"]
        )
        for tf in ("M5", "H1"):
            records = [
                Candle(**json.loads(p))
                for (p,) in db.execute(
                    "SELECT payload FROM candles WHERE symbol=? AND timeframe=? ORDER BY open_time",
                    ("XAUUSD", tf),
                )
            ]
            assert len(records) == len(streams[tf])
            for cached, raw in zip(records, streams[tf], strict=True):
                assert cached.open_time.timestamp() == raw["time"]
                assert all(
                    getattr(cached, k) == raw[k] for k in ("open", "high", "low", "close", "spread")
                )
                assert cached.volume == raw["tick_volume"]
    assert not partial_conflicts, partial_conflicts
    assert not any(orphan_minutes.values()), orphan_minutes
    spreads = np.array([r["spread"] * contract["symbol"]["point"] for r in streams["M5"]])
    for row in monthly.values():
        row.setdefault("M5_flags", 0)
        row.setdefault("H1_flags", 0)
    with (OUT / "monthly-data-quality.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["month", "M1", "M5", "H1", "M5_flags", "H1_flags"])
        writer.writeheader()
        writer.writerows(monthly.values())
    audit = dict(
        status="RAW_DATA_AUDIT_PASS_UTC_REMAINS_UNVERIFIED",
        counts=summary["counts"],
        raw_files_verified=len(manifest),
        database_sha256=sha(database),
        reconciliation=dict(statuses),
        quality_flags_verified=len(issues),
        partial_observation_conflicts=partial_conflicts,
        orphan_minutes=orphan_minutes,
        diagnostic_status=integrity["status"],
        calendar_backtest_eligible=False,
        financial_runs=0,
        strategy_parameter_changes=0,
        spread_price_quantiles=dict(
            zip(
                ["minimum", "median", "p95", "p99", "maximum"],
                np.quantile(spreads, [0, 0.5, 0.95, 0.99, 1]).tolist(),
                strict=True,
            )
        ),
        zero_spread_bars=int(sum(spreads == 0)),
        original_implementation=original_implementation,
        current_auditor_sha256=sha(__file__),
        limitations=[
            "Same-provider resolution consistency is not independent market truth",
            "Timezone research unresolved: no calendar-dependent performance claim",
            "Missing minutes include session boundaries and sparse observations; no repairs",
        ],
    )
    (OUT / "publication-audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    render(summary, contract, audit, list(monthly.values()))
    print(
        json.dumps(
            {k: v for k, v in audit.items() if k not in ("original_implementation", "limitations")}
        )
    )


def render(summary, contract, audit, rows):
    table = "".join(
        "<tr>"
        + "".join(
            f"<td>{html.escape(str(r[k]))}</td>"
            for k in ("month", "M1", "M5", "H1", "M5_flags", "H1_flags")
        )
        + "</tr>"
        for r in rows
    )
    text = f"""<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>XAUUSD · Kiểm tra dữ liệu MT5 cho AZ03</title>
<style>body{{font:15px/1.6 system-ui;max-width:1100px;margin:32px auto;padding:0 18px;
color:#243246;background:#f5f7fa}}table{{border-collapse:collapse;width:100%;background:white}}
td,th{{padding:7px 12px;border-bottom:1px solid #ccd4dd;text-align:right}}th:first-child,
td:first-child{{text-align:left}}a{{color:#165796}}.scroll{{overflow:auto}}
.notice{{padding:16px;background:#fff4db;border-left:4px solid #d39725}}</style>
<h1>XAUUSD: dữ liệu đã tải, giờ lịch sử cần xác minh</h1>
<p>Đã tải 69 phần native M1/M5/H1 từ MT5 FivePercentOnline-Real. Phạm vi raw:
12/2024–13/10/2026; mốc cuối nến M5 đã đóng theo clock native:
{html.escape(summary["native_closed_end_literal"])}. Ký hiệu +00:00 trong archive chỉ là
cách biểu diễn epoch gốc, chưa chứng nhận giờ UTC thực tế.</p>
<div class="notice">Chưa chạy tài khoản AZ03 trên vàng. Tick native lúc 17:22 ngày 13/10
trong khi đồng hồ UTC máy và HTTP ngoài là 14:22, lệch khoảng 3 giờ. The5ers công bố
GMT+2 mùa đông/GMT+3 mùa hè nhưng chưa xác minh được ngày chuyển giờ lịch sử.
Opening 03:00/09:30/14:00 New York, mốc ngày thanh khoản, rollover và reset tháng đều
phụ thuộc giờ đúng; chưa có winrate/lợi nhuận để kết luận.</div>
<h2>Kết quả kiểm tra dữ liệu</h2>
<p>M1: <b>{summary["counts"]["M1"]:,}</b>; M5: <b>{summary["counts"]["M5"]:,}</b>;
H1: <b>{summary["counts"]["H1"]:,}</b>. Không có timestamp trùng, thứ tự sai hoặc hình học
OHLC bất hợp lệ. 130.982 M5 và 10.063 H1 đủ phút đều khớp OHLC với M1 native.
101 M5 và 976 H1 thiếu phút đối chiếu được giữ nguyên và gắn cờ; 953 cờ H1 nằm ở
giờ native 01/23, liên quan biên phiên. Những nến thiếu phút không được xem là đã
xác minh đầy đủ cực trị. Quan sát phút hiện có không mâu thuẫn với biên OHLC.</p>
<p>Không có phút M1 nằm trong khoảng M5/H1 đã đóng mà thiếu nến native tương ứng.
Một nến H1 còn hình thành được lưu raw và không đưa vào cache nến đóng.
Diagnostic không phát hiện chữ ký lặp OHLC đầu giờ; đây không phải chứng nhận dữ liệu
thị trường sạch. Các resolution cùng nhà cung cấp không xác minh giá độc lập.</p>
<h2>Chi phí hợp đồng XAUUSD</h2>
<p>Tick 0,01; giá trị tick 1 USD/lot, tương đương 100 USD/điểm giá/lot.
Lot 0,01–100, bước 0,01. Spread lịch sử dùng số native ×0,01,
median {audit["spread_price_quantiles"]["median"]:.2f},
p95 {audit["spread_price_quantiles"]["p95"]:.2f} điểm giá;
không áp sàn spread 1,52 của NAS100. Swap snapshot cả hai chiều
{contract["calibration"]["long_points_per_day"]:.3f} điểm/ngày, thứ Sáu tính ba lần;
đây là proxy hiện tại, không phải lịch sử swap đã xác minh.
Margin broker tính thử một lot phù hợp mô hình 4% giá trị danh nghĩa.
Commission/slippage lịch sử chưa được xác minh.</p>
<h2>Quy tắc dự kiến kiểm chứng</h2>
<p>AZ03 giữ nguyên: TP 2,25R, risk 1%, SL ngoài union cấu trúc + max(tick, 0,25 ATR gốc),
S04 bắt buộc swing M5 bảo vệ, opening tùy chọn bảo vệ và cần đồng thuận H1 đã đóng.
BE cần close trước đó &gt;1R rồi sweep liquidity sáu nến đã biết và rejection,
hiệu lực từ open sau. Một fill mỗi vùng, cần cấu trúc mới để vào lại.
Reset tháng 10.000 USD, admission 9.000 USD, tối đa sáu vị thế.
Chưa thay đổi Pine hay chạy tối ưu vàng.</p>
<h2>Đối chiếu theo tháng raw</h2><p>12/2024 là warmup, 10/2026 chưa đủ tháng.
Đây là thống kê dữ liệu, không phải bảng lợi nhuận.</p>
<div class="scroll"><table><thead><tr><th>Tháng native</th><th>M1</th><th>M5</th><th>H1</th>
<th>M5 thiếu phút</th><th>H1 thiếu phút</th></tr></thead><tbody>{table}</tbody></table></div>
<h2>Bằng chứng</h2><p><a href="monthly-data-quality.csv">CSV dữ liệu theo tháng</a> ·
<a href="validation-summary.json">Đối chiếu M1</a> ·
<a href="publication-audit.json">Audit độc lập raw/cache</a> ·
<a href="input-integrity.json">Diagnostic OHLC</a> ·
<a href="raw-manifest.json">69 file raw và SHA256</a> ·
<a href="contract-snapshot.json">Hợp đồng và lệch clock</a> ·
<a href="../az03-cross-asset-review/timezone-review.md">Review thời gian</a> ·
<a href="https://the5ers.com/faqs/market-trading-hours/">Giờ giao dịch The5ers</a></p>
<p>Cache raw không dùng làm input nghiên cứu UTC cho đến khi có bằng chứng về lịch
chuyển giờ. Giữ nguyên archive; mọi chuyển đổi sau này phải tạo cache dẫn xuất riêng,
công khai quy tắc và kiểm tra các tuần Mỹ/Châu Âu đổi giờ khác nhau.</p></html>"""
    (OUT / "report.html").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
