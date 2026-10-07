"""Build a Vietnamese report that distinguishes shadow evidence from funded goals."""

import gzip
import html
import json
from pathlib import Path

OUT = Path("reports/nas100/h1-m5-pullback-entry")


def main():
    board = json.loads((OUT / "scoreboard.json").read_text(encoding="utf-8"))
    rows = board["rows"]
    stress = [r for r in rows if r["cost"] == "the5ers_stress"]
    best = max(stress, key=lambda r: r["mean_net_r"])
    capacity = max(stress, key=lambda r: r["fraction_days_at_least_three"])
    independent = json.loads((OUT / "independent_audit.json").read_text(encoding="utf-8"))
    upper_stress = max(
        r["optimistic_all_entry_doubletouch_plus_ambiguous_mean"]
        for r in independent["rows"]
        if r["cost"] == "the5ers_stress"
    )
    stops = {"ifvg": "Sau IFVG", "sweep": "Sau wick sweep", "origin": "Sau vùng đẩy"}
    anchors = {"near": "Mép gần", "midpoint": "Giữa IFVG"}
    all_negative = all(r["mean_net_r"] < 0 for r in stress)
    conclusion = (
        "Cả 12 nhánh stress đều có R/cơ hội trung bình âm."
        if all_negative
        else "Có nhánh stress dương trong mô phỏng riêng; cần kiểm tra tài khoản theo thời gian."
    )
    table = []
    for r in rows:
        with gzip.open(OUT / f"{r['id']}.json.gz", "rt", encoding="utf-8") as stream:
            artifact = json.load(stream)
        selected = set(artifact["selected_ids"])
        fields = (
            "setup_id",
            "placed_at",
            "status",
            "entry_time",
            "entry_interval_end",
            "entry_at_open",
            "entry_price",
            "initial_stop",
            "initial_target",
            "exit_time",
            "exit_reason",
            "exit_price",
            "gross_risk_points",
            "budget_points",
            "pnl_points",
            "uncertain",
            "entry_target_order_ambiguous",
            "financing_points",
        )
        detail = dict(
            summary=r,
            decisions=[
                {k: ep[k] for k in fields if k in ep} | dict(selected=ep["setup_id"] in selected)
                for ep in artifact["episodes"]
            ],
        )
        (OUT / f"{r['id']}.json").write_text(
            json.dumps(detail, ensure_ascii=False, allow_nan=False), encoding="utf-8"
        )
        cells = [
            stops[r["stop_mode"]],
            anchors[r["anchor"]],
            r["expiry_bars"],
            "Stress" if r["cost"] == "the5ers_stress" else "Spread lịch sử",
            r["shadow_entries"],
            f"{r['mean_net_r']:+.4f}",
            f"{r['average_executable_opportunities']:.2f}",
            f"{r['fraction_days_at_least_three']:.1%}",
            r["entry_target_ambiguous_episodes"],
            r["uncertain_episodes"],
            r["unresolved_open_episodes"],
        ]
        table.append(
            "<tr>"
            + "".join(f"<td>{html.escape(str(v))}</td>" for v in cells)
            + f'<td><a href="{r["id"]}.json">Dữ liệu</a></td></tr>'
        )
    page = f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>IFVG: entry khi giá hồi về vùng</title>
