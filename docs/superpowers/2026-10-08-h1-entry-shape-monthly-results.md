# So sánh bộ lọc nến sau sweep/reclaim H1

Đã kiểm thử sáu bộ mới và hai đối chứng, hai mức chi phí: 16 đường tài khoản,
976 chu kỳ tháng, 25,979 lượt entry. Cùng setup xuất hiện ở nhiều cấu hình;
tổng lượt entry không phải số mẫu độc lập.

## Quy tắc

Quét extreme của một H1 đã hoàn tất trước M5 rồi đóng quay lại ≥1tick.
Giữ H1 cùng hướng, cấu trúc tuổi≤24h, ATR14 trước sweep, mức vật lý chỉ dùng
một lần kể cả lần đầu bị loại. Chỉ thay bộ lọc thân nến và vị trí close trong
nửa nến. Entry open M5 kế tiếp; SL ngoài toàn vùng sweep +max(1tick,.05ATR).
Giữ nguyên ID và thứ tự xét setup giữa các bộ.

TP toàn bộ2.25R trước phí. Nhánh nâng4R chỉ nâng sau breakout ủng hộ đã đóng
và đạt >1R thực thi. BE chỉ sau một nến trước đã đóng >1R và liquidity rejection.
Không partialTP, time exit, trailing hay giả đóng lệnh cuối tháng.

## Kết quả sau chi phí stress

| Bộ | Bộ lọc nến / TP | Win ròng | R/tháng | Trung vị | Tháng dương | 2022 | 2025 | 2026 | Lệnh/ngày | Ngày ≥3 | Vi phạm sàn |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| F01 | Thân + nửa nến (đối chứng) / 2,25R | 24.40% | -5.409 | -9.205 | 12/59 | -3.314 | -6.147 | -6.686 | 1.043 | 11.91% | 2 |
| F02 | Thân + nửa nến (đối chứng) / 2,25R; nâng4R khi được xác nhận | 20.35% | -5.488 | -9.247 | 10/59 | -4.789 | -6.414 | -5.812 | 0.988 | 11.07% | 2 |
| F03 | Chỉ nửa nến / 2,25R | 23.15% | -7.738 | -9.438 | 5/59 | -6.543 | -8.924 | -7.137 | 1.307 | 21.75% | 2 |
| F04 | Chỉ nửa nến / 2,25R; nâng4R khi được xác nhận | 19.48% | -7.171 | -9.429 | 7/59 | -6.634 | -7.729 | -6.466 | 1.236 | 20.14% | 2 |
| F05 | Chỉ thân nến / 2,25R | 24.79% | -5.372 | -9.129 | 11/59 | -3.065 | -6.320 | -6.116 | 1.098 | 13.07% | 1 |
| F06 | Chỉ thân nến / 2,25R; nâng4R khi được xác nhận | 20.48% | -5.533 | -9.275 | 11/59 | -4.627 | -7.077 | -5.331 | 1.018 | 11.99% | 1 |
| F07 | Bỏ cả hai / 2,25R | 20.44% | -9.386 | -9.521 | 0/59 | -9.298 | -9.467 | -9.594 | 1.242 | 24.52% | 0 |
| F08 | Bỏ cả hai / 2,25R; nâng4R khi được xác nhận | 17.27% | -9.105 | -9.553 | 2/59 | -9.525 | -8.784 | -8.751 | 1.181 | 23.21% | 2 |

Bộ có trung bình cao nhất trong nhóm mới: F05,
-5.372R/tháng.
Dương đồng thời2025 và2026: không có.
Thứ hạng không chứng minh đáp ứng mục tiêu. Phải đồng thời >6R/tháng,
gần như mỗi ngày≥3 actual entries, sàn90% và profit dương đều.

## Tài khoản và báo cáo

Mỗi tháng reset10.000USD; sàn9.000USD gồm floating. Risk1% equity hiện tại
cho SL và phí fill, lots làm tròn xuống. Không dự phòng financing tương lai.
Giữ nguyên 674 lượt vượt ngân sách và
20 chu kỳ vi phạm sàn; không cắt số lỗ trên giấy.
R/tháng=(equity cuối tháng−10.000)/100. Lệnh mở cuối tháng được đánh dấu floating,
không tạo exit giả. Ngày không có lệnh và tất cả2026 được giữ.
59 tháng đầy đủ;2022/2025 có12 tháng,2026 có9; hai tháng biên chưa đầy đủ.

report.html có từng lệnh entry/SL/TP/lý do/P&L/diễn biến thắng thua.
monthly-averages.csv có trung bình; all-months.csv có tất cả tháng và số dư;
year-comparison.csv so sánh2022/2025/2026.

## Kiểm chứng và giới hạn

869 kiểm thử đạt;16 kiểm thử mới RED→GREEN. Kiểm chứng độc lập toàn source
và H1, geometry, priority, tài khoản, admission, BE/earnedTP, đối chứng chính xác;
CSV/HTTP/browser/hash đạt. Đối chứng F01/F02 khớp toàn bộ raw/public E03/E04.
Không có Important finding chưa xử lý. Mục tiêu vẫn chưa đạt.

Spread floor1.52điểm là giả định sensitivity;commission0,swap,margin là proxy
chưa xác minh live. Lịch sử đã tái sử dụng; không có holdout độc lập mới.
Các rule cụ thể là giả thuyết nghiên cứu từ liquidity reclaim.
