# So sánh dấu hiệu BE trên tài khoản reset từng tháng

18 phương pháp × hai mức phí = 36 đường tài khoản, 2.196 chu kỳ tháng,
148,434 bản ghi entry. Lượt trước đã kiểm tra sweep trước entry; lượt này
tách dấu hiệu BE trên hai nhóm entry giữ nguyên. Mục tiêu còn chưa đạt.

Mỗi tháng New York bắt đầu lại ở 10.000 USD, sàn 9.000 USD tính cả floating.
Risk dự kiến 1% equity lúc entry cho SL và chi phí fill, không dự phòng swap
tương lai. SL sau vùng 6 nến M5 đã đóng +.05 ATR gốc, tối đa 3 vị thế. Không
cộng vốn hay mang vị thế sang tháng tiếp theo. Lệnh chưa đóng có profit thực
hiện để trống; equity tháng ghi cả floating tại giá cuối quan sát, không
tạo giá đóng lệnh giả. R tháng=(equity cuối−10.000)/100; R lệnh chia risk riêng
lúc entry. Trung bình/trung vị dùng 59 tháng đầy đủ; giữ cả hai tháng thiếu,
2026, 1.301 ngày quan sát gồm zero và ngày dưới 3 entry.

## Các bộ

C01–C09 dùng IFVG cùng hướng H1 và thân inversion≥.5 ATR gốc.
C10–C18 thêm pivot/range sweep≤6 nến M5 như nghiên cứu trước.
Trong mỗi nhóm entry: ba bộ đầu BE theo một trong hai dấu hiệu (đối chứng),
ba bộ tiếp chỉ BE theo sweep/rejection liquidity, ba bộ cuối chỉ BE theo
pullback FVG mạnh. Mọi BE cần một nến trước đã đóng strictly>1R gross tại quote
thực thi. Không BE chỉ vì chạm ngưỡng, không dùng chính nến hiện tại để tạo
điều kiện “trước đó”. Không yêu cầu cả hai dấu hiệu cùng xuất hiện.

Trong mỗi nhóm BE: TP toàn bộ 2.25R gross; hoặc nâng TP4R sau completedclose>1R
và breakout hỗ trợ; hoặc nâng TP4R khi breakout/FVG hỗ trợ rồi trailing sau vùng
continuation mới chỉ khi khóa strictly>2R gross. Giá stop BE bù phí khớp và
financing đã biết, có hiệu lực từ nến sau. Không TP một phần/hạn giữ lệnh.
Entry, tín hiệu hỗ trợ, vị trí SL, lot/risk, floor và chronology giữ nguyên;
khác biệt duy nhất là dấu hiệu BE được chọn. Không gán Tier A theo winner.

Mục tiêu giữ nguyên net>6R/tháng, lợi nhuận đều, gần như ngày nào cũng≥3entry,
sàn 90%; thống kê là tham khảo, không thêm cổng lọc hoặc cắt tháng lỗ.

## Kết quả

