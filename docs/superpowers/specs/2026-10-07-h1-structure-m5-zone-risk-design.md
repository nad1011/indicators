# IFVG theo cấu trúc H1, entry M5 và SL theo vùng

Trạng thái: người dùng đã chốt ba lựa chọn ngày 07/10/2026; lập kế hoạch
triển khai trên nhánh nghiên cứu, chưa chạy phương pháp mới.
Thay thế mục tiêu cũ ≥3R/tháng và trung bình 1–6 lệnh/ngày. Giữ nguyên dữ liệu,
khai báo và kết quả của các nghiên cứu trước; audit đã PASS theo rule cũ.

## 1. Yêu cầu đã xác nhận

- Risk ngân sách tối đa 1% vốn hiện tại mỗi lệnh, có chi phí và lot làm tròn xuống.
- Equity sau phí, gồm realized và floating P&L, không dưới 90% vốn ban đầu.
- Lợi nhuận ròng >6R/tháng; không đổi dấu > thành ≥.
- 3 lệnh mỗi ngày gần như bắt buộc; ưu tiên số ngày có ≥3 lệnh đã khớp, không
  chỉ trung bình. Được nới điều kiện tín hiệu để tăng cơ hội, không ép setup giả.
- TP toàn bộ vị thế **>2R trước phí**, không đổi dấu > thành ≥. Đề xuất baseline
  2,25R, so sánh 2,5R và 3R. Không TP từng phần. BE là ngoại lệ bảo vệ lệnh.
- Chọn hướng theo cấu trúc H1 trong khoảng gần đây; entry IFVG ở M5 và chú ý
  quét thanh khoản trước entry.
- SL nằm sau một vùng xác định: FVG, liquidity hoặc vùng đẩy giá M5; không nhân
  khoảng SL cũ với 1/1,5/2 để thay cho cấu trúc.
- BE cần một trong hai dấu hiệu: quét liquidity/rejection **OR** pullback FVG
  mạnh. Dùng định nghĩa đã trình bày: nến đóng từng đạt >1R trước khi cấp phép
  BE; không BE tự động chỉ vì giá vượt ngưỡng.
- Thời gian giữ không là mục tiêu cần tối ưu; không ép đóng mỗi ngày lúc 12/16h.
- R/lệnh, quý/năm dương và độ chắc chắn thống kê là tham khảo, không loại cấu hình.
- Không gửi lệnh MT5; không sửa Pine/tier production hoặc merge/push.

Mục tiêu >6R/tháng tạm hiểu là **trung bình** sau chi phí theo các yêu cầu trước.
Không bảo đảm từng tháng >6R. Báo từng tháng, tháng âm và chuỗi tháng âm để người
dùng đánh giá “R đều”. Hai chỉ số cửa sổ 20 lệnh cũng đề xuất chuyển thành tham
khảo; người dùng chưa nêu riêng hai chỉ số này trong cập nhật.

## 2. Ba lựa chọn kiến trúc để so sánh

1. **Khuyến nghị: cấu trúc H1, quét M5, rồi IFVG M5.** H1 chọn hướng và còn hiệu
   lực; M5 quét ngược hướng rồi inversion thuận H1. Nhiều cơ hội hơn quét H1.
2. **Chặt hơn: cấu trúc H1 và quét vùng H1/phiên, rồi IFVG M5.** Vùng liquidity
   lớn có ý nghĩa hơn, nhưng có thể không đủ 3 lệnh/ngày.
3. **Tiếp diễn sau hồi về vùng đẩy M5.** H1 còn hướng, M5 hồi về FVG/vùng đẩy,
   quét swing nội bộ rồi IFVG cùng hướng. Phải giữ nguồn vùng, thời điểm hình
   thành và cực trị quét.

Ba kiến trúc không được chọn theo kết quả tương lai của từng lệnh. So sánh trên
cùng ngày, cùng chi phí và cùng quy tắc account. Chưa chốt số cấu hình; cần đo
số cơ hội trước khi mở một grid lớn.

“Chú ý dấu hiệu bị quét” chưa đồng nghĩa mọi entry bắt buộc có sweep. Mỗi kiến
trúc cần đối chứng H1+IFVG vẫn ghi trạng thái sweep nhưng không loại setup vì
thiếu sweep, để đo giá trị của điều kiện này và tác động lên số lệnh. Không
gắn yêu cầu sweep bắt buộc cho người dùng khi chưa được xác nhận.

