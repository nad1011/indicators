# Chi phí và diễn biến sau SL: CISD H1/M5

Chẩn đoán 14.823 entry thực tế, gồm 9.293 lệnh chạm SL ban đầu, từ H01/H03/H09/H11
với TP cố định 2,25R. Bao gồm mọi entry của 21 tháng đầy đủ, cả hai mức chi phí,
cả lệnh cuối tháng chưa đóng. Không chạy lại account, đổi SL, lọc lệnh hoặc cộng
profit sau khi đã thoát. Các cấu hình có thể dùng lại cùng cơ hội thị trường.

Theo dõi sau thoát chỉ áp dụng `stop_loss` thông thường; `gap_stop_loss`, BE,
TP và lệnh mở vẫn nằm trong tập entry/CSV nhưng không thuộc nhóm theo dõi này.

Proxy chi phí = spread lúc entry + hai lần slippage + commission hai chiều,
chia khoảng SL gốc. Đây không phải phí thực tế từng lệnh hoặc kết quả giả định
không phí; chưa gồm swap/gap. Spread/swap/margin vẫn là proxy chưa xác minh live.

Ví dụ H09: H1 CISD, M5 entry trực tiếp, sweep tham khảo, TP toàn bộ 2,25R.

| Năm | Chi phí | Entry | Trung vị SL, điểm giá | Trung vị proxy chi phí/SL | SL ban đầu | TP close trước | Đi ngược thêm 1R trước | Cửa sổ chưa đủ |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2025 | Cơ sở | 1.553 | 30,83 | 5,64% | 936 | 180 | 523 | 194 |
| 2026 | Cơ sở | 883 | 37,37 | 4,79% | 547 | 86 | 304 | 98 |
| 2025 | Stress | 702 | 37,23 | 15,37% | 454 | 93 | 240 | 97 |
| 2026 | Stress | 771 | 38,31 | 14,94% | 491 | 80 | 284 | 81 |

Hai cột diễn biến xét tối đa 48 nến M5 sau toàn bộ nến thoát: close bid với BUY,
close ask với SELL. Đếm sự kiện đầu tiên: close đạt TP gốc hoặc đi ngược thêm một
khoảng SL gốc ngoài SL ban đầu. Dừng ở gap, cuối chu kỳ tháng hoặc cuối dữ liệu.
Cửa sổ chưa đủ vẫn có thể đã ghi nhận một sự kiện; không cộng cột này với hai
cột sự kiện. Số còn lại chưa gặp cả hai mốc trong cửa sổ quan sát.

Diễn biến sau SL không cho phép mặc định rằng mọi lệnh bị stop quá sớm sẽ thắng
khi nới SL. Đổi vùng SL cũng đổi lots, TP theo R, thời gian giữ, margin, BE và
khả năng nhận lệnh tiếp theo; phải kiểm thử account mới để kết luận. Chi phí
stress chiếm phần đáng kể của khoảng SL, nhưng cấu hình cơ sở cũng chưa ổn định
trong 2026. Chưa có bằng chứng một thay đổi SL đơn lẻ giải quyết được mục tiêu.

Đây là phân tích mô tả trên dữ liệu đã sử dụng; không là holdout, nghiên cứu
quan hệ nhân quả hoặc bộ lọc được xác nhận. Không dùng kết quả đáng ngờ năm 2022
làm chuẩn. Giữ các cờ chất lượng phút trong từng entry, không loại lệnh có cờ.

Artifact: `reports/nas100/h1-cisd-stop-cost-diagnostic-v3/` có declaration,
diagnostic JSON, cohort CSV và trade CSV. Hai lần đọc schema thất bại trước xuất
kết quả được giữ riêng; không thay đổi kết quả tiền của nghiên cứu CISD.

Review độc lập đối soát toàn bộ 14.823 entry, 9.293 SL, 16 cohort và 406.460
quoted close sau thoát; khớp tất cả ô CSV, thời gian, short ask, null PnL lệnh
mở và cửa sổ bị ngắt. Đây là kiểm chứng phép tính, không là strategy PASS.
