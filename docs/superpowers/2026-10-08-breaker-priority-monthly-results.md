# Breaker: so sánh với thứ tự entry cố định

Đã loại sai lệch do mã setup chứa rule. Cùng một cơ hội thị trường nay có
cùng thứ tự xét entry trên mọi bộ; không đổi parent ID, risk hay quản lý lệnh.
Thứ tự tái dựng từ block candle, hướng gốc, formation, failure và signal time.
Nguồn setup giữ nguyên từng byte; kiểm chứng scanner được tái sử dụng theo hash,
không tuyên bố có lượt scanner hoặc mẫu thị trường mới.

Đã tính lại 20 đường tài khoản / 1.220 chu kỳ / 20,497 lượt entry.
59 tháng đầy đủ, 2 tháng đầu/cuối chưa đủ; năm2026 có9 tháng đầy đủ.

| Bộ | H1 / body / TP | Win ròng | R/tháng TB | Trung vị | Tháng dương | IQR R | 2025 | 2026 | Lệnh/ngày |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| W01 | Đối chứng / 2,25R | 29.95% | -0.836 | -1.329 | 24/59 | 6.451 | -0.397 | -0.877 | 0.756 |
| W02 | Đối chứng / 2,25R; earned 4R | 24.03% | -0.429 | +0.153 | 31/59 | 9.055 | +0.205 | -1.590 | 0.723 |
| W03 | failure_and_entry / 0ATR / 2,25R | 29.71% | -1.214 | -1.329 | 25/59 | 8.300 | -1.031 | -0.500 | 0.823 |
| W04 | failure_and_entry / 0ATR / 2,25R; earned 4R | 24.32% | -0.593 | -0.920 | 26/59 | 10.023 | -0.506 | +0.011 | 0.802 |
| W05 | failure_and_entry / 0.5ATR / 2,25R | 29.95% | -0.836 | -1.329 | 24/59 | 6.451 | -0.397 | -0.877 | 0.756 |
| W06 | failure_and_entry / 0.5ATR / 2,25R; earned 4R | 24.03% | -0.429 | +0.153 | 31/59 | 9.055 | +0.205 | -1.590 | 0.723 |
| W07 | entry_only / 0ATR / 2,25R | 29.27% | -1.350 | -1.506 | 25/59 | 8.545 | -0.932 | -0.322 | 0.853 |
| W08 | entry_only / 0ATR / 2,25R; earned 4R | 24.09% | -0.628 | -0.920 | 27/59 | 10.983 | -0.545 | -0.250 | 0.838 |
| W09 | entry_only / 0.5ATR / 2,25R | 29.32% | -1.105 | -1.508 | 21/59 | 7.020 | -0.203 | -0.691 | 0.787 |
| W10 | entry_only / 0.5ATR / 2,25R; earned 4R | 23.61% | -0.539 | -0.553 | 26/59 | 10.990 | +0.281 | -1.718 | 0.762 |

Bộ tốt nhất trong nhóm so sánh: W06,
-0.429R/tháng sau stress,
31/59 tháng dương.
Nhóm dương đồng thời2025+2026: không có.
Chưa đạt lợi nhuận >6R/tháng, gần như mỗi ngày >=3entry hoặc profit dương đều.
Ngay cả khi nhận mọi tín hiệu nguồn trên1.301ngày quan sát, bộ nhiều cơ hội nhất
chỉ có 1.156setup/ngày,
12.38%ngày có>=3setup. Đây là
giới hạn trước mọi bước từ chối risk/capacity, nên nới capacity không giải quyết
được mục tiêu tần suất.6tín hiệu nguồn cuối tuần được liệt kê riêng trong audit.
Đối chứng và bộ strict/strong có cùng lệnh vật lý và tiền theo từng tháng,
được kiểm chứng riêng. Không coi khác biệt namespace là lợi thế.

Mỗi tháng reset10.000USD, sàn9.000USD gồm floating. Risk1% equity entry gồm
SL/phí fill; lots làm tròn xuống. SL ngoài vùng origin+.05ATR/min1tick.
FullTP2.25R gross; earned4R chỉ khi nến đã >1R và breakout ủng hộ.
BE liquidity rejection sau một nến trước đóng >1R. Không partial, time exit,
trailing hay chốt giả cuối tháng. Lệnh mở cuối tháng tính floating.
R/tháng=(equity cuối tháng−10.000)/100.

Đã giữ 1,669 lượt vượt ngân sách bởi gap/financing,
1 chu kỳ vi phạm sàn trên toàn bộ20đường.
Các lượt entry giữa các cấu hình có thể dùng cùng một cơ hội thị trường.

822 kiểm thử đạt;7 kiểm thử mới RED→GREEN; scoped Ruff/format đạt.
Kiểm chứng tài khoản/geometry/admission/BE/TP/priority/controls/CSV/browser
đạt. Chi phí spreadfloor1.52, commission0, swap/margin là proxy chưa xác minh live;
lịch sử đã tái dùng, không phải holdout độc lập.

- report.html: từng lệnh, entry/SL/TP, lý do, profit và diễn biến thắng/thua.
- monthly-averages.csv: trung bình tháng theo từng bộ.
- all-months.csv: số lệnh, profit, balance/equity từng tháng, kể cả2026.
- year-comparison.csv: so sánh2022/2025/2026.
- outcome-diagnosis.csv: đóng góp TP/SL/BE và thời gian giữ theo năm, chỉ mô tả.

Quyết định triển khai: dùng bản account riêng để giữ nguyên báo cáo cũ và
parent IDs; chi phí là thêm một bản account cần bảo trì. Không có minor hoãn lại.
Mục tiêu vẫn đang tiếp tục; nhóm breaker này chưa phù hợp để chọn chạy funded.
