# AZ03 trên MT5

Bot Python dùng NAS100 của broker hiện tại, MT5 phải mở và máy không được ngủ.
Cài đặt mặc định **observe**: đọc dữ liệu/tín hiệu và tính lot; không gửi lệnh.
Ngày 2026-10-14, người dùng đã xác nhận bật giao dịch. Bản cài hiện chạy **live**
trên NAS100 của evaluation đã liên kết; chỉ vào khi có tín hiệu mới hợp lệ.
Không cần cài lại Position Sizer, không sửa file của EA bên thứ ba.

## Quy tắc

- Risk dự kiến tối đa **100 USD/lệnh**, gồm stop loss và dự phòng chi phí cấu hình.
- SL nằm ngoài vùng cấu trúc được bảo vệ + max(tick, 0,25 ATR gốc).
- TP **2,25R** từ giá fill thực, làm tròn ra tick. Không partial/extension.
- BE chỉ sau một close trước >1R, rồi quét liquidity sáu M5 liên tục và rejection
  ngược hướng có thân >=0,25 ATR; cập nhật ở nến sau. TP giữ nguyên.
- Một vị thế bot đồng thời; không vào lại vùng đã dùng nếu chưa có cấu trúc mới.
- Lưu vùng, intent và vị thế qua restart. Không reset tài khoản hàng tháng.
- Không tự gửi lại entry khi kết quả MT5 chưa rõ. Chỉ quản lý BE cho lệnh ngoài
  AZ03 nếu bạn chọn từng lệnh và xác nhận SL gốc trên dashboard.

100 USD là ngân sách dự kiến; gap, swap và trượt giá ngoài dự phòng có thể làm
lỗ thực vượt mức đó. Cấu hình máy đã xác minh 2026-10-14 dùng dự phòng 42 USD/lot:
swap bảy ngày 25,025 USD/lot + lệch SL lớn nhất đã quan sát 16,77 USD/lot,
làm tròn lên. Commission NAS100 bằng 0 theo 52 giao dịch và FAQ broker.
Entry deviation dự phòng thêm 0,10 USD/lot. Giá TP dựa trên risk giá, không kéo
TP để bù phí. Ví dụ SL 50 điểm: 1,08 lot, risk dự kiến 99,47 USD.
Swap lấy snapshot hiện tại; bảy ngày và mức lệch đã quan sát là dự phòng hữu hạn,
không phải cam kết chi phí/trượt giá tương lai có trần.

## Điều khiển đã cài

Desktop có `AZ03 MT5 observe`, `stop`, `status`, `preflight`.
Observe chạy thu nhỏ; Stop yêu cầu vòng lặp dừng và giữ SL/TP trên server,
không đóng vị thế. Status và Preflight là đọc trạng thái.
Dữ liệu riêng của máy tại `%LOCALAPPDATA%\AZ03-MT5`:
`config.json`, `feed.sqlite`, `state.json`, `status.json`, `events.jsonl`.
Không xóa state/feed để xử lý lỗi: có thể mất khóa vùng và bằng chứng fill.
Không khởi chạy nhiều process; khóa OS ngăn chạy trùng.

### Dọn file sinh tự động

Từ thư mục dự án, xem trước bằng `& .\scripts\clean_generated_files.ps1`.
Chạy `& .\scripts\clean_generated_files.ps1 -Apply` để xóa các cache được liệt kê.
Script giữ nguyên dữ liệu nghiên cứu, audit scripts, `.venv` và trạng thái bot
trong `%LOCALAPPDATA%\AZ03-MT5`; nó từ chối file Git đang theo dõi và reparse point.

## Theo dõi log

Log tại `%LOCALAPPDATA%\AZ03-MT5`. Bot Python chạy bên ngoài MT5 nên log này
không nằm trong tab Experts của terminal.
Desktop đã có **AZ03 MT5 monitor**: heartbeat, kiểm tra process và ba sự kiện
gần nhất, cập nhật mỗi hai giây. Đóng cửa sổ này không dừng bot.

- `status.json`: snapshot cập nhật mỗi vòng lặp (~1 giây), gồm mode/action,
  PID, balance/equity, blockers, halt, vị thế và kết quả tín hiệu của vòng hiện tại.