## 3. Định nghĩa vận hành đề xuất, chưa phải yêu cầu người dùng

### Cấu trúc H1 gần đây

- Chỉ dùng H1 đã đóng; swing xác nhận bằng 2 nến mỗi bên, chỉ có từ thời điểm
  nến thứ hai bên phải đóng. Không dùng thời điểm pivot làm thời điểm biết pivot.
- Bullish khi H1 đóng vượt swing high đã xác nhận ít nhất một tick; bearish đối
  xứng. Ghi nhận swing đối diện đã xác nhận tại lúc phá làm vùng bảo vệ.
- Đóng phá vùng bảo vệ làm hướng mất hiệu lực; phá cấu trúc đối diện xác nhận
  hướng mới. Trạng thái trung tính/thiếu dữ liệu không cấp phép entry.
- “Gần đây”: so sánh hiệu lực 4/8/24 giờ từ nến H1 phá cấu trúc để đo tác động
  nới thời hạn. Tuổi tính theo
  thời gian UTC thực, không chỉ số nến; phiên đóng không tự gia hạn context.
- Gap chưa xác minh làm context không chắc chắn; không nối swing qua khoảng
  trống để khẳng định cấu trúc. Không thay cấu trúc bằng EMA50 cũ.

### Quét liquidity trước entry M5

- Long: low xuyên mức đáy đã biết ít nhất một tick, rồi nến đóng lấy lại mức.
  Short đối xứng qua đỉnh. Mức phải được xác nhận trước khi nến quét bắt đầu.
- Nguồn so sánh: swing M5; swing H1; high/low phiên đã hoàn tất hoặc ngày trước.
  Không dùng high/low cuối phiên hiện tại cho một quyết định sớm trong phiên.
- Hiệu lực quét đề xuất 6 hoặc 12 nến M5, trong context H1 đang còn hiệu lực.
  Quét cùng nến inversion vẫn là quyết định ở cuối nến, vào từ nến sau; ghi riêng
  để so sánh với quét xảy ra ở nến trước inversion.
- Quét hai phía cùng nến không chứng minh hướng; bỏ cơ hội với lý do lưu lại.

### IFVG và entry M5

- FVG ba nến đã đóng: long cần bearish FVG bị nến đóng phá biên trên; short
  cần bullish FVG bị nến đóng phá biên dưới. Hướng phải đồng thuận H1 tại entry.
- So sánh tuổi FVG tối đa 6/12/30 nến để có đối chứng nới thời hạn. Bộ quét giữ
  nhiều vùng đang chờ độc lập, không làm mất vùng còn hợp lệ chỉ vì có FVG mới.
  Vùng giữ ID,
  ngày tạo và ngày inversion; không tái sử dụng một inversion đã giao dịch.
- So sánh vào giá mở nến sau inversion và retest biên IFVG có nến đóng lấy lại
  trong tối đa 3 nến. Context hết hạn, stop bị phá hoặc dữ liệu trống thì hủy
  cơ hội chưa vào; không xóa lệnh đã vào dựa trên kết quả.

### Stop theo vùng, khóa trước lúc khớp

Ba lựa chọn độc lập, đối xứng long/short:

1. Sau biên xa của vùng IFVG dùng để vào.
2. Sau cực trị của nến quét liquidity đã lấy lại mức; không dùng chính đường
   liquidity làm SL nếu wick quét đã xuyên qua đường đó.
3. Sau vùng gốc đẩy giá M5: nến ngược hướng gần nhất trong 3 nến trước nến đẩy
   gây inversion; nến đẩy thuận có thân ≥0,5 ATR. Dùng toàn bộ high/low nến gốc,
   không dùng tên “vùng đẩy” nếu không có nến gốc thỏa định nghĩa.

Buffer đề xuất `max(1 tick, 0,05 ATR M5)`; ATR từ nến đã đóng trước quyết định.
Long đặt dưới biên thấp, short trên biên cao, làm tròn tick ra ngoài. Thiếu vùng,
stop sai phía hoặc khoảng risk không dương thì không có lệnh hợp lệ. Không chọn
vùng sau khi biết MAE/MFE. Ghi `stop_region_id`, `known_at`, biên vùng và buffer.

### TP, BE và trailing

