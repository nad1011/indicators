# Order block và previous trading day liquidity, recent-only

User yêu cầu tiếp tục nghiên cứu ICT, bổ sung order block và PDH/PDL. Mục tiêu
vẫn >6 account R/tháng, gần mỗi ngày >=3 entry, reset $10,000 mỗi NY month,
risk dự kiến 1% equity, floating floor $9,000. Không tối ưu theo 2022.

So sánh H1 FVG fresh/respected đã khai báo trước, mỗi context bốn nguồn:
IFVG pivot-required đối chứng; IFVG pivot OR previous-day sweep-required;
order block sweep-required; union IFVG external + order block external.
Không đổi ngưỡng theo kết quả năm hoặc tháng.

Previous trading day dùng ngày kết thúc 17:00 America/New_York (DST-aware),
gồm M5 opens từ 17:00 ngày trước tới trước 17:00 ngày kết thúc. Chỉ công bố
sau 17:00 đã hoàn tất, Monday–Friday, bỏ ngày đầu thiếu boundary dưới dạng
decision công khai. Không tạo nến thiếu. High/low là extrema của bars quan sát,
không khẳng định high/low thị trường thật khi có gap/missing-minute flags.
Mức mới thay mức cũ khi ngày kế hoàn tất, age tối đa 96 giờ để bao gồm weekend;
nguồn thời gian không lấy từ ngày tương lai. PDH/PDL có hiệu lực trước open
nến sweep. Sweep: wick vượt ít nhất tick và close trở lại qua mức; tiêu thụ
mức sau sweep, hai phía cùng nến không cấp sweep mới. Cùng hướng chọn mức
PDH/PDL nếu pivot cũng quét trong nến đó. Sweep valid 12 M5 bars; M5 gap reset
recent sweeps/local pivots/IFVG/ATR. Published daily levels giữ qua gap cho tới
thay thế/hết96h; mức đã tiêu thụ không phục hồi. Publications trong gap chỉ
available khi reopen, known_at phải <= open hiện tại.

IFVG inversion giữ toàn bộ baseline M5 và H1 đã đóng. External mức được thêm
vào liquidity pool trước nến; không dùng PDH/PDL như target hay thay rule BE.
Entry sau inversion, stop union known IFVG/sweep/origin, buffer .05ATR/tick.

Order block dùng scanner đã có: body displacement >=.5 prior ATR14, close
phá range 6 bars, last opposing candle trong 6 bars là block. Near-edge hồi
rồi close reclaim cùng hướng trong 12 bars, close tốt hơn displacement.
Stop union block + whole displacement origin + actual recent sweep candle.
Require pivot OR previous-day sweep trong 12 bars tại confirmation. Known
block không chứng minh institutional orders. Những block không có sweep ghi
rejection; không biến absence thành missing price.

Union giữ một signal mỗi direction/confirmation clock: ưu tiên IFVG nếu
cả hai xuất hiện, không cộng hai lệnh cho cùng confirmation. Physical priority
giữ độc lập profile, chi phí và outcome. Không ép ba entry/ngày.

Money dùng nguyên engine recent_ict_capacity, admission control/max3, next
M5 open, full TP2.25 gross; không partial/trailing/time exit. Liquidity BE sau
một quoted close riêng trước đó >1R. Costs historical spread floor1.52points;
stress+2spread/+1slippage/fill, unchanged swap/margin. Model cost/risk overshoots
và floor breaches giữ nguyên. Open month-end mark, không fake exits/carry.

Input recent cache SHA5852c208c23200f7351c5926bae682348307c65046eaac1fc2ff58561cd823e9,
Dec2024 warmup, Jan2025–06Oct2026 accounts. Giữ40M5/958H1 qualityflags;
sameprovider M1 reconciliation không là independent market truth. Diagnostic
input-integrity.json trước run. H1 sources giữ hash, nghiên cứu tái dùng,
không có untouched holdout. Report từng trade và USD tháng; tháng10partial
giữ riêng. Statistics là tham khảo; software PASS không là strategy PASS.
