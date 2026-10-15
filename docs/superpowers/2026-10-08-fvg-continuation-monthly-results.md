# FVG tiếp diễn theo H1: kết quả từng tháng và từng lệnh

Đã kiểm thử **16 phương pháp FVG tiếp diễn và 2 đối chứng MSS/FVG**, với 36 đường chi phí,
2.196 chu kỳ tháng và 46,663 bản ghi entry. **Chưa có bộ đáp ứng yêu cầu.**
Mỗi tháng reset 10.000 USD, sàn 9.000 USD gồm floating. Risk 1% equity tại entry;
SL ngoài vùng giá với buffer 0,05 ATR, TP toàn bộ 2,25R hoặc nâng lên 4R khi
có breakout ủng hộ và nến đã đóng trên 1R. BE chỉ sau một nến trước đã vượt 1R
và xuất hiện liquidity rejection. Không chốt một phần hoặc giới hạn thời gian
giữ lệnh. Tối đa 3 vị thế; chỉ thêm cùng hướng khi SL các lệnh liên quan bảo vệ
net ≥0 sau chi phí đã biết.

Entry mới xét mọi FVG thường cùng hướng H1, không bắt buộc MSS M5. Nến giữa
phải displacement ≥0,5 ATR14 trước nến; gap 3 nến ≥1tick. Sweep pivot đã biết
hoặc extrema 6 nến trước phải xảy ra trong 6 nến trước formation hoặc trong
pullback sau lần đầu touch, tùy cấu hình. Sweep còn mới ≤6 nến tại entry.
Trong ≤12 nến sau formation, giá chạm mép hoặc midpoint rồi đóng directional
reclaim ≥1tick; entry ở open M5 kế tiếp. Close strictly qua far edge, gap hoặc
H1 không còn aligned sẽ hủy vùng. Midpoint là giả thuyết nghiên cứu riêng,
không giả limit fill sớm. Mỗi vùng chỉ tạo tối đa một signal; duplicates theo
clock và mọi rejection vẫn được ghi lại. Hai đối chứng giữ nguyên I11/I12
của nghiên cứu MSS/FVG trước, kể cả lịch sử từng lệnh.

Trung bình dùng 59 tháng đầy đủ: 2022 và 2025 có 12 tháng; 2026 có 9 tháng.
Tháng 10/2021 và 10/2026 thiếu dữ liệu vẫn nằm trong report. Ngày không có
lệnh và lệnh còn mở được giữ lại. Vốn cuối tháng gồm floating; không giả đóng
lệnh. R tài khoản = (equity cuối tháng − 10.000)/100, khác tổng R từng lệnh.

Chi phí stress và so sánh năm:

| Bộ | Entry / SL / TP | Win ròng | TP toàn bộ | R/tháng TB | Trung vị | Tháng dương | 2022 TB | 2025 TB | 2026 TB | Lệnh/ngày | Chạm sàn |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| K01 | ict_range_all / sweep / 2.25R | 30.88% | 26.92% | -0.477 | -0.533 | 26/59 | -0.564 | +0.673 | -1.657 | 0.713 | 0 |
| K02 | ict_range_all / sweep / earned4R | 25.03% | 17.17% | +0.127 | -0.666 | 28/59 | -0.626 | +1.276 | -0.660 | 0.700 | 0 |
| K03 | continuation_before_formation_near / sweep / 2.25R | 30.34% | 26.39% | -1.684 | -2.866 | 22/59 | +1.356 | -1.280 | -0.827 | 1.161 | 0 |
| K04 | continuation_before_formation_near / sweep / earned4R | 23.82% | 17.06% | -1.466 | -1.980 | 24/59 | +1.219 | -2.577 | +1.602 | 1.118 | 0 |
| K05 | continuation_before_formation_near / pullback / 2.25R | 23.47% | 22.58% | -6.056 | -9.183 | 8/59 | -0.936 | -7.077 | -6.100 | 1.041 | 1 |
| K06 | continuation_before_formation_near / pullback / earned4R | 17.54% | 15.68% | -6.279 | -9.304 | 9/59 | -1.624 | -7.014 | -5.731 | 0.960 | 1 |
| K07 | continuation_before_formation_midpoint / sweep / 2.25R | 27.73% | 24.82% | -2.446 | -3.066 | 17/59 | -0.676 | -2.369 | +1.206 | 0.881 | 0 |
| K08 | continuation_before_formation_midpoint / sweep / earned4R | 21.36% | 15.73% | -2.327 | -3.492 | 16/59 | -1.633 | -2.083 | +3.406 | 0.855 | 0 |
| K09 | continuation_before_formation_midpoint / pullback / 2.25R | 22.69% | 21.79% | -4.725 | -4.917 | 11/59 | -1.066 | -5.948 | -3.157 | 0.772 | 0 |
| K10 | continuation_before_formation_midpoint / pullback / earned4R | 16.91% | 14.85% | -5.225 | -5.890 | 11/59 | -0.887 | -6.661 | -2.390 | 0.752 | 0 |
| K11 | continuation_pullback_near / sweep / 2.25R | 21.86% | 21.08% | -7.491 | -9.448 | 4/59 | -4.303 | -8.203 | -7.860 | 1.104 | 2 |
| K12 | continuation_pullback_near / sweep / earned4R | 17.74% | 15.74% | -7.170 | -9.543 | 6/59 | -3.820 | -8.207 | -6.556 | 1.062 | 3 |
| K13 | continuation_pullback_near / pullback / 2.25R | 22.48% | 21.59% | -7.280 | -9.338 | 5/59 | -3.968 | -8.409 | -7.433 | 1.141 | 1 |
| K14 | continuation_pullback_near / pullback / earned4R | 18.56% | 16.33% | -6.811 | -9.321 | 8/59 | -3.419 | -7.550 | -6.818 | 1.123 | 2 |
| K15 | continuation_pullback_midpoint / sweep / 2.25R | 21.50% | 20.59% | -7.341 | -9.509 | 4/59 | -4.623 | -7.614 | -7.375 | 1.032 | 3 |
| K16 | continuation_pullback_midpoint / sweep / earned4R | 16.47% | 15.10% | -7.263 | -9.521 | 6/59 | -4.939 | -8.081 | -6.371 | 0.974 | 2 |
| K17 | continuation_pullback_midpoint / pullback / 2.25R | 21.34% | 20.34% | -7.288 | -9.483 | 4/59 | -4.646 | -7.877 | -7.881 | 1.014 | 1 |
| K18 | continuation_pullback_midpoint / pullback / earned4R | 16.68% | 15.26% | -6.996 | -9.326 | 5/59 | -4.961 | -7.976 | -6.140 | 0.989 | 1 |

