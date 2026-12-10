# Các rule hiện tại để cùng chỉnh sửa

## Cập nhật từ người dùng: thay thế mục tiêu cũ

Ngày 07/10/2026, người dùng yêu cầu giữ sàn 90% vốn ban đầu và risk 1%,
đổi mục tiêu thành **>6R ròng/tháng**, **ít nhất 3 lệnh/ngày**, TP toàn bộ vị
thế >2R trước phí, không TP từng phần. R/lệnh, quý/năm dương và độ chắc chắn thống kê
chuyển thành tham khảo. Phương pháp mới cần cấu trúc H1 gần đây, quét thanh
khoản trước entry M5, SL sau vùng FVG/liquidity/vùng đẩy giá M5 và BE có dấu
hiệu quét thanh khoản hoặc pullback FVG mạnh khi đã trên 1R.

Người dùng đã chốt: 3 lệnh từng ngày gần như bắt buộc, được nới điều kiện entry;
TP **>2R trước phí**; BE dùng **một trong hai** dấu hiệu. Kế hoạch mới dùng
TP2,25 baseline, báo đầy đủ ngày thiếu 3 lệnh; không tự biến “gần như” thành
ngưỡng pass 80/90/95%. Không dùng số pass của mục
tiêu cũ để khẳng định đã đạt mục tiêu mới. Các mục 1–7 bên dưới mô tả chính
xác các đợt **đã chạy**, không phải bộ rule mới đã được triển khai.

### Đã triển khai và chạy theo yêu cầu mới

Báo cáo: `reports/nas100/h1-m5-daily-three/report.html`.
40 cấu hình tín hiệu trên lịch sử năm năm, 39 cấu hình tài khoản với hai kịch bản
phí mỗi bộ: 78 đường tài khoản. Risk ngân sách tối đa 1% equity hiện tại,
sàn cố định 90% vốn đầu gồm floating; lot làm tròn xuống; TP toàn vị thế
2,25/2,5/3R gross. Hai dấu hiệu BE dùng OR sau khi một nến trước đã đóng >1R.
Giữ lệnh không có cutoff giờ. Kéo target lên 4R và trailing vùng khóa >2R
chỉ khi có hỗ trợ, so sánh phá cấu trúc và FVG tiếp diễn. SL sau vùng IFVG,
wick quét hoặc vùng gốc đẩy M5. Tối đa 1/2/3 vị thế là đối chứng nghiên cứu,
không tăng nhiều entry ở cùng thời điểm để làm đẹp tần suất.

H1 xác nhận swing bằng 2 nến phải được so với bản nới còn 1 nến phải; cả hai
chỉ dùng nến đã đóng. Không lọc điểm/tier. Sweep trước entry được so sánh
bắt buộc và chỉ ghi nhận; không dùng lookahead để tạo hướng hoặc vùng SL.

Chưa bộ nào đạt đầy đủ: 0/78. Bộ tín hiệu nới rộng nhất có 7,74 cơ hội/ngày,
92% ngày đủ ba cơ hội; sau khớp và các giới hạn tài khoản, stress cao nhất
chỉ 18,06% ngày đủ ba lệnh. R stress cao nhất −0,01361R/tháng và vốn giảm 9,32%.
Không chọn mô hình chạy thật dựa trên bảng xếp hạng này. Mọi ngày zero do thiếu
setup hoặc cạn khoảng risk tới sàn đều giữ trong mẫu, gồm hai ngày biên một phần.

R/lệnh, quý/năm dương và khoảng thống kê đều tham khảo. Margin, dữ liệu trống,
vượt dự phòng swap và vị thế cuối kỳ báo riêng ở độ tin cậy, không nhập vào
cổng số học. Margin đã được hiệu chỉnh để tính cả vị thế thoát trong nến;
trades/equity/kết quả mục tiêu gốc giữ nguyên và lưu được đối chiếu.

Thiết kế để cùng chỉnh tiếp:
`specs/2026-10-07-h1-structure-m5-zone-risk-design.md`.

## Điểm `total` và tier khác tổng lợi nhuận R

Trong `src/indicators/scoring.py`, điểm chất lượng ban đầu có công thức
`total = sweep + mss + smt + h1 + plan`, tối đa 100:

| Nhóm | Cách cộng điểm | Tối đa |
| --- | --- | ---: |
| Sweep | Nguồn khác M5: 15, chỉ M5: 8; độ xuyên 0,05–0,5 ATR: 5, ngoài khoảng: 2; mức lấy lại ≥2/3 biên nến: 5, thấp hơn: 2 | 25 |
| MSS | Thân ≥1 / ≥0,6 / ≥0,3 ATR: 15 / 10 / 5, nhỏ hơn: 0; thân/biên ≥0,7 / ≥0,5: 5 / 3, nhỏ hơn: 0; phá cấu trúc ≥0,1 ATR: 5, nhỏ hơn: 2 | 25 |
| SMT | Có phân kỳ: 20; không có: 0 | 20 |
| H1 | Cùng hướng: 15; trung tính: 5; khác trạng thái trên: 0 | 15 |
| Plan | RR ≥2 / ≥1,5 / ≥1,2: 10 / 7 / 4; khoảng SL 0,5–2,5 ATR: 5, ngoài khoảng: 0 | 15 |

