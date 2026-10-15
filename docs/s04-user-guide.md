# AZ03 TradingView và replay S04

S04 cố định: H1 FVG đã respect, M5 IFVG/order block cùng hướng, sweep pivot
hoặc previous trading-day high/low. SL ngoài union vùng cấu trúc +0,25 ATR,
TP toàn bộ 2,25R trước phí, risk dự kiến 1% equity entry, tối đa 6 vị thế.
BE cần một nến trước đóng >1R rồi liquidity rejection; áp dụng từ nến sau.
Không partial, trailing hoặc giới hạn thời gian giữ lệnh.

`tradingview/s04_entry_planner.pine` đã được cập nhật thành **AZ03** theo yêu cầu
ngày 13/10/2026. Replay và báo cáo S04 bên dưới vẫn là S04 gốc. Bản Pine S04
trước khi cập nhật được giữ nguyên tại
`tradingview/archive/s04_entry_planner_v1.pine`.

AZ03 ghép nguồn S04 với opening range. Nguồn S04 bắt buộc có swing M5 bảo vệ;
nguồn opening bổ sung swing khi có. Swing là pivot hai nến mỗi bên đã xác nhận,
không bị close phá và không quá 60 phút từ nến trung tâm. SL nằm ngoài union
gốc và toàn bộ đoạn từ nến swing đến nến xác nhận, cộng max(tick, 0,25 ATR gốc).

Opening lấy đủ ba nến M5 đầu tại **03:00, 09:30, 14:00 New York**, tự đổi theo
DST. Chỉ xét breakout đầu tiên có thân cùng hướng ≥0,5 ATR, trước close của
phút thứ 90. H1 đã đóng phải đủ 100 nến quan sát; BUY cần close > EMA20,
EMA20 tăng và EMA20 > EMA50; SELL đối xứng. Break đầu bị từ chối sẽ tiêu thụ
cửa sổ, không thử lại khi trend đổi. Entry opening không yêu cầu sweep;
**BE của cả hai nguồn vẫn bắt buộc sweep/rejection**, sau một close trước đó >1R.

Mỗi vùng chỉ có một fill. Vùng đã dùng vẫn khóa sau khi thoát lệnh; muốn vào
lại vùng giao nhau cần cấu trúc khác với **cả hai cực trị tạo vùng xuất hiện
sau entry trước**. Swing bổ sung không đổi thời điểm các cực trị gốc. Vùng
trùng vị thế đang mở bị chặn ở cả BUY và SELL. Khóa vùng reset theo chu kỳ tháng,
không phụ thuộc giới hạn lịch sử tam giác đang hiển thị.

## Replay trên máy

Từ PowerShell trong `C:\Dev\indicators`:

```powershell
.venv/Scripts/python.exe scripts/run_s04_replay.py --data reports/nas100/s04-offline-replay
```

Mở <http://127.0.0.1:8766>. Chọn tháng và lệnh; **Phát**, **+1**, **−1** hoặc
thanh thời gian để quan sát. Mỗi nến có bước close rồi open kế tiếp: close
xác nhận setup/BE, open nhận hoặc từ chối entry và kích hoạt BE. Open chỉ hiện
giá mở, chưa hiện high/low/close tương lai. Giá SL/TP và lý do ở khung bên phải.
Liquidity mặc định ẩn; vùng H1/M5 có thể tắt. Khung kết quả lịch sử mở riêng,
có thể chứa kết quả sau con trỏ replay. Giải thích win/loss mô tả đường giá
và rule thoát; không chứng minh nguyên nhân hành vi của thị trường.

Balance cộng lãi/lỗ đã chốt; equity cộng cả floating tại thời điểm con trỏ.
Mỗi tháng New York bắt đầu $10.000, sàn dự kiến $9.000; cuối tháng ghi nhận
floating, không tạo exit giả. October 2026 chưa đủ tháng. Lệnh tháng trước
không carry sang chu kỳ sau. Risk 1% là ngân sách lúc entry; round lot xuống
có thể làm lỗ SL thấp hơn 1%, gap và swap có thể làm lỗ thực lớn hơn 1%.

Replay không đọc terminal, tài khoản hoặc phát thông báo. Dừng server bằng
Ctrl+C. Các JSON được đối chiếu hash khi tải; report S04 gốc giữ nguyên.

## Indicator AZ03

