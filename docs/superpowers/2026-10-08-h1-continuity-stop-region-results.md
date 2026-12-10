# H1 continuity: vùng SL và số vị thế, chỉ phí cơ sở

Đã chạy 18 cấu hình/396 chu kỳ tháng trên tín hiệu IFVG kết hợp order block
theo H1 continuity đã đóng băng. Thay SL ngoài vùng cấu trúc gốc hoặc vùng gốc
cộng cực trị 6/12 nến M5 đã đóng; đệm 0,05/0,25/0,5 ATR gốc; tối đa 3/6 vị thế.
Giữ entry, sweep, hướng và thứ tự ưu tiên. Chỉ tính chi phí cơ sở, không stress.

| Bộ | SL | Max vị thế | R TB/tháng | Trung vị | Lệnh/tháng | Win ròng | Tháng dương | IQR | Độ lệch chuẩn | Thủng sàn |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S01 = E07 | Union + 0,05 ATR | 3 | 5,75 | 5,87 | 36,43 | 36,53% | 15/21 | 13,19R | 9,45R | 0 |
| S04 | Union + 0,25 ATR | 6 | 8,39 | 9,66 | 39,19 | 37,56% | 14/21 | 22,61R | 13,56R | 0 |
| S06 | Union + 0,5 ATR | 6 | 7,11 | 8,20 | 40,19 | 36,55% | 15/21 | 15,30R | 12,08R | 0 |
| S12 | Union + cực trị M5 6 nến + 0,5 ATR | 6 | 7,12 | 4,51 | 40,52 | 36,36% | 13/21 | 19,57R | 13,32R | 0 |
| S17 | Union + cực trị M5 12 nến + 0,5 ATR | 3 | 4,99 | 2,36 | 33,43 | 36,10% | 13/21 | 12,59R | 10,50R | 0 |

SL rộng hơn chưa giải quyết đồng thời mục tiêu win rate, độ đều và khoảng
50 entry/tháng. S04 có mean profit cao nhất và win rate nhỉnh hơn đối chứng,
nhưng IQR và độ lệch chuẩn tháng đều tăng mạnh. S12 có số lệnh cao nhất,
40,52/tháng, vẫn thấp hơn khoảng 50 và chỉ 13/21 tháng dương. S17 giảm IQR
nhẹ nhưng std tăng, số lệnh và win rate giảm. Không kết luận phương pháp tốt
nhất từ profit trung bình. Giữ S01/E07 làm bộ đối chứng tiếp theo.

Ba bộ S07/S08/S14 mỗi bộ có một chu kỳ thủng sàn; giữ nguyên bằng chứng.
S07 thủng ở 05/2026, S08 và S14 ở 05/2025. Chúng không phù hợp yêu cầu vốn.
S04 vẫn có 216 quyết định từ chối vì dự phòng sàn, 163 vì margin, 10 vì capacity.
SL rộng giảm phần nào margin rejection nhưng TP xa/holding/account path thay
đổi, nên số entry không tự tăng. Không ép số lệnh bằng cách bỏ giới hạn vốn.

Tài khoản reset 10.000 USD mỗi tháng, sàn floating 9.000 USD, risk dự kiến 1%
equity entry gồm khớp SL; lot làm tròn xuống. TP toàn bộ 2,25R trước phí. BE
liquidity sau nến trước riêng đã đóng strictly >1R, hiệu lực từ nến sau.
Không partial TP/trailing/time exit/target extension. Future swap không dự
phòng ở sizing nhưng trừ đầy đủ khi phát sinh; gap/swap có thể vượt ngân sách.
21 tháng đầy đủ 01/2025–09/2026; 10/2026 tới 06/10 giữ riêng. Floating cuối
tháng vẫn cộng vào profit, không giả đóng/carry. 40–60 entry là tham khảo.

Đối soát độc lập 14.159 bản ghi lệnh của 18 bộ (có trùng cơ hội): 14.093 đã
đóng, 66 còn mở; 964 lỗ vượt ngân sách entry được giữ, 3 chu kỳ thủng sàn,
0 vi phạm risk dự kiến. 730.564 sự kiện đường giá, 21.816 quyết định entry,
404.019 equity books thường và 296 gap books được kiểm tra. Toàn bộ điều kiện
BE và 3.976 update/evidence cùng inventory FVG được đối chiếu; không extension.
CSV, journal SL thực tế, 60 HTTP files và browser 18 bộ/tháng/win/loss/open/
mobile đã qua. S01/S02 tái tạo nguyên vẹn E07/E10 ở toàn bộ 44 chu kỳ/1.601
entry; bộ kiểm thử 1.043 tests pass. Software/accounting pass không phải
mục tiêu chiến lược đạt; trạng thái tổng hợp trong verification.json.

Giữ 40 M5/958 H1 flags thiếu phút. Recent đối chiếu M1 cùng provider, chưa
chứng nhận giá độc lập và chưa có holdout mới. Spread có sàn 1,52 điểm,
commission 0, swap/margin proxies. Không dùng lịch sử 2022 để tối ưu.

Kết luận giả thuyết: thay SL/capacity trên cùng nguồn không đủ tăng số lệnh
và độ đều. Bước tiếp theo cần nguồn setup/cấu trúc khác có luận điểm rõ, hoặc
phân tích mức tập trung cơ hội thua theo cấu trúc; không tiếp tục quét đệm SL
chỉ để chọn một con số profit cao.

Bảng so sánh: http://127.0.0.1:8765/runs/h1-continuity-stop-region-monthly/results.html

Từng lệnh/tháng: http://127.0.0.1:8765/runs/h1-continuity-stop-region-monthly/report.html
