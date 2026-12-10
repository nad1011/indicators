# Đặc tả: lõi NAS100 Sweep–MSS–IFVG và backtest MT5

Ngày: 2026-10-06
Trạng thái: người dùng đã duyệt đặc tả và yêu cầu viết kế hoạch triển khai; kế hoạch còn cần được duyệt trước khi triển khai. Yêu cầu bổ sung: phân tích và báo cáo tất cả giao dịch mô phỏng trong pha backtest, không chỉ thống kê tổng hợp.

## 1. Mục tiêu và quyết định đã được duyệt

Xây dựng hệ thống local hỗ trợ người dùng giao dịch thủ công NAS100. SP500 chỉ là thị trường đối chiếu, không phải sản phẩm phát entry. Python là lõi của dữ liệu, chiến lược, backtest, thông báo và dashboard; Pine Script triển khai cùng đặc tả nhưng không được hứa có tín hiệu giống tuyệt đối khi nguồn dữ liệu khác nhau.

Các quyết định người dùng đã chốt:

- NAS100 là mã giao dịch; SP500 là mã đối chiếu trên MT5.
- M5 tìm setup; H1 cung cấp bối cảnh.
- Bắt buộc chuỗi liquidity sweep → MSS → IFVG.
- Entry tham chiếu tại close của nến M5 đảo FVG; không đợi retest.
- Cho phép tất cả các phiên broker có giao dịch hợp lệ, không giới hạn New York.
- Thanh khoản gồm swing M5, swing H1, đỉnh/đáy ngày trước và các phiên đã kết thúc.
- H1 góp điểm tier, không phải bộ lọc hướng bắt buộc.
- Tier S: >=85; A: >=70 và <85; B: >=55 và <70; C: <55.
- Chỉ setup A/S được coi là đủ điều kiện thông báo entry; ngưỡng mặc định 70, có thể cấu hình.
- Chỉ thông báo; người dùng tự vào lệnh. Không tự đặt, sửa hoặc đóng lệnh MT5.
- Nghiên cứu bằng dữ liệu MT5 sáu tháng gần nhất, với M5 và H1 lấy riêng.
- Dashboard sau này đọc toàn bộ giao dịch tài khoản, kể cả giao dịch thủ công.

Các chi tiết số học ở phần sau là mặc định kỹ thuật đề xuất để người dùng duyệt cùng đặc tả này. Đây không phải tham số đã chứng minh sinh lời.

## 2. Chia phạm vi và thứ tự xây dựng

Đây là đặc tả triển khai riêng cho phần 1: dữ liệu MT5 chỉ đọc, lõi chiến lược và backtest. Các phần khác có vòng đặc tả → kế hoạch → triển khai riêng sau khi lõi được kiểm chứng.

1. Lõi + dữ liệu + backtest: phạm vi tài liệu này.
2. Indicator TradingView: kế thừa hợp đồng setup và bảng điểm đã ổn định, thiết kế UI và kiểm thử đối chiếu riêng.
3. Telegram: thông báo A/S, chống trùng, xử lý độ trễ và lỗi gửi; không nhận lệnh giao dịch từ chat.
4. Dashboard local: trạng thái MT5, toàn bộ vị thế/lệnh chờ/lịch sử, thống kê và liên kết setup–trade có xác nhận.

Không xây tất cả thành microservices. Không thêm LLM vào quyết định giao dịch hay chấm điểm. Không cài hoặc chạy mã từ repository skill bên ngoài trong phần 1. Repository tradermonty/claude-trading-skills chỉ được đánh giá khi thiết kế phần dashboard; chưa xác minh nội dung nên chưa xem là dependency.

## 3. Kiến trúc phần 1

Các nhóm module dự kiến trong gói Python hiện có, không tạo monorepo mới:

- `domain`: cấu hình có version, nến, mức thanh khoản, sweep, MSS, vùng FVG, setup, breakdown điểm và trạng thái vòng đời.
- `market_data`: adapter MT5 chỉ đọc, lịch giao dịch quan sát được, chuẩn hóa UTC, cache, báo cáo chất lượng và căn chỉnh NAS100/SP500.
- `storage`: SQLite lưu metadata, nến, setup và run; migration có version, transaction và khóa duy nhất chống trùng.
- `strategy`: xác nhận pivot, mức thanh khoản, state machine, SMT, scoring và kế hoạch lệnh.
- `research`: replay theo thời gian, mô phỏng khớp lệnh/rủi ro, benchmark và đánh giá ngoài mẫu.
- `reporting`: đầu ra có cấu trúc và tích hợp báo cáo hiện tại; không thiết kế lại toàn bộ dashboard trong phần này.
- `scripts`: CLI tải lịch sử, chạy nghiên cứu và kiểm tra dữ liệu.

Lõi nhận sự kiện nến đã đóng và snapshot dữ liệu có sẵn tại thời điểm đó. Nó không import MetaTrader5, không gửi Telegram và không ghi trực tiếp SQLite. Adapter/orchestrator đảm nhiệm I/O. Cùng một reducer/state machine được dùng cho replay và quét realtime sau này.

Không thay thế toàn bộ `fvg.py` ngay lập tức. Giữ hàm/kiểm thử cũ để tạo benchmark và dùng các primitive phù hợp. Script bot tự đặt lệnh cũ phải được chuyển thành lối vào đã ngừng hỗ trợ, không còn gọi `order_send`; tài liệu phải nói rõ thay đổi này. Không tự đóng vị thế đang tồn tại trong quá trình nâng cấp.

## 4. Hợp đồng dữ liệu MT5

### 4.1. Nguồn và khoảng dữ liệu

Đọc riêng NAS100 M5, NAS100 H1, SP500 M5 và SP500 H1 từ terminal MT5 local. Xác nhận symbol tồn tại và lưu quy cách contract, tick size, tick value, currency, digits, volume min/max/step và tên server trong metadata; không lưu password trong DB hoặc báo cáo.

Mốc kết thúc là nến M5 đã đóng mới nhất tại lúc tải. Mốc bắt đầu là mốc kết thúc trừ sáu tháng lịch (`DateOffset(months=6)`), không cố định 180 ngày. Lưu mốc thực tế vào run manifest. Ví dụ nếu kết thúc 2026-10-06 thì ngày bắt đầu mục tiêu là 2026-04-06; lần chạy khác tính lại.

Tải thêm tối thiểu 100 nến H1 trước mốc bắt đầu để khởi tạo EMA/cấu trúc và ít nhất một ngày/phiên đã hoàn tất cho mức thanh khoản. Warmup không được tính vào hiệu suất. Dữ liệu thiếu warmup phải được báo cáo; không giả vờ EMA đã ổn định.

Tải theo chunk, đọc lại vùng biên để phát hiện dữ liệu được broker cập nhật, rồi upsert. Cache không được làm cho lần tải “mới nhất” âm thầm sử dụng dữ liệu cũ. Không sửa thiết lập terminal Max bars tự động. Nếu terminal/broker không có đủ sáu tháng, trả coverage thực tế và hướng dẫn người dùng; không thay bằng Yahoo hay dữ liệu tổng hợp mà không có duyệt.

### 4.2. Thời gian và chất lượng

MT5 timestamp là thời điểm mở nến. Lưu cả `open_time` và `close_time`; chỉ phát sự kiện khi `close_time <= thời điểm quan sát`. H1 chỉ được dùng khi đã đóng, join theo close_time với hướng backward. Không forward-fill một nến H1 chưa đóng.

UTC là chuẩn lưu trữ. Kiểm tra index tăng, uniqueness, giá hữu hạn/dương, High >= max(Open, Close), Low <= min(Open, Close), High >= Low và volume không âm. Ghi báo cáo thiếu nến, khoảng nghỉ, timestamp trùng, nến bất thường và coverage từng symbol/timeframe. Phân biệt khoảng nghỉ thường xuyên của broker với thiếu dữ liệu nghi ngờ; trường hợp không xác định được thì gắn cờ, không kết luận chắc chắn.

Đối chiếu SP500 M5 yêu cầu cùng open_time/close_time với NAS100, không sử dụng nến tương lai hoặc dữ liệu cũ điền vào chỗ trống. Thiếu SP500 làm SMT unavailable và được 0 điểm, không tự rescale thang điểm.

