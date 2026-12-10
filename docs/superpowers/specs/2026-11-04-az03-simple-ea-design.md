# AZ03 Simple — đề xuất EA tối giản

Trạng thái: APPROVED 2026-11-04; người dùng đã duyệt lập plan và triển khai. Chưa cài bản gọn.

## Mục tiêu người dùng

Một EA chạy đúng AZ03 trên MT5, dễ bật và theo dõi, không yêu cầu người dùng
Review/Confirm nhiều file hoặc vận hành một hệ thống chứng nhận release.
Thành công là tín hiệu, quản lý lệnh và rủi ro đúng chiến lược đã chốt; không phải
chỉ làm cho các đèn trạng thái chuyển xanh. Không nghiên cứu hoặc tối ưu chiến lược.

## Phương án

1. Chỉ ẩn bớt panel: thay đổi nhỏ nhưng giữ nguyên clock proof, chứng nhận và
   migration trong đường chạy; không đáp ứng yêu cầu đơn giản hóa toàn bộ.
2. **Khuyến nghị: EA AZ03 Simple độc lập, dùng lại lõi chiến lược hiện có.**
   Dùng luồng dữ liệu và thực thi gọn, không tạo các đối tượng proof giả để vượt
   guard của bản cũ. Bản hiện tại và bằng chứng cũ được giữ để đối chiếu.

## Phần giữ nguyên

- Quy tắc AZ03 đã chọn: H1/M5, điều kiện vào lệnh, SL theo cấu trúc, TP 2.25R,
  BE theo sweep/rejection và khóa vùng/một lần khớp. Không thêm bộ lọc hoặc đổi
  tham số chiến lược.
- Risk vào lệnh đến SL là 1% vốn gốc 100.000 USD, tức 1.000 USD; chi phí riêng.
  Lot làm tròn xuống theo broker. Kiểm tra margin, stop/freeze level, giá và
  quyền giao dịch trước khi gửi lệnh.
- Giới hạn tài khoản hiện có, kiểm tra ngày giao dịch và hạn chế tin tức đã
  thỏa thuận. Không bỏ các điều kiện này chỉ để bot được phép gửi lệnh.
- Đối soát vị thế/lệnh thật, bảo vệ khỏi gửi trùng khi restart hoặc kết quả gửi
  lệnh chưa rõ. EA mặc định chỉ quản lý lệnh mang đúng symbol/magic của nó.

## Luồng chạy gọn

1. Gắn EA và nạp Inputs một lần: symbol, magic, vốn gốc, risk và cấu hình broker.
   Đọc H1/M5 bằng timeframe cố định; việc người dùng đổi khung chart không được
   khiến chiến lược chạy theo H1/M1 thay cho M5.
2. Lấy nến đã đóng trực tiếp từ MT5, kiểm tra đủ warmup và đồng bộ dữ liệu.
   Dùng lại phép tính/điều kiện chiến lược hiện có.
3. Đối soát inventory và state tối thiểu, kiểm tra điều kiện giao dịch cần thiết,
   tính lot, OrderCheck rồi gửi lệnh qua adapter native gọn. Kết quả chưa rõ thì
   đối soát trước khi cho phép một lần gửi khác.
4. Lưu checkpoint/nhật ký gọn khi state giao dịch thay đổi: watermark nến, khóa
   vùng, intent, ticket, mức SL/TP/BE gốc và baseline tài khoản. Không serialize
   toàn bộ lịch sử/coverage nhiều lần mỗi giây. Tệp bị lỗi vẫn phải chặn gửi mới.
5. Cập nhật trạng thái nhỏ, đọc được, không dùng monitor làm nguồn cấp quyền.

## Clock và calendar

Giờ phiên và ngày broker vẫn phải đúng. Cấu hình múi giờ broker một lần; kiểm tra
offset hiện tại tự động, dùng mapping có nguồn rõ ràng cho nến lịch sử/warmup.
Không suy ra offset lịch sử từ offset hôm nay hoặc tự chọn quy tắc DST chưa
được xác minh. Tận dụng mapping/bằng chứng lịch sử đã có khi phù hợp.

