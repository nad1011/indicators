"""Publish saved BTC diagnostic accounts. Never rerun financial simulation."""
# ruff: noqa: E501

import csv
import html
import json
from pathlib import Path

OUT = Path("reports/btcusd/az03-transfer-test-20261013")
INPUT = Path("reports/btcusd/az03-validation-20261013")
MODES = ("FIXED2", "FIXED3")


def main():
    if (OUT / "report.html").exists():
        raise FileExistsError("Published report cannot be overwritten")
    summary = json.loads((OUT / "summary.json").read_text())["results"]
    quality = json.loads((INPUT / "validation-summary.json").read_text())
    data, overruns = {}, {}
    for mode in MODES:
        data[mode] = {}
        for name in ("monthly", "trades", "daily", "decisions"):
            with (OUT / mode / f"{name}.csv").open(encoding="utf-8-sig", newline="") as f:
                data[mode][name] = list(csv.DictReader(f))
        losses = [
            r
            for r in data[mode]["trades"]
            if r["partial_month"] == "False"
            and r["exit_time"]
            and float(r["pnl_money"]) < -float(r["risk_budget_money"]) - 1e-8
        ]
        overruns[mode] = dict(
            count=len(losses),
            records=losses,
            max_excess_usd=max(
                (-float(r["pnl_money"]) - float(r["risk_budget_money"]) for r in losses), default=0
            ),
        )
    (OUT / "realized-risk-overruns.json").write_text(
        json.dumps(overruns, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    rows = ""
    sources = ""
    for mode, s in summary.items():
        rows += f"""<tr><td>{mode}</td><td>{s["mean_monthly_r"]:.3f}</td>
<td>{s["median_monthly_r"]:.3f}</td><td>{100 * s["net_win_rate"]:.2f}%</td>
<td>{s["mean_monthly_entries"]:.2f}</td><td>{s["positive_months"]}/{s["full_months"]}</td>
<td>{s["total_entries"]}/{s["closed_trades"]}</td><td>{s["zero_entry_days"]}</td>
<td>{s["broker_entry_margin_failures"]}</td></tr>"""
        for family, values in s["by_source"].items():
            win = values["net_win_rate"]
            sources += (
                f"<tr><td>{mode}</td><td>{family}</td><td>{values['entries']}</td>"
                f"<td>{values['closed']}</td><td>{100 * win:.2f}%</td></tr>"
                if win is not None
                else f"<tr><td>{mode}</td><td>{family}</td><td>{values['entries']}</td><td>0</td><td>—</td></tr>"
            )
    risk = "".join(
        f"<li>{mode}: {s['observed_floor_months']} tháng thủng sàn quan sát; "
        f"{s['actual_close_margin_bars']} vi phạm margin close ở mô hình 4%; "
        f"{s['risk_violations']} lỗi planned risk; {s['region_violations']} lỗi khóa vùng. "
        f"{overruns[mode]['count']} lệnh lỗ vượt budget 1%, vượt tối đa "
        f"{overruns[mode]['max_excess_usd']:.2f} USD. "
        f"Margin broker 50%: {s['broker_entry_margin_failures']} entry không đủ equity, "
        f"thiếu tối đa {s['broker_max_entry_margin_deficit']:.2f} USD; "
        f"{s['broker_close_margin_failures']} mốc close thiếu margin. "
        f"{s['unresolved_positions']} vị thế cuối chu kỳ chưa đóng, không tính win/loss. "
        f"Cờ setup/holding/H1 recursive: {s['quality_setup_exposed_trades']}/"
        f"{s['quality_holding_exposed_trades']}/{s['h1_lineage_exposed_trades']} entry.</li>"
        for mode, s in summary.items()
    )
    partial = "".join(
        f"<li>{mode}, {r['month']}: {r['entries']} entry, {r['net_account_r']:.3f}R "
        "(chưa đủ tháng; loại khỏi thống kê 21 tháng).</li>"
        for mode, s in summary.items()
        for r in s["partial_months"]
    )
    content = """<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>BTCUSD · AZ03 diagnostic transfer</title>
<style>body{font:15px/1.6 system-ui;max-width:1200px;margin:28px auto;padding:0 16px;background:#f5f7fa;color:#243246}
.notice{padding:16px;background:#fff0d2;border-left:4px solid #bd8320}table{border-collapse:collapse;background:white;min-width:700px;width:100%}
th,td{padding:6px 10px;text-align:right;border-bottom:1px solid #d0d8e0;white-space:nowrap}th:first-child,td:first-child{text-align:left}
.scroll{overflow:auto}select{padding:8px;margin:8px}a{color:#165796}svg{width:100%;background:white}</style>
<h1>BTCUSD · AZ03 giữ nguyên</h1>
<div class="notice"><b>Đây là hai bài test chẩn đoán, chưa phải backtest khớp giờ và margin của broker.</b>
FIXED2/FIXED3 trừ cố định 2/3 giờ khỏi epoch native trong toàn bộ dữ liệu, giữ tất cả nến.
Đối chiếu độc lập chủ yếu hỗ trợ +2 mùa đông/+3 mùa hè và DST Mỹ; nến quanh chuyển giờ chưa ánh xạ chắc chắn.
Cả hai offset cố định đều sai ở một phần lịch sử; không chọn offset theo lợi nhuận. Opening/New York,
liquidity ngày, BE, swap rollover và reset tháng có thể khác lịch thực tế.</div>
<p>BTCUSD MT5 FivePercentOnline-Real, không phải BTCUSDT futures. Phạm vi Jan2025–Sep2026: 21 tháng đủ;
Dec2024 warmup; Oct13 2026 chưa đủ. Account R = 100 USD trên chu kỳ 10.000 USD.
Win ròng tính lệnh đã đóng có PnL sau spread/swap &gt;0, bao gồm BE có lãi; không đồng nghĩa tỷ lệ TP.</p>
<p>R tháng tính theo equity cuối chu kỳ, gồm lãi/lỗ đánh dấu của vị thế chưa đóng.
Các tổng rủi ro bên dưới áp dụng cho 21 tháng đủ. Tháng 10 riêng: FIXED2 không còn vị thế mở;
FIXED3 còn một vị thế chưa đóng.</p>
<h2>Kết quả chẩn đoán sau chi phí proxy</h2><div class="scroll"><table><tr><th>Giả định</th><th>R/tháng</th>
<th>Median R</th><th>Win ròng</th><th>Entry/tháng</th><th>Tháng dương</th><th>Entry/đã đóng</th>
<th>Ngày không entry</th><th>Entry thiếu margin 50%</th></tr>SUMMARY_ROWS</table></div>
<p>Các con số mô phỏng bên dưới không chứng minh có thể khớp toàn bộ lệnh trên tài khoản broker hiện tại.
Không tối ưu BTC hay thay đổi indicator trong đợt test này.</p>
<ul>PARTIAL_ROWS</ul>
<h2>Chi phí và khả năng thực thi</h2>
<p>Tick 0,01; 1 USD/điểm giá/lot; contract 1 BTC/lot. Spread lịch sử native ×0,01, không áp sàn NAS100.
Swap snapshot mode4 bằng USD tiền tài khoản: long 68,8/short 60 USD/lot/ngày. Mô phỏng tính một lần
mỗi midnight UTC giả định, đủ 7 ngày; đây là proxy, không xác minh lịch charge.
Trường swap_rollover3days=7 nằm ngoài enum ngày 0–6, không tự hiểu là Chủ nhật hay triple.
Commission/slippage giả định 0; OHLC spread không thay lịch sử bid/ask tick.</p>
<p><b>MT5 hiện tính margin khoảng 50% giá trị hợp đồng, trong khi admission nghiên cứu giữ 4%.</b>
Audit bổ sung tính gross margin 50% cho từng fill/close trên book đã lưu, không chạy lại book với admission50%.
Các fill thiếu margin không phải lệnh khả thi tại broker; loại chúng ra sẽ thay đổi equity/admission về sau,
nên không được suy ra lợi nhuận book thật bằng phép trừ đơn giản.</p>
<ul>RISK_ROWS</ul>
<p>FIXED2 thủng sàn khi tài khoản đã flat lúc 2025-07-30 03:15 UTC giả định:
equity 8.991,5365 USD, thiếu 8,4635 USD so với sàn 9.000 USD.
18 dòng equity ghi nhận mức này trong một chu kỳ, không phải 18 lệnh vi phạm riêng.</p>
<h2>Quy tắc giữ nguyên</h2><p>TP2,25R; structural unionSL + max(tick,0,25ATR gốc), S04 bắt buộc swingM5,
opening optional swingM5 + đồng thuận H1; BE cần close trước &gt;1R rồi sweep liquidity sáu nến đã biết
và rejection, hiệu lực open sau; khóa một fill/vùng cần cấu trúc gốc mới; risk1%, flooradmission9000,
monthlyreset10000, tối đa6, researchmargin4%. Entry vẫn chỉ thứ Hai–Sáu theo New York giả định;
nến cuối tuần vẫn tác động SL/TP/BE/swap. Nến chạm SL/TP cùng lúc dùng SL trước.</p>
<h2>Chất lượng dữ liệu</h2><p>QUALITY_TEXT
Same-provider đối chiếu M1 chỉ xác minh tính nhất quán resolution, không chứng nhận giá thị trường độc lập.
BinanceBTCUSDT được dùng cho đối chiếu clock có giới hạn, không thay giá/input BTCUSD.</p>
<h2>Nguồn entry trong tài khoản chung</h2><div class="scroll"><table><tr><th>Giả định</th><th>Nguồn</th>
<th>Entry</th><th>Đã đóng</th><th>Win ròng</th></tr>SOURCE_ROWS</table></div>
<p>Phân bổ chịu cạnh tranh admission/khóa vùng; không phải hai backtest nguồn độc lập.</p>
<h2>Xem từng tháng và lệnh</h2><select id="clock"><option>FIXED2</option><option>FIXED3</option></select>
<select id="month"><option value="">Tất cả tháng</option></select>
<svg id="chart" viewBox="0 0 1100 270" role="img" aria-label="R tài khoản từng tháng"></svg>
<p id="downloads"></p><div id="tables"></div>
<h2>Bằng chứng</h2><p><a href="summary.json">Kết quả JSON</a> · <a href="declaration.json">Khai báo trước run</a> ·
<a href="realized-risk-overruns.json">Lỗ vượt budget</a> · <a href="run-artifact-manifest.json">Manifest run</a> ·
<a href="../az03-validation-20261013/publication-audit.json">Đối chiếu raw/M1/cache</a> ·
<a href="../az03-cross-asset-review/pre-run-review.md">Pre-run review</a> ·
<a href="../az03-cross-asset-review/binance-clock-comparison.json">Đối chiếu clock độc lập</a> ·
<a href="../az03-cross-asset-review/transfer-data-audit.json">Audit saved accounts</a></p>
SCRIPT_BODY</html>"""
    # The existing, tested report controls operate only on saved CSV rows.
    template = Path("scripts/render_xauusd_az03_transfer.py").read_text()
    start = template.index("<script>const data=DATA_JSON;")
    finish = template.index("</script>", start) + len("</script>")
    controls = template[start:finish].replace("data.NY7.monthly", "data.FIXED2.monthly")
    controls = controls.replace(
        "'conservative_margin_bars']",
        "'conservative_margin_bars','broker_entry_margin_failures','broker_close_margin_failures']",
    )
    quality_text = (
        f"{quality['counts']['M1']:,} M1, {quality['counts']['M5']:,} M5, "
        f"{quality['counts']['H1']:,} H1 đã đóng; 56 cờ M5/1.322 cờ H1 thiếu phút "
        "giữ nguyên với ID raw. Không repair/loại nến; nến đủ phút khớp OHLC; "
        "không phát hiện chữ ký lặp đầu giờ. "
    )
    content = (
        content.replace("SUMMARY_ROWS", rows)
        .replace("PARTIAL_ROWS", partial)
        .replace("RISK_ROWS", risk)
        .replace("SOURCE_ROWS", sources)
        .replace("QUALITY_TEXT", html.escape(quality_text))
        .replace("SCRIPT_BODY", controls)
        .replace("DATA_JSON", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"))
    )
    (OUT / "report.html").write_text(content, encoding="utf-8")
    print("Published saved BTC diagnostic results; no account rerun")


if __name__ == "__main__":
    main()