### 4.3. Ngày và phiên

Không có bộ lọc entry theo phiên. Phiên chỉ cung cấp mức thanh khoản và nhãn phân tích:

- Asia: 09:00–17:00 Asia/Tokyo.
- London: 08:00–16:00 Europe/London.
- New York: 08:00–17:00 America/New_York.

Dùng timezone database để xử lý DST; phiên có thể chồng lấn và setup có thể có nhiều nhãn. Ngoài ba cửa sổ là nhãn Other, vẫn được giao dịch. Chỉ dùng high/low phiên sau khi phiên kết thúc và dữ liệu đủ điều kiện.

Ngày tham chiếu mặc định 00:00–24:00 UTC, có thể cấu hình timezone và giờ rollover. Đỉnh/đáy ngày trước theo boundary này phải được ghi nhãn rõ, không gọi là RTH/settlement. Với ngày không có nến, dùng ngày giao dịch có dữ liệu hoàn tất gần nhất; ghi ngày nguồn. Không ghép mức từ một ngày có dữ liệu bất thường chưa được kiểm tra.

## 5. Vòng đời setup không nhìn trước

### 5.1. Mức thanh khoản

Pivot M5/H1 dùng 2 nến mỗi bên mặc định. Pivot chỉ tồn tại sau close của nến xác nhận bên phải. Level lưu cả thời điểm pivot và thời điểm được xác nhận. Không dùng pivot được xác nhận chính ở nến sweep để cho rằng level đã tồn tại trước sweep.

Swing M5 nằm trong 72 nến M5 gần nhất; swing H1 trong 72 nến H1 gần nhất. Đỉnh/đáy ngày và phiên lấy từ bucket hoàn tất gần nhất. Nhóm các mức cùng phía nếu khoảng cách <= max(2 tick, 0.05 ATR M5 trước sweep); mức đại diện là biên ngoài của cụm theo phía quét. Không cộng điểm nhiều lần cho cùng cụm.

Một mức đã bị quét được đánh dấu consumed; không tái dùng cho nhiều sweep trong cùng engine run. Reset chỉ khi có mức mới được xác nhận hoặc bucket ngày/phiên mới.

### 5.2. Sweep

Long: low < level - epsilon và close > level. Short: high > level + epsilon và close < level. Epsilon = max(1 tick, 0.02 ATR của nến M5 đã đóng trước sweep). Yêu cầu xuyên và reclaim trên cùng một nến đóng; multi-bar reclaim chưa thuộc v1.

Nếu một nến quét cả hai phía thì đánh dấu ambiguous, không bắt đầu chuỗi. Mỗi hướng có tối đa một chuỗi đang hoạt động. Sweep hợp lệ mới cùng hướng thay chuỗi chưa entry cũ; ghi lý do superseded. Hai hướng được theo dõi độc lập nhưng chỉ có tối đa một tín hiệu entry trên một nến.

### 5.3. MSS

Tại sweep, đóng băng mức cấu trúc đối ứng là swing M5 đã xác nhận gần nhất trước sweep: high cho long, low cho short, trong lookback 72 nến. Không có mức này thì không khởi tạo chuỗi.

Sau sweep, long yêu cầu close > frozen_high + 1 tick; short yêu cầu close < frozen_low - 1 tick. MSS chỉ bằng close, không bằng wick. Nến MSS phải sau nến sweep; có thể cùng nến với IFVG inversion. MSS phải xảy ra trong 12 nến M5 sau sweep, bao gồm nến thứ 12; hết hạn khi số nến lớn hơn 12.

Độ mạnh displacement góp điểm, không là điều kiện nền bổ sung trong v1. ATR dùng cho chuẩn hóa là ATR M5 của nến ngay trước MSS.

### 5.4. FVG và IFVG

Giữ quy tắc ba nến cũ và so sánh nghiêm ngặt. Long chỉ sử dụng FVG bearish; short chỉ dùng FVG bullish. Theo dõi các vùng phù hợp tạo từ nến sweep trở đi, không sử dụng FVG đã tạo trước sweep trong v1. FVG có thể hình thành trước MSS nhưng inversion không được xảy ra trước MSS.

