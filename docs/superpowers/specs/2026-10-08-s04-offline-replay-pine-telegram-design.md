# S04: replay offline, Pine và thông báo Telegram

Trạng thái: người dùng chốt triển khai inline bằng executing-plans. Thông báo
desktop của TradingView thay Telegram/webhook trong phiên bản này. Chưa nối MT5.

UI Pine: mặc định chỉ dấu entry nhỏ, vùng setup mới nhất và đường entry/SL/TP
gọn; không lặp nhãn mỗi nến, không vẽ mọi vùng lịch sử. H1 và liquidity là lớp
tùy chọn. Bảng nhỏ có thể tắt, chỉ hướng H1/trạng thái setup/vị thế mô phỏng.
Chi tiết giá và lý do nằm trong alert và Data Window; màu nhẹ, ít input.

## Mục đích và phạm vi

Người dùng đã chọn S04 và yêu cầu làm replay trực quan, đối chiếu với report,
cập nhật Pine để quan sát trên TradingView, thêm thông báo khi có tín hiệu.
Dừng nghiên cứu tối ưu: không tìm thêm strategy hoặc thay rule vì profit.

Ba phần có thứ tự phụ thuộc: chuẩn hóa S04 và replay; Pine theo cùng rule;
thông báo từ sự kiện Pine. Mỗi phần có kiểm tra riêng. Không có chức năng đặt,
sửa hoặc đóng lệnh broker. Indicator và Telegram trình bày tín hiệu cùng trạng
thái vị thế mô phỏng, không xác nhận người dùng đã vào lệnh thực.

## 1. Cấu hình S04 cố định

Tạo cấu hình có phiên bản riêng, lấy thông số từ account S04 đã được chọn tại
`reports/nas100/h1-continuity-stop-region-monthly/c7d7630ed44c574493e48e3d.json`.
Các module đã được hash trong nghiên cứu và báo cáo cũ giữ nguyên; module mới
gọi lại logic gốc, không biến đổi nguồn frozen hoặc ghi đè kết quả.

- H1: giữ FVG đã respect; vùng cùng hướng đang chờ respect không thay thế ngay
  vùng đang hoạt động. Giữ chính xác quy tắc hết hạn, hủy và xử lý gap của S04.
- M5: union IFVG/order block, sweep pivot đã xác nhận hoặc previous trading
  day high/low; thời hạn, merge và IFVG ưu tiên theo nguồn S04. Mốc ngày là
  17:00 America/New_York với DST, không dùng daily candle tùy tiện của feed.
- SL union các vùng đã biết, buffer max(tick, 0,25 ATR gốc). Transform áp dụng
  một lần vào child gốc; giữ ID và thứ tự ưu tiên vật lý gốc.
- Entry ở open M5 kế tiếp theo quy tắc gap và admission gốc; TP toàn bộ 2,25R
  trước phí; tối đa 6 vị thế mô phỏng. Không partial/trailing/time exit.
- BE liquidity: phải có nến trước riêng đóng strictly >1R theo executable
  quote, rồi có liquidity rejection theo manager S04; hiệu lực từ nến sau.
  Không bổ sung PDH/PDL vào manager BE nếu manager gốc không dùng chúng.
- Risk dự kiến 1% equity entry, round lot xuống; giữ spread/swap/margin, floor
  admission và overshoot thực theo account S04. Risk dự kiến không bảo đảm lỗ
  thực dưới 1% khi gap hoặc có financing.
- Replay nghiên cứu: reset 10.000 USD/tháng New York, floor equity 9.000 USD;
  mark floating cuối tháng, không tạo exit giả và không carry giữa chu kỳ.

Không biến target chuẩn thành input tối ưu. Thông số symbol/feed, tick,
spread, lot, swap và vốn mô phỏng cần được ghi rõ để không nhận nhầm parity.

## 2. Replay trực quan offline

Server/view riêng chỉ đọc dữ liệu đã lưu; không khởi tạo AccountProvider,
MT5Reader hoặc gọi endpoint account của dashboard hiện tại. Dùng recent cache
đã được đối chiếu M1, preserve 40 M5 và 958 H1 quality flags; kiểm tra hash và
read-only diagnostic trước khi tái dựng nguồn. Không sửa hoặc loại dữ liệu.

Giao diện localhost có M5 và H1 đồng bộ, chọn tháng/lệnh, play/pause/step và
điều chỉnh tốc độ. Hiển thị vùng FVG/order block, liquidity bị sweep, union SL,
entry/TP/active SL, thời điểm BE, profit/equity và lý do entry/win/loss.
Chỉ hiện bằng chứng khi đã biết tại thời điểm replay; giữ cả lệnh đang mở.
Chart dùng dữ liệu tới con trỏ; view tổng kết lịch sử được phân biệt rõ.

Có hai lớp: tín hiệu đủ điều kiện và quyết định account nhận/từ chối. Người
dùng thấy lý do từ chối margin/floor/capacity, tránh nhầm setup thành entry.
Chất lượng dữ liệu và thứ tự intrabar chưa xác định hiển thị ở lệnh liên quan.

Chế độ xem report gốc đọc trực tiếp artifact S04; chế độ kiểm tra tái dựng
nguồn/account bằng cùng input và tham số. Đối chiếu toàn bộ 22 chu kỳ, setup
IDs, entry, SL, TP, lot, admission, BE, exit và tiền tháng; 21 tháng đủ được
đánh giá riêng với October chưa đủ. Không chạy thêm grid hoặc stress profit.
UI và export mới ở thư mục riêng, không ghi đè 141 artifact đã xác minh.

## 3. Pine S04 trên TradingView

Tạo indicator S04 riêng; giữ `ifvg_entry_planner.pine` gốc. Port toàn bộ logic
đã đóng băng, không dùng EMA H1 hoặc bộ lọc giờ cũ thay thế S04. Chỉ lấy H1 đã
đóng, không lookahead/repaint. Tín hiệu M5 chỉ xác nhận khi nến đóng.

Trình bày hai sự kiện khác nhau: setup confirmed ở close M5 và entry mô phỏng
ở open M5 kế tiếp. Entry alert cần xử lý tick đầu nến mới, không chờ hết nến
entry. Nếu dùng giá close làm entry tham chiếu phải ghi rõ; không gọi đó là
entry next-open. BE alert phát khi quyết định được xác nhận, ghi rõ bắt đầu có
hiệu lực từ nến sau. Nhiều sự kiện cùng nến phải được giữ, không bị mất bởi
giới hạn alert frequency hoặc rollback của Pine.

Pine duy trì paper book tối đa 6 vị thế với vốn/cost inputs để phân biệt entry
và setup bị từ chối. Equity, lot và profit đều là mô phỏng; không đọc account
funded. Những chi tiết bid/ask, spread lịch sử, swap, margin và closure learning
không thể tái hiện đủ trên feed cần báo rõ khác biệt, không gọi là parity đã
qua khi chỉ khớp hình vẽ hoặc subset rule.

Kiểm tra Pine/Python bằng fixtures long/short, H1 boundaries, pivots, sweep,
IFVG/OB collision, SL và BE timing. Muốn khẳng định Pine chạy/compile và khớp
trên TradingView cần kiểm tra Pine Editor và export/replay dữ liệu thực trên
nền tảng. Nếu chưa truy cập nền tảng, ghi rõ phần chưa kiểm chứng.
Feed TradingView có thể khác The5ers; sai khác được đối chiếu trên input giống
nhau trước, khác feed được ghi thành khác biệt dữ liệu, không sửa S04 để khớp.

## 4. Desktop alert được chọn; Telegram để sau

User chốt alert desktop TradingView và theo dõi độ trễ, không cần server local,
tunnel hoặc Telegram lúc này. Pine phát setup khi M5 đóng (nhanh nhất theo rule
đã chốt), entry mô phỏng khi nến sau mở và BE khi được xác nhận. Người dùng có
thể bật/tắt entry/BE; setup alert mặc định bật. Những sự kiện cùng tick được
gộp thành một thông báo để không mất event. Desktop hiển thị do TradingView
alert được người dùng tạo và quyền thông báo OS/trình duyệt.

Nội dung có source timestamp UTC, thời điểm chạy alert (`timenow`), event ID
và giá tham chiếu. Chênh giữa source và `timenow` đo phần xử lý trước alert,
không đo thời điểm toast đến máy. Cung cấp CSV nhập thời điểm desktop nhận
thực tế; thống kê độ trễ median/p95/max riêng nếu người dùng thu được dữ liệu.
Chưa có mẫu đo không hiển thị số giả. Replay lịch sử không phát alert.

Phần Telegram/webhook dưới đây lưu làm phương án tương lai, không thuộc
implementation hiện tại:

Đề xuất TradingView alert gửi JSON tới dịch vụ webhook chuyên biệt, dịch vụ
ghi event vào hàng đợi bền rồi gửi Telegram. Chưa triển khai dịch vụ công khai
trong giai đoạn offline. Chuẩn bị receiver, cấu hình môi trường và hướng dẫn;
token bot/chat ID chỉ lưu tại dịch vụ, không nhúng Pine, log hoặc report.

Phương án thay thế là webhook trực tiếp Telegram: đơn giản hơn nhưng token ở
alert URL và không có hàng đợi/event ledger chống trùng của ứng dụng.
Dịch vụ receiver riêng là phương án mặc định của bản thiết kế.

Event có version, event ID, position/setup ID, symbol, timeframe, feed,
direction, event type, thời gian UTC, reference entry, SL, TP, RR và lý do.
Entry event có risk/lot/equity mô phỏng với nhãn tương ứng. BE ghi SL mới và
effective time. Exit, nếu bật, ghi TP/SL mô phỏng, không ghi fill broker.

Loại thông báo đang chờ lựa chọn người dùng: mặc định đề xuất entry và BE;
chỉ entry hoặc thêm TP/SL cũng có thể chọn. Replay offline không gửi alert
lịch sử ra Telegram. Live send chỉ bật với bot và destination được chỉ định.

Receiver tách khỏi dashboard read-only; có xác thực webhook bằng secret riêng,
giới hạn payload, kiểm tra schema/symbol/timeframe/time, rate limit và event
ID ổn định theo version/symbol/feed/direction/clock/source/event type.
Không ghi secret vào event ledger. Lưu event trước khi trả thành công, xử lý
Telegram ở worker, chống nhận trùng, retry có giới hạn và hết hạn tin cũ.
Timeout transport có thể không biết đã gửi hay chưa; không hứa exactly-once
Telegram delivery, giữ trạng thái uncertain để xem xét.

Kích hoạt thật cần endpoint HTTPS công khai và TradingView hỗ trợ webhook;
localhost tự nó không nhận được alert cloud. Có thể deploy receiver hoặc dùng
tunnel khi người dùng chọn. Gửi tin thật/đưa dịch vụ lên internet là bước riêng
sau kiểm tra offline, không mặc nhiên bật từ replay.

## Kiểm tra nghiệm thu

1. Cấu hình khớp nguyên bản S04; không chạm cache hoặc artifact cũ.
2. Replay/account tái dựng khớp S04 từng lệnh và tổng kết 22 chu kỳ, giữ quality.
3. UI stepping không hiện bằng chứng tương lai; H1/M5, BE và skipped entries đúng.
4. Pine logic/fixtures tương ứng, sai khác feed/costs và phần chưa compile ghi rõ.
5. Entry/BE events có ID ổn định, không mất event cùng nến và không gửi lịch sử.
6. Desktop alert realtime only, sự kiện cùng nến không mất; source timestamp
   và generated timestamp riêng. CSV đo thời điểm nhận không suy diễn từ timenow.

## Thứ tự thực hiện sau khi duyệt

Chuẩn hóa cấu hình và event schema; replay + đối chiếu S04; Pine + parity;
desktop alert + hướng dẫn/đo độ trễ. Viết implementation plan có checklist và
thực hiện lần lượt trong phiên chính. Không commit/push hoặc chọn Astra.