Tier S: 85–100; A: 70–<85; B: 55–<70; C: <55. Đây là điểm heuristic,
**70 điểm không có nghĩa xác suất thắng 70%**. Điểm thiếu SMT không được
chia lại về thang 100. Nhãn A chưa chứng minh có lợi thế sau chi phí.
H1 trong điểm này là bias của reducer cũ; không phải cấu trúc H1 mới mà
người dùng vừa yêu cầu.

Nguồn direct IFVG của hai đợt 1.332/3.240 cấu hình có `score={}`,
`total=null`, `tier=null`: không chấm A/S và không lọc theo điểm. `total_r`
trong bảng kết quả là tổng R ròng của các lệnh đã khớp, không phải điểm
`total`. Pine `ifvg_entry_planner.pine` hiện cũng không chứa công thức tier
trên; không được xem đây là chứng minh Pine và reducer đã đồng nhất.

Đây là bản rà soát, chưa thay đổi rule chạy backtest. Bạn có thể sửa trực tiếp
nội dung bên dưới hoặc trả lời trong chat. Các kết quả cũ giữ nguyên khai báo.

## 1. Các mục tiêu bạn đã đưa ra

| Rule | Đang áp dụng | Bạn muốn đổi thành |
| --- | --- | --- |
| Risk mỗi lệnh | Ngân sách tối đa 1% vốn hiện tại, gồm chi phí; lot làm tròn xuống | |
| Sàn tài khoản | Vốn gồm lãi/lỗ đã chốt và thả nổi không dưới 90% vốn ban đầu | |
| TP mặc định | 2R tính từ giá khớp và stop ban đầu, trước phí thoát lệnh | |
| Kéo dài lệnh | Chỉ khi có dấu hiệu hỗ trợ; thử riêng phá cấu trúc, FVG tiếp diễn và một trong hai | |
| BE | Chỉ sau quét thanh khoản và dấu hiệu đảo chiều; không BE tự động ở +0,5R | |
| Tần suất | Trung bình 1–6 lệnh/ngày có dữ liệu, gồm ngày không có lệnh | |
| Theo phiên | Mục tiêu khoảng 1–2 lệnh/phiên, đang là chẩn đoán, không bắt buộc | |
| Lợi nhuận | Trung bình ít nhất 3R ròng/tháng, mong muốn 5R | |

Sàn cố định không phải giảm 10% từ đỉnh. Ví dụ vốn 100.000 lên 120.000 rồi về
105.000 vẫn trên sàn 90.000. Nếu từng xuống 89.000 thì vi phạm dù sau đó hồi lại.
Tần suất 1–6 là trung bình, chưa phải giới hạn cứng 6 lệnh trong từng ngày.

## 2. Nguồn tín hiệu và các điều kiện đang thử

Nguồn: NAS100 M5, 60 tháng 06/10/2021–06/10/2026, 12.253 quan sát IFVG.
ATR là thước đo biên dao động trung bình; các ngưỡng ATR dùng giá trị có sẵn ở
thời điểm tín hiệu, không lấy nến tương lai.

Base đang dùng bộ quét IFVG gốc: gap ba nến, nến đóng phá qua biên gap theo
hướng ngược tạo inversion; giữ một vùng đang chờ, tối đa 30 nến. Stop gốc dùng
biên vùng và hỗ trợ/kháng cự swing đã xác nhận, thêm buffer bằng mức lớn hơn
giữa 0,1 ATR và 5% độ rộng vùng gap của bộ quét.
Swing được xác nhận bằng hai nến mỗi bên, lấy trong khoảng 72 nến. Chú ý: đây
là nguồn IFVG gốc dùng cho nghiên cứu, chưa chứng minh đồng nhất hoàn toàn
với Pine hiện tại. H1/SMT không phải điều kiện bắt buộc trong đợt mới.
Score `total` và tier gốc không được dùng làm ngưỡng chọn lệnh ở đợt mới;
đợt mới không bắt buộc Sweep/MSS trước IFVG.