Inversion long: close > zone_high; short: close < zone_low. Nến inversion phải sau nến tạo FVG. Entry là close của nến inversion. Toàn chuỗi hết hạn sau 30 nến M5 từ sweep; FVG cũng hết hạn sau 30 nến từ khi tạo.

Trước entry, nếu long có close dưới đáy nến sweep, hoặc short có close trên đỉnh nến sweep, chuỗi bị invalidated. Khoảng nghỉ thị trường không tự tiêu tốn số nến nhưng phải được ghi nhận; không nối qua một khoảng thiếu dữ liệu nghi ngờ chưa giải quyết.

Nếu nhiều vùng cùng hướng đảo ở cùng nến, chấm từng ứng viên rồi chọn điểm cao nhất; hòa điểm chọn RR thực tế cao hơn, tiếp theo vùng tạo gần nhất, cuối cùng ID ổn định. Nếu cả hai hướng cùng đủ điều kiện ở một nến, đánh dấu ambiguous và không phát entry. Một chuỗi chỉ tạo một setup entry, sau đó kết thúc; setup dưới ngưỡng cũng kết thúc chuỗi và được lưu.

### 5.5. Hợp đồng setup

Setup có ID ổn định từ strategy version, symbol, direction, sweep time, MSS time, FVG creation và inversion time; DB unique key ngăn trùng. Lưu nguồn level, điều kiện xác nhận, mọi timestamp, entry/SL/TP, actual RR, điểm từng mục, total/tier, đủ ngưỡng hay không, trạng thái SMT, chất lượng dữ liệu và cấu hình run.

Không có xác suất thắng trong model. Setup là khuyến nghị nghiên cứu, không phải giao dịch đã thực hiện.

## 6. Bảng điểm v1: 100 điểm, giải thích được

Chỉ chấm sau khi điều kiện sweep/MSS/IFVG và kế hoạch giá hợp lệ. Không được lấy tổng điểm để bù một điều kiện nền thiếu. Tất cả mốc dưới đây là tham số versioned, đóng băng trước đánh giá ngoài mẫu.

### 6.1. Sweep: tối đa 25

- Nguồn level: 15 nếu cụm có H1/ngày trước/phiên hoàn tất; 8 nếu chỉ M5. Chọn loại cao nhất, không cộng dồn.
- Penetration/ATR trước sweep: 5 nếu từ 0.05 đến 0.50; 2 nếu ngoài khoảng nhưng sweep vẫn hợp lệ.
- Reclaim: 5 nếu close nằm trong 1/3 phía trên range nến cho long, hoặc 1/3 phía dưới cho short; trường hợp còn lại 2.

### 6.2. MSS: tối đa 25

- Body/ATR trước MSS: >=1.0 cho 15; >=0.6 cho 10; >=0.3 cho 5; còn lại 0.
- Body/range: >=0.70 cho 5; >=0.50 cho 3; còn lại 0.
- Close vượt frozen level: >=0.10 ATR cho 5; nhỏ hơn cho 2. MSS hợp lệ vẫn bắt buộc vượt epsilon.

### 6.3. SP500/SMT: tối đa 20

SMT được xác định tại sweep, chỉ dùng dữ liệu có sẵn lúc đó. Với các mức có anchor tương ứng trên hai sản phẩm (cùng ngày hoàn tất hoặc cùng phiên hoàn tất), NAS100 quét/reclaim một phía và SP500 không vượt mức tương ứng trong cùng nến: 20 điểm. Cả hai cùng sweep, SP500 đã vượt mức, thiếu anchor tương ứng hoặc thiếu nến đồng bộ: 0 điểm, ghi rõ reason.

V1 không ghép tùy ý hai swing gần nhau giữa sản phẩm để gọi SMT. Sweep chỉ có level swing M5/H1 vẫn hợp lệ nhưng chưa nhận SMT nếu không có anchor ngày/phiên tương ứng. Trường hợp SP500 sweep còn NAS100 không sweep không đáp ứng điều kiện nền NAS100 của chiến lược này.

### 6.4. H1: tối đa 15

