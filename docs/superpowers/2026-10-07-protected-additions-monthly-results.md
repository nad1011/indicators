# Thêm vị thế IFVG khi lệnh trước được bảo vệ: kết quả tháng

8 phương pháp × hai mức chi phí = 16 đường tài khoản / 976 chu kỳ tháng /
63,628 bản ghi entry. Mục tiêu chiến lược vẫn active và chưa đạt.
Lượt trước đã hoàn tất kiểm tra IFVG formation, không có phương pháp khả thi.

Mỗi tháng New York reset về 10.000 USD; sàn 9.000 USD tính cả floating.
Risk mỗi entry là 1% equity hiện tại cho SL/phí fill; không dự phòng swap tương
lai. Không chuyển vốn/lệnh sang tháng sau; terminal positions ghi riêng và mark
theo giá cuối quan sát, không tạo exit giả. R tháng = (equity cuối − 10.000)/100;
R lệnh chia risk riêng lúc entry. Trung bình dùng 59 tháng đầy đủ, giữ hai
tháng thiếu và toàn bộ 2026. 1.301 ngày quan sát gồm cả zero/deficient days.

## So sánh thực tế

Thống kê accepted C05 stress cho thấy nhóm chưa có lệnh cùng hướng mở có mean
+.052540R/lệnh; nhóm đã có một/hai lệnh cùng hướng mean -.031391/-.045827R.
Đây là cohort mô tả, không phải account khi bỏ những lệnh đó. Lượt này chạy
tài khoản riêng cho bốn chính sách để kiểm tra giả thuyết exposure cùng hướng:

- `control`: base, tối đa ba vị thế; không thêm cổng admission.
- `single`: chỉ một vị thế đang mở, bất kể hướng.
- `protected_same_direction`: mọi lệnh cùng hướng đang mở phải có active SL
  bảo vệ net ≥0, gồm slippage, commission và financing đã phát sinh tại OPEN.
  BE từng được đặt có thể mất bảo vệ vì financing mới; không dùng stop_kind
  như bằng chứng thay cho tính tiền. Lệnh hướng ngược vẫn theo floor/capacity.
- `fresh_zone`: FVG gốc của entry mới phải hoàn tất strictly sau entry của mọi
  lệnh cùng hướng đang mở, và không muộn hơn OPEN hiện tại. Vùng mới là bằng
  chứng giá mới; không khẳng định risk độc lập về thống kê.

Gap-exits tại OPEN được xử lý trước entry; intrabar-exits xảy ra sau không cấp
vốn/capacity cho OPEN trước đó. Rule chỉ từ chối entry mới, không đóng sớm lệnh
cũ, không giảm risk mỗi lệnh. Tín hiệu/H1/body≥.5ATR/ID/order/SL giữ nguyên.
SL sau sáu nến M5 hoàn tất+.05 ATR inversion. TP toàn bộ2.25R gross; một nửa
các bộ nâng fullTP4R chỉ sau breakout hỗ trợ và completed executable close>1R.
BE chỉ liquidity rejection sau một nến trước đã đóng >1R. Không partialTP/hạn
giữ lệnh/trailing mới/tier fitted. Net>6R đều/tháng, gần như ngày nào cũng≥3
entry và sàn90% vẫn là yêu cầu; không có threshold thống kê mới làm cổng pass.

