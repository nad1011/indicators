"""Publish saved transfer results; never execute sources or accounts."""

# ruff: noqa: E501

import csv
import gzip
import hashlib
import html
import json
from collections import Counter
from pathlib import Path

OUT = Path("reports/xauusd/az03-transfer-test-20261013")


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def inspect_losses(folder):
    records = []
    floors = []
    for line in gzip.open(folder / "AZ03-cycles.jsonl.gz", "rt", encoding="utf-8"):
        cycle = json.loads(line)
        if cycle["window"]["partial_month"]:
            continue
        floors.extend(cycle["audit"]["observed_floor"])
        for trade in cycle["result"]["trades"]:
            if trade["exit_time"] is None:
                continue
            excess = -trade["pnl_money"] - trade["entry_risk_budget_money"]
            if excess > 1e-8:
                records.append(
                    dict(
                        month=cycle["window"]["month"],
                        setup_id=trade["setup"]["setup_id"],
                        entry_time=trade["entry_time"],
                        exit_time=trade["exit_time"],
                        reason=trade["exit_reason"],
                        pnl_money=trade["pnl_money"],
                        budget=trade["entry_risk_budget_money"],
                        excess_usd=excess,
                        finance_money=trade["financing_points"] * trade["lots"] * 100,
                    )
                )
    return dict(
        count=len(records),
        max_excess_usd=max((r["excess_usd"] for r in records), default=0),
        reasons=dict(Counter(r["reason"] for r in records)),
        losses=records,
        observed_floor_events=floors,
    )


