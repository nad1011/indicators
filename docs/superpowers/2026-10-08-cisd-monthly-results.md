# Kết quả CISD M5 theo H1

8 cấu hình CISD mới, 2 đối chứng IFVG, 2 mức phí: 20 đường tài khoản,
1.220 chu kỳ tháng, 75,937 lượt entry. Các cấu hình có thể dùng lại cùng
một cơ hội; tổng lượt entry không phải số setup độc lập.

## Cách vào lệnh

CISD xác nhận khi M5 đóng qua giá open của nến đầu trong chuỗi nến ngược
liên tiếp gần nhất. H1 đã đóng phải cùng hướng, cấu trúc không quá 24 giờ.
Thân xác nhận >=0,5 ATR14 của các nến trước; close qua mức open >=1 tick.
Chuỗi 1–12 nến, nến ngược cuối nằm trong 6 nến trước. Wick vượt mức chưa đủ.

So sánh entry trực tiếp sau xác nhận với chờ retest trong 12 nến sau:
giá chạm mức CISD rồi đóng cùng hướng, tốt hơn close xác nhận ban đầu.
Khớp thực tế ở open M5 kế tiếp. Sweep gần trong 12 nến là tham khảo hoặc
bắt buộc tùy cấu hình. Gap, H1 đổi/hết hạn hoặc close qua vùng xa hủy retest.

SL ngoài toàn vùng từ nến đầu chuỗi đến nến xác nhận, buffer 0,05 ATR,
ít nhất 1 tick. TP toàn bộ 2,25R trước phí; cấu hình còn lại nâng lên 4R
khi có breakout đã đóng và close thực thi >1R. BE chỉ sau một nến trước
đã đóng >1R, rồi quét liquidity và đóng ngược. Không partial TP hoặc time exit.

## So sánh sau chi phí stress

| Bộ | Entry / sweep / TP | Win ròng | R/tháng | Tháng dương | 2022 | 2025 | 2026 | Lệnh/ngày | Vi phạm sàn |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| D01 | IFVG đối chứng / 2,25R | 30.24% | -1.277 | 13/59 | +19.726 | -6.151 | -6.106 | 2.690 | 2 |
| D02 | IFVG đối chứng / 2,25R; nâng 4R khi đủ dấu hiệu | 25.24% | +1.118 | 18/59 | +18.864 | -0.928 | -1.327 | 2.636 | 0 |
| D03 | CISD direct, sweep tham khảo / 2,25R | 31.84% | +3.057 | 10/59 | +41.626 | -8.247 | -7.016 | 3.560 | 0 |
| D04 | CISD direct, sweep tham khảo / 2,25R; nâng 4R khi đủ dấu hiệu | 27.36% | +3.522 | 11/59 | +41.760 | -9.654 | -1.469 | 3.165 | 1 |
| D05 | CISD direct, sweep bắt buộc / 2,25R | 31.03% | +0.359 | 11/59 | +29.950 | -8.630 | -4.977 | 2.766 | 1 |
| D06 | CISD direct, sweep bắt buộc / 2,25R; nâng 4R khi đủ dấu hiệu | 25.77% | +0.170 | 13/59 | +25.851 | -8.509 | -2.160 | 2.639 | 2 |
| D07 | CISD retest, sweep tham khảo / 2,25R | 29.60% | -2.539 | 10/59 | +17.720 | -9.043 | -6.601 | 2.238 | 0 |
| D08 | CISD retest, sweep tham khảo / 2,25R; nâng 4R khi đủ dấu hiệu | 24.97% | -1.596 | 12/59 | +20.704 | -6.156 | -9.443 | 2.142 | 1 |
| D09 | CISD retest, sweep bắt buộc / 2,25R | 27.00% | -5.315 | 9/59 | +2.794 | -7.787 | -7.348 | 1.620 | 2 |
| D10 | CISD retest, sweep bắt buộc / 2,25R; nâng 4R khi đủ dấu hiệu | 22.79% | -3.957 | 12/59 | +5.630 | -5.433 | -7.089 | 1.646 | 2 |

