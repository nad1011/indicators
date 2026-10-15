# IFVG xuất phát từ FVG có lực tạo vùng rõ: kết quả tháng

12 phương pháp × hai mức chi phí = 24 đường tài khoản, 1.464 chu kỳ tháng và
85,693 bản ghi entry. Lượt trước là tiến triển đã kiểm chứng: nghiên cứu BE
đã hoàn tất 36 đường tài khoản và sáu kiểm tra. Mục tiêu chiến lược vẫn chưa đạt.

Mỗi tháng New York reset về 10.000 USD, sàn 9.000 USD gồm floating. Risk lúc
entry là 1% equity cho SL và phí khớp; không dự phòng financing tương lai.
Lệnh còn mở được ghi riêng và mark theo dữ liệu cuối tháng, không tạo exit
giả hay chuyển lệnh/vốn sang tháng sau. R tháng = (equity cuối − 10.000)/100;
R từng lệnh chia risk riêng tại entry. Trung bình dùng 59 tháng đầy đủ; giữ
hai tháng thiếu, toàn bộ 2026 và 1.301 ngày quan sát gồm ngày không có lệnh.

## Phương pháp

Giả thuyết: FVG gốc hình thành bởi lực đẩy rõ có thể cho IFVG đáng tin hơn
so với mọi gap ba nến. Đây là so sánh thực tế của giả thuyết, chưa phải edge.
Thân nến giữa đo theo hướng FVG gốc, NGƯỢC hướng lệnh IFVG. ATR đo 14 true
range trước nến giữa, dùng close trước từng nến; không lấy nến giữa/entry.
Ngưỡng thân/gap so sánh inclusive bằng Decimal. Geometry và thời điểm FVG
phải khớp parent; lịch M5 từ context ATR đến inversion liên tục. H1 đã đóng
cùng hướng còn trong 24 giờ. Không dùng winner/outcome để gán Tier A.

Mọi bộ giữ thân inversion ≥.5 ATR gốc. Sáu lựa chọn formation là đối chứng;
thân ≥.5 ATR; thân ≥1 ATR; chỉ gap ≥.1 ATR; thân .5/gap .1; thân 1/gap .2.
Ngưỡng bằng 0 nghĩa là bỏ điều kiện tương ứng. Mỗi nguồn so sánh full TP2.25R
và full TP4R chỉ sau completed breakout hỗ trợ với close >1R gross.
BE chỉ theo liquidity sweep/rejection, cần một nến trước đã đóng >1R tại
quote thực thi; lệnh mới áp dụng stop sau khi nến tín hiệu đóng. SL sau vùng
6 nến M5 hoàn tất +.05 ATR inversion; tối đa ba vị thế. Không TP một phần,
không hạn giữ lệnh, không giảm risk hay thêm thống kê làm cổng lọc.

## Kết quả

| Bộ | FVG gốc: thân/gap tối thiểu theo ATR | TP | R/tháng lịch sử | R/tháng stress | Trung vị stress | Entry/tháng stress | Tháng dương stress | Ngày ≥3 entry | Chu kỳ thủng sàn |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| D01 | Đối chứng | 2.25R | +11.884 | -0.363 | -9.424 | 63.41 | 10/59 | 38.66% | 3 |
| D02 | Đối chứng | 2.25R; lên 4R khi breakout hỗ trợ | +13.575 | +1.951 | -9.589 | 61.90 | 13/59 | 39.74% | 3 |
| D03 | 0.5/0 | 2.25R | +6.408 | -3.133 | -9.367 | 55.39 | 8/59 | 36.89% | 0 |
| D04 | 0.5/0 | 2.25R; lên 4R khi breakout hỗ trợ | +6.758 | -1.245 | -9.458 | 56.34 | 11/59 | 38.82% | 1 |
| D05 | 1/0 | 2.25R | +4.146 | -2.282 | -9.405 | 41.49 | 18/59 | 34.67% | 1 |
| D06 | 1/0 | 2.25R; lên 4R khi breakout hỗ trợ | +5.897 | -0.917 | -9.210 | 41.37 | 16/59 | 34.59% | 1 |
| D07 | 0/0.1 | 2.25R | +8.001 | -1.269 | -9.405 | 62.92 | 12/59 | 44.04% | 1 |
| D08 | 0/0.1 | 2.25R; lên 4R khi breakout hỗ trợ | +11.081 | +0.820 | -9.558 | 58.05 | 15/59 | 42.74% | 2 |
| D09 | 0.5/0.1 | 2.25R | +4.326 | -3.052 | -9.381 | 58.14 | 11/59 | 40.43% | 0 |
| D10 | 0.5/0.1 | 2.25R; lên 4R khi breakout hỗ trợ | +6.060 | -1.388 | -9.354 | 52.56 | 14/59 | 38.36% | 2 |
| D11 | 1/0.2 | 2.25R | +3.270 | -2.444 | -9.132 | 38.68 | 19/59 | 31.59% | 1 |
| D12 | 1/0.2 | 2.25R; lên 4R khi breakout hỗ trợ | +4.282 | -0.927 | -9.141 | 36.15 | 19/59 | 29.13% | 0 |

