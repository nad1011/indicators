import html
import json
from pathlib import Path

p = Path("reports/nas100/h1-m5-entry-quality")
b = json.loads((p / "scoreboard.json").read_text(encoding="utf-8"))
labels = {
    "none": "Không lọc",
    "cost0.1": "Phí ước tính ≤10% SL",
    "cost0.2": "Phí ước tính ≤20% SL",
    "body0.25": "Thân thuận ≥0,25 ATR",
    "body0.5": "Thân thuận ≥0,5 ATR",
    "sweep_close": "Sweep + đóng thuận vùng trên/dưới nến",
}
stops = {"ifvg": "Sau IFVG", "sweep": "Sau wick sweep", "origin": "Sau vùng đẩy"}
rows = []
for r in b["rows"]:
    rows.append(
        "<tr>"
        + "".join(
            "<td>" + html.escape(str(v)) + "</td>"
            for v in [
                stops[r["stop_mode"]],
                labels[r["policy"]],
                "Stress" if r["cost"] == "the5ers_stress" else "Spread lịch sử",
                r["shadow_entries"],
                f"{r['mean_net_r']:+.4f}",
                f"{r['average_executable_opportunities']:.2f}",
                f"{r['fraction_days_at_least_three']:.1%}",
                r["unresolved_open_episodes"],
                r["uncertain_episodes"],
            ]
        )
        + "</tr>"
    )
text = (
    """<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>IFVG: lọc entry có cải thiện không?</title><style>body{background:#f3f5f9;color:#1c2c3f;font:16px/1.6 system-ui;margin:0}main{max-width:1100px;margin:auto;padding:20px}.notice{background:#fff0ce;padding:16px}.table{overflow:auto}table{border-collapse:collapse;background:white}td,th{padding:10px;white-space:nowrap;border-bottom:1px solid #ddd}a{color:#075baa}@media(max-width:600px){main{padding:12px}h1{font-size:25px}}</style><main><h1>IFVG: lọc entry có cải thiện không?</h1><p class="notice"><b>Cả 18 nhánh stress đều có R/lệnh trung bình âm.</b> Chưa có nhóm entry phù hợp để đưa sang tài khoản funded.</p><p>Đây là mô phỏng từng cơ hội riêng, các lệnh có thể chồng nhau. Số dưới đây là cơ hội giả lập đủ điều kiện, không phải tần suất hoặc lợi nhuận của một tài khoản.</p><p>Giữ cùng tín hiệu H1/M5, TP toàn bộ 2,25R trước phí, SL theo vùng, BE theo một trong hai dấu hiệu và không đóng theo giờ. So sánh sáu cách lọc entry. Chi phí ước tính dùng spread biết tại entry và trượt hai lần; swap thực tế trừ riêng.</p><p>Lọc phí ≤10% SL tốt nhất vẫn âm −0,0218R/cơ hội, chỉ khoảng 1,18 cơ hội/ngày và 14,8% ngày đủ ba. Các bộ có nhiều cơ hội hơn cũng âm. Thêm bộ lọc chưa tạo lợi thế sau phí.</p><div class="table"><table><tr><th>Vùng SL</th><th>Điều kiện entry</th><th>Phí</th><th>Cơ hội</th><th>R ròng/cơ hội đã đóng</th><th>Cơ hội/ngày</th><th>Ngày ≥3 cơ hội</th><th>Còn mở cuối kỳ</th><th>Dữ liệu chưa chắc</th></tr>"""
    + "".join(rows)
    + """</table></div><p><a href="scoreboard.json">36 kết quả</a> · <a href="declaration.json">Khai báo trước khi chạy</a> · <a href="../h1-m5-daily-three/report.html">78 tài khoản funded</a></p></main></html>"""
)
(p / "report.html").write_text(text, encoding="utf-8")
assert text.count("<tr>") == 37
print("QUALITY_REPORT 36 rows")
