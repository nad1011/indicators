# Liquidity reclaim theo H1: kết quả tháng và từng lệnh

Đã kiểm thử 8 phương pháp mới và 2 đối chứng FVG tiếp diễn,20 đường chi phí,
1.220 chu kỳ và 35,379 lượt entry trên tất cả cấu hình. Những lượt entry
lặp giữa cấu hình không phải các cơ hội thị trường độc lập. Đây là nghiên
cứu cải thiện tỷ lệ thắng và profit dương đều; chưa xác nhận đạt mục tiêu.

Entry mới: quét pivot width2 đã confirmed hoặc extrema12 M5 trước, vượt
≥1tick rồi đóng ≥1tick về trong. Nến directional đóng ở nửa favorable;
H1 completed/current/age≤24h cùng hướng. So sánh entry next-open ngay
sau sweep với nến sau phá high/low của nến sweep bằng body≥0,5priorATR14,
trong≤6nến. Không bắt buộc FVG/MSS. Pending hủy khi gap/H1 đổi/expiry/
close ngoài level/wick phá sweep extreme; sweep mới supersedes. SL ngoài
toàn bộ nến sweep+.05ATR14/min1tick, rounded outward.

Reset10.000USD mỗi tháng, floor9.000USD gồm floating. Risk1% equity tại
entry gồm initialSL và modeled fills, lots round down; không dự phòng swap
tương lai. FullTP2,25R hoặc earned4R khi breakout completed >1R; BE sau
separate earlier executable close >1R và liquidity rejection. Không partial,
trailing hoặc time exit. Max3positions/protected additions giữ nguyên.
L01=K03 và L02=K04 exact raw/public controls cả hai mức phí.

Trung bình dùng59tháng đầy đủ:2022/2025 có12tháng,2026 có9tháng.
Tháng10/2021 và10/2026 partial vẫn được hiển thị; zero/deficient days và
month-end positions retained. Equity gồm floating; không carry/fake exit.
AccountR=(equity cuối tháng−10.000)/100, khác tổng normalized tradeR.

Sau chi phí stress:

| Bộ | Entry / TP | Win ròng | R/tháng TB | Trung vị | Tháng dương | 2022 TB | 2025 TB | 2026 TB | Lệnh/ngày | Vi phạm sàn |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| L01 | continuation_before_formation_near / 2.25R | 30.34% | -1.684 | -2.866 | 22/59 | +1.356 | -1.280 | -0.827 | 1.161 | 0 |
| L02 | continuation_before_formation_near / earned4R | 23.82% | -1.466 | -1.980 | 24/59 | +1.219 | -2.577 | +1.602 | 1.118 | 0 |
| L03 | reclaim_pivot_reclaim / 2.25R | 24.56% | -6.454 | -9.547 | 9/59 | -1.734 | -8.467 | -5.511 | 1.304 | 1 |
| L04 | reclaim_pivot_reclaim / earned4R | 21.03% | -6.003 | -9.417 | 10/59 | -2.534 | -6.908 | -6.667 | 1.268 | 0 |
| L05 | reclaim_pivot_breakout / 2.25R | 28.09% | -2.070 | -1.938 | 21/59 | +2.414 | -2.254 | -4.997 | 0.784 | 0 |
| L06 | reclaim_pivot_breakout / earned4R | 22.86% | -1.743 | -1.938 | 22/59 | +3.287 | -3.238 | -3.969 | 0.753 | 0 |
| L07 | reclaim_range_reclaim / 2.25R | 24.78% | -7.596 | -9.427 | 5/59 | -3.821 | -9.556 | -8.603 | 1.624 | 0 |
| L08 | reclaim_range_reclaim / earned4R | 20.29% | -7.966 | -9.550 | 4/59 | -5.336 | -9.617 | -9.656 | 1.557 | 0 |
| L09 | reclaim_range_breakout / 2.25R | 27.08% | -4.723 | -5.667 | 7/59 | -0.491 | -5.866 | -4.514 | 1.410 | 1 |
| L10 | reclaim_range_breakout / earned4R | 21.29% | -3.560 | -9.198 | 11/59 | -0.440 | -4.939 | -3.437 | 1.331 | 1 |

Mean stress tốt nhất trong nhóm mới: L06,
-1.743R/tháng,
22/59 tháng dương,
win ròng 22.86%,
0.753lệnh/ngày.
Bộ có năm yếu hơn trong2025/2026 tốt nhất: L06.
Nhóm mới có mean cả2025 và2026 dương: không có.
Không coi ít lệnh hoặc mean âm là thành công vì std thấp hoặc chưa chạm sàn.
>6R/tháng, gần3actual entries/ngày, floor90% và lợi nhuận dương đều vẫn là
yêu cầu đồng thời. History tái dùng không là independent holdout.

Report từng trade entry/SL/TP/lots/reasons/P&L/outcome, monthly count/profit/
balance/equity. Win ròng và fullTP riêng; BE lãi nhỏ không là fullTP. Outcome
notes mô tả OHLC đã thấy, không suy diễn institutional cause. CSV:
monthly-averages, all-months và year-comparison2022/2025/2026.

689testsPASS,45targeted,5filesRuff/formatPASS; independentpreflight238scanner
assertions và48actualaccountcases. Historicalsource/H1/geometry/account/
admission/money/management/CSV/monthlystatistics đã đối soát trong các
artifact có scope cụ thể. Browser10methods/61months/2025+26/open/details/
cards/mobile. Giữ nguyên 1,270 lệnh vượt lossbudget
và 5 cycles vi phạm sàn; không clip loss. Entry
sizing1% không bảo đảm realized loss≤1% khi gap/financing.

Hai nguồn FXOpen HTTP200 đã lưu HTML/text/hash trong research sources;
nguồn thứ cấp không chứng minh lợi nhuận. Rolling12/pivot và các confirmation
là proxy declared nghiên cứu ICT-inspired, không tự chứng minh có clustered
stops hay sao chép đầy đủ TurtleSoup. Spreadfloor1,52points là sensitivity
assumption; stress+2spread/+1adversepoint/fill. Commission0, swap long3,575/
short3,438points,tripleFriday,margin4% chưa xác minh live. Không live/Pine/
push/merge. Mục tiêu tối ưu chưa được xác nhận đạt.

Report:http://127.0.0.1:8765/runs/liquidity-reclaim-monthly/report.html
