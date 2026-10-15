# ICT ordinary FVG: kết quả từng tháng và từng lệnh

Đã kiểm thử **16 phương pháp ICT mới và 2 đối chứng IFVG**, với 36 đường chi phí,
2.196 chu kỳ tháng và 28,438 bản ghi entry. **Chưa có bộ đáp ứng yêu cầu.**
Mỗi tháng reset 10.000 USD, sàn 9.000 USD gồm floating. Risk 1% equity tại entry;
SL ngoài vùng giá với buffer 0,05 ATR, TP toàn bộ 2,25R hoặc nâng lên 4R khi
có breakout ủng hộ và nến đã đóng trên 1R. BE chỉ sau một nến trước đã vượt 1R
và xuất hiện liquidity rejection. Không chốt một phần hoặc giới hạn thời gian
giữ lệnh. Tối đa 3 vị thế; chỉ thêm cùng hướng khi SL các lệnh liên quan bảo vệ
net ≥0 sau chi phí đã biết.

Entry mới cần quét pivot đã xác nhận hoặc cực trị của 6 nến trước; sau đó
MSS phá swing đối diện bằng displacement, tạo FVG thường với 3 nến, rồi hồi
về FVG và đóng reclaim. Khớp ở open M5 kế tiếp. MSS trong 12 nến sau sweep,
FVG trong 6 nến sau MSS, retest trong 6 nến sau FVG. Thân MSS/nến giữa ≥0,5
ATR14 trước nến, tính bằng Decimal. Silver Bullet dùng giờ New York
03–04, 10–11, 14–15, có điều chỉnh DST. Đây là mô hình ICT được quy tắc hóa
để nghiên cứu; các nguồn FXOpen đã tải và đọc không chứng minh lợi nhuận.

Trung bình dùng 59 tháng đầy đủ: 2022 và 2025 có 12 tháng; 2026 có 9 tháng.
Tháng 10/2021 và 10/2026 thiếu dữ liệu vẫn nằm trong report. Ngày không có
lệnh và lệnh còn mở được giữ lại. Vốn cuối tháng gồm floating; không giả đóng
lệnh. R tài khoản = (equity cuối tháng − 10.000)/100, khác tổng R từng lệnh.

Chi phí stress và so sánh năm:

| Bộ | Entry / SL / TP | Win ròng | TP toàn bộ | R/tháng TB | Trung vị | Tháng dương | 2022 TB | 2025 TB | 2026 TB | Lệnh/ngày | Chạm sàn |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| I01 | body0.5 / control / 2.25R | 30.24% | 28.22% | -1.277 | -9.404 | 13/59 | +19.726 | -6.151 | -6.106 | 2.690 | 2 |
| I02 | body0.5 / control / earned4R | 25.24% | 21.10% | +1.118 | -9.267 | 18/59 | +18.864 | -0.928 | -1.327 | 2.636 | 0 |
| I03 | ict_pivot_all / sweep / 2.25R | 29.51% | 25.62% | -0.828 | -0.541 | 26/59 | +0.243 | -0.481 | -0.859 | 0.444 | 0 |
| I04 | ict_pivot_all / sweep / earned4R | 23.73% | 16.49% | -0.360 | -0.639 | 24/59 | +0.105 | +1.143 | -0.414 | 0.436 | 0 |
| I05 | ict_pivot_all / pullback / 2.25R | 22.16% | 21.10% | -2.874 | -3.747 | 15/59 | +0.213 | -4.622 | -0.796 | 0.439 | 0 |
| I06 | ict_pivot_all / pullback / earned4R | 17.99% | 16.19% | -2.693 | -2.168 | 15/59 | -1.084 | -4.103 | +0.111 | 0.433 | 1 |
| I07 | ict_pivot_silver_bullet / sweep / 2.25R | 33.33% | 30.77% | +0.113 | +0.000 | 18/59 | +0.121 | +0.141 | +0.470 | 0.060 | 0 |
| I08 | ict_pivot_silver_bullet / sweep / earned4R | 26.92% | 24.36% | +0.379 | +0.000 | 16/59 | +0.230 | -0.135 | +0.988 | 0.060 | 0 |
| I09 | ict_pivot_silver_bullet / pullback / 2.25R | 24.00% | 22.67% | -0.318 | +0.000 | 15/59 | +0.189 | -0.819 | -0.171 | 0.058 | 0 |
| I10 | ict_pivot_silver_bullet / pullback / earned4R | 20.00% | 18.67% | -0.263 | +0.000 | 13/59 | +0.146 | -0.684 | +0.199 | 0.058 | 0 |
| I11 | ict_range_all / sweep / 2.25R | 30.88% | 26.92% | -0.477 | -0.533 | 26/59 | -0.564 | +0.673 | -1.657 | 0.713 | 0 |
| I12 | ict_range_all / sweep / earned4R | 25.03% | 17.17% | +0.127 | -0.666 | 28/59 | -0.626 | +1.276 | -0.660 | 0.700 | 0 |
| I13 | ict_range_all / pullback / 2.25R | 22.25% | 21.22% | -4.280 | -5.006 | 12/59 | -1.361 | -5.141 | -3.792 | 0.677 | 0 |
| I14 | ict_range_all / pullback / earned4R | 16.69% | 14.91% | -4.530 | -4.514 | 8/59 | -2.909 | -5.236 | -3.779 | 0.656 | 1 |
| I15 | ict_range_silver_bullet / sweep / 2.25R | 33.86% | 30.71% | +0.256 | +0.000 | 23/59 | +0.397 | -0.138 | +0.419 | 0.098 | 0 |
| I16 | ict_range_silver_bullet / sweep / earned4R | 27.56% | 20.47% | +0.428 | +0.000 | 19/59 | +0.150 | -0.492 | +0.440 | 0.098 | 0 |
| I17 | ict_range_silver_bullet / pullback / 2.25R | 23.48% | 20.87% | -0.552 | +0.000 | 15/59 | -0.059 | -1.637 | +0.125 | 0.088 | 0 |
| I18 | ict_range_silver_bullet / pullback / earned4R | 19.13% | 16.52% | -0.455 | +0.000 | 13/59 | -0.101 | -1.367 | +0.447 | 0.088 | 0 |