FVG tiếp diễn mới có mean tốt nhất là **K04**:
-1.466R/tháng sau stress,
trung vị -1.980R,
24/59 tháng dương và
1.118 lệnh/ngày.
Bộ tốt nhất theo năm yếu hơn trong 2025/2026 là K03.
Các bộ FVG tiếp diễn có mean cả 2025 và 2026 dương: không có.
Các số liệu dùng so sánh, không mặc định là đáp ứng yêu cầu. Mục tiêu >6R/tháng,
gần 3 entry/ngày, sàn 90% và lợi nhuận dương ổn định cần đạt đồng thời.
Bộ ít lệnh hoặc mean âm không thành công chỉ vì độ lệch chuẩn nhỏ hoặc không
chạm sàn. Dữ liệu 2025/2026 đã xem nhiều lần, không phải tập kiểm tra độc lập.

Mỗi lệnh có entry, SL, TP, lots, lý do vào/bảo vệ/thoát, P&L ròng và diễn biến
thắng/thua theo OHLC đã quan sát. Phân tích mô tả đường giá; không khẳng định
nguyên nhân thị trường khi thiếu dữ liệu hỗ trợ. Win ròng và tỷ lệ chạm TP
toàn bộ tách riêng; BE lãi nhỏ không tính là full TP. CSV từng tháng có số
lệnh, profit, balance và equity. year-comparison.csv so sánh 2022/2025/2026.

644 tests PASS, gồm 39 tests scanner/journal/grid. Các sửa lỗi đã được kiểm tra
RED→GREEN. Reviewer kiểm 255 assertions về tính nhân quả, dữ liệu tương lai và
ranh giới, cùng 32 trường hợp account tổng hợp. Author và reviewer kiểm source
được nhận/bị loại, vùng SL, risk, TP, BE, extension, reset tháng, P&L, tần suất,
CSV, độ phân tán theo tháng và 4 đối chứng. K01=I11 và K02=I12 khớp toàn bộ
raw/public economics ở cả hai mức phí. Browser kiểm 18 phương pháp, 2025/2026,
cards, chi tiết lệnh, CSV và màn hình mobile. Artifact ghi phạm vi cụ thể;
không chứng minh khớp tick thực tế hoặc bảo đảm drawdown tương lai.

Giữ nguyên 1,694 lệnh lỗ vượt ngân sách và
38 chu kỳ vi phạm sàn trên toàn bộ
36 đường mô phỏng, gồm đối chứng; không cắt bỏ số lỗ. Sizing đầu lệnh đúng
ngân sách 1%, nhưng gap và phí giữ lệnh có thể làm lỗ thực tế vượt mức này.
Spread floor 1,52 điểm là giả định độ nhạy; stress thêm 2 điểm spread và
1 điểm bất lợi mỗi fill. Commission 0, swap long 3,575/short 3,438 điểm,
triple Friday và margin 4% là proxy chưa xác minh live. Không có live orders
hoặc sửa Pine/push/merge. Mục tiêu tối ưu chưa đạt.

Report: http://127.0.0.1:8765/runs/fvg-continuation-monthly/report.html
