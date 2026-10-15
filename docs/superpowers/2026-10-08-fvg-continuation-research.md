# FVG tiếp diễn theo H1: kiểm tra tần suất và lợi nhuận theo tháng

Mục tiêu vẫn là tỷ lệ thắng cao hơn và profit dương đều giữa các tháng.
Yêu cầu giữ nguyên: reset tháng 10.000 USD, sàn equity 9.000 USD, risk 1%
equity tại entry, full TP >2R trước phí, không chốt một phần/time exit;
BE sau một nến trước đã đóng trên 1R và liquidity rejection. Dùng TP 2,25R
hoặc nâng 4R khi breakout ủng hộ đã đóng trên 1R, không trailing. Số entry
gần 3/ngày và >6R/tháng vẫn là mục tiêu, không bỏ khi chọn bộ đẹp.

Turn trước là progress: nghiên cứu nguồn ICT và hoàn tất 16 phương pháp mới,
36 đường phí, 2.196 chu kỳ, 28.438 entry với kiểm tra độc lập. Kết quả chưa
đạt. I16 +0,428R/tháng nhưng 2,15 lệnh/tháng; I12 có 15,36 lệnh/tháng nhưng
2026 âm. Nguồn scanner sweep→MSS→FVG tạo quá ít setup. Giảm số yêu cầu về
đảo chiều để nghiên cứu một cấu trúc entry khác, không sửa kết quả cũ.

Nguồn nghiên cứu là các HTML thực đã tải/đọc và hash trong
`reports/nas100/ict-pattern-research/verified-sources.json`, nhất là FXOpen
FVG vs liquidity void: FVG thường 3 nến với nến giữa displacement, chờ hồi
về vùng, fill không được bảo đảm. Entry ở mức giữa FVG là giả thuyết riêng
được kiểm thử; không nói nguồn này chứng minh mức giữa tốt hơn. Không dùng
limit fill nội nến; xác nhận nến đóng rồi entry next contiguous M5 open.

## Quy tắc nguồn tín hiệu mới

1. H1 đóng, cấu trúc cùng hướng ≤24h, snapshot khớp giờ hiện tại. Dùng
   `structure_timeline` width1 bất biến đã review. M5 phải liên tục.
2. Mọi FVG thường cùng hướng H1 được xét khi nến thứ ba đóng. Bullish:
   high nến 1 < low nến 3 ít nhất 1 tick; bearish ngược lại. Thân nến giữa
   cùng hướng ≥0,5 ATR14 trước nến đó; tính Decimal. Không bắt buộc MSS M5.
3. Sweep proxy là pivot width2 đã biết trước sweep hoặc cực trị 6 nến trước.
   Quét ít nhất 1 tick rồi đóng strictly về trong mức. Ưu tiên event mới nhất;
   nếu hai proxy cùng bar, pivot ưu tiên. Quét hai phía trên cùng nến thì
   không đủ điều kiện và hủy các vùng pending; swept/broken pivots consumed
   cả trong ATR warmup. Không tái dùng liquidity đã bị phá đóng.
4. So sánh hai thời điểm: sweep trong ≤6 nến trước formation (có thể cùng
   nến formation), hoặc sweep trong pullback sau formation và trước/đúng
   confirmation. H1 phải cùng hướng tại sweep/formation/entry. Sweep sau
   formation chỉ đủ điều kiện nếu sau lần đầu touch mức entry, không chọn
   sweep trước pullback để giải thích entry. Latest sweep ≤6 bars tại entry.
5. Trong ≤12 nến sau formation, touch và nến đóng directional reclaim ≥1tick
   qua mức entry. So sánh near edge với midpoint Decimal(low+high)/2. Có thể
   touch/reclaim trên cùng nến đã đóng; entry là open nến kế tiếp. Close
   strictly qua far edge invalidates, gap/H1 đổi/stale cũng hủy. Một vùng
   tối đa một signal; không tái dùng sau entry. Mỗi signal có evidence đầy đủ.
6. SL ngoài vùng sweep hoặc toàn bộ pullback từ lần đầu touch mức entry đến
   confirmation, buffer max(1tick,0,05 ATR14 tại confirmation), rounded ra
   ngoài. Không có vùng thì reject; SL đã bị phá tại signal close thì reject.
7. Tất cả phiên weekday NY; không Silver Bullet để tránh giới hạn cơ hội vào
   ba giờ. Protected same-direction additions, tối đa3 vị thế, không đổi
   sizing/cost/account engine. Engine chỉ lấy tối đa một signal mỗi clock,
   deterministic setup ID order; tất cả duplicates/rejections vẫn lưu.

Grid cố định 2 thời điểm sweep ×2 độ sâu entry ×2 SL ×2 TP =16 phương pháp
mới,32 đường phí,1.952 chu kỳ; thêm hai control I11/I12 từ nghiên cứu trước
(range-all sweep MSS FVG) với4 đường phí244 chu kỳ. Tổng18 phương pháp,
36 đường phí2.196 chu kỳ. Không sửa rule sau khi thấy 2025/2026.

Report từng trade/entry/SL/TP/reason/P&L/outcome; monthly count/profit/equity,
net-win/fullTP rate riêng, mean/median/std/IQR, positive months và tần suất,
2022/2025/2026 và tháng10/2026 partial. Gap/financing vượt risk/floor giữ thật.
History đã tái dùng nhiều lần, không gọi holdout. Spread floor1,52/stress+2
spread/+1slippage mỗi fill, swap/margin/commission proxies chưa xác minh live.
Không live orders/Pine/push/merge; giữ nguyên shared work và các run bất biến.

## Kết quả đã hoàn tất

Run chính kết thúc exit 0: 36 đường phí, 2.196 chu kỳ và 46.663 entry
trên tất cả cấu hình; không coi các lượt entry lặp giữa cấu hình là các
cơ hội thị trường độc lập. Tám artifact đối soát cuối cùng PASS; source
độc lập kiểm đủ 708.820 quyết định và 8.644 setup mới. 644 tests PASS;
CSV tổng hợp và HTTP report đã đối chiếu lại sau khi xuất.

Cả 16 phương pháp mới đều có mean âm dưới stress. K04 tốt nhất trong nhóm
mới vẫn −1,466R/tháng; không có bộ mới với mean cả 2025 và 2026 dương.
Nghiên cứu hoàn tất; mục tiêu >6R/tháng, gần 3 entry/ngày và sàn equity 90%
chưa đạt. Kết quả chi tiết: `2026-10-08-fvg-continuation-monthly-results.md`.
