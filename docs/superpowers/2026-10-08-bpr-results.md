# Balanced Price Range trên 2025–2026

Đã thử nguồn ICT mới: phần giao hai FVG M5 ngược chiều, theo hướng FVG mới và H1 đã đóng.
8 cấu hình, hai mức chi phí, 352 chu kỳ tháng; 5.054 bản ghi entry qua các cấu hình.
Hai bộ có trung bình tháng dương ở cơ sở; cả tám bộ âm dưới stress ở cả 2025 và 2026.
Không có bộ đạt đồng thời >6R/tháng, profit dương đều và gần mỗi ngày ≥3 entry.
Không chọn bộ thưa chỉ vì thua ít. Mục tiêu vẫn ACTIVE/unmet.

## Entry / SL / TP

Hai FVG ba nến M5 ngược chiều cách tối đa 12 nến; middle body cùng hướng >=0,5 prior ATR14.
Chọn opposite FVG mới nhất có giao thực >=1 tick; không lấy union hai vùng.
H1 cùng hướng, cấu trúc tuổi <=24 giờ, dùng snapshot đã đóng tại thời điểm đó.
Chờ 1–12 nến sau hình thành vùng: touch mép gần/giữa vùng, đóng cùng hướng qua mức >=1 tick.
Giá xác nhận tốt hơn close hình thành FVG mới (long thấp hơn, short cao hơn).
Entry ở open M5 kế tiếp; gap/H1 đổi-hết hạn/close qua mép xa/expiry hủy setup.

Sweep six-bar extreme gần trong 12 nến được ghi tham khảo hoặc bắt buộc tùy bộ.
SL ngoài toàn vùng ba nến FVG mới tới retest, gồm wick; buffer max(tick,0,05 ATR).
Risk 1% equity lúc entry gồm fill cost, lots làm tròn xuống; max3/control fixed.
Full TP2,25R trước phí; bản còn lại nâng toàn bộ lên 4R khi quoted confirmation close>1R
và có completed breakout hỗ trợ. BE chỉ sau một nến trước đã đóng >1R rồi quét/reject liquidity.
Không partial TP, trailing, time exit hoặc giả đóng cuối tháng.

## Kết quả

| Bộ | Rule | Entry cơ sở/stress | R/tháng cơ sở | R/tháng stress | Win ròng stress | Tháng dương stress | 2025 stress | 2026 stress | Thủng sàn stress |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| P01 | mép gần, sweep tham khảo, TP 2,25R | 369/369 | -0.979 | -3.477 | 24.11% | 4/21 | -3.889 | -2.928 | 0 |
| P02 | mép gần, sweep tham khảo, TP nâng 4R có điều kiện | 362/354 | +0.722 | -2.715 | 18.05% | 6/21 | -3.899 | -1.136 | 0 |
| P03 | mép gần, sweep bắt buộc, TP 2,25R | 293/295 | -1.354 | -3.137 | 22.95% | 6/21 | -3.067 | -3.230 | 0 |
| P04 | mép gần, sweep bắt buộc, TP nâng 4R có điều kiện | 283/288 | +0.273 | -2.505 | 17.67% | 7/21 | -2.977 | -1.875 | 0 |
| P05 | giữa vùng, sweep tham khảo, TP 2,25R | 347/346 | -1.530 | -3.408 | 23.98% | 6/21 | -4.377 | -2.115 | 0 |
| P06 | giữa vùng, sweep tham khảo, TP nâng 4R có điều kiện | 337/340 | -0.605 | -3.215 | 17.37% | 8/21 | -4.213 | -1.886 | 0 |
| P07 | giữa vùng, sweep bắt buộc, TP 2,25R | 265/274 | -1.801 | -2.877 | 23.62% | 6/21 | -3.149 | -2.514 | 1 |
| P08 | giữa vùng, sweep bắt buộc, TP nâng 4R có điều kiện | 261/271 | -1.059 | -3.246 | 16.54% | 6/21 | -3.844 | -2.449 | 1 |

Source feasibility trước tiền: near/advisory407, near/required316, midpoint/advisory378,
midpoint/required289 research setups. Khoảng0,63–0,88setup/weekday; nguồn tốt nhất chỉ
6,5% ngày có >=3 setup trước admission. Đây là setup, không phải entry thực tế.
Actual account ngày>=3 cao nhất5,01%; không khắc phục yêu cầu tần suất.

Mỗi tháng reset$10000; sàn$9000 gồm floating. Rtháng=(equitycuối−10000)/100.
21 tháng đầy đủ:2025có12,2026có9; tháng10/2026chưa đủ vẫn hiển thị riêng.
Balance chỉ gồm tiền chốt; equity cộng floating. Giữ đủ tháng không lệnh và15openrecords.
5039closedrecords;213lượt lỗ vượt ngân sách do gap/financing;2chu kỳ thủng sàn.
Không có plannedriskbudgetviolation. Không cắt số lỗ để làm đẹp kết quả.

## Report và evidence

- Tóm tắt: http://127.0.0.1:8765/runs/bpr-monthly/results.html
- Từng trade/tháng: http://127.0.0.1:8765/runs/bpr-monthly/report.html
- `reports/nas100/bpr-monthly/monthly-averages.csv` và từngaccountmonths/tradesCSV.
- Nguồn khái niệm HTTP200/HTML/text/hash:
  https://www.luxalgo.com/library/concept/balanced-price-range/

13tests mới RED→GREEN; fullsuite920PASS13,13s; scopedfivefilesRuff/formatPASS.
Independent fullsource4streams/8fullprefixes/1390regionalchildrenPASS trước monetary.
Public/raw/CSVmoney toàn16paths352cycles5054entriesPASS;52HTTPfilesexactbytes,
summary8rows và report filters/desktop/mobilePASS. Audits độc lập từng tài khoản và
finalreview được ghi riêng trong các artifact; không coi softwarePASS là strategyPASS.

Source attempt đầu failedDecimalserialization trước có bất kỳ tiền nào; declaration/log giữ
nguyên. RegressionRED→GREEN và sourcev2độc lập; không overwrite lần thất bại.
Các guessedURL404 giữ trong evidence, không dùng làm nguồn thành công.

## Giới hạn và hướng tiếp tục

Không tối ưu recent để bắt chước2022: cache cũ có nến M5 hour-startOHLC đáng ngờ.
Recent đối chiếu M1 cùng provider, giữ40M5/958H1flags; chưa là independent market truth.
Lịch sử nghiên cứu tái dùng, chưa holdout. Spreadfloor1,52, stress+2spread/+1slippage mỗifill;
commission0, swap/margin là proxy chưa xác minh live. OHLCequitybounds không phải tickpath.
5054records lặp cơ hội qua profile, không là5054independentsetups.

Theo evidence hiện tại, BPR bản này không cải thiện đủ entry quality hay capacity.
Cần nghiên cứu giả thuyết khác hoặc kết hợp có đối chứng, giữ nguyên risk/floor/TP;
không tăng exposure hoặc bỏ cost/floor để tạo bộ pass.
