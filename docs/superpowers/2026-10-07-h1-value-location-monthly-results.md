# H1 value-location: kết quả từng chu kỳ tháng

Đã chạy 18 phương pháp, mỗi phương pháp hai mức phí: 36 đường tài khoản,
2.196 chu kỳ tháng độc lập, 116,147 bản ghi entry. Không cộng các phương pháp
thành một tài khoản hay xem các bản ghi lặp là những lệnh độc lập.

Mỗi tháng bắt đầu lại ở 10.000 USD, sàn 9.000 USD tính cả lỗ đang mở.
Risk dự kiến 1% equity tại entry, gồm khoảng entry–SL và chi phí khớp được mô hình hóa.
Không dự phòng swap tương lai trong khối lượng. SL sau vùng 6 nến M5 đã đóng,
buffer .05 ATR gốc; tối đa 3 vị thế. Gap, spread thay đổi và phí giữ lệnh có thể
làm lỗ thực tế vượt 1% hoặc thủng sàn; các trường hợp này được giữ nguyên.

Lãi/lỗ và vị thế không mang sang tháng sau. Lệnh còn mở cuối chu kỳ vẫn ghi
“Còn mở”, profit đã chốt để trống. Equity cuối tháng gồm floating theo giá cuối
cùng quan sát, không tạo giá đóng lệnh giả. R của tháng = (equity cuối tháng
− 10.000)/100. R từng lệnh chia cho ngân sách 1% lúc entry nên là chỉ số riêng.
Trung bình và trung vị dùng 59 tháng đầy đủ; hai tháng đầu/cuối thiếu dữ liệu
vẫn hiển thị. 2026 có trong báo cáo. Ngày không có entry và ngày dưới 3 entry
vẫn tính vào thống kê 1.301 ngày trong tuần quan sát được.

## Các phương pháp

- V01–V03: đối chứng IFVG cùng hướng H1.
- V04–V06: đối chứng thêm thân inversion ≥.5 ATR gốc.
- V07–V09: entry ở nửa thuận hướng của vùng 6 nến H1 đã đóng.
- V10–V12: entry ở nửa thuận hướng của vùng 12 nến H1 đã đóng.
- V13–V15: nới vị trí thành 75% vùng 12 nến H1 đã đóng.
- V16–V18: như trên, thêm thân inversion ≥.5 ATR gốc.

Với lệnh long, vị trí = (close M5 − đáy H1)/(đỉnh H1 − đáy H1);
short phản chiếu từ đỉnh. Các bộ mới yêu cầu thân M5 thuận hướng, snapshot H1
đã đóng đúng giờ hiện tại/cùng hướng, cấu trúc không quá 24h, observation đầu
của vùng không quá 24h. Chỉ dùng extrema của H1 đã hoàn tất, không suy đoán
các giờ đóng cửa thiếu dữ liệu. Entry ở open M5 quan sát liền sau inversion.

Trong mỗi nhóm: bộ đầu TP toàn bộ 2.25R trước phí; bộ thứ hai nâng TP toàn bộ
lên 4R khi nến đóng đạt >1R và breakout cùng hướng; bộ thứ ba nâng TP khi
breakout hoặc continuation FVG ủng hộ, trailing sau vùng mới chỉ khi khóa >2R
trước phí. BE cần một nến trước đã đóng >1R, rồi một trong hai dấu hiệu:
sweep/rejection liquidity hoặc pullback FVG mạnh. Không TP một phần,
không áp hạn giữ lệnh. Cùng mục tiêu >6R ròng/tháng và gần như mỗi ngày ≥3
entry; các chỉ số thống kê chỉ tham khảo, không thêm cổng loại phương pháp.

## So sánh tháng đầy đủ

