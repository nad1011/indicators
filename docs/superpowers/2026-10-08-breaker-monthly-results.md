# Kết quả breaker M5 theo H1

Đợt này thử nguồn setup mới, không phụ thuộc tín hiệu IFVG gốc. Có 8 bộ mới,
2 đối chứng IFVG cũ, 2 mức chi phí: 20 đường tài khoản, 1.220 chu kỳ tháng,
31,296 lượt entry. Các cấu hình có thể dùng lại cùng một cơ hội thị trường.

## Phương pháp được thử

M5 displacement phá range6, body >=0,5 prior ATR14, chọn nến ngược cuối
trong 6 nến trước làm block gốc. Quan sát cả hai hướng, chưa cần H1 cùng
hướng ở formation gốc. Trong 24 nến sau, lần close đầu tiên qua mép xa
tiêu thụ block: chỉ đạt breaker nếu >=1tick, body đảo hướng >=0,5 prior ATR
và H1 đã đóng cùng hướng mới, cấu trúc <=24h. Wick vượt mép chưa đủ.

Sau failure chờ retest mép hoặc giữa block trong 12 nến tiếp, nến đóng
cùng hướng qua mức ít nhất1tick, tốt hơn close failure. Không entry ngay
nến failure. Khớp thật ở open M5 kế tiếp. Mỗi block/hướng dùng một lần;
first failure bị từ chối không được thử lại trên block đã hỏng.

So sánh SL ngoài block hoặc toàn nhịp từ block đến failure, buffer0,05ATR
failure/min1tick, lots làm tròn xuống. Sweep gần ghi tham khảo; không
dựng FVG/MSS. Gap/H1đổi/hết hạn/close qua vùng xa hủy retest.

TP toàn bộ mặc định 2,25R trước phí; bộ còn lại chỉ nâng toàn bộ lên 4R khi
đã trên 1R và có completed breakout cùng hướng. BE sau một nến trước đã
đóng trên 1R rồi quét liquidity và đóng ngược lại. Không partial TP,
trailing hoặc thoát vì hết thời gian.

## Kết quả sau chi phí stress

| Bộ | Entry / TP | Win ròng | R/tháng TB | Trung vị | Tháng dương | 2022 TB | 2025 TB | 2026 TB | Lệnh/ngày | Vi phạm sàn |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Q01 | IFVG cũ / 2,25R | 30.24% | -1.277 | -9.404 | 13/59 | +19.726 | -6.151 | -6.106 | 2.690 | 2 |
| Q02 | IFVG cũ / 2,25R, nâng 4R khi đủ dấu hiệu | 25.24% | +1.118 | -9.267 | 18/59 | +18.864 | -0.928 | -1.327 | 2.636 | 0 |
| Q03 | Breaker near, SL block / 2,25R | 25.34% | -3.210 | -1.942 | 19/59 | +0.357 | -3.280 | -2.568 | 0.752 | 1 |
| Q04 | Breaker near, SL block / 2,25R, nâng 4R khi đủ dấu hiệu | 20.25% | -2.386 | -1.962 | 19/59 | +1.589 | -2.230 | -2.036 | 0.746 | 0 |
| Q05 | Breaker near, SL origin / 2,25R | 29.95% | -0.836 | -1.329 | 24/59 | +0.934 | -0.397 | -0.877 | 0.756 | 0 |
| Q06 | Breaker near, SL origin / 2,25R, nâng 4R khi đủ dấu hiệu | 24.03% | -0.429 | +0.153 | 31/59 | +1.141 | +0.205 | -1.590 | 0.723 | 0 |
| Q07 | Breaker midpoint, SL block / 2,25R | 24.30% | -3.986 | -4.796 | 15/59 | -2.660 | -3.376 | -3.422 | 0.809 | 0 |
| Q08 | Breaker midpoint, SL block / 2,25R, nâng 4R khi đủ dấu hiệu | 19.82% | -3.754 | -4.597 | 17/59 | -2.351 | -2.964 | -2.392 | 0.784 | 0 |
| Q09 | Breaker midpoint, SL origin / 2,25R | 28.23% | -1.972 | -1.620 | 23/59 | -0.534 | -0.065 | -0.839 | 0.806 | 0 |
| Q10 | Breaker midpoint, SL origin / 2,25R, nâng 4R khi đủ dấu hiệu | 21.94% | -1.464 | -1.594 | 22/59 | +0.224 | +0.262 | -1.607 | 0.780 | 0 |

8/8 bộ mới có R trung bình toàn kỳ âm; 8/8 bộ mới
có R trung bình năm 2026 âm. Nhóm mới dương đồng thời 2025 và 2026:
**không có**.

Bộ mới tốt nhất theo trung bình toàn kỳ là **Q06**:
-0.43R/tháng,
31/59 tháng dương,
win ròng 24.03%,
0.72 lệnh/ngày.
Đây là xếp hạng nghiên cứu, chưa là khuyến nghị dùng. Cần đồng thời đạt
>6R/tháng, gần như mỗi ngày >=3 entry, sàn90% và profit dương đều.

## Bảng tài khoản

Mỗi tháng reset 10.000 USD; sàn 9.000 USD gồm floating. Risk entry1% current
equity gồm SL và phí fill, không reserve financing tương lai. Profit giữ
nguyên kể cả gap/financing: 1,528 lượt lỗ vượt ngân
sách và 3 chu kỳ vi phạm sàn trên mọi cấu hình.
Các vi phạm được hiển thị, không cắt lỗ trên giấy.

R/tháng=(equity cuối tháng−10.000)/100. Lệnh cuối tháng còn mở ghi floating,
không giả chốt. Trung bình dùng 59 tháng đầy đủ; 2022/2025 có12, 2026 có9.
Tháng đầu/cuối chưa đủ và ngày không có/thiếu setup vẫn được giữ.

- `monthly-averages.csv`: số lệnh/profit/equity trung bình tháng.
- `all-months.csv`: số lệnh, profit, balance và equity sau từng tháng.
- `year-comparison.csv`: so sánh 2022, 2025, 2026.
- HTML: từng lệnh entry/SL/TP, evidence, profit và diễn biến thắng/thua.

## Kiểm chứng và giới hạn

792 kiểm thử đạt, gồm30 kiểm thử cho thay đổi này; scoped Ruff/format đạt.
Chín artifact kiểm chứng riêng nguồn/H1, vùng SL, tài khoản, admission,
BE/earnedTP, tiền và 4 đối chứng exact raw/public. CSV/HTTP/hash và giao
diện desktop/mobile kiểm tra. Kiểm chứng đúng phép tính không chứng minh
phương pháp có lợi thế. Dữ liệu đã tái dùng, không là holdout mới.

Nguồn: https://atas.net/blog/what-are-ict-order-blocks-and-breaker-blocks-in-trading/
HTTP200 HTML/text/hash lưu ở order-block-research; breaker-research tham chiếu nguyên hash. Đây là nguồn giáo dục,
không chứng minh win rate; các ngưỡng M5 là proxy nghiên cứu đã khai báo.

Phí live chưa xác minh: spread floor1,52 điểm giả định; stress thêm2 điểm
spread và1 điểm slippage mỗi fill. Commission0; swap long/short3,575/3,438
điểm, triple Friday và margin4% là proxy chưa xác minh live.

Mục tiêu tối ưu win/profit dương đều vẫn chưa được xác nhận đạt.
Báo cáo: http://127.0.0.1:8765/runs/breaker-monthly/report.html