Bộ CISD có R trung bình toàn kỳ cao nhất: **D04**,
+3.522R/tháng,
win ròng 27.36%,
11/59 tháng dương.
Cấu hình CISD dương đồng thời 2025 và 2026: **không có**.
Đây là xếp hạng lịch sử; chưa chứng minh đạt mục tiêu >6R/tháng,
gần như mỗi ngày >=3 entry, giữ sàn 90% và profit dương đều.

## Đọc bảng tài khoản

Mỗi tháng reset 10.000 USD, sàn equity 9.000 USD gồm lệnh đang mở.
Risk mỗi entry 1% equity lúc vào gồm SL và phí fill, lots làm tròn xuống.
R tháng=(equity cuối tháng−10.000)/100. Balance là tiền đã chốt;
equity gồm floating. Cuối tháng không giả thoát lệnh.
Trung bình dùng 59 tháng đầy đủ; 2022/2025 có 12 tháng, 2026 có 9 tháng.
Giữ tháng đầu/cuối chưa đủ và ngày không có hoặc thiếu entry.

Không reserve swap tương lai, không cắt số lỗ trên giấy:
2,746 lượt lỗ vượt ngân sách entry và
17 chu kỳ vi phạm sàn trên toàn bộ 20 đường tài khoản.

- `monthly-averages.csv`: số lệnh/profit/equity trung bình mỗi tháng.
- `all-months.csv`: từng tháng có bao nhiêu lệnh, profit, balance và equity.
- `year-comparison.csv`: 2022, 2025 và 2026.
- HTML/từng account CSV: entry/SL/TP, lý do, profit và diễn biến thắng/thua.

## Kiểm chứng

762 kiểm thử đạt, gồm 26 kiểm thử riêng; 5 file scoped Ruff/format đạt.
Chín artifact kiểm chứng nguồn/H1, vùng SL, tiền, BE/earned TP, admission,
giao diện và 4 đối chứng exact raw/public. Dữ liệu và mã giữ nguyên hash.
Đúng phép tính không chứng minh có lợi thế: lịch sử đã tái dùng,
chưa có holdout mới. Kiểm tra account có phạm vi như từng artifact;
không tái dựng toàn bộ mọi intrabar path và mọi pre-admission skip.

Nguồn giáo dục đã lưu HTML/text/hash:
https://www.luxalgo.com/library/concept/change-in-state-of-delivery/
https://www.luxalgo.com/library/indicator/cisd-projections/
Nguồn giải thích pattern, không chứng minh lợi nhuận.

Phí live chưa xác minh: spread floor 1,52 điểm là giả định;
stress thêm 2 điểm spread và 1 điểm slippage mỗi fill. Commission 0,
swap long/short 3,575/3,438 điểm, triple Friday, margin 4% là proxy.

Báo cáo: http://127.0.0.1:8765/runs/cisd-monthly/report.html
Mục tiêu tối ưu vẫn đang mở; không chọn cấu hình chỉ vì thứ hạng cao.

## Chẩn đoán 2025–2026

Ở D03 (CISD trực tiếp, sweep tham khảo, TP 2,25R), mức phí cơ sở cho
win ròng 45,85% năm 2022, 27,53% năm 2025 và 29,69% năm 2026.
R tài khoản trung bình tháng lần lượt +147,32 / −3,72 / −0,18.
Phí stress cho +41,63 / −8,25 / −7,02R/tháng. Đây là những đường tài
khoản khác nhau: phí thay đổi cả entry được nhận và thời điểm chặn sàn,
không thể coi chênh lệch lợi nhuận là phép trừ phí trên cùng danh sách lệnh.

24 nhóm mô tả của D03/D04/D07/D08 lưu trong
`reports/nas100/cisd-context-diagnostic/cohorts.csv`. Chỉ tính lệnh đã đóng
ở tháng đầy đủ; không suy ra loại bỏ nhóm nào sẽ có account tốt hơn.
Quan sát cho thấy phương pháp giảm hiệu quả ngay ở mức phí cơ sở.
Không có bằng chứng chỉ chỉnh ngưỡng CISD sẽ phục hồi pattern năm 2022.
