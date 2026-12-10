# M5 reclaim sau khi quét extreme H1 đã hoàn tất

Đã thử 12 bộ mới, 2 đối chứng, 2 mức chi phí: 28 đường tài khoản,
1.708 chu kỳ tháng, 17,365 lượt entry. Cùng cơ hội thị trường có thể xuất hiện
ở nhiều cấu hình; số entry cộng dồn không phải số mẫu độc lập.

## Phương pháp

Extreme của 1/3/6 nến H1 liền nhau đã hoàn tất trước open M5. Mỗi extreme
vật lý chỉ xét lần quét/đóng xuyên đầu tiên, kể cả nếu bị loại về H1/body/risk.
M5 wick vượt ≥1tick rồi close quay lại ≥1tick, thân cùng hướng và close trong
nửa ủng hộ. Entry ở open M5 kế tiếp sau reclaim, hoặc sau breakout thân
≥.5ATR sweep trong ≤6 nến sau. Pending bị thay thế/hủy bởi sweep mới,
hai phía, gap, expiry, close phá mức hoặc wick vượt vùng. H1 cùng hướng
tại confirmation; snapshot hiện tại, tuổi cấu trúc ≤24h.

SL ngoài toàn vùng nến sweep + max(1tick,.05priorATR14), ATR cố định trước
nến sweep. TP toàn bộ 2.25R gross; bộ earned4R chỉ nâng khi nến đã >1R và
breakout ủng hộ. Liquidity BE sau một nến trước đóng >1R. Không partial TP,
time exit/trailing/chốt giả cuối tháng. Priority từ mốc cực trị/sweep/confirmation,
không phụ thuộc rule; không repurpose parent IDs.

## Kết quả sau chi phí stress

| Bộ | H1 bars / xác nhận / TP | Win ròng | R/tháng TB | Trung vị | Tháng dương | IQR R | 2022 | 2025 | 2026 | Lệnh/ngày | Ngày ≥3 | Vi phạm sàn |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E01 | Breaker đối chứng / 2,25R | 29.95% | -0.836 | -1.329 | 24/59 | 6.451 | +0.934 | -0.397 | -0.877 | 0.756 | 3.38% | 0 |
| E02 | Breaker đối chứng / 2,25R; earned4R | 24.03% | -0.429 | +0.153 | 31/59 | 9.055 | +1.141 | +0.205 | -1.590 | 0.723 | 3.31% | 0 |
| E03 | 1 / reclaim / 2,25R | 24.40% | -5.409 | -9.205 | 12/59 | 8.302 | -3.314 | -6.147 | -6.686 | 1.043 | 11.91% | 2 |
| E04 | 1 / reclaim / 2,25R; earned4R | 20.35% | -5.488 | -9.247 | 10/59 | 6.997 | -4.789 | -6.414 | -5.812 | 0.988 | 11.07% | 2 |
| E05 | 1 / breakout / 2,25R | 25.89% | -1.789 | -1.946 | 10/59 | 5.219 | -0.201 | -3.146 | -0.453 | 0.434 | 1.08% | 0 |
| E06 | 1 / breakout / 2,25R; earned4R | 18.59% | -2.380 | -2.251 | 9/59 | 6.017 | -0.363 | -4.716 | -1.145 | 0.430 | 1.08% | 0 |
| E07 | 3 / reclaim / 2,25R | 24.54% | -2.914 | -2.909 | 13/59 | 7.543 | -0.158 | -2.816 | -1.619 | 0.594 | 2.46% | 0 |
| E08 | 3 / reclaim / 2,25R; earned4R | 20.65% | -2.891 | -3.539 | 17/59 | 8.869 | -1.167 | -3.582 | -1.306 | 0.580 | 2.31% | 0 |
| E09 | 3 / breakout / 2,25R | 23.22% | -1.323 | -0.998 | 12/59 | 2.963 | -0.715 | -1.450 | -1.401 | 0.208 | 0.08% | 0 |
| E10 | 3 / breakout / 2,25R; earned4R | 17.80% | -1.440 | -0.999 | 7/59 | 3.374 | -0.715 | -1.739 | -1.886 | 0.206 | 0.08% | 0 |
| E11 | 6 / reclaim / 2,25R | 23.15% | -1.426 | -0.993 | 21/59 | 4.140 | -1.380 | -1.788 | +0.849 | 0.264 | 0.23% | 0 |
| E12 | 6 / reclaim / 2,25R; earned4R | 18.75% | -1.467 | -0.999 | 22/59 | 4.592 | -1.700 | -2.321 | +0.451 | 0.264 | 0.23% | 0 |
| E13 | 6 / breakout / 2,25R | 23.15% | -0.457 | +0.000 | 16/59 | 1.507 | -0.249 | -0.841 | -1.060 | 0.085 | 0.00% | 0 |
| E14 | 6 / breakout / 2,25R; earned4R | 19.44% | -0.472 | -0.996 | 11/59 | 1.982 | -0.249 | -1.091 | -1.358 | 0.085 | 0.00% | 0 |

Bộ có R trung bình cao nhất trong nhóm mới: E13,
-0.457R/tháng,
16/59 tháng dương.
Dương đồng thời 2025 và 2026: không có.
Đây là mô tả nghiên cứu; chưa tự động là phương pháp được chọn. Mục tiêu
>6R/tháng, gần như mỗi ngày ≥3 actual entry, sàn90% và profit dương đều
phải được chứng minh đồng thời, không thay mục tiêu bằng bộ đứng đầu bảng.

## Tài khoản và báo cáo

Mỗi tháng reset 10.000 USD, sàn 9.000 USD gồm floating. Risk1% current
equity cho SL và phí fill; lots làm tròn xuống, không reserve financing tương lai.
727 lượt vượt ngân sách và 6
chu kỳ vi phạm sàn được giữ nguyên, không cắt lỗ trên giấy. R/tháng =
(equity cuối tháng−10.000)/100, khác normalized tradeR.
59 tháng đầy đủ;2022/2025 có12,2026 có9. Hai tháng đầu/cuối chưa đủ,
ngày không/thiếu setup, lệnh cuối tháng mở đều được giữ. Floating không phải exit.

- report.html: entry/SL/TP, lý do entry, profit và diễn biến thắng/thua từng lệnh.
- monthly-averages.csv: trung bình số lệnh/profit/equity từng bộ.
- all-months.csv: mọi tháng, số lệnh/profit/balance/equity, gồm cả2026.
- year-comparison.csv: so sánh2022/2025/2026.

## Kiểm chứng

853 kiểm thử đạt;31 kiểm thử mới gồm16 scanner và2 runner RED→GREEN,
13 bổ sung causal/boundary checks. Scoped Ruff/format đạt. Independent source
decision replay/H1, geometry, account, admission, BE/earnedTP, exact controls,
CSV/HTTP/browser/hash đạt. Nguồn đối chứng được tái sử dụng theo hash,
scanner H1 extreme mới được kiểm chứng riêng. Quy tắc cụ thể là mô hình nghiên
cứu từ khái niệm liquidity reclaim, không tuyên bố là thuật toán ICT chuẩn.

Spread floor1.52điểm là sensitivity giả định, commission0/swap/margin là proxy
chưa xác minh live. Lịch sử đã tái sử dụng, không có holdout độc lập mới.
Không có important finding chưa xử lý hoặc minor hoãn lại. Mục tiêu vẫn active.