| Bộ | Entry | Dấu hiệu BE | TP/support | R/tháng lịch sử | R/tháng stress | Trung vị stress | Entry/tháng stress | Tháng dương stress | Ngày ≥3 entry | Thủng sàn stress |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| C01 | body0.5 | either | none | +11.252 | -0.287 | -9.429 | 61.69 | 11/59 | 36.66% | 2 |
| C02 | body0.5 | either | breakout | +12.524 | +0.411 | -9.460 | 61.90 | 11/59 | 38.20% | 2 |
| C03 | body0.5 | either | either +trailing | +12.104 | +0.856 | -9.438 | 67.02 | 12/59 | 40.58% | 2 |
| C04 | body0.5 | liquidity | none | +11.884 | -0.363 | -9.424 | 63.41 | 10/59 | 38.66% | 3 |
| C05 | body0.5 | liquidity | breakout | +13.575 | +1.951 | -9.589 | 61.90 | 13/59 | 39.74% | 3 |
| C06 | body0.5 | liquidity | either +trailing | +13.490 | +1.663 | -9.576 | 67.46 | 14/59 | 41.81% | 2 |
| C07 | body0.5 | fvg_pullback | none | +11.637 | -0.687 | -9.427 | 62.78 | 10/59 | 36.97% | 2 |
| C08 | body0.5 | fvg_pullback | breakout | +12.338 | +1.750 | -9.457 | 63.53 | 14/59 | 39.20% | 2 |
| C09 | body0.5 | fvg_pullback | either +trailing | +13.201 | +1.214 | -9.416 | 64.80 | 13/59 | 38.97% | 2 |
| C10 | either6_strong | either | none | +5.905 | -2.348 | -9.379 | 52.81 | 11/59 | 35.74% | 0 |
| C11 | either6_strong | either | breakout | +6.421 | +0.124 | -9.329 | 56.69 | 19/59 | 38.59% | 1 |
| C12 | either6_strong | either | either +trailing | +8.078 | -1.605 | -9.309 | 55.90 | 16/59 | 37.43% | 0 |
| C13 | either6_strong | liquidity | none | +6.021 | -2.581 | -9.440 | 49.80 | 11/59 | 33.90% | 0 |
| C14 | either6_strong | liquidity | breakout | +6.969 | -0.359 | -9.497 | 51.68 | 16/59 | 36.20% | 0 |
| C15 | either6_strong | liquidity | either +trailing | +7.350 | -1.206 | -9.418 | 56.27 | 14/59 | 37.82% | 0 |
| C16 | either6_strong | fvg_pullback | none | +6.377 | -1.946 | -9.379 | 52.80 | 12/59 | 35.51% | 0 |
| C17 | either6_strong | fvg_pullback | breakout | +6.810 | +0.268 | -9.422 | 54.58 | 17/59 | 36.89% | 1 |
| C18 | either6_strong | fvg_pullback | either +trailing | +7.657 | -1.219 | -9.381 | 54.00 | 15/59 | 36.28% | 0 |

Trung bình stress cao nhất: C05 +1.950934R /
+195.09 USD mỗi tháng đầy đủ. Trung vị
-9.588773R, 13/59 tháng dương,
12/59 tháng >6R, 61.90entry/tháng,
39.74%ngày≥3entry,
3chu kỳ thủng sàn. Năm2026 đầy đủ trung bình
-3.993937R.

Trong các BE một dấu hiệu, cao nhất C05:
+1.950934R/tháng, trung vị -9.588773R,
13/59tháng dương,
39.74%ngày≥3entry,
3chu kỳ thủng sàn.

Không phương pháp nào chứng minh đồng thời yêu cầu lợi nhuận đều>6R, frequency
và floor. Không chọn một bộ chỉ vì mean cao; giữ mục tiêu active/unmet.

## Kiểm tra và giới hạn

506 test toàn repository và 19 test mới qua; scoped Ruff/format qua.
Manager có16NotImplementedRED rồiGREEN; fixture short được phản chiếu OHLC
đúng trong GREEN. Accountfork ban đầu được generator tạo trước test, sau đó
trở về emptyNotImplementedstub, bỏ backup, quan sát3RED rồi regenerate/GREEN;
không gọi đây là first-timeTDD hoàn hảo. Quy trình này được ghi trong ledger.
Ruff toànrepository còn8E501 scriptcũ ngoài phạmvi; archivedhashesgiữ nguyên.

Author và Sol reviewer độc lập kiểm tra 36.950 quyết định entry của hai nguồn.
Author kiểm tra mọi trade/cycle/risk/SL/TP/P&L/BE/singletrigger/extension/trailing/
CSV/hash. Sol reviewer tái dựng entryequity/lots/accountmoney và BE/support
OHLC/quote/threshold trong phạm vi reviewer_account_audit.json. 12đường control
C01–C03=P04–P06,C10–C12=P16–P18 khớp đầy đủ raw/public cả hai mức phí.
Không claim đã replay độc lập mọi intrabar, mọi accountadmission bị từ chối
hoặc scanner gốc. Terminal/minimum dùng exportedmarks/book có ghi scope rõ.
Browser kiểm tra18bộ/61tháng/2026/open/detail/BEselectedrules/CSV/desktopmobile.

Lịch sử MT5 đã dùng lại cho nghiên cứu, không là holdout mới. Spreadfloor1.52
điểm là sensitivity assumption; stress+2spread/+1adversepoint mỗi fill.
Commission0,swaplong3.575/short3.438/tripleFriday/margin4% là proxy chưa xác minh
live/quá khứ độc lập. Gap/financing/spread có thể mất hơn1%entryrisk hoặc vượt
sàn; giữ mọi overshoot, không lossclip. OHLC không xác định đầy đủ thứ tựtick.
Không đặt lệnh, thay Pine, push hay merge.

Report: http://127.0.0.1:8765/runs/selective-be-monthly/report.html