| Bộ | Quy tắc thêm lệnh | TP | R/tháng lịch sử | R/tháng stress | Trung vị stress | Entry/tháng stress | Tháng dương stress | Ngày ≥3 entry | Chu kỳ thủng sàn stress |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| A01 | control | 2.25R | +11.884 | -0.363 | -9.424 | 63.41 | 10/59 | 38.66% | 3 |
| A02 | control | 2.25R; nâng 4R khi breakout hỗ trợ | +13.575 | +1.951 | -9.589 | 61.90 | 13/59 | 39.74% | 3 |
| A03 | single | 2.25R | +6.650 | -1.904 | -9.404 | 54.97 | 12/59 | 46.27% | 1 |
| A04 | single | 2.25R; nâng 4R khi breakout hỗ trợ | +7.019 | +0.090 | -9.240 | 46.24 | 16/59 | 39.74% | 0 |
| A05 | protected_same_direction | 2.25R | +7.593 | -1.277 | -9.404 | 57.93 | 13/59 | 48.65% | 2 |
| A06 | protected_same_direction | 2.25R; nâng 4R khi breakout hỗ trợ | +10.275 | +1.118 | -9.267 | 56.76 | 18/59 | 49.42% | 0 |
| A07 | fresh_zone | 2.25R | +10.890 | -1.001 | -9.442 | 59.24 | 10/59 | 39.89% | 3 |
| A08 | fresh_zone | 2.25R; nâng 4R khi breakout hỗ trợ | +12.798 | +0.669 | -9.553 | 62.39 | 13/59 | 42.81% | 3 |

Best mean stress: A02 +1.950934R /
+195.09 USD mỗi tháng; trung vị -9.588773R,
13/59 tháng dương, 3 chu kỳ thủng sàn.

Best bộ admission mới: A06 +1.117651R /
+111.77 USD mỗi tháng; 56.76 entry/tháng;
equity cuối trung bình 10111.77 USD. Trung vị
-9.266974R, 18/59 tháng dương,
14/59 tháng >6R, 49.42%
ngày có≥3entry, 0 chu kỳ thủng sàn. Năm2026 đầy đủ
trung bình -1.326783R/tháng.

Không có bằng chứng đạt đồng thời lợi nhuận đều>6R, gần như daily≥3entry và
floor. Không chọn winner chỉ theo mean; giữ mục tiêu active/unmet.

## Kiểm tra

534 test repository/14 test mới qua, scoped Ruff/format qua. Pure admission
RED7NotImplemented rồiGREEN7; account RED7 trước explicit fork rồiGREEN7.
Author và Sol reviewer độc lập kiểm tra18475body-control parent decisions,
khớp source cũ. Kiểm tra mọi trade/month/risk/SL/TP/BE/extension/P&L/reset/
CSV/dailyactualcounts và bốn exact controls A01=C04/A02=C05 cả hai mức phí.
Audit admission kiểm tra 160,835 lần predicate được gọi,
kể cả reject, dựng live inventory và active stop từ completed updates trước
OPEN, phí/swap hiện tại và fresh-zone clock; không dùng kết quả để fit rule.

Raw addition record lưu live clocks/stops/fees nhưng không ghi candidate FVG
clock riêng. Đây là khoảng thiếu traceability nhỏ; candidate được join lại từ
immutable parent theo regional child ID trong admission-predicate-evidence.jsonl.gz.
Supplement giữ originalparentID/FVGclock/direction/currentOPEN/predicate/account
admission result cho mọi call, kể cả reject. Không sửa archived production hay
rerun primary; scope/hash bổ sung nằm trong admission_audit.json/reviewer audit.

Không tuyên bố replay mọi intrabar, mọi original floor/margin skip hoặc scanner
H1/IFVG gốc. Terminal floating và minimum dùng exported marks/book với phạm vi
ghi rõ. Browser qua eight methods/61months/2026/open/detail/newcapacityreason/
CSV/desktopmobile. Nguồn/code/database hashes vẫn khớp sau chạy.

Đây là lịch sử MT5 đã tái dùng, chưa là holdout mới. Spreadfloor1.52điểm là
sensitivity assumption; stress+2spreadpoints/+1adversepoint mỗi fill. Commission0,
swaplong3.575/short3.438points/tripleFriday/margin4% chưa xác minh độc lập live.
Giữ mọi financing/gaploss>1% và floorovershoot; không clip loss. OHLC không
xác định toàn bộ thứ tựtick. Không đặt lệnh/Pine/push/merge/unrelatedcommits.

Report: http://127.0.0.1:8765/runs/protected-additions-monthly/report.html