| Thành phần | Các giá trị trong đợt 3.240 cấu hình | Bạn muốn đổi thành |
| --- | --- | --- |
| Hướng | Long và short | |
| Bộ lọc thân nến IFVG | Không lọc; thân thuận ≥0,5 ATR; thân thuận ≥1 ATR | |
| Vào ngay | Nến đóng xác nhận IFVG, vào ở giá mở nến kế tiếp | |
| Chờ giá đi thuận | Vượt giá tín hiệu 0 / 0,25 / 0,5 ATR bằng nến đóng; chờ tối đa 2 nến | |
| Chờ phá biên nến | Nến đóng vượt high/low của nến IFVG 0 / 0,1 ATR; tối đa 2 nến | |
| Chờ hồi | Giá hồi qua giá tín hiệu 0 / 0,1 ATR, rồi nến thuận đóng lấy lại mức đó; tối đa 3 nến | |
| Chờ lấy lại vùng IFVG | Giá hồi qua biên vùng 0 / 0,1 ATR, rồi nến thuận đóng lấy lại biên; tối đa 3 nến | |
| Hủy khi chờ | Stop bị chạm, khoảng trống dữ liệu hoặc hết thời hạn | |
| Stop | Khoảng cách stop gốc ×1 / ×1,5 / ×2, cố định trước khi chờ xác nhận | |
| Giờ vào, New York | 09:30–16:00; 00:00–16:00; 00:00–12:00 | |
| Giữ tối đa | 1 / 2 / 24 giờ, vẫn đóng theo giờ cố định bên dưới | |
| Giờ đóng | 16:00 cho hai khung đầu; 12:00 cho khung sáng | |
| Số vị thế đồng thời | Một vị thế; bỏ qua setup trùng thời gian đang giữ lệnh | |

Tổng: 10 cách vào ×3 stop ×3 bộ lọc thân ×3 khung giờ ×3 thời gian giữ
×4 cách quản lý =3.240 cấu hình. Mỗi cấu hình chạy cả hai mức chi phí.
Cả thời điểm IFVG gốc và thời điểm xác nhận muộn phải nằm trong khung giờ.

## 3. Giữ lệnh, BE và trailing đang được định nghĩa thế nào

| Thành phần | Rule đợt mới | Bạn muốn đổi thành |
| --- | --- | --- |
| Đối chứng | TP2 cố định, không BE hoặc trailing | |
| Hỗ trợ bằng phá cấu trúc | Nến đóng vượt đỉnh/đáy 6 nến trước; thân thuận ≥0,5 ATR; đóng ở 25% cuối biên hướng thuận | |
| Hỗ trợ bằng FVG tiếp diễn | Ba nến đã đóng tạo gap thuận; thân nến giữa ≥0,5 ATR; nến cuối đóng ở 25% cuối biên hướng thuận | |
| Kết hợp | Một trong hai dấu hiệu trên, không bắt buộc cùng lúc | |
| Kéo TP | Có hỗ trợ trước khi TP2 bị chạm thì kéo lên TP4 | |
| Thời hạn hỗ trợ | 12 nến M5; dấu hiệu mới gia hạn, hết hạn thì đóng ở giá mở nến kế tiếp | |
| BE phòng vệ | Long quét đỉnh 6 nến trước / short quét đáy, rồi đóng ngược qua mức đó với thân ngược ≥0,25 ATR | |
| Điều kiện đặt BE | Giá còn đủ xa để đặt stop bù phí hợp lệ, stop không được nới | |
| Trailing | Chỉ khi hỗ trợ còn hiệu lực và lợi nhuận tại nến đóng ≥2R; theo low/high 7 nến, buffer 0,05R | |

Ba cách có hỗ trợ đều dùng BE phòng vệ. Stop/TP cũ xử lý trước; tín hiệu của
nến vừa đóng chỉ đổi lệnh từ nến kế tiếp. Nếu stop và TP cùng chạm trong một
nến, mô phỏng chọn stop trước vì không có dữ liệu tick để biết thứ tự.

Đợt 1.332 cấu hình trước thử thêm: lookback 6/12 nến, TP kéo dài 3/4/5R,
hạn hỗ trợ 6/12 nến, trailing 3/7 nến; có đối chứng TP2 với BE phòng vệ.

## 4. Chi phí và giả định thực thi

- Spread lịch sử lấy từ MT5; stress thêm 2 điểm spread và 1 điểm trượt giá mỗi fill.
- Commission bằng 0; swap hiện tại dùng làm giả định cho lịch sử.
- Vốn nghiên cứu 10.000, margin 4% giả định; vốn khác phải kiểm tra lại giới hạn lot.
- Vào ở giá mở nến sau xác nhận; không dùng giá đóng đã biết để giả định khớp ngay.
- Gap có thể làm lỗ vượt ngân sách stop 1%; P&L gap vẫn nằm trong kết quả.
- Vốn thả nổi tính bằng cận bảo thủ từ OHLC sau phí, chưa phải đường giá tick thực tế.
- Tần suất chia 1.293 ngày có dữ liệu, gồm ngày không có lệnh và ngày biên một phần.
- Tổng R chia 60 tháng; không bắt buộc từng tháng đạt 3R.
- Lịch sử đã dùng nhiều lần; chưa phải xác nhận ngoài mẫu độc lập.

