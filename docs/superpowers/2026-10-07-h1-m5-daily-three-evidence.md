# H1/M5: kết quả theo rule mới

## Rule đã dùng

Sàn equity cố định 90% vốn đầu; budget risk 1% equity tại entry có phí và lot
làm tròn xuống. R mục tiêu >6/tháng trung bình sau phí trên 60 tháng.
TP toàn bộ >2R gross: baseline2,25, so sánh2,5/3, kéo4 khi có hỗ trợ.
BE dùng liquidity rejection OR strong continuation-FVG pullback sau một nến
trước đã đóng >1R. Không partialTP, không time/support-expiry exit.

H1 recent BOS dùng swing được xác nhận; M5 giữ nhiều FVG, inversion hoặc
retest. Stop sau vùng IFVG/wick sweep/displacement origin, buffer và tick
outward. So sánh1/2/3 vị thế; cùng thời điểm chỉ nhận một cơ hội.

## Kết quả trên lịch sử đã xem

| Đợt | Cấu hình | Kết quả |
| --- | ---: | --- |
| Capacity swing H1 hai nến phải | 36 | Tốt nhất5,06 cơ hội/ngày,71,79% ngày≥3 |
| Capacity swing H1 một nến phải | 4 | Tốt nhất7,74 cơ hội/ngày,92,01% ngày≥3 |
| Funded control | 27 ×2 phí | 0/54 đạt, stress cao nhất−0,06742R/tháng |
| Quản lý có hỗ trợ/TP2,5/3 | 12 ×2 phí | 0/24 đạt, stress cao nhất−0,01361R/tháng |

Tỷ lệ ngày≥3 đã khớp stress cao nhất18,06%; khác92% cơ hội trước tài trợ.
R stress tốt nhất tổng−0,81655R/1275lệnh, vốn giảm9,32376%, chỉ15,14% ngày≥3.
Tài khoản có R cao nhất và có tần suất cao nhất là hai phương án khác nhau.
Chưa có phương pháp phù hợp để chọn; không suy ra không tồn tại phương pháp
khác. Không dùng dữ liệu đã xem làm holdout mới.

## Kiểm chứng và giới hạn

- SQLite chỉ đọc/immutable SHA256
  `f828075dbb66584aa793c00d805988ddef4fbb0c44e43c58182745f202ade484`.
- Các bản khai báo trước kết quả giữ source/implementation hashes không đổi.
  Nguồn49helper cũ không sửa. SourceV1 không sửa khi thêmV2.
- Độc lập rà54control:89.732lệnh/11.614BE,3 vị thế cuối kỳ.
  Rà24management:76.776lệnh/15.517BE/23.209extensions/1.857trailing.
  Risk, cash, floatingbook, daily/monthly/goals và causality khớp.
- Marginoriginal bỏ sót vị thế thoát trong nến: version2 overlay kiểm cả
  vị thế trong nến, bỏ open-gap exits khỏi high sau thoát; không thay fills,
  book hay numericalgoal. 78account exposurecounts không đổi,61maxmargin
  được hiệu chỉnh. Giữ original+corrected/hash để rà lại.
- OHLC equity/margin là biên bảo thủ; hedges không chứng minh các cực trị
  đồng thời. Spread lịch sử; stress+2điểm spread/+1điểm slippage mỗi fill,
  commission0. Swap/margin4% là proxy hiện tại; reserve7ngày không là deadline.
- R/lệnh, quý/năm dương, bootstrap95% chỉ tham khảo. NewYork monthlyreport
  và UTC statisticaladvisory ghi timezone riêng; hai kỳ biên partial giữ lại.
- Browser Edge1440/390,4charts/78points/link/dashboard PASS.
- Fullsuite308passed; Ruff substantivechecks PASS. Long declaration strings
  retain sourcehashes and are exempt from line-length check for frozen runners.

## Các quyết định nghiên cứu

- Tiếp tục native theo ủy quyền và câu trả lời người dùng, không thêm vòng
  xin phép; sai định nghĩa thì sửa trước khi chấp nhận mô hình.
- “Gần như” báo bằng coverage/ngày thiếu; chưa tự đặt80/90/95% làm cổng.
  Full numericalpass dùng mọi observedday≥3; không che near-miss.
- GrossTP2,25 là baseline đề xuất để đáp ứng dấu >2; >6net/tháng và sàn90%
  giữ nguyên. Reserve7ngày và concurrency1/2/3 là giả định nghiên cứu.
- Capacity gộp theo actual decision time, không gọi số cơ hội là fundedtrades.
- CapacityV1 yếu nên nới H1pivotwidth2→1 trong4cell đã khai báo; nhanh hơn
  có thể nhiễu hơn. Kết quả funded không được thay bằng capacity.
- Sau54control âm stress, thử12managementcell trên architecture stress ít
  thua nhất và tần suất cao nhất; lựa chọn adaptive/retrospective, không độc lập.
- Sửa confidence bằng marginoverlay, giữ nguyên sourceoutputs; không cần
  rerun fills khi không đổi quyết định entry/exit/equity.
- Giữ nhánh nghiên cứu tại workspace, không merge/push hoặc đặt lệnhMT5.

Báo cáo: `reports/nas100/h1-m5-daily-three/report.html`.
Artifact gốc ở hai thư mục `h1-m5-daily-three` và
`h1-m5-daily-three-management`; reportcombined giữ đường dẫn từng account.
Mục tiêu chiến lược còn chưa đạt.