Dùng NAS100 H1 đóng gần nhất và EMA50 từ H1 riêng. Bias tăng khi Close >= EMA và Close > Open; giảm khi Close <= EMA và Close < Open; còn lại trung tính. Thuận hướng 15, trung tính 5, ngược hướng 0. Không có đủ warmup/dữ liệu hợp lệ: 0 với nhãn unavailable. Không chặn setup ngược hướng bằng filter.

### 6.5. Kế hoạch lệnh: tối đa 15

- Actual RR: >=2.0 cho 10; >=1.5 cho 7; >=1.2 cho 4. RR <1.2 không hợp lệ cho entry.
- Khoảng cách entry–SL/ATR tại inversion: từ 0.5 đến 2.5 cho 5; ngoài khoảng cho 0.

Total là tổng thực, không chuẩn hóa lại khi thiếu SMT/H1. S >=85, A >=70, B >=55, C còn lại. Entry eligible khi total >= cấu hình threshold mặc định 70 và dữ liệu/giá hợp lệ. Lưu breakdown cả setup không eligible.

## 7. Kế hoạch giá và rủi ro mô phỏng

ATR dùng SMA True Range 14 như lõi cũ để giữ tính tương thích. Buffer = max(0.1 ATR, 5% chiều cao FVG, 1 tick).

Long SL dưới min(zone_low, sweep_low, swing support xác nhận gần nhất); short SL trên max(zone_high, sweep_high, swing resistance gần nhất). Làm tròn SL theo hướng ra ngoài bằng tick size; entry là close thực của dữ liệu.

TP ưu tiên opposing swing M5/H1 hoặc level ngày/phiên còn chưa consumed, đã biết tại inversion, gần nhất về giá và nằm đúng phía entry. Nếu target gần nhất đạt >=1.2R dùng target; nếu không đủ hoặc không có thì dùng 2R cố định và ghi rõ fallback. Không bỏ qua vật cản gần để chọn target xa mà không ghi nhận. Kế hoạch dùng fallback có vật cản gần được gắn warning, không tự gọi nó là thanh khoản đã xác nhận. TP làm tròn theo hướng giảm reward; actual RR tính lại từ giá cuối cùng và phải >=1.2.

Sizing mô phỏng mặc định equity 10.000 đơn vị tiền tài khoản, rủi ro 1% equity. Lấy contract metadata để tính PnL/rủi ro theo lot, không coi mỗi điểm NAS100 là một đơn vị tiền. Nếu không xác định được quy đổi tiền tệ/tick economics thì chỉ xuất kết quả theo R, không khẳng định lợi nhuận tiền tệ. Lot làm tròn xuống theo volume_step; dưới minimum thì bỏ lệnh, không nâng lên minimum.

Signal engine không giới hạn hai setup/ngày như cũ. Mô phỏng execution mặc định một vị thế NAS100 tại một thời điểm, không giới hạn số lệnh/ngày, không tự đóng cuối phiên/thứ Sáu; thoát SL/TP hoặc kết thúc nghiên cứu. Những giới hạn này là lựa chọn nghiên cứu, không phải hành động trên tài khoản thật. Lưu tất cả setup kể cả khi vị thế mô phỏng đang mở, gắn lý do không khớp.

## 8. Backtest sáu tháng và tránh tối ưu quá mức

### 8.1. Hai mô hình execution

- Reference close: entry tại close inversion theo lựa chọn của người dùng. Ghi rõ đây là giá tham chiếu không đảm bảo người nhận Telegram khớp được.
- Delayed execution: entry tại open nến M5 kế tiếp cộng spread/slippage theo hướng bất lợi; nếu giá đã vượt SL/TP hoặc RR không còn hợp lệ thì bỏ lệnh, không ép khớp.

Dữ liệu MT5 bars không cho biết đầy đủ đường đi bid/ask trong nến. Nếu có cột spread lịch sử thì lưu đơn vị và sử dụng theo mô hình đã công bố; không coi đó là lịch sử ask OHLC chính xác. Spread/slippage/commission được cấu hình rõ; chạy tối thiểu kịch bản chi phí 0 và kịch bản stress do người dùng cung cấp. Nếu chưa có chi phí broker đã xác minh, không tự gắn nhãn kết quả là net thực tế.