## 5. Những điều kiện pass bổ sung không phải yêu cầu cụ thể của bạn

**Cổng cơ bản** hiện yêu cầu đồng thời:

1. Không thủng sàn 90% vốn ban đầu.
2. Lợi nhuận tài khoản và tổng R dương.
3. Ít nhất 160 giao dịch.
4. Không có bất kỳ giao dịch nào thiếu dữ liệu/giờ đóng cửa chưa xác minh.
5. Không có bất kỳ giao dịch nào có phí giữ qua đêm vượt dự phòng.

**Pass toàn bộ mục tiêu** yêu cầu cổng cơ bản, trung bình 1–6 lệnh/ngày và
≥3R/tháng cùng đạt ở cả spread lịch sử lẫn stress.

**Ổn định sơ bộ** còn thêm sáu ngưỡng do nghiên cứu đặt:

| Ngưỡng | Đang áp dụng | Bạn muốn: bắt buộc / tham khảo / sửa |
| --- | --- | --- |
| R trung bình mỗi lệnh | ≥0,15R | |
| Trung vị tổng R của cửa sổ 20 lệnh | >0 | |
| Cửa sổ 20 lệnh có R dương | ≥60% | |
| Quý có giao dịch đạt R dương | ≥60% | |
| Năm dương | Ít nhất 4 năm, hiện tính cả năm biên một phần | |
| Khoảng ước lượng thống kê R/lệnh | Cận dưới 95% khi lấy mẫu lại theo block >0 | |

Không có ngưỡng win rate hay PF bắt buộc riêng trong đợt mới. Drawdown từ
đỉnh không còn làm điều kiện loại. Ngưỡng ổn định không phải nguyên nhân duy
nhất khiến đợt mới có 0 pass toàn bộ: stress cao nhất 2,964R/tháng đã dưới mốc3.

## 6. Đánh giá việc quá khắt khe

Ngưỡng 0,15R/lệnh dễ xung đột mục tiêu nhiều lệnh: nếu giao dịch 5 lệnh/ngày,
20 ngày/tháng thì 0,03R/lệnh đã tương đương 3R/tháng. Ngưỡng 0,15 yêu cầu khoảng
15R/tháng ở tần suất đó. Không nên tự coi 0,15 là yêu cầu của bạn.

Loại toàn bộ cấu hình chỉ vì vài lệnh chưa chắc chắn cũng rất nghiêm. Đợt
trước có 12 cấu hình đạt các mục tiêu số học ở cả hai chi phí nhưng không qua
cổng dữ liệu/chi phí. Chưa được xóa những giao dịch này để làm kết quả đẹp;
có thể thay điều kiện nhị phân bằng tỷ lệ lệnh bị ảnh hưởng và kết quả của
các kịch bản xử lý xấu, nếu bạn chọn hướng đánh giá đó.

Đợt mới: 3.240 cấu hình, 2.218 đủ tần suất, 271 giữ sàn ở cả hai mức chi phí,
14 qua cổng cơ bản, 0 đạt ≥3R/tháng ở cả hai mức chi phí. Cao nhất 2,964R/tháng;
mẫu qua cổng cơ bản tốt nhất đạt 0,875R/tháng và 0,407 lệnh/ngày. Vì vậy bỏ sáu
ngưỡng ổn định vẫn không làm đợt mới đạt mục tiêu 3R. Các số này đã khớp audit
toàn bộ 6.480 đường tài khoản và 29.030 giao dịch shortlist, PASS theo rule cũ.
Đây không phải xác nhận phương pháp H1/M5 hoặc mục tiêu >6R mới.

## 7. Hướng đề xuất để bạn chỉnh

Giữ sàn vốn, risk 1%, TP2 và mục tiêu R/tần suất theo yêu cầu bạn. Chuyển sáu
ngưỡng ổn định thành chỉ số tham khảo. Báo riêng “đạt mục tiêu số học” và
“độ tin cậy dữ liệu/thực thi”, thay vì gom mọi vấn đề thành một nhãn fail.
Nếu sửa mục tiêu R, tần suất hoặc tiêu chuẩn dữ liệu thì khai báo rõ trước
đợt mới; giữ kết quả cũ để so sánh.

Phần bạn muốn sửa trước:

- Base IFVG / điều kiện vào:
- Stop ban đầu:
- Dấu hiệu hỗ trợ / kéo TP:
- BE / trailing:
- Phiên / thời gian giữ:
- Mục tiêu R / số lệnh:
- Điều kiện đánh giá bắt buộc:
- Điều kiện chỉ để tham khảo:
