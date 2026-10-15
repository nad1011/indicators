# Liquidity reclaim theo H1, không bắt buộc FVG

Nghiên cứu tiếp trong phạm vi đã được người dùng cho phép. Đợt trước là
progress: đã hoàn tất và đối soát FVG continuation, cả 16 bộ mới có mean
stress âm. Không chọn riêng 2026 để gọi thành công. Diagnostic theo năm
trong `reports/nas100/fvg-continuation-monthly/yearly-trade-diagnostic.json`
cho thấy K03 stress win ròng 37,62% năm 2022, 30,05% năm 2025 và 32,49%
năm 2026. Cần đổi entry architecture, không chỉ nới thêm FVG.

Giả thuyết: sweep một liquidity level đã biết rồi đóng phục hồi theo H1,
vào sớm hơn sequence FVG, có thể cải thiện tỷ lệ thắng và giảm tác động
entry muộn. So sánh immediate reclaim và displacement phá nến sweep.
Đây là proxy nghiên cứu ICT-inspired; không khẳng định sao chép đầy đủ
Turtle Soup hay xác định được hành vi institutional từ OHLC.

Hai nguồn FXOpen đã thực tải HTTP200, lưu HTML/text/hash tại
`reports/nas100/liquidity-reclaim-research/sources.json`:
`what-is-ict-turtle-soup-and-how-can-you-use-it-in-trading/` mô tả false
breakout, wick vượt level/close quay vào, bias higher timeframe và entry
confirmation; bài `liquidity-grabs-identification-and-trading-strategies/`
nhấn mạnh sweep không bảo đảm reversal. Nguồn là tài liệu thứ cấp, không
chứng minh profitability. Immediate reclaim và phá nến sweep thay MSS
là hai giả thuyết riêng được kiểm thử, không gán cho nguồn.

## Quy tắc cố định trước outcomes

- H1 completed structure width1 cùng hướng, age ≤24h và current-hour
  snapshot, dùng engine H1 đã đối soát. M5 liên tục; gap reset ATR/pivots/
  pending. Không dựng pivot qua gap. Context clocks phải unique/ordered.
- So sánh level: pivot width2 confirmed trước open nến sweep, age ≤72 M5;
  hoặc high/low của 12 nến M5 liên tục trước đó, known tại open nến sweep.
  Chọn pivot mới nhất nếu nhiều level cùng phía. Consume mọi pivot bị
  sweep hoặc close-break, kể cả warmup/không aligned. Hai-sided sweep
  trên một nến cancels pending và không entry. Rolling range là proxy
  internal liquidity, không phải level tự chứng minh có clustered stops.
- Sweep ≥1tick beyond level rồi đóng ≥1tick về trong. Nến sweep directional
  cùng hướng và close trong nửa favorable của range (≥50% long, ≤50%
  short). ATR14 prior Decimal phải có. Không bắt buộc FVG/MSS.
- `reclaim`: signal ngay khi nến sweep đóng. `breakout`: một nến sau,
  trong ≤6 nến, đóng ≥1tick qua high/low của nến sweep cùng thân
  directional ≥0,5 prior ATR14. Không dùng chính nến sweep làm breakout.
  Pending hủy khi H1 không aligned, gap, age >6, close strictly qua
  swept level hoặc adverse wick strictly qua extreme nến sweep. Nếu có
  sweep mới cùng hướng, supersede pending cũ; giữ reason mọi cancellation.
- Một signal mỗi sweep. Signal price là close đã biết; fill thật ở open
  M5 kế tiếp theo account engine, mọi skips/duplicates retained. SL ngoài
  toàn bộ nến sweep, buffer max(1tick,0,05 ATR14 tại confirmation), rounded
  outward. Không giảm lots theo target hay dời SL để làm đẹp results.
- 2 level sources ×2 confirmations ×2 TP modes =8 phương pháp mới.
  TP full 2,25R hoặc earned4R khi completed breakout ủng hộ đã vượt 1R.
  BE liquidity rejection only, sau separate earlier executable close >1R.
  Không trailing/partial/time exit. Không sửa account engine.
- Thêm 2 exact controls K03/K04 từ đợt continuation trước, cả hai costs.
  Tổng10 phương pháp,20 paths,1.220 cycles (61 NY months,59 complete).
  Reset10.000USD mỗi tháng, equity floor9.000USD gồm floating; mỗi entry
  risk1% current equity gồm SL/fill fees, lots round down. Max3 vị thế,
  protected additions như engine trước. Month-end mark/no carry/fake exit.
- SQLite/cost assumptions/history/windows giữ nguyên. Giữ zero/deficient
  days, partial months, all2026, gap/financing loss overshoots và floor
  breaches. Chi phí stress +2 spread points/+1 adverse point per fill;
  floor1,52points và swaps/margin/commission vẫn chưa xác minh live.

Report từng trade/entry/SL/TP/reason/P&L/outcome và tháng/count/profit/
balance/equity. So sánh2022/2025/2026, net wins/fullTP riêng, mean/median/
std/IQR/positive months. Không gọi thắng bằng thấp std khi mean âm. >6R/
tháng, gần3actual entries/ngày, floor90% và lợi nhuận dương đều vẫn phải
đạt đồng thời. Dữ liệu tái dùng không là holdout. Không live/Pine/push/merge.

## Kết quả và bằng chứng

Primary66293 terminal exit0:20paths1220cycles35379entry across configs,
không coi entries lặp là thị trường độc lập. Cả8bộ mới meanstress âm;
L06 tốt nhất −1,743R/tháng,22/59tháng dương,2025−3,238R và2026−3,969R.
Tăng frequency bằng immediate reclaim giảm tỷ lệ thắng và không tạo
profit đều. Mục tiêu vẫn chưa đạt; không chọn bộ mới dùng funded.

Author acceptedsource16405 và5geometrypolicies18429records PASS;
independent fullsource182006decisions120068H1comparisons PASS. Author
account40608/admission93789 vàrevieweraccount35136 terminalexit0PASS,
73157calledpredicates và4exactRAW+PUBLICcontrols. Giữ1270lossbudget
overshoots5floorcycles trên toàn bộ paths. Browser10methods/61months/
2025+26/open/details/mobilePASS. NinefinalartifactsPASS; CSV20averages/
1220months/60annualrows,frozenhashes vàHTTPbytes đối chiếuPASS.
Freshfullsuite689PASS12.78s;45targetedPASS;5scopedfilesRuff/formatPASS.

Kết quả chi tiết: `2026-10-08-liquidity-reclaim-monthly-results.md`.