1. Mở TradingView, chọn NAS100 của feed bạn dùng, khung **5 phút**.
2. Pine Editor → script mới → dán `tradingview/s04_entry_planner.pine` → Save
   → Add to chart. Giữ indicator cũ riêng nếu cần đối chiếu.
3. Chart chỉ có **tam giác entry** đã được paper account nhận ở open sau.
   Không có vòng tròn hoặc tooltip đen khi rê chuột. Tam giác đang xem màu
   vàng và lớn hơn các dấu còn lại. Setup bị từ chối không có tam giác.
4. Khi thêm indicator, TradingView yêu cầu chọn thời điểm. Nếu chưa thấy
   tam giác, chọn một nến để hoàn tất thêm indicator rồi chọn lại theo bước 5.
   **Bảng chi tiết setup** bật mặc định, chứa H1, sweep/range, lý do entry/SL,
   Entry/SL/TP, BE, risk/lot và kết quả mô phỏng. Vùng setup/union và các đường
   giá theo cùng lệnh với bảng. Lệnh opening hiển thị EMA20/EMA50 đã lưu thay
   cho vùng H1 respect; vùng H1 chỉ áp dụng cho lệnh S04. Phần SL ghi union
   bảo vệ và thời điểm swing M5 được xác nhận.
5. Chọn lệnh bằng menu **More (⋯) của indicator → Reset points → chọn nến
   có tam giác**. Hoặc chọn tên indicator trên chart để hiện vạch thời gian,
   rồi kéo vạch sang nến entry khác. Chart cập nhật Entry/SL/TP và bảng của
   lệnh đó. **Pine không nhận click trực tiếp vào label tam giác**; việc chọn
   nến dùng bộ chọn thời gian của TradingView. Xem [tài liệu Time input](https://www.tradingview.com/pine-script-docs/concepts/inputs/#time-input).
6. **Settings → Inputs → Chi tiết setup → Chọn lệnh trên chart** bật mặc định.
   Tắt để theo vị thế đang mở mới nhất hoặc setup mới nhất khi không có vị
   thế mở. Có thể nhập **Nến entry muốn xem** trong Settings thay cho kéo vạch;
   bộ chọn dùng múi giờ chart, bảng ghi UTC. Mặc định giữ 60 setup, tối đa 120;
   lệnh đang mở được giữ. Chỉ chọn được entry còn trong bộ nhớ và lịch sử chart
   đã tải. Nến không có entry báo không khớp và xóa các đường/vùng của lệnh cũ,
   không tự chọn lệnh gần nhất. **Hiển thị** có thể tắt tam giác/vùng/bảng nhỏ.
7. Chi tiết lệnh cũ bao gồm những cập nhật BE/thoát đã xảy ra tới thời điểm
   chart hiện tại, không phải ảnh chụp chỉ những gì đã biết tại nến có dấu.
   Dùng Bar Replay khi muốn quan sát quá trình theo thời gian. Kết thúc tháng
   chỉ ghi reset chu kỳ, không dựng thêm fill hoặc lợi nhuận thoát giả.
8. Kiểm tra **Chi phí mô phỏng** theo symbol: USD/điểm/lot, lot min/step/max,
   spread và swap. Những input này chỉ phục vụ paper account trên chart.

Pine là bản port cần kiểm chứng trên TradingView. Kiểm tra Python hoặc kiểm
tra văn bản Pine không chứng minh script compile, chạy realtime hoặc khớp
tín hiệu. Hiện chưa có xác nhận compile/runtime từ Pine Editor. Nếu Editor
báo lỗi, lưu nguyên thông báo và dòng lỗi để sửa trước khi dùng demo.

Replay dùng bid, spread lịch sử và metadata The5ers đã lưu; TradingView có
thể dùng giá khác. Pine dùng spread cố định tối thiểu 1,52 điểm; không đọc
tài khoản funded. Tiêu chí chọn giữa nhiều candidate cùng thời điểm của
Python dùng SHA256; Pine giữ một candidate mỗi hướng, IFVG rồi OB rồi opening,
lấy vùng đầu tiên theo thứ tự scan sau bộ lọc protection. Vùng hiển thị và vùng
chờ entry dùng cùng candidate;
ID chứa thời gian formation/sweep và biên vùng. Vì vậy chưa thể
coi Pine có parity từng lệnh với report. Chu kỳ đầu tiên của chart có thể
thiếu warmup. Chart OHLC không xác định thứ tự SL/TP intrabar; simulator
chọn SL trước khi cả hai chạm trong cùng nến.

## Bật thông báo desktop

1. Settings indicator → **Desktop alert**: Setup xác nhận bật mặc định;
   Entry mô phỏng tắt mặc định; BE bật mặc định. Setup dùng close tham chiếu,
   chưa phải giá khớp open kế tiếp hoặc xác nhận bạn đã vào lệnh.
2. Create Alert → Condition: **AZ03 · S04 + Opening / M5 → Any alert() function call**.
   Trong Notifications bật **Show popup / desktop notification** theo giao
   diện TradingView; cho phép thông báo trình duyệt hoặc ứng dụng và OS.
3. Chọn thời hạn alert và tạo. Sau khi sửa source hoặc input, **xóa/tạo lại
   alert**: TradingView chạy bản chụp script/settings tại lúc tạo alert.
4. Khi có setup realtime, thông báo chứa một batch JSON. Mỗi event có ID,
   BUY/SELL, entry tham chiếu, SL, TP và `source_utc`; batch có `generated_utc`.
   BE ghi SL mới hiệu lực từ nến sau. Sự kiện cùng tick nằm trong cùng batch.
   Phiên bản batch/event hiện là `az03-v1`; phải tạo lại alert sau cập nhật.

Không phát lại thông báo từ lịch sử/replay. Setup chờ M5 đóng theo rule,
entry mô phỏng xử lý tick đầu nến sau. Server TradingView, feed, mạng và OS
đều có thể tạo độ trễ; chưa có đo thực tế hoặc cam kết số giây. Máy cần có
ứng dụng/trình duyệt và quyền thông báo phù hợp để nhận desktop.

## Ghi nhận độ trễ

Copy `docs/s04-alert-latency-template.csv` sang file riêng. Mỗi event một
dòng: ID, source UTC, generated UTC, thời điểm desktop thực sự hiện UTC.
Ví dụ định dạng timestamp `2026-10-08T14:00:02+00:00`. Batch nhiều event dùng
chung generated/received. Để trống received nếu chưa quan sát; không điền 0.
Đồng bộ đồng hồ Windows; timestamp nhập tay có sai số phản ứng người quan sát.

```powershell
.venv/Scripts/python.exe scripts/summarize_s04_alert_latency.py path/to/capture.csv
```

Output tách source→desktop, generated→desktop và source→generation, có median,
p95, max và số mẫu thiếu. `generated_utc` một mình không đo được thời điểm
toast tới máy. Chưa có mẫu thì thống kê là `null`.

## Dữ liệu và phạm vi kiểm chứng

Nghiên cứu AV02 ngày 13/10/2026 đã hoàn tất năm lượt bổ sung. AZ03 thêm đồng
thuận H1 cho nguồn opening, đạt 6,23R/tháng và win ròng 35,87% trong 21 tháng
đủ, so với AV02 5,80R và 34,90%. Tháng dương tăng 15 lên 16, nhưng số lệnh
giảm 39,81 xuống 35,95/tháng và ngày chốt lãi giảm 171 xuống 158. TP vẫn
2,25R, SL theo cấu trúc và BE theo sweep/rejection. Đây là kết quả nghiên cứu;
indicator hiện đã port AZ03, chưa có xác nhận parity từng lệnh trên TradingView.
Chi tiết trong
[báo cáo năm lượt](../reports/nas100/av02-final-five-enhancements-20261013/report.html).

Nguồn recent-only: `nas100-recent-minute-checked.sqlite`, 2024-12 warmup và
2025–2026; giữ 40 cờ M5/958 cờ H1 thiếu phút. Khung replay hiện cờ setup,
holding đã biết và H1 lineage của lệnh đang mở. Lineage là khả năng chịu ảnh
hưởng, không khẳng định phụ thuộc trực tiếp. Đối chiếu M1 cùng provider
chỉ chứng minh nhất quán giữa độ phân giải, chưa có xác nhận thị trường độc lập.
Không dùng 2022 làm benchmark. Khớp account/replay không chứng nhận giá nguồn.

Phần đã làm tại máy: dựng lại S04, đối chiếu tài khoản, replay, port Pine,
contract alert và công cụ đo độ trễ. Phần cần theo dõi trên TradingView:
compile, realtime rollback/H1, event delivery, khác feed và từng lệnh demo.
Chưa nối MT5, Telegram hoặc đặt lệnh broker.