- TP toàn bộ vị thế, so sánh 2,25/2,5/3R **gross**, tính từ giá khớp và SL ban
  đầu. Làm tròn target ra ngoài để vẫn >2R; spread/slippage/commission/swap
  trừ khi báo R ròng. Không đòi từng lệnh TP có R ròng >2.
- Có hỗ trợ bằng phá cấu trúc M5 hoặc FVG tiếp diễn thì được kéo target lên 4R.
  Thiếu hỗ trợ không tự động đóng lệnh sớm. Bỏ cơ chế support-expiry exit cũ.
- Quét phòng vệ: long quét đỉnh liquidity biết trước rồi đóng xuống lại mức;
  short quét đáy rồi đóng lên lại mức. Mức có ID và thời điểm được biết.
- Pullback FVG mạnh đề xuất: sau khi nến đóng từng đạt >1R, nến ngược có thân
  ≥0,5 ATR quay vào FVG thuận tạo sau entry. Vùng phải tồn tại trước nến hồi.
  Đây là một định nghĩa để người dùng sửa, không suy diễn đã được đồng ý.
- BE chỉ hiệu lực từ nến tiếp theo sau dấu hiệu đã đóng, bù phí thoát và phí
  giữ đã phát sinh/dự phòng. Không BE tự động chỉ vì vượt +1R. Stop không nới.
- Trailing theo vùng thuận mới chỉ khi market hỗ trợ và có thể khóa mức lời
  >2R gross. Nếu chưa có stop vùng hợp lệ trên 2R thì
  giữ stop cũ hoặc BE hợp lệ; không trailing chốt thắng 0,5/1R.
- SL và gap vẫn có thể làm lỗ; BE có thể âm khi gap/slippage vượt dự phòng.
  Quy định TP>2R gross không có nghĩa mọi lệnh đều thắng >2R ròng.

### Giữ lệnh, chi phí và công suất

- Không dùng time-exit 1/2/24 giờ hoặc flat 12/16h để tối ưu lợi nhuận. Cần
  tính swap theo thời gian thực; dữ liệu kết thúc khi còn vị thế thì đánh dấu
  chưa giải quyết, không giả định đã chốt thắng hoặc xóa vị thế.
- Helper `CandleSeries.executable_deadline()` cũ tự rút deadline về trước giờ
  nghỉ quan sát, ngay cả khi `flat_hour=None`. Engine mới không được âm thầm
  kế thừa cách đóng đó khi tuyên bố không ép đóng theo giờ. Giờ nghỉ không có
  báo giá khác khoảng trống dữ liệu chưa biết; cần lưu phân loại và đánh dấu
  floating P&L/gap/slippage đúng phạm vi dữ liệu.
- Nếu không có ngày đóng tối đa thì phải có cách dự phòng financing khai báo
  trước entry; phí qua đêm không được dùng sau khi biết ngày thoát để sizing.
- Giữ một vị thế làm đối chứng. Một vị thế giữ lâu có thể giảm số entry; báo
  riêng setup phát hiện, setup bị overlap và lệnh đã khớp. Không tính setup bị
  bỏ qua thành một trong 3 lệnh/ngày.
- Nhiều vị thế cần xác nhận tổng risk đồng thời, mô phỏng floating P&L tổng và
  margin tổng. Chưa tự bật pyramiding để ép đủ tần suất.
- Cổng trước entry đề xuất: equity sau chi phí trừ lỗ stop dự kiến của các vị
  thế đang mở và 1% risk dự kiến của lệnh mới vẫn phải ≥90% vốn ban đầu.
  Khoản lỗ còn có thể phát sinh của vị thế mở tính từ giá mark hiện tại tới stop,
  không trừ floating loss đã phản ánh trong equity thêm lần nữa. Khi không có
  vị thế mở, cổng dùng equity hiện tại trừ risk ngân sách của lệnh mới. Thiếu
  khoảng chịu lỗ thì bỏ entry, không hạ risk để ép đủ 3 lệnh. Cổng này kiểm bằng
  thông tin tại quyết định; vẫn phải tính gap thực tế trong kết quả. Nó không
  chứng minh sàn tuyệt đối khi thị trường mở gap vượt stop.

## 4. Cổng mục tiêu và chỉ số tham khảo