- `events.jsonl`: lịch sử theo nến M5 mới và lỗi/block; `signals` ghi source,
  side, entry/SL/TP, lot, risk dự kiến và outcome khi có setup. Không ghi dòng
  `waiting_for_close` mỗi giây nên log có thể im trong vài phút.
- `live.stderr.log`: traceback nếu process live lỗi; `live.stdout.log` là stdout,
  có thể trống trong hoạt động bình thường.

Theo dõi sự kiện mới liên tục trong PowerShell (Ctrl+C chỉ dừng xem log):

```powershell
Get-Content "$env:LOCALAPPDATA\AZ03-MT5\events.jsonl" -Tail 10 -Wait
```

Theo dõi heartbeat và process mỗi hai giây, trong cửa sổ PowerShell khác:

```powershell
while ($true) {
    $BotStatus = Get-Content "$env:LOCALAPPDATA\AZ03-MT5\status.json" -Raw | ConvertFrom-Json
    $BotAge = ([DateTimeOffset]::UtcNow - [DateTimeOffset]::Parse($BotStatus.at)).TotalSeconds
    $BotRunning = $null -ne (Get-Process -Id $BotStatus.pid -ErrorAction SilentlyContinue)
    [pscustomobject]@{
        Time = $BotStatus.at
        Mode = $BotStatus.mode
        Action = $BotStatus.action
        Running = $BotRunning
        AgeSeconds = [math]::Round($BotAge, 1)
        Equity = $BotStatus.equity
        Positions = $BotStatus.open_positions
        Blockers = $BotStatus.blockers -join ', '
        Halt = $BotStatus.halt
    } | Format-List
    Start-Sleep -Seconds 2
}
```

Nếu `Running=False` hoặc timestamp đứng yên quá 30 giây, status cũ không chứng
minh bot đang chạy. Đọc lỗi bằng:

```powershell
Get-Content "$env:LOCALAPPDATA\AZ03-MT5\live.stderr.log" -Tail 30
```

Khóa file Windows thoáng qua được thử lại tối đa sáu lần khi thay JSON; lỗi
kéo dài vẫn dừng/raise thay vì giả báo thành công. Cơ chế này không gửi lại lệnh.

```powershell
$env:PYTHONPATH='C:\Dev\indicators\src'
C:\Dev\indicators\.venv\Scripts\python.exe C:\Dev\indicators\scripts\az03_mt5_bot.py preflight
C:\Dev\indicators\.venv\Scripts\python.exe C:\Dev\indicators\scripts\az03_mt5_bot.py observe
C:\Dev\indicators\.venv\Scripts\python.exe C:\Dev\indicators\scripts\az03_mt5_bot.py stop
```

`verify` xác minh lại giờ UTC, lịch sử tài khoản đầu ngày và chi phí. Nó không
đặt lệnh và không cấp quyền live:

```powershell
C:\Dev\indicators\.venv\Scripts\python.exe C:\Dev\indicators\scripts\az03_mt5_bot.py verify
```

Lệnh chạy đặt lệnh sau khi đã được cấp quyền live và preflight không có blocker:

```powershell
C:\Dev\indicators\.venv\Scripts\python.exe C:\Dev\indicators\scripts\az03_mt5_bot.py live
```

Dừng observer trước khi chạy live; singleton lock không cho hai process chạy cùng.

## Web dashboard