ICT mới có mean tốt nhất là **I16**:
+0.428R/tháng sau stress,
trung vị +0.000R,
19/59 tháng dương và
0.098 lệnh/ngày.
Bộ tốt nhất theo năm yếu hơn trong 2025/2026 là I07.
Các bộ ICT có mean cả 2025 và 2026 dương: I07.
Các số liệu dùng so sánh, không mặc định là đáp ứng yêu cầu. Mục tiêu >6R/tháng,
gần 3 entry/ngày, sàn 90% và lợi nhuận dương ổn định cần đạt đồng thời.
Bộ ít lệnh hoặc mean âm không thành công chỉ vì độ lệch chuẩn nhỏ hoặc không
chạm sàn. Dữ liệu 2025/2026 đã xem nhiều lần, không phải tập kiểm tra độc lập.

Mỗi lệnh có entry, SL, TP, lots, lý do vào/bảo vệ/thoát, P&L ròng và diễn biến
thắng/thua theo OHLC đã quan sát. Phân tích mô tả đường giá; không khẳng định
nguyên nhân thị trường khi thiếu dữ liệu hỗ trợ. Win ròng và tỷ lệ chạm TP
toàn bộ tách riêng; BE lãi nhỏ không tính là full TP. CSV từng tháng có số
lệnh, profit, balance và equity. year-comparison.csv so sánh 2022/2025/2026.

605 tests PASS, gồm 44 tests scanner/journal/grid. Các sửa lỗi đã được kiểm tra
RED→GREEN. Reviewer kiểm 247 assertions về tính nhân quả, dữ liệu tương lai và
ranh giới, cùng 32 trường hợp account tổng hợp. Author và reviewer kiểm source
được nhận/bị loại, vùng SL, risk, TP, BE, extension, reset tháng, P&L, tần suất,
CSV, độ phân tán theo tháng và 4 đối chứng. I01=A05 và I02=A06 khớp toàn bộ
raw/public economics ở cả hai mức phí. Browser kiểm 18 phương pháp, 2025/2026,
cards, chi tiết lệnh, CSV và màn hình mobile. Artifact ghi phạm vi cụ thể;
không chứng minh khớp tick thực tế hoặc bảo đảm drawdown tương lai.

Giữ nguyên 1.325 lệnh lỗ vượt ngân sách và 4 chu kỳ vi phạm sàn trên toàn bộ
36 đường mô phỏng, gồm đối chứng; không cắt bỏ số lỗ. Sizing đầu lệnh đúng
ngân sách 1%, nhưng gap và phí giữ lệnh có thể làm lỗ thực tế vượt mức này.
Spread floor 1,52 điểm là giả định độ nhạy; stress thêm 2 điểm spread và
1 điểm bất lợi mỗi fill. Commission 0, swap long 3,575/short 3,438 điểm,
triple Friday và margin 4% là proxy chưa xác minh live. Không có live orders
hoặc sửa Pine/push/merge. Mục tiêu tối ưu chưa đạt.

Report: http://127.0.0.1:8765/runs/ict-sweep-fvg-monthly/report.html