Nếu cùng một nến sau entry chạm SL và TP, mặc định SL trước theo hướng bảo thủ và ghi số trường hợp ambiguous. Nến entry close không được dùng high/low trước close để tính đã chạm SL/TP. Gap qua stop xử lý tại open bất lợi, không giả sử luôn khớp đúng SL. Forced exit cuối dữ liệu được gắn riêng.

### 8.2. Các đối chứng

- Legacy: IFVG cũ, giữ cấu hình phiên NY/2 lệnh ngày như trước, ghi nhãn legacy original.
- IFVG control all-session: IFVG không sweep/MSS, mở tất cả phiên, dùng cùng execution/chi phí/contract model với chiến lược mới để so sánh công bằng; không gọi đây là bản cũ nguyên trạng.
- New ungated: sweep–MSS–IFVG, lưu và phân tích mọi tier.
- New A/S: cùng chiến lược, threshold 70.
- SMT ablation: bỏ điểm SMT, giữ threshold và mẫu dữ liệu tương ứng để đo tác động; báo rõ đây là biến thể scoring, không chứng minh quan hệ nhân quả.

### 8.3. Ngoài mẫu

Báo cáo toàn bộ sáu tháng nhưng tách 4 tháng đầu là development và 2 tháng cuối là holdout. State có thể warmup qua boundary; không dùng giao dịch mở trước boundary để tính là holdout entry. Không thay ngưỡng/điểm sau khi xem holdout rồi gọi kết quả đó là ngoài mẫu.

Thống kê: số setup/giao dịch/bỏ lệnh, return và R, win rate, expectancy, profit factor, max drawdown, thời gian giữ, mức chi phí, theo tier, hướng, phiên, tháng và trạng thái SMT. Tier ít mẫu phải được cảnh báo; không hứa lợi nhuận hoặc kết luận tier cao chắc thắng. Thử độ nhạy các ngưỡng quanh mặc định ở development, không tìm tổ hợp tốt nhất trên cả sáu tháng.

## 9. Đầu ra và khả năng tái lập

Một run tạo manifest JSON, data-quality report, setup breakdown CSV, trades CSV, stats JSON/CSV và báo cáo HTML khi các dữ liệu đầu vào hợp lệ. Manifest có strategy/config version, commit nếu có, hashes dữ liệu, mốc thời gian, symbol metadata, coverage, giả định chi phí và execution, warmup, thời điểm tải.

Phân biệt setup, eligible setup và executed simulated trade. Mọi số không hữu hạn phải serialize thành null với reason, không để Profit Factor vô hạn làm hỏng HTML. Ghép trade–setup bằng setup_id chính xác, không bằng timestamp gần nhất trong một giờ. Chế độ R-only phải hiển thị rõ, không dùng ký hiệu USD cho account currency chưa biết.

Phần 1 ưu tiên nội dung/reproducibility, giữ giao diện báo cáo cơ bản hiện có; dashboard monitor tài khoản và UI Pine đẹp nằm ở các phần tiếp theo.

Theo yêu cầu bổ sung của người dùng, báo cáo phải phân tích mọi giao dịch mô phỏng trong mọi variant/execution/cost scenario, không chỉ một mẫu hoặc top/bottom. Mỗi trade có setup_id chính xác, thời gian sweep/MSS/inversion/entry/exit, tier và điểm thành phần tại entry, nguồn level, H1/SMT, phiên, entry/SL/TP tham chiếu và giá khớp mô phỏng, initial risk, chi phí, gross/net R, PnL tiền tệ nếu có cơ sở, thời gian giữ, exit reason, MFE/MAE theo R và mức độ không chắc chắn intrabar. Với exit bar chỉ có OHLC, MFE/MAE chính xác trước lúc thoát không xác định được: xuất lower/upper bounds và nhãn, không dùng toàn range nến thoát như giá chắc chắn đã trải qua khi còn giữ lệnh. Giải thích bằng quy tắc/dữ liệu đã lưu, không bịa nguyên nhân thị trường hoặc gọi điểm tier là xác suất thắng.

