# Order block M5 theo H1: nghiên cứu tiếp

Đợt trước là progress: đã chạy và kiểm chứng 8 bộ hồi mới, 2 đối chứng,
20 đường chi phí, 49.614 lượt entry. Không bộ hồi mới nào có trung bình
dương năm 2026 ở cả phí cơ sở và stress. Mục tiêu vẫn chưa đạt.

Tiếp tục theo quyền nghiên cứu phương pháp ICT khác đã được người dùng
cho phép. Triển khai inline; không Astra, live orders, Pine, push hoặc merge.
Không sửa các bộ đã đóng băng. Brainstorming/writing-plans áp dụng cho
thiết kế và kiểm chứng; không xin lại quyền nghiên cứu đã có.

## Giả thuyết và lựa chọn

Order block sau phá cấu trúc, rồi hồi xác nhận theo hướng H1 có thể tạo
nguồn entry tốt hơn IFVG đảo chiều. Chọn hướng này vì nguồn hồi IFVG vẫn
âm 2026; breakout ngay dễ đuổi giá; thêm filter thời gian dễ giảm số lệnh.
Không đổi mục tiêu thành ít lệnh hoặc lợi nhuận âm nhưng ít biến động.

Nguồn thứ cấp đã đọc và lưu HTTP 200, HTML/text/hash:
https://atas.net/blog/what-are-ict-order-blocks-and-breaker-blocks-in-trading/
Tài liệu mô tả nến ngược cuối trước displacement, retest và SL ngoài vùng.
Không suy diễn lệnh tổ chức từ OHLC; đây là proxy cụ thể, không bằng chứng
có lợi thế. Các URL lỗi ghi lại; nguồn dùng thật nằm ở sources.json.

## Quy tắc khai báo trước outcomes

- Dữ liệu SQLite 5 năm và timeline H1 gốc không đổi. Chỉ dùng H1 đã đóng
  trong giờ hiện tại, cấu trúc cùng hướng tuổi 0–24h. M5 gap hủy vùng đang
  chờ và xóa ATR/sweep/used-block; không dựng nhịp xuyên gap.
- ATR14 là trung bình true range 14 M5 trước nến displacement, tính Decimal.
  Break long đóng >= đỉnh 6 nến trước + 1 tick, previous close <= mức đó;
  short đối xứng. Body displacement cùng hướng >=0,5 ATR trước nó.
- Trong 6 nến trước, chọn nến ngược hướng cuối cùng (doji không tính).
  Vùng order block là full high/low của nến ấy, đóng băng tại displacement.
  Vùng origin là min/max từ nến block tới displacement, cũng đóng băng.
  Chỉ tạo một vùng mỗi candle/direction trong segment, không tái tạo vùng
  đã bị hủy/thua. Không bắt buộc FVG hoặc IFVG.
- Entry strictly later trong 12 M5: so sánh chạm mép near hoặc midpoint;
  nến cùng hướng đóng >=1 tick qua mức entry, close phải tốt hơn close
  displacement. Touch và confirm được cùng nến. Entry tại next contiguous
  open thực tế, không giả fill limit. Wick vượt distal được giữ nếu close
  không vượt; close strictly vượt distal hủy. H1 đổi/stale/missing, gap và
  tuổi >12 hủy. Nến thứ 12 được confirm rồi mới hết hạn.
- Sweep là tham khảo, không thêm filter chặn: rolling6 low/high đã biết
  trước sweep open; wick vượt >=1tick và close phục hồi. Hai phía cùng nến
  mơ hồ không là sweep mới. Tại confirm ghi sweep cùng hướng trong <=12
  nến contiguous, hoặc ghi không có. Mọi entry giải thích evidence này.
- So sánh SL ngoài block hoặc ngoài origin, buffer .05 ATR displacement
  (min1tick), làm tròn ra ngoài. Sizing theo vùng thực tế như engine đã kiểm.
- 2 entry ×2 vùng SL ×2 TP =8 bộ mới, thêm 2 đối chứng P01/P02 nguyên bản;
  20 đường chi phí, 61 chu kỳ mỗi đường. Default full TP2,25R trước phí;
  earned4R chỉ breakout cùng hướng và executable close>1R. BE liquidity
  rejection sau một executable close riêng trước đó>1R. Không partial,
  trailing, time exit. Max3 vị thế; protected same-direction additions.
- Mỗi tháng reset 10.000 USD, sàn 9.000 USD gồm floating. Risk entry1%
  current equity gồm SL và phí fill, lots round down; không reserve phí
  financing tương lai. Giữ gap/financing losses vượt risk và mọi floor breach.
- Giữ 2026, zero/deficient days, partial endpoints, month-end opens marked.
  Primary59 full months; 2022/2025=12,2026=9. Costs và limitations không đổi.
  Data đã dùng nhiều lần, không phải untouched holdout.

## Bằng chứng cần có

Từng lệnh entry/SL/TP/evidence/P&L/outcome; từng tháng count/profit/balance/
equity; năm2022/25/26, win ròng, fullTP, mean/median và phân tán tháng.
Không chọn bộ âm hoặc ít lệnh. Mục tiêu đồng thời >6R/tháng, gần như mỗi
ngày>=3 entry, sàn90%, win và profit dương đều vẫn giữ nguyên.

Source cần prefix-safe và full rejected/first-confirmation replay, H1
independent reconstruction; stop geometry tất cả configs; raw/public đối
chứng exact; accounting/admission/management/fees/floor/CSV/HTTP/browser
kiểm độc lập. Audit PASS không đồng nghĩa phương pháp có lợi nhuận.
