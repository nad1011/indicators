# S04: vùng trùng, bảo vệ SL và ngày thiếu entry

Yêu cầu mới cho phép nghiên cứu tiếp sau giới hạn ba đợt cũ. Người dùng chốt
một lệnh mỗi vùng, kể cả sau khi đóng; muốn vào lại phải có cấu trúc mới.
Đã hoàn tất một đợt hữu hạn: S04 đối chứng và 5 biến thể, 132 chu kỳ tháng.
Không có biến thể đạt yêu cầu giữ profit và win rate; **giữ S04 gốc**.
Không sửa Pine, không đặt lệnh, không chạy stress profit.

## Chẩn đoán

Trong 823 entry gốc có 220 entry bổ sung dùng lại cùng sweep, thuộc178 sweep
có nhiều entry. Có87 SL ban đầu nằm bên trong cực trị đã xuất hiện từ sweep
tới close xác nhận setup. Đây là chẩn đoán cấu trúc đã biết, không chứng minh
những SL đó chắc chắn sai hoặc cứ nới SL là có lợi.

21 tháng đủ có455 ngày trong dữ liệu NY được engine coi là weekday, trong đó
285 ngày không có entry;257 ngày không có setup,27 ngày chỉ có entry bị từ chối,
1 ngày có setup nhưng thiếu open liên tục. Mẫu có cả ngày lễ/phiên ngắn;
không tuyên bố455 ngày đều là phiên giao dịch đầy đủ. Vì257 ngày không có setup,
chỉ khử entry trùng hoặc nới SL không thể giải quyết phần lớn ngày trống.

## Kết quả sau phí cơ sở

| Bộ | Rule | R TB/tháng | R trung vị | Win ròng | Entry/tháng | Tháng dương | Ngày trống/455 |
|---|---|---:|---:|---:|---:|---:|---:|
| S04 | Gốc | 8,39 | 9,66 | 37,56% | 39,19 | 14/21 | 285 |
| R01 | Một lệnh/vùng | 2,49 | 1,37 | 35,39% | 17,86 | 13/21 | 270 |
| R02 | R01 + SL toàn nhịp sweep | 2,78 | 1,38 | 36,00% | 17,95 | 14/21 | 270 |
| R03 | R02 + swing M5 đã xác nhận | 1,57 | 0,44 | 33,78% | 17,71 | 11/21 | 273 |
| R04 | R03 + entry sweep phá range theo H1 FVG | 1,80 | 1,62 | 35,25% | 19,19 | 12/21 | 265 |
| R05 | R04 + H1 phá swing khi thiếu H1 FVG | −2,44 | −9,16 | 29,61% | 56,62 | 7/21 | 149 |

1 account R =100 USD; profit tháng gồm floating cuối tháng, không giả đóng.
Win ròng là PnL>10^-8 USD trong lệnh đã đóng, hòa vốn không tính thắng.
October2026 là tháng thiếu, giữ riêng, không đưa vào bảng trung bình.

R01/R02 giảm tập trung vốn và mức biến động profit tháng nhưng loại nhiều
entry có lợi. R02 giảm std tháng từ13,56R xuống7,34R, các nến vi phạm margin
theo bound giảm43 xuống0; profit và win vẫn thấp hơn gốc. R03 không có thêm
lợi thế quan sát được từ swing SL. R05 mở rộng cơ hội và giảm ngày trống,
nhưng expectancy âm và chỉ7/21 tháng dương, nhất là2026 yếu hơn2025.
Không chọn R05 chỉ vì đạt khoảng50 entry/tháng.

Khóa vùng dùng interval union gốc cố định, không trượt theo candidate mới;
cùng sweep không vào lại, vùng chồng lấn cùng H1 bị khóa sau exit, H1 mới
cần sweep sau entry trước mới được dùng lại vùng giá. Lock reset theo chu kỳ
tháng cùng tài khoản. Đây là một định nghĩa máy cụ thể cho feedback, không
chứng minh mọi vùng trader nhìn bằng mắt sẽ được phân loại giống nhau.

R01–R05 không có vi phạm khóa vùng, risk dự kiến hoặc chu kỳ thủng sàn trong
mẫu. Thực lỗ vượt ngân sách vẫn xảy ra: lần lượt25/25/25/27/84 lệnh đã đóng,
do gap và financing theo engine. Risk1% không phải bảo đảm actual loss<=1%.

## Kiểm chứng và giới hạn

- Chạy lại diagnostic chỉ recent cache, không thấy recurring aggregate signature.
  SHA256 `5852c208c23200f7351c5926bae682348307c65046eaac1fc2ff58561cd823e9`.
- Tự tổng hợp lại645.375 phút M1 gốc đã lưu, kiểm hash69 native files:
  129.052 M5 và9.929 H1 đủ phút khớp; giữ40M5/958H1 missing-minute flags.
  Đây là độc lập thuật toán trên cùng provider, chưa có independent venue feed.
- Dựng lại1.219 setup S04 khớp exact nguồn geometry gốc;22 tài khoản tháng
  gồm823 entry khớp toàn bộ raw record gốc sau quality annotation.
- Prefix M5 nguồn bổ sung ở3 mốc khớp; test H1 fallback, swing confirmation,
  gap, long/short, khóa vùng sau exit, denial không consume, control exact.
- Review độc lập: account/sizing/TP, nguồn causal, protected region không thu
  hẹp; không Critical/Important còn mở. Hai thiếu sót export đã sửa từ saved
  accounts: mọi setup có disposition và có daily/weekly export. Không rerun
  simulation hoặc thêm profile sau khi xem kết quả.
- Primary output có2 dust-positive BE của S04,1 củaR04,7 củaR05. Finalization
  dùng ngưỡng10^-8 USD, lưu primary manifest/summary để audit, open PnL=null.
- Browser Edge:30 lựa chọn profile/tháng khớp số hàng, không JS errors;
  desktop/mobile screenshots lưu cùng report.
- Dữ liệu2025–2026 đã dùng nghiên cứu nhiều lần, chưa có holdout chưa đụng tới.
  Không dùng2021–2022 hay suy diễn giá thiếu. Kết quả exploratory, không xác
  nhận khả năng giữ profit/win tương lai hoặc parity của feed TradingView.

Báo cáo: [report.html](../../reports/nas100/s04-refinement-20261009/report.html).
Nguồn và nhật ký account đầy đủ cùng thư mục;CSV monthly/trades/daily/weekly/
decisions; summary, manifest, prefix checks và input audit.

Kết luận: đã chứng minh feedback vùng trùng/SL có trường hợp cụ thể, nhưng
5 chỉnh sửa này chưa giải quyết đồng thời profit, win và số ngày có entry.
Giữ S04, kết thúc đợt này; không âm thầm chọn bộ kém hơn hoặc mở quét mới.