Cổng số học mới: giữ sàn vốn, risk đúng ngân sách, >6R ròng/tháng, tần suất mới,
không TP từng phần, target >2R gross và quản lý đúng nguyên nhân.
Kiểm cả spread lịch sử và stress, báo riêng kết quả mỗi chi phí. Không tiếp tục
dùng `monthly_goal()` cũ ≥3R hoặc `account_goals()` cũ trung bình 1–6.

R/lệnh ≥0,15, tỷ lệ quý/năm dương, cận bootstrap 95% và đề xuất hai cửa sổ 20 lệnh
là tham khảo. Mọi tháng/năm vẫn được báo; chuyển về tham khảo không xóa năm âm.
Độ đầy đủ dữ liệu, phí/margin và nhân quả thực thi báo riêng khỏi đạt số học;
thiếu dữ liệu không được tự coi lệnh thắng chắc chắn hoặc kết luận live khả thi.

Trung bình 3–6/ngày giữ làm chẩn đoán theo trao đổi trước; không coi số 6 là
trần bắt buộc mới. Ưu tiên từng ngày ≥3 và báo ngày thiếu trực tiếp; phương pháp
không đạt thì không ép tạo setup giả.

## 5. Đối chiếu đọc lại dữ liệu cũ, không chạy lại mô phỏng

Nguồn: `scoreboard.json`, `search_space.json` của hai đợt; 1.293 ngày, 60 tháng.
Đọc lại ngày 07/10/2026 trước khi triển khai mục tiêu mới:

| Đợt | Cấu hình | Trung bình ≥3/ngày, cả hai phí | >6R/tháng, cả hai phí | R/tháng stress cao nhất |
| --- | ---: | ---: | ---: | ---: |
| Supported TP2 | 1.332 | 33 | 0 | 3,128594 |
| Confirmed TP2 | 3.240 | 154 | 0 | 2,964189 |

Không cấu hình cũ nào đạt mục tiêu mới dù bỏ các cổng thống kê. Bảng này chỉ
đối chiếu số học; không kiểm chứng cấu trúc H1/SL theo vùng mới. Audit confirmed
TP2 đã PASS trên declaration cũ, không được đổi nhãn thành audit rule mới.

Trong các cấu hình đủ trung bình ≥3/ngày, tốt nhất ở stress vẫn âm: đợt supported
−2,748965R/tháng, đợt confirmed −2,019876R/tháng. Vì vậy cần cải thiện lợi thế của
entry/stop; chỉ tăng số lệnh chưa giải quyết được mục tiêu.

Kiểm công suất nguồn IFVG chưa lọc H1/sweep/overlap:

| Khung NY | Tín hiệu | Tín hiệu/ngày | Ngày dưới 3 tín hiệu | Ngày dưới 3, bỏ hai ngày biên |
| --- | ---: | ---: | ---: | ---: |
| 00:00–16:00 | 8.954 | 6,925 | 61/1.293 | 60/1.291 |
| 00:00–24:00 | 11.977 | 9,263 | 8/1.293 | 7/1.291 |

Ngay cả nguồn cũ cả ngày còn có ngày dưới 3 tín hiệu. Nếu yêu cầu từng ngày ≥3,
không thể chỉ lọc thêm trên nguồn này mà đạt; cần bộ quét mới/phạm vi mới hoặc
kết luận không khả thi. Mẫu số này là ngày có dữ liệu cũ, chưa phải lịch ngày
giao dịch của broker đã xác minh. Các tín hiệu không phải lệnh đã khớp.

Bằng chứng và hash nguồn lưu ở:
`reports/nas100/h1-structure-design-review/prior_grid_screen.json` và
`reports/nas100/h1-structure-design-review/raw_source_capacity.json`.

Reviewer Sol đã tính độc lập từ bảng và đồng hồ tín hiệu, khớp cả histogram,
danh sách ngày thiếu và hash nguồn. Bằng chứng:
`reports/nas100/h1-structure-design-review/independent_prior_screen_audit.json`.