Xuất bảng tất cả trade dạng CSV/JSON và HTML có thể tìm/lọc; sổ nhận xét từng trade bằng tiếng Việt và báo cáo tổng kết bằng Markdown. Kiểm tra số bản ghi và tập ID phân tích bằng đúng tập trade đã mô phỏng, không chỉ kiểm tra số lượng. Setup bị bỏ lệnh cũng có ledger riêng với lý do. Giao dịch legacy không có sweep/MSS/tier thì ghi không áp dụng, không tạo giả lịch sử điều kiện. Báo cáo này không phải phân tích lịch sử tài khoản thật; lịch sử thật thuộc phần dashboard sau.

## 10. Kiểm thử và tiêu chí nghiệm thu

- Fixture tổng hợp cho pivot confirmation, sweep reclaim, ambiguous sweep, MSS, expiry, invalidation, FVG inversion, nhiều ứng viên và tie-break.
- Prefix invariance: kết quả đến thời điểm T không thay đổi khi nối thêm nến tương lai.
- Batch replay và event-by-event tạo cùng setup_id/điểm/mức giá.
- H1 không xuất hiện trước close_time; SP500 missing/future không được dùng như xác nhận.
- DST, phiên chồng lấn, bucket ngày, khoảng nghỉ và warmup.
- Bảng điểm kiểm tra từng boundary, không cộng điểm cụm trùng, missing SMT không rescale.
- Lot dưới minimum bị bỏ; tick rounding; economics/currency không rõ thì R-only.
- SL/TP cùng nến, gap, next-open delay, spread và phí; không sử dụng intrabar trước entry close.
- Fake MT5 adapter/SQLite để kiểm tra download chunk, lỗi kết nối, coverage thiếu, upsert và restart idempotency mà không cần tài khoản thật.
- Kiểm tra không có đường gọi đặt/sửa/đóng lệnh MT5 trong ứng dụng mới và entrypoint bot cũ đã ngừng đặt lệnh.
- Regression giữ các test IFVG cũ, bổ sung integration tests cho CLI nghiên cứu.
- Ruff/pytest phải báo kết quả thực tế; không tuyên bố kiểm thử đã pass khi chưa chạy.

Nghiệm thu phần 1 khi có tests offline, CLI replay tái lập, kiểm tra không-lookahead, báo cáo breakdown và adapter MT5 chỉ đọc. Nghiệm thu dữ liệu thật sáu tháng là bước riêng, chỉ hoàn tất nếu terminal local và broker cung cấp đủ; việc thiếu môi trường không được che bằng dữ liệu giả.

## 11. Lộ trình các phần sau, chưa phải đặc tả triển khai

Indicator: quy tắc versioned giống Python; mức giá và tier có breakdown; hiển thị có thể chọn lọc để tránh rối; alerts phân biệt setup và entry. Cần kiểm tra nến đóng và nguồn H1/SMT riêng, không hứa parity trên broker feed khác.

Telegram: notification-only, chứa ID/tier/reasons/timezone/entry tham chiếu/SL/TP/actual RR; anti-duplicate bền vững, retry giới hạn và tín hiệu stale. Không gửi password/account secrets. Việc gửi tin nhắn test thật cần xác nhận chat đích trước.

Dashboard: bind localhost mặc định; đọc positions, pending orders, deals và account. Đối soát deal thành trade theo position ID, xử lý partial close, phí/swap, currency, manual trades, nhiều magic; kết nối setup với trade không suy đoán chắc chắn chỉ từ thời gian gần nhau. Không có nút giao dịch trong v1. Thiết kế UI và đánh giá skill bên ngoài làm trong vòng thiết kế riêng.

## 12. Cổng duyệt tiếp theo

Người dùng duyệt hoặc yêu cầu sửa đặc tả này trước. Sau khi được duyệt mới gọi skill writing-plans để viết kế hoạch triển khai phần 1. Kế hoạch bằng văn bản phải được duyệt và người dùng chọn cách thực thi theo quy trình brainstorming trước khi sửa mã sản phẩm/cài dependencies.

Chưa commit tài liệu vì người dùng chưa yêu cầu commit. Không dùng việc duyệt kiến trúc để suy ra đã duyệt toàn bộ các mặc định kỹ thuật hoặc các kế hoạch chưa tồn tại.
