# Hoàn tất ba đợt bổ sung; giữ S04 và dừng tìm kiếm

Đã hoàn tất giới hạn ba đợt người dùng yêu cầu: đợt 1 thêm FVG thuận hướng
có displacement phá range 6 nến; đợt 2 bỏ yêu cầu phá range; đợt 3 so bộ lọc
giờ New York và nến xác nhận mạnh. Tổng cộng 30 cấu hình bổ sung, 660 chu kỳ
tháng, chỉ chi phí cơ sở. Hai đợt cuối gồm 18 cấu hình, 396 chu kỳ.

Giữ **S04** theo phương án dự phòng của người dùng. Các bộ mới cải thiện một
số mặt nhưng chưa đồng thời cải thiện win rate, số lệnh và độ đều profit.
Dừng tìm kiếm sau đợt 3. Mục tiêu ban đầu chưa đạt đầy đủ: S04 chưa đạt khoảng
50 lệnh/tháng và lợi nhuận tháng còn chênh lệch lớn.

| Bộ | R trung bình/tháng | R trung vị | Lệnh/tháng | Win ròng | Tháng dương | Độ lệch chuẩn R | IQR R |
|---|---:|---:|---:|---:|---:|---:|---:|
| S04 giữ lại | 8,39 | 9,66 | 39,19 | 37,56% | 14/21 | 13,56 | 22,61 |
| F08 đợt 1: thêm FVG mép gần | 8,65 | 12,54 | 42,71 | 37,26% | 15/21 | 12,55 | 21,60 |
| L08 đợt 2: thêm FVG mép gần | 7,95 | 12,54 | 43,52 | 36,85% | 15/21 | 12,55 | 24,73 |
| L14 đợt 2: thêm FVG giữa vùng | 9,32 | 10,81 | 40,67 | 38,24% | 14/21 | 13,91 | 25,29 |
| L18 đợt 3: FVG giữa vùng + xác nhận mạnh | 6,12 | 3,87 | 28,86 | 37,04% | 16/21 | 11,19 | 12,02 |

F08 tăng tần suất và giảm chênh lệch nhưng win rate giảm nhẹ. L14 tăng profit,
win rate và tần suất nhưng chênh lệch profit tăng. Các bộ lọc giờ New York còn
khoảng 21–23 lệnh/tháng và 1,67–2,65R/tháng; xác nhận mạnh còn khoảng 27–30
lệnh/tháng. Không lấy win rate hoặc profit lớn nhất làm tiêu chí duy nhất.
Không cộng profit các cấu hình có lệnh trùng nhau.

## S04 được giữ như thế nào

- H1 FVG đã được hồi xác nhận giữ hướng; M5 IFVG hoặc order block, có sweep
  pivot hoặc previous day high/low trước entry. Entry open M5 kế tiếp.
- SL ngoài union FVG/liquidity/nguồn đẩy, đệm 0,25 ATR gốc; tối đa 6 vị thế.
- Risk dự kiến 1% equity lúc entry, gồm chi phí fill SL; lot làm tròn xuống.
- TP toàn bộ 2,25R trước phí; không partial, trailing hay thoát theo thời gian.
- BE sau một nến trước riêng đã đóng trên 1R, rồi quét liquidity và đóng từ
  chối; chỉ có hiệu lực từ nến sau.
- Mỗi tháng reset 10.000 USD, sàn floating equity 9.000 USD. Trong bảng tháng,
  1 account R = 100 USD, profit bao gồm floating của lệnh còn mở. Không giả
  đóng lệnh cuối tháng hoặc mang vị thế sang chu kỳ sau.

S04 có trung bình profit tháng 838,91 USD, equity cuối tháng trung bình
10.838,91 USD. Tháng tệ nhất −9,56R, tốt nhất +35,59R; 7/21 tháng không dương.
Không quan sát thủng sàn trong mẫu này. Có 53 lệnh thực lỗ vượt ngân sách do
gap/financing và 43 nến vi phạm margin theo mô hình. Giữ các sự kiện đó nguyên
trong báo cáo; không đồng nhất risk dự kiến đúng với lỗ thực luôn dưới 1%.
Đây chưa phải kết luận chiến lược sẵn sàng cho tài khoản funded thực tế.

## Kiểm tra và giới hạn

Primary hai đợt cuối: session 53375, exit 0, `DONE final two capped rounds`.
11.217 entry thực, 11.148 lệnh đóng, 69 lệnh còn mở trong các chu kỳ; 684
sự kiện lỗ vượt ngân sách, không vi phạm risk dự kiến tại entry hoặc chu kỳ
thủng sàn. L01/L02 tái hiện chính xác S03/S04: 44 chu kỳ, 1.563 entry, tất cả
trường raw và summary bằng nhau. 118 artifact gốc được giữ nguyên.

1.053 test qua; Ruff các file mới qua. Báo cáo 18 cấu hình và trang riêng S04
được kiểm tra bằng trình duyệt, bộ lọc tháng/kết quả, dữ liệu HTTP và màn hình
điện thoại. Kiểm tra độc lập nguồn, entry/SL/risk, account, management, book,
quality và export được lưu cùng báo cáo.

Kết quả trung bình dùng 21 tháng đủ 01/2025–09/2026; tháng 10/2026 chỉ đến
06/10 17:20 UTC giữ riêng. Nguồn recent cache có hash
`5852c208c23200f7351c5926bae682348307c65046eaac1fc2ff58561cd823e9`.
Giữ 40 cờ M5 và 958 cờ H1 thiếu phút. Đối chiếu M1 cùng nhà cung cấp chỉ chứng
minh tính nhất quán độ phân giải, chưa chứng nhận giá độc lập. Lịch sử đã dùng
nghiên cứu nhiều lần, chưa có holdout mới. Không dùng 2022 làm chuẩn tối ưu.
Spread, swap và margin là các giả định mô hình; không chạy thêm stress profit.

## Báo cáo

- [Kết luận và tài khoản S04 từng tháng](http://127.0.0.1:8765/runs/final-two-rounds-monthly/selection.html)
- [Từng lệnh S04: entry, SL, TP, lý do và profit](http://127.0.0.1:8765/runs/final-two-rounds-monthly/s04-report.html)
- [So sánh hai đợt cuối](http://127.0.0.1:8765/runs/final-two-rounds-monthly/results.html)
- [So sánh cả ba đợt CSV](../../reports/nas100/final-two-rounds-monthly/three-round-comparison.csv)

Không tự động tiếp tục tối ưu sau giới hạn này. Bất kỳ nghiên cứu mới nào cần
yêu cầu mới của người dùng; việc giữ S04 không phải cam kết profit tương lai.
