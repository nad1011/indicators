# FVG tiếp diễn: sweep tham khảo so với bắt buộc

8 cấu hình mới,16 đường chi phí,352 chu kỳ tháng, 19,915
bản ghi entry qua các bộ; 19,845 đóng,
70 còn mở. Các cấu hình dùng chung nhiều cơ hội;
không cộng lợi nhuận hoặc gọi các bản ghi lặp là mẫu độc lập.

## Quy tắc

FVG thường3nến M5 cùng hướng H1 swing/CISD đã đóng, tuổi cấu trúc≤24h.
Thân nến giữa cùng hướng≥0,5ATR14 biết trước nến. Trong12nến tiếp theo, hồi
chạm mép gần/giữa vùng rồi nến cùng hướng đóng reclaim; entryopenM5kế tiếp.
Sweep cực trị6nến trước biết trướcopen, wickquét≥tick rồi closephục hồi,
tuổi≤6nến tại entry. So sánh ghi sweep tham khảo với bắt buộc; lệnh không có
sweep ghi rõ không có, không giả tạo MSS/IFVG. Gap/closequa mépxa/H1đổi hủy.
SL ngoài toàn vùng từ nến đầu formation tới confirmation, buffer .05ATR/tick.
FullTP2,25R trước phí, không nângTP ở nghiên cứu này. BE sau separateearlier
quotedclose>1R rồi quét/reject liquidity; khôngpartial/trailing/timeexit.
Max3/control, risk1%equityentrygồmSL/fillfees, lotsrounddown; reset$10000/tháng,
sànfloating$9000. Opencuốithángmark, khôngfakeexit/carry vào accountthángmới.

## Kết quả

| Bộ | H1/depth/sweep | R/tháng cơ sở | R/tháng stress | Trung vị stress | Win ròng stress | Tháng dương stress | 2025 stress | 2026 stress | Ngày≥3 stress | Thủng sàn stress |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| F01 | swing/near/advisory | -2.263 | -7.241 | -9.399 | 27.74% | 2/21 | -8.293 | -5.839 | 39.00% | 1 |
| F02 | swing/near/required | +3.066 | -4.770 | -9.260 | 28.38% | 5/21 | -5.095 | -4.335 | 48.37% | 2 |
| F03 | swing/midpoint/advisory | -4.016 | -9.168 | -9.516 | 26.29% | 1/21 | -9.572 | -8.630 | 35.29% | 1 |
| F04 | swing/midpoint/required | +0.102 | -5.407 | -9.162 | 27.52% | 5/21 | -7.903 | -2.078 | 42.48% | 1 |
| F05 | CISD/near/advisory | -2.323 | -8.019 | -9.567 | 26.37% | 1/21 | -6.761 | -9.696 | 35.95% | 0 |
| F06 | CISD/near/required | +0.231 | -3.993 | -9.354 | 28.27% | 5/21 | -2.200 | -6.383 | 39.00% | 1 |
| F07 | CISD/midpoint/advisory | -2.610 | -7.303 | -9.522 | 25.52% | 3/21 | -8.114 | -6.220 | 34.86% | 2 |
| F08 | CISD/midpoint/required | -1.806 | -5.802 | -9.091 | 26.59% | 4/21 | -6.527 | -4.835 | 32.24% | 2 |

Số paths trung bình>6R/tháng: 0; ngày≥3actualentries
cao nhất 60.57%. Giữ đủ
969 lượt lỗ vượt riskbudget do thực tế
gap/financing; 25 chu kỳ vi phạm sàn.
Plannedriskviolations 0. Không cắt số lỗ.
Chưa chọn bộ nào cho mục tiêu profitdươngđều,>6R/tháng,gần mỗi ngày3entry.

Trước tiền, nguồn advisoryswingnear có8,88cơ hội uniqueclock/weekday,
96,9%ngày≥3; actualentry bị giới hạn bởi tài khoản/position/risk/floor.
Không dùng nguồn dày để suy luận strategy có lợi nhuận.

21tháng đầy đủ:12tháng2025/9tháng2026, tháng10/2026 riêng vì kết thúc06/10.
1Raccounttháng=$100. Balance gồmrealizedprofit, equity cộngfloating.
Giữ cảzerodays/months/openpositions và mọiqualityflags.

## Report

- http://127.0.0.1:8765/runs/fvg-sweep-optional-monthly/results.html
- http://127.0.0.1:8765/runs/fvg-sweep-optional-monthly/report.html
- monthly-money-averages.csv: trung bình lệnh/profitUSD/balance/equity tháng.
- all-months-money.csv: đủ352chu kỳ với từng thánglệnh/profit/balance/equity.
- CSV/JSON mỗiaccount: từngentry/SL/TP/reason/profit/outcome/management/quality.

## Kiểm chứng và giới hạn

974fullsuitePASS14,04s;21tests mới scanner/journal sau RED→GREEN.
Nguồn8streams/16fullprefixes/20052regionalchildren độc lậpPASS trước tiền;
loader/preflight giữdataclass/hash/unchangedengine. Các audit tiền và publication
ghi phạm vi riêng trongverification.json; softwarePASS không là strategyPASS.

RecentM1đối chiếu cùng provider, giữ40M5/958H1missing-minuteflags; không là
independentmarkettruth/tickpath. Không dùng2022đángngờ làm benchmark.
Lịch sử nghiên cứu tái dùng, chưaholdout. FXOpen FVG archive đọc lại/hashchecked:
https://fxopen.com/blog/en/fair-value-gaps-vs-liquidity-voids-in-trading/
Rule là giả thuyết nghiên cứu, không nguồn nào chứng minhprofitability.
Historicalspreadfloor1,52; stress+2spread/+1slippage mỗifill;commission0;
swap/margin giữproxy lịch sử. MT5 hiện tại khớp economics/commission/swap/margin,
nhưng không chứng nhận phíhistorical hoặcslippage. Gap/financingovershoots giữ.
OHLCfloatingfloor là cận bảo thủ, không đường tick được chứng minh.
Mục tiêu chiến lược vẫn chưa đạt; không khuyến nghị sparse/leastlosingmethod.
