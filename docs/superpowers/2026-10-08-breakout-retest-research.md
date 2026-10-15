# Breakout M5 giữ mức phá rồi retest theo H1

Đợt liquidity-reclaim trước là progress: 16 bộ/32 paths/704 cycles đã đối soát,
nhưng tất cả stress means âm cả hai năm. Mục tiêu win/profit đều, >6R/tháng,
gần mỗi ngày≥3 actualentries, risk1% và equityfloor90% vẫn chưa đạt.

Giả thuyết: sau M5 displacement phá một mức cấu trúc biết trước theo H1,
retest giữ được mức phá có thể tạo continuation tốt hơn fade một sweep.
Đây là proxy ICT-inspired cấu trúc/displacement/retest, không gọi là đầy đủ
order block hay một phương pháp ICT gốc, không chứng minh institutional flow.
ATAS order-block/displacement/retest archive được đọc lại/hashchecked, không
fetch mới hoặc suy diễn tài liệu chứng minh profitability. Giữ mục tiêu gốc.

## Rule cố định trước outcomes

- H1 original completed swing hoặc completed CISD nguyên trạng, cùng hướng,
  current-hour snapshot và structure age≤24h. Dữ liệu recent12/2024 warmup,
  account2025-01-01T05:00Z–2026-10-06T17:20Z, giữ40M5/958H1 qualityflags.
- Mức phá: high/low của6 hoặc12 M5 liên tục hoàn tất trước open nến phá;
  nếu nhiều cực trị cùng giá, chọn nến gần nhất làm physical level source.
  Close xuyên ≥1tick cùng hướng H1, previousclose ở phía chưa phá; consume
  level source ngay lần cross đầu, kể cả body yếu/ATR warmup. Gap reset mọi
  pending/used/ATR. Không dùng wick đơn thuần để hình thành breakout.
- Thân nến phá cùng hướng≥0,5ATR14 trước nến; tick threshold Decimal.
  Một pending mỗi hướng. Breakout mới đủ điều kiện supersede pending cũ,
  sau khi xử lý pending đã tồn tại; tối đa một signal mỗi nến.
- Chờ tối đa12nến sau breakout; không retest ngay nến phá. Nến xác nhận
  phải wick chạm/vượt level, close ≥1tick giữ mức phá, body cùng hướng>0,
  close có giá tốt hơn close breakout. Mỗi breakout tối đa một entry.
- So sánh `retest` và `held_retest`: held yêu cầu một nến sau breakout đã
  đóng ≥1tick giữ level ở trước open nến retest; chính nến retest không
  tự cung cấp bằng chứng hold. Không yêu cầu FVG hoặc chốt nhỏ để tăngwin.
- Pending hủy khi close strict qua level ngược hướng, H1 mất alignment,
  gap hoặc expired. Wick có thể sâu; SL ngoài toàn vùng từ nến breakout
  đến confirmation+max(tick,.05formationATR), biết tại confirmation.
  Không đổi riskbudget theo độ rộng SL. Sweep bất lợi của formation bar
  được ghi khi có, tham khảo không bắt buộc; không giả tạo sweep/reversal.
- Physical priority: level sourceclose/side/price, breakoutclose, direction,
  confirmationclose; không context/TP/cost/policy/outcome. Không cộng bộ trùng.
- Grid H1model2×lookback2×confirmation2×TP2=16profiles/32costpaths/704cycles
  nếu source đủ để tiếp tục account. Account engine recent unchanged,
  max3/control,monthlyreset$10000/floatingfloor$9000,risk1%entryequity,
  fillcosts và lotsrounddown. FullTP2,25R; earned4R chỉ quotedclose>1R+
  supportingcompletedbreakout; BE separateearlierquotedclose>1R rồi liquidity
  rejection. Khôngpartial/trailing/timeexit/fakemonthclose/carry cycle.
- Historicalspreadfloor1,52 vàstress+2spread/+1slippage mỗifill; commission0,
  swap/margin proxies lịch sử giữ nguyên. CurrentMT5 observations không
  chứng nhận historicalcosts/slippage. Gaps/financingovershoots/floorfailures
  và mọi zeros/2026/partial/open giữ lại. Không dùng2022đángngờ làm chuẩn.

## Kiểm chứng

Meaningful RED→GREEN mirroredrange6/12/retest/hold/time/lookahead/gap/consume/
expiry/region/journal; source-only fullprefix gồmdecisions/context/setups,
đếm mọisetup/geometry/quality/observedweekday. Independent source review
trước tiền. Một retainedprimary nếu tiếp tục; allaccounts/candidates/fills/
management/book/margin/quality/export/exactunchangedengine parity vàpublication.
Report từng lệnh/tháng bằngUSD; không kết luận ítlỗ hoặc auditPASS là đạtgoal.
Không live/Pine/push/merge/unrelatedcommit. Never Astra.

## Correction trước chạy tài khoản

Source v1 được giữ nguyên và không dùng để kết luận: zero ATR cho phép doji
formation, và gap cancellation ghi thời điểm open dù reducer chỉ nhận completed
bars. Ba regression cases đã fail đúng trước fix. Source v2 yêu cầu body>0
ngoài >=0,5ATR; gap cancellation biết ở close nến đầu sau gap. Không đổi những
ngưỡng khác hoặc account engine. Lưu scanner-v1.py cùng declaration cũ.
