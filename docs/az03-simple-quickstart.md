# AZ03 Simple quickstart

AZ03Simple là một EA, có một nút bật/tạm ngưng lệnh mới. Sau mỗi lần gắn EA,
đổi chart gây khởi tạo lại hoặc restart MT5, lệnh mới mặc định **TẮT**.
Người dùng tự bật trong MT5. Tạm ngưng vẫn giữ quản lý SL/TP/BE cho lệnh đúng
symbol/magic khi MT5 và broker cho phép. Không gắn đồng thời bản cũ và bản Simple.

1. Đóng terminal và Tester trước khi cài. Giữ nguyên bản cũ, profile, owner,
   journal, proof và build để rollback. Installer không attach EA hay bật AlgoTrading.
2. Người cài dùng `scripts/install_az03_simple.ps1` với đường dẫn rõ ràng:
   `-TerminalDataPath`, `-SourceHome` (thư mục legacy đúng binding), `-BindingPath`
   (JSON riêng), `-ProvenancePath` (guarded Simple suite vừa kiểm chứng).
   `-StageOnly -StagePath <workspace>/.tmp/<fresh-directory>` chỉ chuẩn bị và kiểm tra;
   không thay đổi terminal hoặc profile gốc. Không chia sẻ binding/state riêng.
3. Gắn **AZ03Simple** trên một chart và nạp preset `AZ03Simple.set`. Chỉ có
   symbol, magic và tên profile. H1/M5 cố định, không phụ thuộc timeframe chart.
   Vốn gốc cố định 100.000 USD; risk giá đến SL 1.000 USD, chi phí riêng.
   SL cấu trúc, TP 2.25R, BE theo sweep/rejection và các khóa vùng giữ nguyên.
4. Trong MT5, Tools > Options > Expert Advisors, cho phép WebRequest tới:
   `https://www.cloudflare.com`, `https://www.google.com`,
   `https://nfs.faireconomy.media`. EA tự refresh khi toàn tài khoản flat,
   không có intent chưa rõ hoặc setup cần thực thi. Không cần service/Telegram.
5. Kiểm tra Observe thực tế: nến đã đóng, giờ broker/UTC, calendar, profile,
   trạng thái đối soát, lệnh ngoài phạm vi EA và panel. Fixture/compile không
   chứng minh Live-ready. Khi dữ liệu và quyền MT5 hợp lệ, người dùng tự bật
   AlgoTrading và nút lệnh mới; không có bước tự bật từ installer.

Panel hiển thị lý do chờ chính. Profile hết hạn, thiếu mapping lịch sử, lệch giờ,
calendar hết hạn hoặc lệnh gửi chưa rõ đều chặn lệnh mới. Không đổi offset hôm nay
cho nến cũ. Ngoại lệ vận hành được duyệt ngày 06/11/2026: khi hai lần xác minh
giờ độc lập trước/sau cùng offset và cách nhau tối đa 2 giờ, EA có thể bổ sung
riêng mốc nến native thật bị thiếu theo giả định offset không đổi trong khoảng đó.
Không phủ giờ cho toàn bộ khoảng trống; cuối tuần, chuyển giờ New York, offset
khác nhau hoặc khoảng dài hơn vẫn dừng. Các mốc bổ sung ghi rõ giả định; bot lưu
trạng thái và phát lại nến để bắt kịp, không vào lệnh từ tín hiệu phát lại.
Sau thời gian offline hoặc giữ lệnh lâu vượt giới hạn này, vẫn có thể cần bổ sung
mapping có nguồn riêng. Không tự suy quy tắc DST. Bảo vệ lệnh vẫn
được ưu tiên, broker SL/TP hiện có được giữ khi không thể sửa an toàn.

Nếu cài thất bại, installer phục hồi các file đã thay từ backup và giữ thư mục
transaction để kiểm tra. Rollback sau cài: tắt lệnh mới, đóng MT5, dùng
`rollback.json` trong thư mục transaction để phục hồi đúng các file đã lưu;
file có giá trị null là file mới trước đó chưa tồn tại. Giữ trạng thái Simple
mới hơn nếu đã có lệnh hoặc lifecycle thay đổi; không chép state cũ đè lên state
mới. Khôi phục thủ công có đối soát trước khi gắn lại bản cũ. Installer không
xóa/chỉnh sửa source, owner, journal hoặc proof của bản cũ.
