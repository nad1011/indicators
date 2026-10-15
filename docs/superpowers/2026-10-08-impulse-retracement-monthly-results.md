# Kết quả thử vào lệnh sau nhịp hồi

Chưa có phương pháp mới đáp ứng yêu cầu. Cả 8 bộ hồi mới đều âm trung bình
sau chi phí stress. Năm 2026 vẫn âm ở cả phí cơ sở và phí stress.

Đã thử 8 bộ mới và 2 bộ IFVG cũ làm đối chứng, mỗi bộ ở 2 mức chi phí:
1.220 chu kỳ tháng và 49,614 lượt entry. Một cơ hội có thể xuất hiện trong
nhiều cấu hình, nên tổng này không phải số cơ hội độc lập.

## Cách vào lệnh được thử

Giữ hướng H1 và tín hiệu IFVG gốc. Khi nến đảo IFVG đóng đủ mạnh, cố định
đỉnh/đáy của 6 nến M5 đã đóng. Chờ giá hồi 50% hoặc 61,8% trong 12 nến tiếp
theo, rồi có nến đóng phục hồi cùng hướng. Giá tín hiệu phải tốt hơn giá
IFVG gốc; khớp thật ở open M5 kế tiếp, có spread và trượt giá.

So sánh có/không bắt buộc sweep gần. SL nằm ngoài đầu nhịp giá đã cố định,
có buffer 0,05 ATR gốc hoặc ít nhất một tick. Không dời vùng hồi theo dữ liệu
tương lai, không giả định khớp limit, không khẳng định IFVG gốc còn nguyên.

TP toàn bộ mặc định 2,25R trước phí. Bộ còn lại chỉ nâng TP toàn bộ lên 4R
khi đã trên 1R và có nến phá cấu trúc cùng hướng. BE chỉ sau một nến trước
đã đóng trên 1R, rồi có sweep liquidity và đóng ngược lại. Không chốt một
phần, trailing hoặc thoát vì hết thời gian.

## Kết quả sau chi phí stress

| Bộ | Entry / TP | Win ròng | R/tháng TB | Trung vị | Tháng dương | 2022 TB | 2025 TB | 2026 TB | Lệnh/ngày | Vi phạm sàn |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| P01 | IFVG cũ / 2,25R | 30.24% | -1.277 | -9.404 | 13/59 | +19.726 | -6.151 | -6.106 | 2.690 | 2 |
| P02 | IFVG cũ / 2,25R, nâng 4R khi đủ dấu hiệu | 25.24% | +1.118 | -9.267 | 18/59 | +18.864 | -0.928 | -1.327 | 2.636 | 0 |
| P03 | Hồi 50.0%, sweep tham khảo / 2,25R | 29.60% | -2.644 | -8.789 | 17/59 | +5.281 | +1.373 | -6.193 | 1.852 | 1 |
| P04 | Hồi 50.0%, sweep tham khảo / 2,25R, nâng 4R khi đủ dấu hiệu | 22.73% | -2.905 | -9.254 | 15/59 | +5.502 | -1.868 | -5.042 | 1.614 | 1 |
| P05 | Hồi 50.0%, sweep bắt buộc / 2,25R | 28.53% | -3.392 | -9.235 | 19/59 | +2.310 | +0.938 | -7.233 | 1.458 | 0 |
| P06 | Hồi 50.0%, sweep bắt buộc / 2,25R, nâng 4R khi đủ dấu hiệu | 21.41% | -3.610 | -9.216 | 16/59 | +2.307 | -0.853 | -6.364 | 1.357 | 2 |
| P07 | Hồi 61.8%, sweep tham khảo / 2,25R | 28.40% | -3.260 | -9.259 | 16/59 | +6.946 | -3.983 | -6.855 | 1.665 | 2 |
| P08 | Hồi 61.8%, sweep tham khảo / 2,25R, nâng 4R khi đủ dấu hiệu | 22.43% | -2.853 | -9.369 | 16/59 | +5.578 | -3.390 | -4.781 | 1.537 | 1 |
| P09 | Hồi 61.8%, sweep bắt buộc / 2,25R | 26.91% | -4.333 | -9.350 | 15/59 | +1.394 | -3.042 | -7.282 | 1.373 | 2 |
| P10 | Hồi 61.8%, sweep bắt buộc / 2,25R, nâng 4R khi đủ dấu hiệu | 21.14% | -4.164 | -9.306 | 14/59 | +0.670 | -3.030 | -6.747 | 1.343 | 2 |