Trung bình stress cao nhất là D02: +1.950934R /
+195.09 USD/tháng; trung vị -9.588773R,
13/59 tháng dương, 12/59 tháng >6R,
39.74% ngày có ≥3 entry, 3
chu kỳ thủng sàn. Equity cuối tháng trung bình 10195.09 USD.

Trong các bộ formation mới, tốt nhất D08:
+0.819631R/tháng, trung vị -9.558283R,
15/59 tháng dương, 58.05 entry/tháng,
42.74% ngày có ≥3 entry, 2
chu kỳ thủng sàn. Năm 2026 đầy đủ trung bình -1.497718R.

Không phương pháp nào chứng minh lợi nhuận đều >6R/tháng, gần như mỗi ngày
≥3 entry và không thủng sàn đồng thời. Giữ mục tiêu active/unmet.

## Capacity tín hiệu, trước mô phỏng tài khoản

- body_control: tối đa 96.23% ngày có ≥3 thời điểm tín hiệu, trước capacity/margin/floor.
- formation_body0.5: tối đa 89.47% ngày có ≥3 thời điểm tín hiệu, trước capacity/margin/floor.
- formation_body1: tối đa 66.95% ngày có ≥3 thời điểm tín hiệu, trước capacity/margin/floor.
- formation_gap0.1: tối đa 92.93% ngày có ≥3 thời điểm tín hiệu, trước capacity/margin/floor.
- formation_body0.5_gap0.1: tối đa 85.55% ngày có ≥3 thời điểm tín hiệu, trước capacity/margin/floor.
- formation_body1_gap0.2: tối đa 55.42% ngày có ≥3 thời điểm tín hiệu, trước capacity/margin/floor.

Đây là upper bound dùng tín hiệu đã hoàn tất; không phải số entry thực tế,
không là cổng mới và không loại ngày thiếu. Việc lọc formation làm giảm cơ hội
có thể khớp. Floor/capacity/margin tiếp tục quyết định entry của từng tài khoản.

## Kiểm tra và giới hạn

520 test toàn repository và 14 test mới qua; scoped Ruff/format qua. Đã quan
sát 14 NotImplemented RED trước implementation; ba fixture OHLC không hợp lệ
trong vòng GREEN được sửa thành OHLC thật hợp lệ. Hai bộ đối chứng D01=C04,
D02=C05 khớp public và raw cả hai mức phí. Author và reviewer độc lập dựng
lại toàn bộ 110.850 quyết định formation từ SQLite, gồm trường hợp reject.
Kiểm tra tài khoản đối chiếu mọi trade/month/risk/SL/TP/P&L/BE/extension/CSV,
reset và ngày có/không có entry; phạm vi cụ thể trong audit JSON.

Không tuyên bố replay độc lập toàn bộ intrabar, account admission bị từ chối
hay scanner H1/IFVG gốc. Terminal/minimum dùng exported marks với scope được
ghi rõ. Browser kiểm tra 12 bộ, 61 tháng, 2026/open filters, entry explanation,
12 cột lệnh, CSV và desktop/mobile. Nguồn/code/database hash không đổi.

Lịch sử đã tái dùng để nghiên cứu, chưa có holdout mới. Spread floor 1.52 điểm
là giả định độ nhạy; stress thêm 2 spread points và 1 adverse point mỗi fill.
Commission 0, swap long 3.575/short 3.438 points, triple Friday, margin 4% là
proxy chưa xác minh độc lập live/quá khứ. Giữ mọi gap/financing loss >1% và
floor overshoot; không clip loss. OHLC không xác định thứ tự mọi tick.
Không đặt lệnh, sửa Pine, push, merge hay commit ngoài phạm vi.

Report: http://127.0.0.1:8765/runs/ifvg-formation-monthly/report.html
