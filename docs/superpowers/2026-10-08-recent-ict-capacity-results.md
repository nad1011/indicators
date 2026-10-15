# Kết quả ICT trên dữ liệu 2025–2026

Chưa tìm được phương pháp đáp ứng đồng thời lợi nhuận >6R/tháng, lợi nhuận
đều giữa các tháng, gần mỗi ngày ≥3 lệnh và sàn equity 90% với risk 1%.

Đã chạy 24 cấu hình, hai mức chi phí, 1.056 chu kỳ tháng. Mỗi chu kỳ bắt đầu
$10.000, sàn floating $9.000. Có 21 tháng đầy đủ: 12 tháng năm 2025 và 9 tháng
năm 2026; tháng 10/2026 hiện riêng vì dữ liệu kết thúc ngày 06/10. Tổng 54.892
bản ghi entry có lặp giữa các cấu hình, không phải 54.892 cơ hội độc lập.

## Các phương pháp đã so sánh

- IFVG theo cấu trúc H1, không thêm lọc độ mạnh nến; SL ngoài cực trị 6 nến M5.
- IFVG thêm thân H1 cùng hướng và thân M5 ≥0,5 ATR trước tín hiệu; cùng SL.
- FVG tiếp diễn: quét thanh khoản trong pullback, M5 đóng reclaim rồi entry
  ở open kế tiếp; SL ngoài toàn vùng pullback đã quan sát.

Mỗi phương pháp so sánh tối đa 1 vị thế, 3 vị thế, 3 vị thế chỉ thêm cùng hướng
khi SL các lệnh liên quan đã bảo vệ kết quả ròng ≥0, và 6 vị thế. Đây là giới
hạn vị thế đồng thời, không phải ép số lệnh mỗi ngày.

TP toàn bộ 2,25R trước phí; bản mở rộng TP toàn bộ 4R cần nến đóng >1R và
breakout hỗ trợ đã hoàn tất. BE chỉ sau một nến đóng trước đó >1R rồi có quét
và rejection liquidity. Không TP một phần, trailing hay ép thoát cuối tháng.
Lệnh mở cuối chu kỳ được đánh dấu theo giá quan sát cuối, không tạo exit giả
và không chuyển sang tài khoản tháng kế tiếp.

## Những con số dễ gây hiểu nhầm

| Cấu hình | Chi phí | R trung bình/tháng | R tháng trung vị | Tháng có lãi | Ngày ≥3 entry | Tháng thủng sàn |
|---|---|---:|---:|---:|---:|---:|
| R16: IFVG + thân H1, 6 vị thế, TP mở rộng khi có xác nhận | Spread lịch sử có sàn giả định | +6,64 | −9,42 | 7/21 | 50,8% | 0 |
| Cùng R16 | Stress | −3,11 | −9,37 | 5/21 | 41,6% | 1 |
| R14: IFVG + thân H1, 3 vị thế có SL bảo vệ, TP mở rộng | Stress | +0,50 | −9,17 | 7/21 | 46,0% | 0 |

R16 đạt trung bình >6R ở mức chi phí thấp, nhưng 14/21 tháng không có lãi.
Tháng tốt nhất +66,39R kéo trung bình lên; 13 tháng dưới −9R. Năm 2025 trung
bình +8,18R/tháng, năm 2026 +4,59R/tháng. Khi tăng chi phí, lợi nhuận trung
bình âm và có tháng thủng sàn. Không chọn R16 cho yêu cầu lợi nhuận đều.

R14 có trung bình cao nhất trong các đường stress, nhưng năm 2026 trung bình
−0,07R/tháng. Không có cấu hình stress nào có trung bình cả 2025 và 2026 dương.
Tỷ lệ ngày ≥3 entry cao nhất của toàn bộ so sánh là 61,0%; chưa gần đủ mọi ngày.
FVG tiếp diễn trong nhóm này cũng không giải quyết được vấn đề lợi nhuận/tần suất.

Nhiều tháng gần sàn khiến simulator không thể nhận thêm risk 1% và vẫn bảo vệ
sàn $9.000 theo giá/SL đã biết. Vì vậy, nâng giới hạn vị thế không tự khắc phục
ngày thiếu lệnh; nó còn có thể đưa tài khoản về gần sàn nhanh hơn. Các ngưỡng
thống kê phụ không được dùng để loại kết quả trong bảng này.

