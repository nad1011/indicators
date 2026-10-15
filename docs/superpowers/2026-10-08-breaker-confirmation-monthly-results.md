# Kết quả thời điểm H1 xác nhận breaker M5

Đợt này thử nguồn setup mới, không phụ thuộc tín hiệu IFVG gốc. Có 8 bộ mới,
2 đối chứng breaker Q05/Q06, 2 mức chi phí: 20 đường tài khoản, 1.220 chu kỳ tháng,
20,508 lượt entry. Các cấu hình có thể dùng lại cùng một cơ hội thị trường.

## Phương pháp được thử

So sánh H1 cùng hướng tại failure và entry với chỉ tại entry. Cấu hình chỉ
entry cho phép chờ H1 khi chưa cùng hướng nhưng không vào ngược H1, không
kéo dài12nến retest. Formation/failure24nến,firststrictclose consumes/gaps/
tick/nearretset/knownregions giữ nguyên. So sánh body failure >=0 và >=0,5
priorATR; body ngược hướng luôn bị loại. Tất cả chỉ dùng near retest,
SL ngoài toàn vùng từ block đến failure, buffer0,05failureATR/min1tick.

TP toàn bộ mặc định 2,25R trước phí; bộ còn lại chỉ nâng toàn bộ lên 4R khi
đã trên 1R và có completed breakout cùng hướng. BE sau một nến trước đã
đóng trên 1R rồi quét liquidity và đóng ngược lại. Không partial TP,
trailing hoặc thoát vì hết thời gian.

## Kết quả sau chi phí stress

| Bộ | Entry / TP | Win ròng | R/tháng TB | Trung vị | Tháng dương | 2022 TB | 2025 TB | 2026 TB | Lệnh/ngày | Vi phạm sàn |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V01 | Breaker đối chứng / 2,25R | 29.95% | -0.836 | -1.329 | 24/59 | +0.934 | -0.397 | -0.877 | 0.756 | 0 |
| V02 | Breaker đối chứng / 2,25R, nâng 4R khi đủ dấu hiệu | 24.03% | -0.429 | +0.153 | 31/59 | +1.141 | +0.205 | -1.590 | 0.723 | 0 |
| V03 | H1 failure_and_entry, body 0ATR / 2,25R | 29.71% | -1.214 | -1.329 | 25/59 | +0.287 | -1.031 | -0.500 | 0.823 | 0 |
| V04 | H1 failure_and_entry, body 0ATR / 2,25R, nâng 4R khi đủ dấu hiệu | 24.32% | -0.593 | -0.920 | 26/59 | +0.721 | -0.506 | +0.011 | 0.802 | 0 |
| V05 | H1 failure_and_entry, body 0.5ATR / 2,25R | 30.05% | -0.818 | -1.263 | 24/59 | +0.934 | -0.397 | -0.761 | 0.756 | 0 |
| V06 | H1 failure_and_entry, body 0.5ATR / 2,25R, nâng 4R khi đủ dấu hiệu | 24.16% | -0.428 | +0.153 | 31/59 | +1.141 | +0.205 | -1.584 | 0.726 | 0 |
| V07 | H1 entry_only, body 0ATR / 2,25R | 29.36% | -1.332 | -1.506 | 25/59 | +0.581 | -0.932 | -0.207 | 0.853 | 1 |
| V08 | H1 entry_only, body 0ATR / 2,25R, nâng 4R khi đủ dấu hiệu | 24.16% | -0.627 | -0.920 | 27/59 | +1.143 | -0.545 | -0.244 | 0.839 | 0 |
| V09 | H1 entry_only, body 0.5ATR / 2,25R | 29.32% | -1.105 | -1.508 | 21/59 | +1.100 | -0.203 | -0.691 | 0.787 | 0 |
| V10 | H1 entry_only, body 0.5ATR / 2,25R, nâng 4R khi đủ dấu hiệu | 23.61% | -0.539 | -0.553 | 26/59 | +1.272 | +0.281 | -1.718 | 0.762 | 0 |

8/8 bộ mới có R trung bình toàn kỳ âm; 7/8 bộ mới
có R trung bình năm 2026 âm. Nhóm mới dương đồng thời 2025 và 2026:
**không có**.

Bộ mới tốt nhất theo trung bình toàn kỳ là **V06**:
-0.43R/tháng,
31/59 tháng dương,
win ròng 24.16%,
0.73 lệnh/ngày.
Đây là xếp hạng nghiên cứu, chưa là khuyến nghị dùng. Cần đồng thời đạt
>6R/tháng, gần như mỗi ngày >=3 entry, sàn90% và profit dương đều.

## Bảng tài khoản

Mỗi tháng reset 10.000 USD; sàn 9.000 USD gồm floating. Risk entry1% current
equity gồm SL và phí fill, không reserve financing tương lai. Profit giữ
nguyên kể cả gap/financing: 1,661 lượt lỗ vượt ngân
sách và 1 chu kỳ vi phạm sàn trên mọi cấu hình.
Các vi phạm được hiển thị, không cắt lỗ trên giấy.

R/tháng=(equity cuối tháng−10.000)/100. Lệnh cuối tháng còn mở ghi floating,
không giả chốt. Trung bình dùng 59 tháng đầy đủ; 2022/2025 có12, 2026 có9.
Tháng đầu/cuối chưa đủ và ngày không có/thiếu setup vẫn được giữ.

- `monthly-averages.csv`: số lệnh/profit/equity trung bình tháng.
- `all-months.csv`: số lệnh, profit, balance và equity sau từng tháng.
- `year-comparison.csv`: so sánh 2022, 2025, 2026.
- HTML: từng lệnh entry/SL/TP, evidence, profit và diễn biến thắng/thua.

## Kiểm chứng và giới hạn

815 kiểm thử đạt, gồm23 kiểm thử cho thay đổi này; scoped Ruff/format đạt.
Mười artifact kiểm chứng riêng nguồn/H1, vùng SL, tài khoản, admission,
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
Báo cáo: http://127.0.0.1:8765/runs/breaker-confirmation-monthly/report.html

## Yếu tố gây nhiễu khi so sánh

Membership vật lý của V05/V06 giống cấu hình đối chứng, nhưng mã setup
mới đổi thứ tự ưu tiên tại một số thời điểm. Account dùng parent setup ID
làm thứ tự phụ, nên hash chứa rule còn đổi thứ tự giữa các rule mới.
Reviewer xác nhận cả6 cặp đều có đổi ưu tiên ở các nhóm setup chung.
Số tiền từng đường tài khoản được kiểm chứng; không được quy chênh lệch
profit đó riêng cho H1/body. Báo cáo chỉ mô tả các đường tài khoản thực sự
đã chạy; chưa chứng minh quan hệ nhân quả hay cải thiện phương pháp.

Đối chứng strict-strong mới so với cũ thay đổi profit ở tháng2024-04,
2024-08 và2026-09. Chi tiết số tiền từng cặp và clocks ở
`reviewer_priority_comparison.json`. Cần nghiên cứu với ưu tiên cố định
theo dấu mốc giá/thời gian của setup trước khi kết luận tác động rule.