<style>
body{{background:#f3f5f9;color:#1c2c3f;font:16px/1.6 system-ui;margin:0}}
main{{max-width:1200px;margin:auto;padding:24px}}h1{{line-height:1.25}}
.notice{{background:#fff0ce;padding:16px;border-radius:8px}}
.table{{overflow:auto}}table{{border-collapse:collapse;background:white}}
td,th{{padding:10px;white-space:nowrap;border-bottom:1px solid #ddd}}
th{{text-align:left}}a{{color:#075baa}}dt{{font-weight:bold}}dd{{margin-bottom:12px}}
@media(max-width:600px){{main{{padding:12px}}h1{{font-size:25px}}}}
</style></head><body><main>
<h1>IFVG: entry khi giá hồi về vùng</h1>
<p class="notice"><b>{conclusion}</b> Chưa có phương pháp được xác nhận đạt yêu cầu funded.</p>
<p>Giả thuyết: chờ giá hồi về mép gần hoặc giữa IFVG giúp giảm việc đuổi giá sau inversion.
So sánh 24 nhánh: 2 vị trí entry × 2 thời hạn chờ × 3 vùng SL × 2 mức phí.</p>
<p>Giữ cấu trúc H1 đã đóng, entry M5, TP toàn bộ 2,25R trước phí, không TP một phần.
BE cần nến trước đã đóng trên 1R và có sweep/rejection <b>hoặc</b> pullback FVG mạnh.
Không giới hạn thời gian giữ lệnh. Thời hạn 6/12 nến chỉ áp dụng khi đang chờ entry.</p>
<p><b>Nhánh stress ít âm nhất:</b> {stops[best["stop_mode"]]},
{anchors[best["anchor"]]}, chờ {best["expiry_bars"]} nến:
{best["mean_net_r"]:+.4f}R/cơ hội đã đóng,
{best["average_executable_opportunities"]:.2f} cơ hội/ngày,
{best["fraction_days_at_least_three"]:.1%} ngày có ≥3 cơ hội.</p>
<p><b>Nhánh stress nhiều ngày đủ ba nhất:</b>
{capacity["fraction_days_at_least_three"]:.1%} ngày,
{capacity["mean_net_r"]:+.4f}R/cơ hội. Số lượng entry tự nó chưa tạo lợi thế.</p>
<p>Kiểm tra độc lập cũng thử cách có lợi hơn: ghi TP sau entry cho các nến
có thứ tự chưa rõ, kể cả cùng nến chạm SL và TP. Cả 12 nhánh stress vẫn âm;
nhánh ít âm nhất trong giả định này đạt {upper_stress:+.4f}R/cơ hội đã đóng.
Giữ nguyên mẫu đã đóng và lệnh còn mở. Sự bất định trong nến chưa giải thích được
lợi thế bị thiếu. Đây vẫn là kiểm tra trên dữ liệu cũ.</p>
<p><b>Cách đọc:</b> đây là các cơ hội mô phỏng độc lập, có thể chồng nhau.
Mỗi khoảng M5 có nhiều vùng chạm chỉ giữ một cơ hội theo quy tắc cố định.
Không cộng chúng thành lợi nhuận/tháng hoặc số lệnh của một tài khoản.</p>
<dl>
<dt>R ròng/cơ hội</dt><dd>Lợi nhuận sau spread, slippage và swap chia ngân sách rủi ro
của cơ hội đã đóng. Giữ riêng cơ hội còn mở; không ghi thành thắng hoặc thua.</dd>
<dt>Ngày ≥3 cơ hội</dt><dd>Tỷ lệ trên 1.301 ngày quan sát, gồm ngày không có entry và
hai ngày đầu/cuối thiếu một phần. Chưa phải tỷ lệ ngày tài khoản đặt được ≥3 lệnh.</dd>
<dt>TP cùng nến chưa rõ</dt><dd>Giá chạm TP và entry trong cùng nến nhưng chưa biết
thứ tự. Không ghi TP chắc chắn nếu giá đóng chưa chứng minh đã vượt TP sau entry.
Giữ cờ bất định ở toàn bộ kết quả sau đó.</dd>
<dt>Stress</dt><dd>Spread lịch sử cộng 2 điểm giá; trượt 1 điểm mỗi lần khớp.
Swap và margin là proxy nghiên cứu, chưa đủ để xác nhận điều kiện broker.</dd>
</dl>
<p>Lệnh entry là <b>market-on-touch</b>: chạm mức cố định thì khớp thị trường có
slippage. Giá có thể xấu hơn mức kích hoạt. OHLC không cho thời điểm khớp chính xác.</p>
<p><b>Yêu cầu tài khoản vẫn giữ nguyên:</b> risk 1% equity/lệnh, equity không dưới
90% vốn ban đầu kể cả lệnh đang mở, trung bình &gt;6R ròng/tháng và gần mỗi ngày ≥3 lệnh.
Đợt này chưa đánh giá các mục tiêu đó trên tài khoản; cần mô phỏng nhiều lệnh theo
đúng thứ tự thời gian trước khi chọn phương pháp. Dữ liệu đã dùng nghiên cứu trước,
không phải kiểm định trên mẫu mới.</p>
<div class="table"><table><thead><tr>
<th>SL</th><th>Entry</th><th>Chờ (nến M5)</th><th>Phí</th><th>Cơ hội</th>
<th>R ròng/cơ hội</th><th>Cơ hội/ngày</th><th>Ngày ≥3</th>
<th>TP cùng nến chưa rõ</th><th>Tổng bất định</th><th>Còn mở</th><th>Chi tiết</th>
</tr></thead><tbody>{"".join(table)}</tbody></table></div>
<p><a href="scoreboard.json">24 kết quả và từng ngày thiếu lệnh</a> ·
<a href="declaration.json">Khai báo trước khi chạy</a> ·
<a href="arithmetic_audit.json">Kiểm tra phép tính</a> ·
<a href="independent_audit.json">Kiểm tra độc lập và thứ tự khớp có lợi hơn</a> ·
<a href="../h1-m5-daily-three/report.html">78 mô phỏng tài khoản trước</a></p>
</main></body></html>"""
    (OUT / "report.html").write_text(page, encoding="utf-8")
    declaration = json.loads((OUT / "declaration.json").read_text(encoding="utf-8"))
    (OUT / "manifest.json").write_text(
        json.dumps(
            dict(
                run_id="nas100-h1-m5-pullback-shadow-2026-10-07",
                created_at=board["completed_at"],
                start=declaration["start"],
                end=declaration["end"],
                source="mt5_cache",
                strategy_version="h1-m5-pullback-shadow-v1",
                performance_status="shadow_only_no_candidate",
                analysis_coverage=dict(trades=0, analyses=24),
                assumptions=dict(money_mode="Independent shadow episodes"),
                warnings=["retrospective", "overlapping episodes", "no funded result claim"],
            ),
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    parent = OUT.parent / "h1-m5-daily-three" / "report.html"
    original = parent.read_text(encoding="utf-8")
    link = (
        '<p><a href="../h1-m5-pullback-entry/report.html">'
        "24 nhánh entry khi giá hồi về IFVG</a></p>"
    )
    if link not in original:
        parent.write_text(original.replace("</main>", link + "</main>"), encoding="utf-8")
    assert page.count("<tr>") == 25
    print("PULLBACK_REPORT 24 rows")


if __name__ == "__main__":
    main()
