# Kết quả order block M5 theo H1

Đợt này thử nguồn setup mới, không phụ thuộc tín hiệu IFVG gốc. Có 8 bộ mới,
2 đối chứng IFVG cũ, 2 mức chi phí: 20 đường tài khoản, 1.220 chu kỳ tháng,
54,170 lượt entry. Các cấu hình có thể dùng lại cùng một cơ hội thị trường.

## Phương pháp được thử

M5 đóng phá đỉnh/đáy của 6 nến trước, body cùng hướng >=0,5 ATR14 trước nến
phá. H1 đã đóng phải cùng hướng và còn gần. Chọn nến ngược cuối trong 6
nến trước làm order block, cố định high/low tại nến phá. Chờ giá hồi trong
12 nến tiếp, rồi nến cùng hướng đóng phục hồi qua mép hoặc giữa vùng; giá
tín hiệu phải tốt hơn close displacement. Khớp thật ở open M5 kế tiếp.

So sánh SL ngoài order block hoặc ngoài cả nhịp từ block tới displacement.
Buffer 0,05 ATR displacement, ít nhất một tick; lots làm tròn xuống.
Sweep gần được ghi làm evidence tham khảo. Không dựng FVG hoặc khẳng định
OHLC chứng minh lệnh của tổ chức. Mỗi nến block/hướng chỉ tạo vùng một lần.
Gap, H1 đổi/hết hạn hoặc close qua mép xa hủy setup.

TP toàn bộ mặc định 2,25R trước phí; bộ còn lại chỉ nâng toàn bộ lên 4R khi
đã trên 1R và có completed breakout cùng hướng. BE sau một nến trước đã
đóng trên 1R rồi quét liquidity và đóng ngược lại. Không partial TP,
trailing hoặc thoát vì hết thời gian.

## Kết quả sau chi phí stress

| Bộ | Entry / TP | Win ròng | R/tháng TB | Trung vị | Tháng dương | 2022 TB | 2025 TB | 2026 TB | Lệnh/ngày | Vi phạm sàn |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| B01 | IFVG cũ / 2,25R | 30.24% | -1.277 | -9.404 | 13/59 | +19.726 | -6.151 | -6.106 | 2.690 | 2 |
| B02 | IFVG cũ / 2,25R, nâng 4R khi đủ dấu hiệu | 25.24% | +1.118 | -9.267 | 18/59 | +18.864 | -0.928 | -1.327 | 2.636 | 0 |
| B03 | Order block near, SL block / 2,25R | 29.53% | -1.894 | -9.316 | 11/59 | +18.218 | -8.725 | -5.771 | 1.820 | 2 |
| B04 | Order block near, SL block / 2,25R, nâng 4R khi đủ dấu hiệu | 24.51% | -1.074 | -9.197 | 14/59 | +20.239 | -8.277 | -6.708 | 1.732 | 2 |
| B05 | Order block near, SL origin / 2,25R | 29.88% | -1.112 | -9.360 | 11/59 | +21.685 | -8.659 | -6.279 | 1.822 | 1 |
| B06 | Order block near, SL origin / 2,25R, nâng 4R khi đủ dấu hiệu | 24.17% | -1.289 | -9.242 | 14/59 | +19.285 | -8.445 | -6.957 | 1.744 | 2 |
| B07 | Order block midpoint, SL block / 2,25R | 27.35% | -4.331 | -9.429 | 8/59 | +12.546 | -8.995 | -9.269 | 1.600 | 1 |
| B08 | Order block midpoint, SL block / 2,25R, nâng 4R khi đủ dấu hiệu | 23.10% | -3.733 | -9.420 | 9/59 | +13.449 | -8.396 | -8.887 | 1.484 | 1 |
| B09 | Order block midpoint, SL origin / 2,25R | 28.76% | -1.954 | -9.454 | 9/59 | +22.200 | -9.213 | -8.386 | 1.553 | 1 |
| B10 | Order block midpoint, SL origin / 2,25R, nâng 4R khi đủ dấu hiệu | 24.46% | -1.317 | -9.470 | 12/59 | +22.739 | -7.488 | -7.922 | 1.491 | 1 |

8/8 bộ mới có R trung bình toàn kỳ âm; 8/8 bộ mới
có R trung bình năm 2026 âm. Nhóm mới dương đồng thời 2025 và 2026:
**không có**.

Bộ mới tốt nhất theo trung bình toàn kỳ là **B04**:
-1.07R/tháng,
14/59 tháng dương,
win ròng 24.51%,
1.73 lệnh/ngày.
Đây là xếp hạng nghiên cứu, chưa là khuyến nghị dùng. Cần đồng thời đạt
>6R/tháng, gần như mỗi ngày >=3 entry, sàn90% và profit dương đều.

## Bảng tài khoản

Mỗi tháng reset 10.000 USD; sàn 9.000 USD gồm floating. Risk entry1% current
equity gồm SL và phí fill, không reserve financing tương lai. Profit giữ
nguyên kể cả gap/financing: 2,005 lượt lỗ vượt ngân
sách và 18 chu kỳ vi phạm sàn trên mọi cấu hình.
Các vi phạm được hiển thị, không cắt lỗ trên giấy.

R/tháng=(equity cuối tháng−10.000)/100. Lệnh cuối tháng còn mở ghi floating,
không giả chốt. Trung bình dùng 59 tháng đầy đủ; 2022/2025 có12, 2026 có9.
Tháng đầu/cuối chưa đủ và ngày không có/thiếu setup vẫn được giữ.

- `monthly-averages.csv`: số lệnh/profit/equity trung bình tháng.
- `all-months.csv`: số lệnh, profit, balance và equity sau từng tháng.
- `year-comparison.csv`: so sánh 2022, 2025, 2026.
- HTML: từng lệnh entry/SL/TP, evidence, profit và diễn biến thắng/thua.

## Kiểm chứng và giới hạn

736 kiểm thử đạt, gồm24 kiểm thử cho thay đổi này; scoped Ruff/format đạt.
Chín artifact kiểm chứng riêng nguồn/H1, vùng SL, tài khoản, admission,
BE/earnedTP, tiền và 4 đối chứng exact raw/public. CSV/HTTP/hash và giao
diện desktop/mobile kiểm tra. Kiểm chứng đúng phép tính không chứng minh
phương pháp có lợi thế. Dữ liệu đã tái dùng, không là holdout mới.

Nguồn: https://atas.net/blog/what-are-ict-order-blocks-and-breaker-blocks-in-trading/
HTTP200 HTML/text/hash lưu ở order-block-research. Đây là nguồn giáo dục,
không chứng minh win rate; các ngưỡng M5 là proxy nghiên cứu đã khai báo.

Phí live chưa xác minh: spread floor1,52 điểm giả định; stress thêm2 điểm
spread và1 điểm slippage mỗi fill. Commission0; swap long/short3,575/3,438
điểm, triple Friday và margin4% là proxy chưa xác minh live.

Mục tiêu tối ưu win/profit dương đều vẫn chưa được xác nhận đạt.
Báo cáo: http://127.0.0.1:8765/runs/order-block-monthly/report.html
