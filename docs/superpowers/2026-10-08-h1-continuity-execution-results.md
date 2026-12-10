# H1 continuity: chỉ chi phí cơ sở, số vị thế và BE

Đã chạy 12 cấu hình trên cùng tín hiệu recent 2025–2026: IFVG hoặc IFVG kết hợp
order block, tối đa 3/6 vị thế đang mở, BE theo liquidity/FVG pullback/một trong
hai. Chỉ `the5ers_historical_spread`, không mô phỏng profit stress mới.
264 chu kỳ tháng reset 10.000 USD; 21 tháng đầy đủ và tháng 10/2026 một phần.

| Bộ | Phương pháp | R TB/tháng | R trung vị | Lệnh/tháng | Win ròng | Tháng dương | IQR tháng | Độ lệch chuẩn |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| E07 | IFVG + OB, max 3, BE liquidity | 5,75 | 5,87 | 36,43 | 36,53% | 15/21 | 13,19R | 9,45R |
| E10 | IFVG + OB, max 6, BE liquidity | 6,84 | 9,26 | 39,81 | 36,90% | 14/21 | 17,70R | 10,53R |
| E11 | IFVG + OB, max 6, BE FVG | 5,55 | 7,93 | 39,90 | 35,01% | 15/21 | 15,39R | 9,91R |
| E12 | IFVG + OB, max 6, BE một trong hai | 4,98 | 7,68 | 40,29 | 34,56% | 15/21 | 14,43R | 9,71R |

Không có bộ cải thiện đồng thời win rate, độ đều và khoảng 50 lệnh/tháng.
Tăng max 3 lên 6 chỉ bổ sung khoảng 3–4 entry/tháng. E10 có trung bình profit
cao nhất nhưng dao động mạnh hơn E07, ít hơn một tháng dương. E07 vẫn là
đối chứng phù hợp cho mục tiêu độ đều; chưa kết luận phương pháp tốt nhất.
40–60 lệnh chỉ là khoảng tham khảo, không phải ngưỡng pass/fail chính xác.
BE FVG hoặc OR chưa cải thiện win rate trong so sánh này.

Tất cả 12 bộ không ghi nhận chu kỳ thủng sàn và không có vi phạm risk dự kiến.
Điều này không bảo đảm account thật luôn giữ sàn: E10 có 44 lệnh lỗ vượt
ngân sách entry do diễn biến khớp/phí giữ lệnh; vẫn giữ nguyên để đối soát.
Tháng E10 xấu nhất -9,86R, tốt nhất +21,83R; trung bình dương không có nghĩa
tháng nào cũng dương. Risk 1% equity entry, TP toàn bộ 2,25R trước phí, SL
ngoài vùng cấu trúc, không partial/trailing/time exit. BE cần nến trước riêng
đóng trên 1R rồi xuất hiện dấu hiệu chọn, hiệu lực từ nến sau.

E10 còn 192 quyết định từ chối do dự phòng sàn, 176 do margin và 8 do giới hạn
vị thế; không thể ép đạt 50 entry bằng cách bỏ sàn/risk. Các nguyên nhân này
là quyết định mô phỏng, không phải số lượng setup thị trường độc lập.

Hai đối chứng E01/E07 tái tạo chính xác C04/C06 cơ sở ở toàn bộ 44 chu kỳ,
1.475 entry, không thay bất cứ trường raw account nào. Suite 1.038 tests pass.
Kiểm tra trình duyệt cả 12 bộ, lọc tháng/kết quả, chi tiết win/loss/open,
desktop/mobile và 42 nội dung HTTP khớp file đã qua. Đối soát độc lập toàn bộ
lệnh, quản lý BE, quyết định admission, equity/margin và CSV đã qua. Trạng thái
bằng chứng cuối được lưu trong verification.json; mục tiêu nghiên cứu chưa đạt.

Giữ 40 M5 và 958 H1 flags thiếu phút. Recent được đối chiếu M1 cùng nguồn,
chưa có chứng nhận giá độc lập hay holdout chưa sử dụng. Spread sàn 1,52 điểm,
commission 0, swap và margin theo mô hình. Lệnh mở cuối tháng tính floating,
không giả đóng và không carry sang chu kỳ sau. Không dùng 2022 tối ưu.
Tháng 10/2026 chỉ có dữ liệu đến 06/10; không tính vào trung bình 21 tháng.

Report: http://127.0.0.1:8765/runs/h1-continuity-execution-monthly/results.html

Nhật ký: http://127.0.0.1:8765/runs/h1-continuity-execution-monthly/report.html

Hướng nghiên cứu tiếp theo: tăng nguồn cơ hội hợp lệ theo H1/M5 hoặc giảm
chồng lệnh tương quan trước khi tăng capacity; cần kiểm tra cụ thể trên các
tháng âm, không tối ưu riêng các tháng lời rồi suy ra lợi nhuận đều.