Đường stress R cao nhất của đợt confirmed có 1.331 lệnh, trung vị giữ 75 phút,
298 cơ hội bị overlap; 400 lần đóng do hỗ trợ hết hạn, 248 lần đóng theo giờ.
Trong 570 lệnh lãi, 505 có R ròng <2; 36 trong số đó là BE, 469 là nguyên nhân
khác. Có 42 lần TP có R ròng <2 do target gross và ngân sách chi phí.
Không có partial fill. Đây là đối chiếu phương pháp **cũ**, chưa chứng minh sẽ
cải thiện nếu bỏ đóng sớm. Người dùng đã chọn TP>2R gross; engine mới kiểm đúng
định nghĩa đó, không xóa các lệnh lãi nhỏ khỏi lịch sử để nâng R/lệnh.
Bằng chứng: `reports/nas100/h1-structure-design-review/holding_cost_diagnostic.json`.
Reviewer Sol đã đối chiếu độc lập tất cả nhóm nguyên nhân thoát và số lệnh,
duration, overlap, R và swap proxy trong
`reports/nas100/h1-structure-design-review/independent_holding_diagnostic_audit.json`.

Giữ lệnh qua đêm cần tính cả swap. Proxy hiện tại đã khai báo là 3,575 điểm cho
long và 3,438 điểm cho short mỗi rollover thường, thứ Sáu tính ba lần; chưa phải
biểu phí lịch sử đã xác minh. Chọn thời gian giữ không giới hạn không cho phép
sizing bằng phí đã biết sau khi lệnh đóng. Phí dự phòng và chính sách thiếu
dữ liệu cuối kỳ phải được chốt trước chạy.

## 6. Trình tự sau khi định nghĩa được chốt

1. Đóng băng hợp đồng mục tiêu mới và tập giả thuyết H1/sweep/zone; không đổi
   ngưỡng pass sau khi nhìn kết quả.
2. Làm evaluator mới và signal reducer mới, giữ các nguồn cũ đã hash nguyên vẹn.
3. Kiểm nhân quả bằng fixture: pivot H1 chưa xác nhận, expiry, gap, sweep hai phía,
   IFVG/retest, stop theo vùng, BE/pullback/TP và tổng floor của account.
4. Đo công suất tín hiệu và overlap trước; không chạy grid lớn khi entry universe
   không đủ tần suất theo định nghĩa đã chốt.
5. Chạy đối chứng TP2,25 đầy đủ, rồi các cách quản lý đã khai báo; lưu mọi fill, BE,
  financing, rejected setup và tháng âm. Chỉ mở rộng khi kết quả đổi bước tiếp.
6. Kiểm lại độc lập bằng reviewer Sol hiện có, không GPT-6 Astra. Dữ liệu 5 năm
   đã được xem nhiều lần; không gọi kết quả chọn lại trên đó là ngoài mẫu mới.

## 7. Cách triển khai các lựa chọn đã chốt

- Lưu histogram số lệnh, ngày 0/1/2 lệnh, tỷ lệ ngày đạt ≥3 và số ngày thiếu;
  primary gate vẫn yêu cầu từng ngày ≥3 để không âm thầm hạ yêu cầu. “Gần như”
  báo bằng tỷ lệ liên tục, không tự biến thành ngưỡng 80/90/95% pass. Nếu chỉ
  gần đạt thì trình mức thiếu cho người dùng, không gọi đã đạt đầy đủ.
- Giữ ngày không có lệnh. Hai ngày biên không đủ thời gian quan sát báo riêng,
  cả full interval và calendar-day interior; không bỏ ngày vì lệnh thua.
- Nới theo 4/8/24h H1; 6/12/30 nến FVG; sweep bắt buộc hoặc chỉ ghi nhận;
  không lọc thân inversion trong baseline rộng. H1 direction luôn có căn cứ.
- Đối chứng một vị thế. Kế hoạch cho phép so sánh tối đa 2/3 vị thế sau khi
  book vốn tổng đã kiểm đúng risk 1% từng entry, margin và floor tổng. Chưa
  triển khai pyramiding qua helper một vị thế cũ.
- Dự phòng chi phí giữ qua đêm theo 7 ngày lịch tiếp theo từ thời điểm entry,
  không dựa vào ngày thoát tương lai; không dùng hạn này để đóng lệnh. Giữ
  swap thực tế qua mọi rollover, báo vượt dự phòng riêng khỏi số học.
- Giữ lệnh chưa thoát tại cuối dữ liệu trong open-position ledger và equity
  mark-to-market. Không ép đóng để đủ thống kê, không xóa sau khi biết kết quả.
- Sáu ngưỡng ổn định bổ sung đều thành tham khảo; báo độ tin cậy dữ liệu riêng.
- Phương thức thực thi tiếp tục native trong nhánh hiện tại theo ủy quyền
  nghiên cứu đã có; review qua Sol hiện có, không GPT-6 Astra.
