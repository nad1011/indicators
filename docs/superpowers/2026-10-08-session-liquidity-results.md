# Quét thanh khoản phiên trên dữ liệu 2025–2026

16 cấu hình, hai mức chi phí, 704 chu kỳ tháng và 1.352 bản ghi entry.
Các cấu hình chạy độc lập, có thể dùng cùng một cơ hội thị trường.
Tất cả 32 đường tài khoản có profit tháng trung bình âm.
Mục tiêu lợi nhuận dương đều, >6R/tháng và gần mỗi ngày ≥3 entry vẫn chưa đạt.

## Rule đã thử

Quét đỉnh/đáy phiên đã hoàn tất, đóng phục hồi cùng cấu trúc H1 còn gần.
So sánh xác nhận ngay với chờ nến đóng phá đỉnh/đáy nến sweep trong 6 nến M5.
Entry open M5 tiếp theo; SL ngoài toàn vùng sweep tới xác nhận, buffer 0,05 ATR.
So sánh có/không yêu cầu TP2,25R nằm trong biên thanh khoản đối diện tại quote entry.
Short dùng biên bid cộng spread vì thoát ở ask.

TP toàn bộ 2,25R trước phí; tùy cấu hình nâng toàn bộ lên 4R khi đã trên 1R
và có breakout hỗ trợ. BE sau một nến trước đóng >1R rồi quét/reject liquidity.
Không partial TP, trailing hoặc time exit. Tối đa ba vị thế, hai admission policy.
Risk 1% equity lúc entry gồm phí fill, lots làm tròn xuống.

Giờ phiên New York 20–00, 00–06, 06–12, 12–16 là proxy nghiên cứu.
674/674 bracket Asia thiếu M5 clock do đóng cửa; giữ evidence và không dựng giá.
Nguồn có 78 setup phục hồi và 32 breakout trong cửa sổ nghiên cứu;
tự thân không đủ tần suất daytrade yêu cầu.

## Kết quả

| Bộ đại diện | Entry / lọc khoảng TP / TP | Entry cơ sở / stress | R TB tháng cơ sở / stress | Win ròng stress | Tháng dương stress |
|---|---|---:|---:|---:|---:|
| S01 | Phục hồi ngay / không / 2,25R | 76 / 77 | −1,342 / −1,451 | 17,8% | 8/21 |
| S03 | Phục hồi ngay / không / nâng 4R có điều kiện | 76 / 77 | −1,505 / −1,698 | 13,7% | 6/21 |
| S09 | Chờ breakout / không / 2,25R | 32 / 32 | −0,766 / −0,878 | 12,5% | 3/21 |
| S13 | Chờ breakout / có / 2,25R | 10 / 7 | −0,168 / −0,182 | 14,3% | 1/21 |

S13 thua ít do gần như không giao dịch, không được chọn vì thứ hạng.
Chi phí thay đổi đường tài khoản và thứ tự admission; số entry stress có thể tăng.
Tỷ lệ ngày ≥3 lệnh cao nhất chỉ 0,218%; không có cấu hình dương trung bình.
Mở rộng lên 4R hoặc lọc khoảng TP chưa khắc phục được vấn đề này.

Mỗi tháng reset $10.000, sàn floating $9.000; 1R tháng=$100.
Trung bình dùng 21 tháng đầy đủ: 12 tháng 2025, 9 tháng 2026.
Tháng 10/2026 chưa đầy đủ được giữ riêng. Balance gồm tiền chốt; equity thêm floating.
Cuối tháng lệnh mở được mark, không giả chốt: tổng 1.336 lệnh đóng, 16 lệnh mở.
24 lượt lỗ thực tế vượt ngân sách entry do gap/financing được giữ nguyên;
không có planned-risk violation hoặc chu kỳ thủng sàn trong đợt này.

## Báo cáo

- Tóm tắt: http://127.0.0.1:8765/runs/session-liquidity-monthly/results.html
- Từng trade / từng tháng: http://127.0.0.1:8765/runs/session-liquidity-monthly/report.html
- `reports/nas100/session-liquidity-monthly/monthly-averages.csv`.
- Mỗi tài khoản có CSV tháng/trade với entry/SL/TP, lý do, profit và outcome.

## Kiểm chứng và giới hạn

907 tests đạt; 15 tests mới đã RED→GREEN. Scoped Ruff/format đạt.
Independent source reducer khớp toàn stream/decision/context/region/prefix.
Audits toàn 32 account: 1.760 candidate decisions, 408 rejection, 24.946 path events,
23.610 management opportunities, 25.242 equity/margin books và 80.496 CSV cells.
16 đường không bật room check khớp exact engine trước: 352 cycles, 868 trades.
CSV/raw/public arithmetic, HTTP bytes và giao diện desktop/mobile đã đối soát.
Audit đạt không chứng minh lợi thế thị trường.

Dữ liệu 2022 cũ có OHLC đáng ngờ, không dùng làm mẫu tối ưu.
Nguồn recent đối chiếu M1 cùng nhà cung cấp, vẫn giữ 40 M5/958 H1 thiếu phút.
Không phải chứng nhận độc lập về giá thị trường; lịch sử tái dùng, chưa có holdout mới.
Spread floor 1,52 điểm, stress thêm 2 spread/1 slippage mỗi fill; commission 0,
swap/margin là proxy chưa xác minh live. Equity trong nến là cận OHLC, không phải tick path.

Nguồn khái niệm archived FXOpen được reread và kiểm tra hash;
giờ phiên/rule cụ thể do nghiên cứu này khai báo, không là claim của nguồn giáo dục.
Hướng tiếp theo: khảo sát Balanced Price Range (overlap hai FVG ngược chiều),
trước hết đo source capacity và causality. Không khuyến nghị một bộ thưa chỉ vì thua ít.