Nhóm mới tốt nhất theo R trung bình là **P03**, nhưng vẫn chỉ
-2.64R/tháng, có
17/59 tháng dương và
1.85 lệnh/ngày.
Không chọn bộ này để sử dụng. Nhóm mới có trung bình dương đồng thời trong
2025 và 2026: **không có**.

## Tiền tài khoản và cách đọc báo cáo

Mỗi tháng bắt đầu lại với 10.000 USD; sàn 9.000 USD tính cả lệnh đang mở.
Risk khi vào là 1% equity hiện tại, gồm SL và phí khớp mô phỏng; lots làm
tròn xuống. P&L ròng giữ nguyên, kể cả gap và phí giữ lệnh gây lỗ vượt ngân
sách. Có 2,222 lượt lỗ vượt ngân sách và
22 chu kỳ vi phạm sàn trên toàn bộ các cấu hình.
Các vi phạm vẫn hiển thị và khiến bộ đó không đáp ứng yêu cầu.

R tài khoản/tháng = (equity cuối tháng − 10.000)/100. Báo cáo ghi riêng
balance đã chốt và floating của lệnh còn mở; không giả đóng lệnh cuối tháng.
Trung bình dùng 59 tháng đầy đủ. Năm 2022/2025 có 12 tháng, 2026 có 9 tháng
đầy đủ; các tháng đầu/cuối chưa đủ vẫn giữ trong bảng tháng.

- `monthly-averages.csv`: trung bình tháng của từng bộ và mức phí.
- `all-months.csv`: số lệnh, profit, balance và equity sau từng tháng.
- `year-comparison.csv`: so sánh riêng 2022, 2025 và 2026.
- Báo cáo HTML: từng lệnh có entry, SL, TP, nguyên nhân entry, profit và diễn
  biến quan sát được dẫn đến thắng/thua. Win ròng tách với tỷ lệ chạm TP toàn bộ.

## Kiểm chứng và giới hạn

712 kiểm thử đạt, gồm 23 kiểm thử riêng cho thay đổi này. Đã đối chiếu độc
lập nguồn tín hiệu, thời điểm H1, vùng SL, tài khoản, BE/TP, từng khoản tiền,
admission và 4 đường đối chứng nguyên bản. Chín artifact kiểm tra có phạm vi
ghi rõ; CSV, hash và giao diện desktop/mobile được kiểm tra.

Nguồn Fibonacci: https://fxopen.com/blog/en/how-to-use-fibonacci-retracements/
Mức hồi là giả thuyết nghiên cứu, không phải toàn bộ ICT OTE hoặc bằng chứng
có lợi thế. Dữ liệu đã dùng để nghiên cứu nhiều lần, không phải holdout mới.
Phí live The5ers chưa xác minh: spread tối thiểu giả định 1,52 điểm;
stress thêm 2 điểm spread và 1 điểm trượt giá mỗi fill. Commission 0,
swap long/short 3,575/3,438 điểm, ba lần vào thứ Sáu và margin 4% là proxy.

Mục tiêu giữ nguyên: >6R/tháng, gần như mỗi ngày ≥3 entry thực tế, sàn vốn
90% và lợi nhuận dương đều. Đợt này chưa đạt mục tiêu.

Báo cáo: http://127.0.0.1:8765/runs/impulse-retracement-monthly/report.html