Mở **AZ03 MT5 dashboard** trên Desktop hoặc [http://127.0.0.1:8780](http://127.0.0.1:8780).
App chỉ lắng nghe trên máy này; đóng tab không dừng bot. Shortcut khởi động
web server nếu cần và không tự bật giao dịch.

- **Bật live**: chạy bot giao dịch theo quyền live hiện có; kiểm tra binding,
  preflight, halt/intent và singleton vẫn áp dụng. Không thể bật thêm khi đã chạy.
- **Observe**: chạy theo dõi tín hiệu, không gửi lệnh. Dừng live trước khi chuyển.
- **Dừng bot**: dừng process và quản lý BE. Vị thế cùng SL/TP hiện tại vẫn ở
  server; nút này không đóng lệnh. Có thể hủy lần khởi động đang chờ.
- **Preflight**: kiểm tra điều kiện hiện tại; xem blocker và báo cáo đầy đủ ngay
  dưới các nút. Đây không phải nút bỏ qua giới hạn.
- **Xác minh lại**: xác minh giờ, chi phí và baseline như CLI `verify`; không cấp
  quyền live. Chỉ có thể phục hồi lỗi giờ cũ theo điều kiện bên dưới; các halt
  khác giữ nguyên. Xác minh hết hạn sẽ chặn giao dịch cho tới khi hợp lệ.

Dashboard cập nhật mỗi hai giây: equity/balance, dư địa lỗ ngày, bid/ask/spread,
heartbeat, trạng thái, blocker, intent và vị thế bot đang quản lý. Các tab hiển thị
vị thế mở, lệnh chờ, deal MT5 và tín hiệu/log. Có thể xem toàn tài khoản hoặc lọc
AZ03 bằng magic + NAS100; app không có thao tác đặt/đóng lệnh thủ công.
Thiếu báo giá vẫn hiển thị dữ liệu tài khoản với cảnh báo. Mất kết nối web sẽ
khóa các nút và ghi rõ snapshot chưa cập nhật.

Lịch sử chọn 7/30/90 ngày, giới hạn 500 deal mới nhất; cash net từng deal gồm
profit + commission + swap + fee. Đây là deal, không phải round-trip/winrate.
Thời điểm chỉ chuyển UTC khi các giả định giờ hiện tại đồng thuận; lúc không rõ,
hiện timestamp broker. Query có đệm một ngày để giữ bản ghi chưa xác định giờ;
các bản ghi này có thể nằm ngoài khoảng lịch sử đã chọn. Log hiển thị 150 sự
kiện bot/dashboard cuối; đọc tối đa 1 MB mỗi file log. Mỗi sự kiện có mục mở rộng
toàn bộ JSON.

Log cục bộ nằm tại `%LOCALAPPDATA%\AZ03-MT5`:

- `events.jsonl`, `status.json`: hoạt động và heartbeat bot.
- `web-command.json`, `web-actions.jsonl`: kết quả và lịch sử nút điều khiển.
- `live.stderr.log`: lỗi process live.
- `web.stdout.log`, `web.stderr.log`: process web server.

Cài lại shortcut khi cần:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File C:\Dev\indicators\scripts\install_az03_mt5_web.ps1
```

## High Stakes Summer

Nguồn chính thức đã đọc 2026-10-14: [Summer Plan](https://the5ers.com/summer-plan/).
Summer ghi **3% lỗ ngày**, lấy balance/equity cuối ngày, số cao hơn làm baseline.
Two-Step ghi 10% max loss; One-Step ghi 6%. Không áp mức 5% của High Stakes
thường. Người dùng đã xác nhận Two-Step; cấu hình sàn tổng 90.000 USD.
Ngày 2026-10-14, toàn bộ 53 deal có initial deposit 100.000 USD và tổng tiền khớp
balance 97.999,13 USD. Không có vị thế tại 00:00 server, nên balance = equity
đầu ngày và có thể xác minh baseline trực tiếp từ ledger: **100.028,95 USD**.
Daily loss 3.000,8685 USD, sàn ngày **97.028,0815 USD**. Không thay bằng balance
giữa ngày. Nếu có vị thế qua midnight, thiếu deal hoặc cash không khớp,
`verify` sẽ yêu cầu baseline equity từ dashboard thay vì tự suy ra.
Ngày server hiện tại tương ứng 2026-10-14 04:00 → 2026-10-15 04:00 giờ Bangkok.
Xác minh hết hạn tại reset ngày hoặc sau 12 giờ, lấy thời điểm sớm hơn. Chạy lại
`verify` để cập nhật; dữ liệu hết hạn sẽ chặn live, không âm thầm kéo dài baseline.
Hết hạn cũng chặn sửa SL/BE; SL/TP cũ vẫn ở server. Nếu giữ vị thế qua midnight,
cần baseline equity đầu ngày từ dashboard để xác minh lại; ledger không tự tính
được equity quá khứ khi có vị thế mở.
Buffer 200 USD bổ sung và exposure từ mọi vị thế có SL được tính trước entry;
mọi pending order và vị thế thiếu SL đều chặn entry mới.

Không execute trong ±2 phút tin USD high-impact. Bot đọc ForexFactory JSON
có offset ISO tường minh; không suy giờ từ XML. Lịch quá 12 giờ, thiếu coverage
hoặc lỗi fetch sẽ chặn thao tác live. SL/TP cũ vẫn do server thực thi.
Không có chứng nhận hoàn toàn tuân thủ prop firm từ kiểm thử này.

## Đồng hồ và bật live

Epoch broker hiện lệch UTC +3 giờ, đã so với HTTP Date độc lập từ Google và
Cloudflare (không cache; lệch UTC local dưới một giây lúc kiểm tra).
Warmup gần đây chỉ được chuyển khi
NY7 và EET cùng kết quả và khớp offset live; chuyển DST không rõ sẽ dừng.
Archive có anchor cố định; giá completed thay đổi bị chặn và giữ bằng chứng.
Nến mới chỉ được dùng sau khi MT5 đã có nến kế tiếp, qua ít nhất ba giây từ
close và hai mẫu OHLC/volume/spread cách nhau ít nhất hai giây giống nhau.
Thời gian mẫu lấy sau khi API trả dữ liệu. H1 và M5 được xác nhận cùng lượt;
`waiting_for_stable_bar` là chờ bình thường, không đặt halt. Cửa sổ entry
vẫn tối đa 15 giây từ close gốc; nến chậm quá hạn bị bỏ entry.
Nếu nến đã xác nhận bị sửa về sau, bot vẫn chặn và ghi timeframe/time/fields,
bản cũ và bản MT5 trong bảng `revisions` của archive. Không tự thay lịch sử.
Ngày 2026-10-14 đã phục hồi riêng `feed-recovered-20261014.sqlite` sau khi
đối chiếu toàn bộ archive hai lần; config chọn nó qua `archive_file`.
`feed.sqlite` gốc được giữ nguyên. Mọi entry trong thời gian bị chặn được bỏ qua;
khóa vùng và bằng chứng giao dịch không bị reset.
Lần khởi động đầu bỏ qua lịch sử; chỉ entry ngay sau close mới, tối đa 15 giây.
Sau downtime, bot khôi phục trạng thái >1R từ các close bị bỏ lỡ nhưng không gửi
lệnh BE hồi tố cho rejection cũ. Quote/giờ/tin được kiểm tra lại sát lúc gửi lệnh.

Live đã được người dùng xác nhận và bật lúc 2026-10-14 18:06 giờ Bangkok.
Baseline ngày, chi phí và giờ feed hiện hành đã xác minh; status khởi động live
không có blocker hoặc halt. Bản cài hiện dùng `mode=live`, `live_authorized=true`;
cài mới vẫn mặc định observe. Kiểm tra này không chứng nhận giờ/DST lịch sử cũ
hay kết quả tài chính backtest. Thay swap/tick economics hoặc đổi offset server
yêu cầu xác minh lại. Xác minh hiện tại hết hạn lúc 04:00 ngày 15/10 Bangkok;
chạy lại `verify` để cập nhật trước khi bot được phép giao dịch tiếp.
Observer đang chạy không thể tự chuyển sang live chỉ vì config bị đổi.
Nếu `halt` xuất hiện, đối chiếu MT5 positions/orders/deals trước khi xử lý;
không tự clear halt hoặc xóa intent. Lệnh đã fill được khóa vùng dù thoát rồi.
Lỗi/block giống nhau ghi một sự kiện khi trạng thái đổi; heartbeat trong
`status.json` vẫn cập nhật mỗi giây. Chờ nến ổn định không tạo lệnh giao dịch.

Tick quá 15 giây với offset không đổi sẽ hiện **Chờ báo giá mới** và không
gửi entry/BE. Khi tick mới trở lại, bot tiếp tục kiểm tra; không nhận entry
quá cửa sổ 15 giây của close gốc. Giá đọc sau API được so với thời điểm đọc
xong, tránh báo nhầm giờ tương lai khi API chậm. Giới hạn giờ, tin và xác minh
được kiểm tra lại sau lượt đọc cuối trước khi gửi entry hoặc sửa SL/TP.
Offset đổi, timestamp tương lai bất thường, archive revision và giao dịch chưa
đối chiếu vẫn chặn lâu dài; báo giá cũ không được dùng để giao dịch.

Phiên bản trước lưu lỗi chung `stale or ambiguous broker clock` thành halt
dù Verify sau đó đã qua. Nút **Xác minh lại** có thể phục hồi riêng halt đúng
chuỗi này khi bot đã dừng, Verify và Preflight mới đều qua, offset trùng config
và state, tài khoản đúng binding và hoàn toàn không có vị thế/lệnh chờ, không có
intent/amendment/position lưu hay deal bot mới từ close đã xử lý. Có kiểm tra
lại snapshot và tick; toàn bộ state cũ được lưu ở `clock-halt-recovery.json`
trước khi chỉ xóa trường halt. Khóa vùng, attempts, last_close và archive giữ
nguyên. Thiếu bằng chứng hoặc halt khác sẽ không được xóa. Sau đó có thể bấm
**Bật live**; không cần xóa file state hay tự sửa config.

`account binding changed` được giữ là lỗi chặn khi login/server thực sự khác
cấu hình. Nếu MT5 mất kết nối hoặc `account_info()` tạm trả về rỗng, bot hiện
**Chờ MT5 kết nối lại**, không gửi entry/BE và không suy ra đã đổi tài khoản.
Lần đọc account trong vòng lặp dùng một snapshot; cả login và server đều được
kiểm tra. Có intent/amendment chưa đối chiếu thì vẫn khóa, không gửi lại.

Nếu phiên bản cũ đã lưu nhầm `account binding changed` khi reconnect, nút
**Xác minh lại** có thể phục hồi sau khi bot dừng và đúng toàn bộ điều kiện
phục hồi ở trên, thêm yêu cầu terminal đang connected. State trước sửa được
lưu vào `account-binding-recovery.json`; chỉ trường halt được xóa. Không đổi
login/server/magic để khớp tài khoản khác. Tài khoản có vị thế, pending order,
intent/amendment hoặc deal bot mới chưa đối chiếu sẽ không được tự phục hồi.

Position Sizer: chọn Money Risk =100 USD, entry/SL đúng như bot và nhập commission.
Lot có thể lớn hơn bot vì bot trừ dự phòng phí/trượt giá; đây là kiểm tra độc lập,
không dùng TP multiplier bù commission để thay đổi TP 2,25R.

## Nhận quản lý BE cho lệnh vào tay / Position Sizer

Sau cập nhật, process dashboard cũ cần khởi động lại để nạp route/giao diện mới.
Bot đã nạp code mới nhưng phiên dashboard đang mở vẫn là code cũ do thao tác
restart process bị xét duyệt tự động chặn. Chạy tại PowerShell trên máy:

```powershell
& C:\Dev\indicators\scripts\restart_az03_dashboard.ps1
```

Script kiểm tra đúng process dashboard của workspace trước khi restart; không
dừng bot, không gọi API sửa/đóng vị thế. Đợi lệnh điều khiển đang chạy hoàn tất
trước khi dùng; script từ chối nếu dashboard đang busy/startup. Script chưa được
agent thực thi do giới hạn xét duyệt nêu trên. Sau đó tải lại trang console.

Tại dashboard, chọn **Vị thế mở → Toàn tài khoản → Nhận quản lý BE** cạnh lệnh
NAS100. Nhập **SL ban đầu** và xác nhận đây là SL gốc dùng để tính R. Nếu đã
dời SL thì nhập lại SL gốc; bot không suy đoán SL cũ. Lệnh phải có SL bảo vệ
hiện tại, đúng tài khoản đã liên kết và không thuộc AZ03. Lệnh qua Position
Sizer có magic riêng vẫn chọn được; bot giữ nguyên magic đó.

Nhận quản lý không sửa lệnh ngay. Yêu cầu được runner kiểm tra lại với vị thế
thực tế, hết hạn sau60giây nếu chưa nhận. ATR14 M5 tại lúc nhận được cố định cho
điều kiện rejection; cần15nến liên tục để tính TR trước. Chỉ xét các nến bắt đầu
sau khi nhận quản lý: một close trước vượt1R tính từ entry/SL gốc, rồi nến sau
quét liquidity sáu M5 liên tục và rejection ngược hướng thân>=0,25ATR. Không có
BE chỉ vì đạt lợi nhuận và không áp dụng rejection cũ sau downtime. Lệnh BUY
dùng bid, SELL có spread ask; vẫn giữ hạn gửi15giây từ close gốc.

Mức BE bù swap hiện có và dự phòng chi phí/lot cấu hình, làm tròn tick. Chỉ dời
nếu SL mới bảo vệ tốt hơn và đủ khoảng cách stop/freeze broker; TP và khối lượng
giữ nguyên. Không đặt lại risk100USD hay TP2,25R cho lệnh tay: các giới hạn đó
áp dụng entry tự động AZ03. Lệnh tay giữ risk/TP bạn đã đặt. Dự phòng chi phí
hữu hạn không bảo đảm thoát đúng hòa vốn khi có gap/trượt giá.

Tính năng này chỉ gửi `TRADE_ACTION_SLTP`, không gửi lệnh đóng toàn bộ/đóng một
phần hoặc tạo entry mới cho vị thế đã chọn. Broker vẫn đóng vị thế nếu giá chạm
SL/TP. Luồng entry tự động AZ03 tiếp tục theo chế độ hiện có; chọn BE không đổi
chế độ bot.

Mục **BE cho lệnh thủ công** hiển thị đang theo dõi/đã đặt BE/cần đối chiếu/đã
ngừng. **Ngừng BE** chỉ bỏ quyền quản lý, giữ SL/TP đang có trên server. Có thể
nhận lại bằng một xác nhận mới; hồ sơ trước được giữ trong lịch sử. Nếu ticket,
identifier, magic, entry, hướng, khối lượng, SL hoặc TP thay đổi ngoài dự kiến,
bot dừng quản lý lệnh đó. Không gửi lại yêu cầu sửa SL có kết quả chưa rõ; không
cho xóa hồ sơ đang có amendment chưa đối chiếu.

Bot phải LIVE, không halt và còn xác minh giờ/phí/rules; giữ chặn tin USD và
quote/clock/account như luồng hiện tại. Observe/dừng bot không dời BE. Không tự
chọn bất kỳ lệnh đang mở nào khi cài bản cập nhật. Registry riêng
`%LOCALAPPDATA%\AZ03-MT5\manual-be.json` lưu quyền chọn, SL gốc, ATR, trạng thái,
intent sửa SL và log qua restart; không xóa registry để xử lý lỗi.

## Telegram notifications

Khởi động lại dashboard để nạp mục **Telegram notifications**:

```powershell
& C:\Dev\indicators\scripts\restart_az03_dashboard.ps1
```

Agent không thực thi lại thao tác restart dashboard đã bị xét duyệt tự động
chặn trước đó. Script này cần bạn chạy trên máy; chỉ restart web, không dừng bot
và không gọi API giao dịch.

1. Trong Telegram, mở đúng [@BotFather](https://t.me/BotFather), gửi `/newbot`.
   Chọn tên hiển thị và username kết thúc bằng `bot`, ví dụ `dan_az03_alert_bot`.
2. Copy token BotFather cấp, dán vào ô password **BotFather token** trong
   dashboard trên `http://127.0.0.1:8780`, bấm **Lưu token**. Không dán token vào
   hội thoại hỗ trợ. Dashboard xác minh bot bằng `getMe`; token không trả về
   trình duyệt và được mã hóa Windows DPAPI theo user hiện tại.
3. Mở bot mới, gửi `/start`. Trong dashboard bấm **Tìm chat /start**, chọn đúng
   chat riêng của bạn, rồi **Bật thông báo**. Nếu bot có nhiều update cũ, bấm
   tìm tiếp; mỗi lần xử lý tối đa100 update và tiến mốc đọc. Nên tạo bot riêng
   cho AZ03; bot có webhook hay chương trình khác đọc updates có thể không
   khám phá được chat tại đây. Không tự xóa webhook của bot hiện có.
   Chat tìm được sẽ được lưu và giữ sau khi tải lại trang. Nếu chỉ có một chat,
   dashboard chọn sẵn; bạn vẫn cần bấm **Bật thông báo**. Lưu token lại sẽ xóa
   lựa chọn cũ và tắt thông báo; khi đó gửi `/start` mới để tìm lại chat.
4. Bấm **Gửi test**, kiểm tra tin nhắn. Lỗi chưa rõ kết quả sẽ không tự gửi lại;
   kiểm tra Telegram trước khi bấm test lại.

Worker chạy trong process dashboard, không phụ thuộc tab trình duyệt. Đóng tab
vẫn gửi; tắt process dashboard, máy ngủ hoặc mất mạng sẽ gián đoạn. Notifications
không phụ thuộc bot còn quyền LIVE: vẫn có thể báo SL/TP broker trong lúc bot
dừng/observe, miễn dashboard và MT5 còn chạy.

Thông báo gồm entry đã khớp, BE/SL đã đổi, TP đã đổi, SL/TP/thoát lệnh khác và
bot bị chặn. Chỉ theo dõi NAS100 của AZ03 và lệnh thủ công bạn đã chọn quản lý
BE; **Ngừng BE** cũng bỏ lệnh thủ công đó khỏi phạm vi thông báo. Không tự gửi
toàn bộ giao dịch của tài khoản. Entry dựa trên deal, không phải setup hay lệnh
chờ chưa khớp. SL/TP exit dựa trên `DEAL_REASON_SL/TP`, không đoán từ giá gần SL
hay vị thế biến mất. Partial/close-by/reversal thực tế vẫn được ghi nhận là deal;
notifications không tạo các giao dịch đó.

Tin nhắn có position/deal ID, giá, lot, SL/TP khi có và net quan sát được trong
lịch sử hiện có. Net cộng profit/commission/swap/fee của các deal position trong
cửa sổ7ngày, có thể thiếu phí entry cũ hơn; không phải cam kết full round-trip.
Thời gian deal ghi rõ giờ broker, không suy đoán UTC khi lịch sử clock mơ hồ.

Poll khoảng3giây. Xác nhận BE của bot được ghi sau readback broker vào
`confirmed-be.jsonl`; khởi động lại bot theo **Dừng bot → Bật live** trên
dashboard để nạp hook này. Dừng bot giữ nguyên SL/TP trên broker; trong thời
gian dừng không có entry/BE tự động. Dashboard vẫn quan sát thay đổi SL trực
tiếp, nhưng thay đổi ngoài bot diễn ra rồi đảo lại giữa hai poll có thể không
được thấy. Journal là best effort: lỗi ghi không được làm lỗi quản lý giao
dịch, mất điện/đĩa lỗi vẫn có thể mất sự kiện.

Lần bật đầu/chuyển bot/chat/tài khoản chỉ lấy mốc hiện tại, không gửi lịch sử
cũ. Qua restart thông thường giữ mốc và queue; bù deal trong7ngày nếu còn lịch
sử broker. Nghỉ quá7ngày hiện cảnh báo thiếu lịch sử. Queue quá24giờ hết hạn để
tránh gửi tin quá cũ. Token/chat đổi hủy pending cũ. Binding snapshot/tài khoản
phải khớp trước khi xử lý hoặc gửi.

`telegram.sqlite` lưu queue/trạng thái. `sent` là Telegram API đã chấp nhận,
không chứng minh điện thoại đã hiện push. `uncertain` là timeout/crash khi chưa
biết Telegram đã nhận chưa, không tự retry. Chỉ lỗi rate limit429 có phản hồi
rõ mới retry tối đa5lần theo `retry_after`; lỗi quyền/token/chat ghi `failed`.
Xem counters và10tin gần nhất trong **Lịch sử gửi / lỗi Telegram**. Tắt thông
báo không tác động trading. Không xóa queue để sửa lỗi; có thể làm mất mốc.