## Risk và dữ liệu

Tất cả risk dự kiến tại entry nằm trong 1% equity lúc entry, gồm SL và chi phí
khớp mô phỏng; lots làm tròn xuống. Có 2.600 bản ghi lỗ thực tế vượt ngân sách
và 40 chu kỳ thủng sàn trên tất cả đường kết quả. Gap và phí giữ lệnh vẫn được
tính thật; không cắt lỗ bằng phép tính để tạo kết quả đạt yêu cầu.
Sàn được đánh giá theo cận dưới equity từ OHLC M5. Khi có lệnh hai hướng,
các cực trị bất lợi không được chứng minh xảy ra đồng thời; đây là cận bảo thủ,
không phải đường equity tick thực tế hay mức lỗ được bảo đảm khi giao dịch live.

Dữ liệu 2021–2022 cũ có dấu hiệu nến M5 đầu giờ chứa thông tin cả giờ, nên
không dùng lợi nhuận 2022 làm mẫu tối ưu. Run này dùng cache riêng từ tháng
12/2024 để warmup, chỉ tính tài khoản từ tháng 01/2025. M5/H1 được đối chiếu
M1 cùng nhà cung cấp; vẫn giữ 40 M5 và 958 H1 thiếu phút. Mỗi trade có ghi chú
cửa sổ setup, thời gian giữ và khả năng ảnh hưởng của trạng thái H1 tích lũy.
Đó là đối chiếu độ phân giải cùng nguồn, không phải chứng nhận giá thị trường
độc lập. Các giao dịch có cờ chất lượng vẫn nằm trong toàn bộ phép tính.

Spread lịch sử có sàn nhạy cảm giả định 1,52 điểm. Stress thêm 2 điểm spread
và 1 điểm trượt mỗi fill. Commission 0, swap long 3,575/short 3,438 điểm,
triple Friday và margin 4% còn là proxy chưa xác minh live. Lịch sử đã được
dùng cho nghiên cứu; không gọi đây là dữ liệu kiểm thử hoàn toàn mới.

## Report

- `reports/nas100/recent-ict-capacity-monthly/results.html`: kết luận và bảng
  dễ đọc, tách trung bình khỏi độ đều giữa các tháng.
- `reports/nas100/recent-ict-capacity-monthly/report.html`: tất cả strat,
  từng trade, entry/SL/TP/reason/profit, diễn biến thắng/thua và mỗi tháng
  trades/profit/balance/equity.
- `reports/nas100/recent-ict-capacity-monthly/monthly-averages.csv`:
  trung bình, trung vị, độ phân tán, năm 2025/2026 và tần suất.
- Mỗi tài khoản có CSV từng tháng và từng lệnh; raw cycles giữ toàn bộ quyết
  định entry, quản lý lệnh, equity, gap và exposure chất lượng.

Hướng nghiên cứu tiếp theo cần thay giả thuyết entry theo thanh khoản/điểm
vô hiệu, rồi khai báo và kiểm thử trên nguồn gần đây. Kết quả hiện tại không
ủng hộ việc tiếp tục tăng số vị thế để ép tần suất hoặc mô phỏng thành tích 2022.

Mục tiêu chiến lược vẫn chưa đạt; hoàn tất một so sánh và đối soát số liệu
không đồng nghĩa với tìm được phương pháp phù hợp.

## Kiểm chứng

892 tests PASS, scoped lint/format PASS. Đối soát độc lập source/filter và toàn
bộ 48 tài khoản/1.056 chu kỳ PASS: mọi quyết định entry/admission, từng path
OHLC/khớp lệnh/phí giữ, tín hiệu quản lý có và không có, quality joins, equity
trong nến/sàn/margin, summary và CSV. 12 đường protected3/264 chu kỳ giữ
chính xác các raw fields của engine đóng băng sau khi bỏ riêng annotation
chất lượng mới. Browser và HTTP kiểm report, CSV, filter 2025/2026, lệnh mở
và ghi chú quality PASS. Không kiểm chứng broker live hay đường tick thực tế.
