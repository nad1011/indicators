# H1 CISD với entry liquidity reclaim M5

Đợt trước là progress: 16 bộ CISD đã chạy và đối soát account, nhưng chưa đạt
win/profit đều, >6R/tháng, gần mỗi ngày ít nhất 3 entry và sàn equity 90%.
Chẩn đoán sau SL không xác nhận việc nới SL sẽ giải quyết được vấn đề.

Giả thuyết lần này: giữ hướng CISD H1 mới, đổi entry M5 từ phá delivery-open
sang quét liquidity rồi reclaim, có thể vào gần đầu nhịp đảo chiều hơn. So sánh
với cùng scanner liquidity reclaim sử dụng hướng swing H1 cũ. Đây là thay đổi
nguồn entry, không lọc theo outcome, năm hoặc cohort đã thắng.

Tài liệu thứ cấp Turtle Soup/liquidity grabs của FXOpen được đọc lại từ archive
và đối chiếu SHA256 trong `liquidity-reclaim-research/sources.json`. Không gọi đây
là nguồn ICT gốc, không khẳng định scanner mô phỏng đầy đủ Turtle Soup hoặc
OHLC chứng minh hành vi institutional. Không có lượt tải web mới được tuyên bố.

## Rule và đầu vào

- Hai hướng H1: completed swing từ recent base hoặc completed CISD đã kiểm chứng
  trong đợt trước. Không chỉnh thuật toán H1 hoặc các ngưỡng theo outcome.
- Dùng nguyên `liquidity_reclaim.scan/ReclaimRule`: pivot width2 biết trước open,
  age tối đa72 M5; hoặc cực trị 12 nến M5 liên tục trước nến quét. Quét ≥1tick
  rồi đóng ≥1tick vào trong; nến cùng hướng và close ở nửa favorable của range.
- Hai kiểu xác nhận: entry signal lúc nến reclaim đóng; hoặc trong6nến tiếp
  có thân ≥0,5 prior ATR14 đóng phá extreme nến sweep. Giữ consume/supersede/
  cancellation/two-sided/gap rules của scanner nguyên trạng.
- H1 cùng hướng, snapshot giờ hiện tại, structure age≤24h. Khớp open M5 tiếp.
  SL ngoài toàn nến quét +max(tick,0,05ATR tại confirmation), lots làm tròn xuống.
- Dùng account engine recent nguyên trạng: reset mỗi tháng $10.000, sàn equity
  $9.000 gồm floating, risk1% current equity gồm fill costs, max3/control fixed.
  FullTP2,25R gross; so sánh earned4R sau quoted close>1R+completed supporting
  breakout. BE sau một quoted close trước đó>1R rồi liquidity rejection.
  Không partial/timeexit/trailing/fake month-end exit.
- Grid: H1 model2 ×M5 level2 ×confirmation2 ×TP2 =16profiles/32costpaths;
  22 tháng quan sát,21 tháng đầy đủ,704cycles nếu đi tới monetary run.
- Window 2025-01-01T05:00Z–2026-10-06T17:20Z, warmup12/2024. Recent cache/base/
  quality SHA giữ nguyên. Diagnostic integrity không là chứng nhận markettruth;
  M1 cùng provider, giữ40M5/958H1 flags, mọi zero/open/partial/2026/gap/financing.
- Chi phí unchanged: historical spread với floor1,52 price points; stress+2
  spread và+1slippage mỗi fill. Commission0, swap/margin proxy chưa xác minh live.

## Thứ tự kiểm chứng

Trước hết source-only: bind code/input/concept/spec, tạo8streams và8geometry;
full-prefix equality gồm contexts/decisions/setups tại hai cutoff; công bố số
setup mỗi weekday và tỷ lệ ngày≥3, kể cả zero days. Signal không là fill thật.
Physical priority chỉ dùng level source clock/price, sweep clock, direction và
confirmation clock; không phụ thuộc context/TP/cost/policy/outcome. Region thật
giữ nguyên, không nới SL theo kết quả. Source quality không loại bỏ nến.

Nếu source còn có khả năng về tần suất thì tạo runner/journal isolated bằng
meaningful RED→GREEN, review nguồn trước tiền, một monetary run được lưu handle,
rồi đối soát toàn account/fill/management/book/margin/quality/export/parity.
Nếu source quá thiếu lệnh, báo giới hạn nguồn trước, không giả lập tần suất đạt
bằng việc cộng entry của nhiều profile trùng cùng cơ hội.

Không sửa Pine, đặt lệnh live, commit unrelated, push hoặc merge. Never Astra.
Goal vẫn active/unmet nếu chỉ software/source audit đạt.
