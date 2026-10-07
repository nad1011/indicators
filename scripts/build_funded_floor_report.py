"""Explain the user's fixed funded floor without conflating peak drawdown."""

import json

from build_followup_reports import ROOT, read, render, table


def main():
    folder = "funded-floor-audit"
    review = read(folder, "review.json")
    rows = [
        [
            s["study"],
            s["configs"],
            s["both_cost_floor_passers"],
            s["basic_both_cost_passers"],
            s["combined_both_cost_passers"],
        ]
        for s in review["studies"]
    ]
    body = """<p class="notice"><b>Đã sửa cách áp dụng giới hạn theo ví dụ của bạn.</b>
Tài khoản ban đầu100.000 có sàn cố định90.000. Cần tính vốn hiện tại gồm tất cả
lãi/lỗ đã đóng và lãi/lỗ thả nổi, sau chi phí. Drawdown từ đỉnh được báo riêng.</p>
<h2>Hai con số khác nhau</h2>"""
    body += table(
        [
            ["Sàn cố định", "(100.000 − vốn thấp nhất)/100.000", "Không xuống dưới90.000"],
            ["Drawdown từ đỉnh", "(đỉnh vốn − vốn thấp sau đỉnh)/đỉnh vốn", "Chỉ số chẩn đoán"],
        ],
        ["Cách đo", "Công thức", "Vai trò mới"],
    )
    body += """<p>Ví dụ lên108.000 rồi xuống96.000: tài khoản còn trên sàn90.000,
mức giảm so với vốn ban đầu là4%, nhưng giảm từ đỉnh là11,11%. Cách kiểm tra trước
đó yêu cầu cả hai mức giảm≤10%, nên đã loại cả trường hợp còn an toàn theo sàn cố định.</p>
<p>Ví dụ lãi8.000 rồi lỗ12.000: vốn còn96.000; không phải cứ cộng12.000 lỗ là vượt10%.
Nếu balance96.000 nhưng lỗ thả nổi7.000 thì equity89.000, đã vi phạm sàn.
Các lệnh thắng và thua đều được cộng vào vốn; không đếm riêng số lệnh thua.</p>
<h2>Mô phỏng có tính đúng phần đó không?</h2>
<p>Engine tính balance sau từng lệnh bằng balance trước đó cộng P&amp;L sau chi phí.
Trong lệnh đang mở, vốn thấp nhất được tính bằng balance trước entry cộng mức P&amp;L
thả nổi thấp nhất. Trường dữ liệu max_loss_from_initial_pct đã đo đúng sàn cố định;
lỗi diễn giải trước đây là dùng thêm drawdown từ đỉnh làm cổng bắt buộc.</p>
<p>Bài kiểm tra100k thực hiện lệnh thắng+2.000, rồi lệnh sau gap lỗ10.200:
vốn thấp nhất91.800, giảm8,2% so với ban đầu. Risk ngân sách lệnh sau vẫn1% của102k;
gap có thể vượt ngân sách stop. Sàn và risk mỗi lệnh là hai điều kiện khác nhau.</p>
<h2>Đánh giá lại kết quả đã lưu</h2>"""
    body += table(
        rows,
        [
            "Đợt nghiên cứu",
            "Cấu hình",
            "Giữ sàn ở hai chi phí",
            "Qua sàn + mẫu + lợi nhuận + dữ liệu",
            "Đủ toàn bộ daytrade",
        ],
    )
    body += f"""<p>Đã phân loại lại2.184 cấu hình. Có nhiều mẫu giữ sàn tốt hơn con số
drawdown từ đỉnh từng thể hiện, nhưng chưa có mẫu đạt đồng thời trung bình1–2 lệnh/ngày,
≥3R ròng/tháng, sàn90%, mẫu đủ và kết quả dữ liệu chắc chắn ở cả hai chi phí.</p>
<p>Kiểm tra lại{review["shortlist_paths_checked"]} đường tài khoản đã lưu,
{review["shortlist_trades_checked"]:,} lệnh: vốn đáy thả nổi khớp chỉ số sàn ban đầu;
ngân sách risk≤1% vốn trước từng lệnh. Đây là các tài khoản thay thế, không cộng
số lệnh hoặc lợi nhuận giữa chúng.</p>
<h2>Quản lý lệnh mới</h2>
<p>TP mặc định2R từ giá vào thực hiện và stop ban đầu. Chỉ thử kéo dài mục tiêu
và trailing khi nến đóng xác nhận phá cấu trúc với thân mạnh hoặc FVG tiếp diễn.
BE chỉ xét sau quét đỉnh/đáy đã biết rồi đóng ngược lại; không tự bật ở+0,5R.
Mẫu quản lý mới chưa được mô phỏng trong bảng phân loại lại này.</p>
<p>Research đã lưu dùng vốn10k; ví dụ100k chỉ giải thích quy tắc và bài kiểm tra
số học. Lot cap, bước lot và margin có thể khiến mô phỏng100k khác tỷ lệ phóng đại
của10k. Số đáy vốn trênOHLC là cận bảo thủ, chưa là đường quote tick thực tế;
lịch giờCFD/swap/margin và chi phí vẫn có các proxy đã công bố.</p>
<p><a href="declaration.json">Khai báo và hash nguồn</a> ·
<a href="review.json">Kết quả phân loại</a> ·
<a href="reclassified_scoreboard.json">Toàn bộ cấu hình theo sàn mới</a> ·
<a href="shortlist_floor_checks.json">Kiểm tra vốn đáy</a></p>"""
    render(
        folder,
        "Drawdown tài khoản quỹ: sàn cố định và giảm từ đỉnh",
        body,
        "2021-10-06T17:20:00+00:00",
        "2026-10-06T17:20:00+00:00",
        review["shortlist_trades_checked"],
    )
    manifest_path = ROOT / folder / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest.update(
        performance_status="clarified_fixed_floor_no_full_daytrade_passer",
        risk_measure="fixed_initial_equity_floor",
        new_management_tested=False,
    )
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("FUNDED_FLOOR_REPORT_READY", len(rows), flush=True)


if __name__ == "__main__":
    main()