| Phương pháp | R/tháng lịch sử | R/tháng stress | Trung vị stress | Lệnh/tháng stress | Tháng dương stress | Ngày ≥3 lệnh stress | Chu kỳ thủng sàn stress |
|---|---:|---:|---:|---:|---:|---:|---:|
| V01 | +9.109 | -4.129 | -9.458 | 67.37 | 7/59 | 33.44% | 2 |
| V02 | +10.589 | -3.346 | -9.587 | 67.31 | 8/59 | 35.28% | 2 |
| V03 | +8.837 | -3.530 | -9.587 | 68.80 | 9/59 | 35.20% | 2 |
| V04 | +11.252 | -0.287 | -9.429 | 61.69 | 11/59 | 36.66% | 2 |
| V05 | +12.524 | +0.411 | -9.460 | 61.90 | 11/59 | 38.20% | 2 |
| V06 | +12.104 | +0.856 | -9.438 | 67.02 | 12/59 | 40.58% | 2 |
| V07 | +0.007 | -5.981 | -9.314 | 33.20 | 10/59 | 25.44% | 2 |
| V08 | -0.833 | -5.614 | -9.287 | 34.93 | 9/59 | 26.13% | 0 |
| V09 | -0.769 | -5.650 | -9.287 | 34.73 | 10/59 | 26.21% | 1 |
| V10 | -0.839 | -5.306 | -9.337 | 27.15 | 14/59 | 19.37% | 0 |
| V11 | -0.751 | -4.476 | -9.307 | 27.05 | 13/59 | 19.29% | 0 |
| V12 | -0.058 | -5.090 | -9.352 | 27.08 | 13/59 | 18.91% | 0 |
| V13 | -0.446 | -5.780 | -9.499 | 47.37 | 10/59 | 34.28% | 0 |
| V14 | +0.884 | -4.681 | -9.476 | 47.63 | 12/59 | 34.82% | 2 |
| V15 | +0.196 | -5.269 | -9.410 | 47.49 | 11/59 | 34.36% | 0 |
| V16 | +2.462 | -3.740 | -9.307 | 46.92 | 16/59 | 34.90% | 2 |
| V17 | +3.132 | -2.390 | -9.339 | 44.12 | 17/59 | 33.05% | 2 |
| V18 | +4.051 | -3.146 | -9.492 | 45.36 | 18/59 | 33.59% | 2 |

Bộ có trung bình stress cao nhất là V06: +0.855995R
hay +85.60 USD/tháng; vốn cuối tháng trung bình
10085.60 USD. Trung vị -9.438223R,
12/59 tháng dương, 12/59 tháng >6R,
67.02 entry/tháng, 40.58%
ngày đạt ≥3 entry. Có 2 chu kỳ thủng sàn.
Riêng các tháng đầy đủ năm 2026: trung bình -4.186161R.

Chưa có phương pháp đáp ứng đồng thời lợi nhuận đều >6R/tháng, gần như
mỗi ngày ≥3 entry và sàn vốn 90%. Không đề xuất dùng một bộ chỉ vì nó đứng
đầu về trung bình. Mục tiêu nghiên cứu còn chưa đạt.

## Kiểm tra và giới hạn

465 test toàn bộ qua trước khi chạy; 16 test mới qua, kiểm tra Ruff/format
trên ba file mới qua. Ruff toàn repository còn 8 lỗi E501 có sẵn ở các script
cũ ngoài phạm vi, không sửa file nghiên cứu đã đóng băng để làm sạch chúng.
Author và reviewer tái dựng độc lập 110.850 quyết định chọn parent từ dữ liệu H1/M5 bất biến.
Reviewer đối chiếu 21.269 vùng H1 đủ điều kiện với dữ liệu đã đóng. Author
kiểm tra các entry/P&L/SL/TP/management/reset/ngày zero/CSV và 12 đường đối chứng
V01–V06 bằng F01–F06 ở cả hai mức phí. Reviewer Sol kiểm tra độc lập phạm vi
được ghi rõ trong reviewer_account_audit.json và reviewer_code_review.json.
Không khẳng định đã replay độc lập mọi diễn biến intrabar hoặc mọi admission
bị từ chối. Browser kiểm tra 18 strat, 61 tháng, 2026, lệnh mở, chi tiết entry,
12 cột lệnh, ba chỉ số phân phối, desktop và mobile.

Lịch sử MT5 này đã dùng nhiều lần cho nghiên cứu, không phải holdout mới.
Spread tối thiểu 1.52 điểm là giả định độ nhạy; stress thêm 2 điểm spread và
1 điểm bất lợi mỗi fill. Commission 0, swap long3.575/short3.438 điểm với
tripleFriday và margin4% là proxy chưa được xác minh độc lập trong quá khứ.
Các biên OHLC bảo thủ không chứng minh extrema đối nghịch xảy ra đồng thời.
Không đặt lệnh, thay Pine, push hoặc merge.

Báo cáo: http://127.0.0.1:8765/runs/h1-value-location-monthly/report.html