Bản gọn không dùng chuỗi proof UTC theo từng quote, nghi thức Confirm clock hay
tệp clock-extension để vận hành thường ngày. Clock/calendar dùng cache nhỏ có
thời hạn. Một EA tự lấy dữ liệu; không yêu cầu người dùng Start service riêng.
WebRequest chỉ chạy khi tài khoản flat, không có intent đang xử lý và không có
setup cần thực thi; mỗi lượt tối đa một request có timeout hữu hạn. Refresh
trước phiên và khi cache cần gia hạn; không gọi mạng trong đường gửi lệnh hoặc
quản lý vị thế. Cần refresh mà chưa đủ điều kiện thì tạm ngưng lệnh mới, vẫn giữ
bảo vệ broker. Cache chỉ có giá trị sau khi parse/kiểm tra nguồn và thời hạn đạt.

Installer chuyển cấu hình broker/mapping lịch sử cần thiết đã có sang profile
nhỏ của bản gọn; người dùng không phải Import/Commit. Phần chưa có mapping hợp lệ
vẫn phải báo thiếu, không tự gán offset hiện tại cho lịch sử. Khi dữ liệu cần
thiết chưa hợp lệ, UI chỉ hiển thị một lý do dễ hiểu. Không tạo readiness giả.

## UI và quyền Live

- Panel nhỏ: Đang chạy / Chờ tín hiệu / Tạm ngưng, một lý do chính và thông tin
  setup/lệnh/risk cần thiết. Một nút bật hoặc tạm ngưng lệnh mới.
- Tạm ngưng lệnh mới vẫn cho phép bảo vệ lệnh của EA theo SL/TP/BE đã chốt khi
  MT5 và broker còn cho phép giao dịch. Không có nút đóng toàn bộ lệnh mặc định.
- Bỏ các nút Review/Confirm evidence, activation trust, Import/Commit, certificate,
  clock policy và các mã lỗi nội bộ khỏi luồng sử dụng thông thường.
- Sau khi gắn/restart, lệnh mới mặc định tắt. Người dùng bật trực tiếp trong MT5
  một lần; không chờ chữ ký reviewer hoặc Observe hai ngày. Vẫn cần AlgoTrading
  và quyền giao dịch MT5. Không tự bật Live từ code, installer hay monitor.
- Telegram và web monitor không phải điều kiện để giao dịch; mặc định không bật.

## Kiểm chứng và chuyển sang dùng

1. Compile EA 0 lỗi/0 cảnh báo; fixture đối chiếu trực tiếp tín hiệu và hành động
   SL/TP/BE với lõi AZ03 hiện có, không chạy lại nghiên cứu tài chính.
2. Kiểm tra lot/risk, giới hạn tài khoản, restart, lệnh gửi chưa rõ và chống trùng;
   bảo đảm pause chỉ dừng lệnh mới và không quản lý nhầm lệnh ngoài phạm vi EA.
3. Chạy Observe thực tế để kiểm tra nến/giờ, trạng thái và đối soát trên MT5.
   Không áp thời gian chờ hai ngày hoặc chứng nhận release làm gate mặc định.
4. Cài bản gọn riêng để tránh hai EA cùng gửi lệnh. Người dùng bật Live trong MT5
   sau khi các kiểm tra cơ bản đạt. Giữ bản cũ để rollback, không xóa bằng chứng cũ.

Đây là đề xuất thay đổi đường cấp quyền và kiến trúc, chưa phải xác nhận bot sẵn
sàng Live. Sau khi duyệt, viết plan triển khai ngắn theo các bước trên.

## Ngoại lệ clock được người dùng duyệt ngày 06/11/2026

Sau lỗi thực tế qua khoảng nghỉ phiên, người dùng duyệt giả định vận hành có hạn:
offset không đổi giữa hai lần xác minh độc lập có cùng offset, cách nhau tối đa
2 giờ. Chỉ bổ sung các mốc mở/đóng nến native thực sự được cung cấp trong khoảng
đó, mỗi mốc một giây; không cấp coverage cho cả khoảng trống. Các mốc bổ sung
ghi rõ là suy luận theo giả định được duyệt, không phải quan sát UTC lịch sử.

Không dùng mốc suy luận làm bằng chứng cho suy luận tiếp theo. Cuối tuần, khoảng
chuyển giờ New York, offset mâu thuẫn, nguồn thiếu/hết hạn và khoảng quá giới hạn
vẫn chặn. Giữ nguyên profile, dữ liệu nến, chiến lược, SL/TP/BE, risk và lifecycle;
map bổ sung cùng cutoff chống phát lại được lưu nguyên tử trước khi tiếp tục.
Không gửi lệnh từ setup có trước thời điểm phục hồi. Ngoại lệ này thay thế duy
nhất điều cấm tự phục hồi mốc lịch sử trong đúng phạm vi nêu trên.