def main():
    if (OUT / "report.html").exists():
        raise FileExistsError("Published transfer report cannot be overwritten")
    manifest = json.loads((OUT / "run-artifact-manifest.json").read_text())
    assert all(hashlib.sha256((OUT / p).read_bytes()).hexdigest() == h for p, h in manifest.items())
    result = json.loads((OUT / "summary.json").read_text())
    summaries = result["results"]
    data = {}
    losses = {}
    for mode in ("NY7", "EET"):
        folder = OUT / mode
        data[mode] = {
            name: read_csv(folder / f"{name}.csv")
            for name in ("monthly", "trades", "daily", "decisions")
        }
        losses[mode] = inspect_losses(folder)
        assert losses[mode]["count"] == summaries[mode]["losses_exceeding_budget"]
    (OUT / "realized-risk-overruns.json").write_text(json.dumps(losses, indent=2), encoding="utf-8")
    rows = ""
    for mode, s in summaries.items():
        values = (
            mode,
            f"{s['mean_monthly_r']:.2f}",
            f"{s['net_win_rate'] * 100:.2f}%",
            f"{s['mean_monthly_entries']:.2f}",
            f"{s['positive_months']}/21",
            f"{s['median_monthly_r']:.2f}",
            s["zero_entry_days"],
            s["winning_realized_days_utc"],
            s["observed_floor_months"],
            s["actual_close_margin_bars"],
            s["losses_exceeding_budget"],
        )
        rows += "<tr>" + "".join(f"<td>{html.escape(str(v))}</td>" for v in values) + "</tr>"
    sources = ""
    for mode, s in summaries.items():
        for family, attribution in s["by_source"].items():
            values = (
                mode,
                family,
                attribution["entries"],
                attribution["closed"],
                f"{attribution['net_win_rate'] * 100:.2f}%",
            )
            sources += "<tr>" + "".join(f"<td>{html.escape(str(v))}</td>" for v in values) + "</tr>"
    ny = summaries["NY7"]
    partial = ny["partial_months"][0]
    content = """<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AZ03 · XAUUSD transfer test</title><style>
body{font:15px/1.6 system-ui;max-width:1300px;margin:24px auto;padding:0 18px;background:#f5f7fa;color:#243246}
h1{font-size:26px}h2{font-size:20px}table{border-collapse:collapse;background:white;width:100%;font-size:13px}
td,th{padding:8px;border-bottom:1px solid #ccd4dd;text-align:left;white-space:nowrap}
.scroll{overflow:auto;max-height:560px}select{padding:8px;margin:4px}a{color:#165796}
.notice{background:#fff4db;padding:14px;border-left:4px solid #d39725}svg{width:100%;background:white}
</style><h1>AZ03 trên XAUUSD: lợi nhuận và độ ổn định chưa đạt</h1>
<p id="lead">LEAD_TEXT</p>
<div class="notice">Kết quả mô phỏng theo hai giả định timestamp. NY7: clock server là
New York +7 giờ; EET: clock server theo Europe/Helsinki. Cả hai tương thích mức lệch
3 giờ hiện tại, nhưng khác nhau trong các tuần Mỹ/Châu Âu chuyển DST khác ngày.
Lịch giờ server lịch sử chưa được xác minh độc lập. Không chọn giả định theo lợi nhuận,
không xác nhận tính tương đương với TradingView hoặc đủ điều kiện chạy thật.</div>
<p>21 tháng đủ 01/2025–09/2026; tháng 10 tới 13/10/2026 giữ riêng.
Mỗi tháng reset 10.000 USD; 1 account R = 100 USD. R/tháng gồm equity đánh dấu cuối tháng;
win ròng tính PnL &gt;10⁻⁸ USD trên lệnh đã đóng. Vị thế chưa đóng không tạo fill thoát giả.</p>
<div class="scroll"><table><tr><th>Giả định giờ</th><th>R/tháng</th><th>Win ròng</th>
<th>Entry/tháng</th><th>Tháng dương</th><th>Median R</th><th>Ngày trống</th>
<th>Ngày thắng UTC</th><th>Tháng thủng sàn quan sát</th><th>Margin close</th><th>Lỗ vượt budget</th>
</tr>SUMMARY_ROWS</table></div>
<p>Không đạt mục tiêu &gt;4R/tháng và winrate &gt;40%; số entry cũng thấp hơn mức tham chiếu
khoảng 50/tháng. Giữ nguyên chiến lược, không tối ưu thêm vàng trong đợt này.</p>
<h2>Phân bổ entry trong tài khoản chung</h2><div class="scroll"><table><tr>
<th>Giờ</th><th>Nguồn</th><th>Entry</th><th>Đã đóng</th><th>Win ròng</th></tr>SOURCE_ROWS</table></div>
<p>Đây là phân bổ các lệnh đã được nhận trong cùng tài khoản, chịu khóa vùng và cạnh tranh
admission. Không phải backtest độc lập của từng nguồn; không suy ra lợi nhuận khi bỏ một nguồn.</p>
<h2>Chi phí, dữ liệu và rủi ro</h2>
<p>Giữ TP 2,25R, SL ngoài union cấu trúc + max(tick, 0,25 ATR gốc),
required S04/optional opening M5 protection, opening H1 consensus, liquidity sweep/rejection
BE từ open sau, một fill mỗi vùng cần cấu trúc mới, risk 1%, admission 9.000 USD,
tối đa 6 vị thế và margin 4%.</p>
<p>Spread XAUUSD native ×0,01; không áp sàn NAS100 1,52. Giá trị 100 USD/điểm giá/lot.
Swap snapshot 0,891 điểm/ngày cả hai chiều, thứ Sáu ×3. Giữ mô hình tính swap tại
UTC midnight của account nghiên cứu; chưa xác minh rollover broker hay lịch sử swap.
Commission/slippage giả định 0. Spread OHLC không phải lịch sử bid/ask theo tick;
nến vừa chạm SL/TP dùng SL trước.</p>
<p id="risks">RISK_TEXT</p>
<p>101 M5/976 H1 thiếu phút vẫn được giữ và chuyển clock kèm ID raw để audit.
Chỉ nến đã đóng được dùng; diagnostic mỗi cache dẫn xuất không phát hiện chữ ký OHLC
lặp đầu giờ. Same-provider M1 không chứng nhận giá thị trường độc lập.
Clock, chất lượng data và chi phí proxy khiến kết quả vẫn là thử nghiệm.</p>
<h2>Xem theo tháng và từng lệnh</h2>
<select id="clock"><option>NY7</option><option>EET</option></select>
<select id="month"><option value="">Tất cả tháng</option></select>
<svg id="chart" viewBox="0 0 1100 270" role="img" aria-label="R tài khoản từng tháng"></svg>
<p id="downloads"></p><div id="tables"></div>
<p><a href="summary.json">Kết quả JSON</a> · <a href="declaration.json">Khai báo trước run</a> ·
<a href="realized-risk-overruns.json">Lệnh vượt budget</a> ·
<a href="run-artifact-manifest.json">SHA256 nguồn và tài khoản</a> ·
<a href="../az03-validation-20261013/report.html">Báo cáo raw trước test</a> ·
<a href="../az03-cross-asset-review/timezone-review.md">Bằng chứng giờ server</a></p>
<script>const data=DATA_JSON;
const clock=document.getElementById('clock'),month=document.getElementById('month');
const esc=v=>String(v??'—').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
for(const m of data.NY7.monthly){const o=document.createElement('option');o.value=m.month;o.textContent=m.month+(m.partial_month==='True'?' · chưa đủ':'');month.append(o)}
const labels={monthly:'Tháng',trades:'Lệnh',daily:'Ngày',decisions:'Admission',month:'Tháng',partial_month:'Chưa đủ tháng',
entries:'Entry',net_account_r:'R ròng',ending_equity:'Equity USD',source_family:'Nguồn',source:'Loại',direction:'Hướng',entry_time:'Entry UTC giả định',
entry:'Entry',initial_stop:'SL gốc',final_stop:'SL sau BE',target:'TP 2,25R',lots:'Lot',exit_time:'Thoát UTC giả định',
exit_reason:'Lý do thoát',pnl_money:'PnL USD',risk_budget_money:'Risk USD',financing_points:'Swap điểm',be_updates:'Cập nhật BE',
date:'Ngày NY',allowed:'Nhận',reason:'Lý do',setup_quality_flags:'Cờ setup',holding_quality_flags:'Cờ khi giữ',
setup_id:'ID',decision_time:'Đánh giá UTC giả định',minimum_equity_bound:'Equity biên dưới',zero_entry_days:'Ngày trống',
observed_floor_breach:'Thủng sàn quan sát',actual_close_margin_bars:'Vi phạm margin close',conservative_margin_bars:'Cờ margin bảo thủ'};
const columns={monthly:['month','partial_month','entries','net_account_r','ending_equity','zero_entry_days','minimum_equity_bound','observed_floor_breach','actual_close_margin_bars','conservative_margin_bars'],
trades:['month','source_family','source','direction','entry_time','entry','initial_stop','final_stop','target','lots','exit_time','exit_reason','pnl_money','risk_budget_money','financing_points','be_updates','setup_quality_flags','holding_quality_flags'],
daily:['month','date','entries'],decisions:['month','decision_time','allowed','reason','setup_id']};
function draw(){const selected=data[clock.value],m=month.value;
document.getElementById('downloads').innerHTML=['monthly','trades','daily','decisions'].map(k=>`<a href="${clock.value}/${k}.csv">CSV ${labels[k]}</a>`).join(' · ');
document.getElementById('tables').innerHTML=Object.entries(columns).map(([key,cols])=>{const rows=selected[key].filter(r=>!m||r.month===m);return `<h3>${labels[key]} (${rows.length})</h3><div class="scroll"><table><thead><tr>${cols.map(k=>`<th>${esc(labels[k]||k)}</th>`).join('')}</tr></thead><tbody>${rows.map(r=>`<tr>${cols.map(k=>`<td>${esc(r[k])}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`}).join('');
const rows=selected.monthly.filter(r=>!m||r.month===m),values=rows.map(r=>Number(r.net_account_r)),lo=Math.min(-1,...values)-1,hi=Math.max(1,...values)+1;
const y=v=>235-(v-lo)/(hi-lo)*200,w=1000/rows.length;let svg=`<line x1="65" x2="1065" y1="${y(0)}" y2="${y(0)}" stroke="#8794a4"/>`;
for(const v of [lo,0,hi])svg+=`<text x="5" y="${y(v)+4}" font-size="12">${v.toFixed(1)}R</text>`;
rows.forEach((r,i)=>{const v=values[i],x=65+i*w;svg+=`<rect x="${x+3}" y="${Math.min(y(0),y(v))}" width="${Math.max(2,w-6)}" height="${Math.abs(y(v)-y(0))}" fill="${v>=0?'#40aa8b':'#d0707c'}" opacity="${r.partial_month==='True'?'.45':'1'}"><title>${esc(r.month)}: ${v.toFixed(2)}R</title></rect><text x="${x+w/2}" y="255" text-anchor="middle" font-size="10">${esc(r.month.slice(2))}</text>`});document.getElementById('chart').innerHTML=svg;
}clock.onchange=draw;month.onchange=draw;draw();</script></html>"""
    lead = (
        f"Theo giả định NY7, 21 tháng đủ có {ny['mean_monthly_r']:.2f} account R/tháng "
        f"(khoảng {ny['mean_monthly_r'] * 100:.0f} USD trên chu kỳ 10.000 USD), "
        f"win ròng {ny['net_win_rate'] * 100:.2f}%, {ny['mean_monthly_entries']:.2f} entry/tháng, "
        f"{ny['positive_months']}/21 tháng dương. Tháng 10 chưa đủ: "
        f"{partial['entries']} entry, {partial['net_account_r']:.2f}R."
    )
    risk = (
        f"NY7: không quan sát thủng sàn hay margin close; planned-risk và khóa vùng "
        f"không có vi phạm. Có {losses['NY7']['count']} lệnh đã đóng lỗ vượt budget 1% "
        f"do financing/gap; mức vượt lớn nhất {losses['NY7']['max_excess_usd']:.2f} USD. "
        f"{ny['unresolved_positions']} vị thế được đánh dấu cuối tháng, không tính là lệnh win/loss. "
        f"{ny['quality_setup_exposed_trades']} entry có cờ setup, "
        f"{ny['quality_holding_exposed_trades']} có cờ khi giữ; "
        f"{ny['h1_lineage_exposed_trades']} có ảnh hưởng H1 recursive tiềm năng. "
        "Equity/đỉnh drawdown intrabar là biên OHLC; không chứng minh đường giá tick."
    )
    content = (
        content.replace("LEAD_TEXT", html.escape(lead))
        .replace("SUMMARY_ROWS", rows)
        .replace("SOURCE_ROWS", sources)
        .replace("RISK_TEXT", html.escape(risk))
        .replace("DATA_JSON", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"))
    )
    (OUT / "report.html").write_text(content, encoding="utf-8")
    print("Published saved XAU transfer accounts; no financial rerun")


if __name__ == "__main__":
    main()
