# H1 CISD thay cho hướng swing: kiểm thử 2025–2026

Giả thuyết mới: H1 đóng qua giá mở đầu chuỗi nến ngược có thể xác nhận hướng
nhanh hơn swing và cải thiện entry M5. Giữ cùng scanner M5 CISD, SL vùng, TP,
risk 1%, sàn equity90% và account engine để so sánh.

16 cấu hình / 32 đường chi phí / 704 chu kỳ tháng.
Có 44,165 bản ghi entry qua các cấu hình, 44,071 đóng và 94 còn mở. 0/8 bộ H1 mới có trung bình tháng dương dưới stress.


## Rule

H1 đã đóng: close xuyên open đầu run ngược gần nhất ≥1 tick, thân cùng hướng
≥0,5 ATR14 trước nến. Run1–12 nến, nến ngược cuối trong6nến trước.
Wick đơn thuần không đủ. Consume run từ lần cross đầu dù body yếu/warmup,
không tái dùng khi giá quay lại. Vùng từ đầu run đến xác nhận bảo vệ direction.
Close qua vùng hủy bias; CISD ngược đủ điều kiện thay bias.
Giữ nhận diện closure lặp quan sát được theo thời gian; run không vượt qua gap.

Entry M5 CISD trực tiếp hoặc chờ retest; sweep gần tham khảo/bắt buộc.
Khớp open M5 tiếp theo. SL ngoài toàn vùng delivery M5 +max(tick,0,05ATR).
Full TP2,25R gross; bản còn lại nâng full4R khi quoted confirmation close>1R
và có breakout cùng hướng đã đóng. BE sau một nến trước >1R rồi quét/reject
liquidity. Không partialTP/trailing/timeexit/fakemonthclose.
Risk1%entryequity gồm fillcost, lots làm tròn xuống; max3/control fixed.

## So sánh sau chi phí

| Bộ | Context/entry/sweep/TP | R/tháng cơ sở | R/tháng stress | Trung vị stress | Win ròng stress | Tháng dương stress | 2025 stress | 2026 stress | Ngày ≥3 stress | Sàn vi phạm stress |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| H01 | swing/direct/sweeptham khảo/TP2,25R | -5.472 | -10.154 | -9.523 | 26.41% | 0/21 | -10.677 | -9.456 | 21.79% | 2 |
| H02 | swing/direct/sweeptham khảo/TPnâng 4R | -4.396 | -8.594 | -9.656 | 19.13% | 1/21 | -10.161 | -6.506 | 20.04% | 2 |
| H03 | swing/direct/sweepbắt buộc/TP2,25R | -3.033 | -7.950 | -9.489 | 26.40% | 1/21 | -9.863 | -5.400 | 25.05% | 1 |
| H04 | swing/direct/sweepbắt buộc/TPnâng 4R | -3.410 | -7.590 | -9.577 | 19.47% | 1/21 | -10.284 | -3.997 | 26.14% | 1 |
| H05 | swing/retest/sweeptham khảo/TP2,25R | -2.009 | -7.626 | -9.465 | 27.06% | 2/21 | -8.068 | -7.037 | 45.75% | 0 |
| H06 | swing/retest/sweeptham khảo/TPnâng 4R | +0.339 | -7.226 | -9.298 | 20.88% | 3/21 | -6.283 | -8.485 | 45.53% | 0 |
| H07 | swing/retest/sweepbắt buộc/TP2,25R | -2.342 | -7.383 | -9.403 | 26.35% | 3/21 | -7.031 | -7.853 | 40.31% | 0 |
| H08 | swing/retest/sweepbắt buộc/TPnâng 4R | -0.715 | -6.209 | -9.250 | 20.48% | 4/21 | -5.414 | -7.269 | 40.52% | 1 |
| H09 | CISD mới/direct/sweeptham khảo/TP2,25R | +1.755 | -6.132 | -9.552 | 28.59% | 2/21 | -4.598 | -8.179 | 25.49% | 0 |
| H10 | CISD mới/direct/sweeptham khảo/TPnâng 4R | -0.669 | -4.382 | -9.639 | 21.35% | 2/21 | -1.226 | -8.591 | 23.31% | 1 |
| H11 | CISD mới/direct/sweepbắt buộc/TP2,25R | +1.321 | -6.323 | -9.618 | 27.80% | 2/21 | -5.388 | -7.570 | 28.32% | 0 |
| H12 | CISD mới/direct/sweepbắt buộc/TPnâng 4R | +1.945 | -5.677 | -9.618 | 21.20% | 2/21 | -5.220 | -6.285 | 27.02% | 1 |
| H13 | CISD mới/retest/sweeptham khảo/TP2,25R | -1.149 | -6.615 | -9.452 | 27.71% | 3/21 | -6.115 | -7.282 | 43.14% | 1 |
| H14 | CISD mới/retest/sweeptham khảo/TPnâng 4R | -1.924 | -5.940 | -9.345 | 21.23% | 2/21 | -3.620 | -9.034 | 39.43% | 0 |
| H15 | CISD mới/retest/sweepbắt buộc/TP2,25R | -1.428 | -6.282 | -9.375 | 26.90% | 3/21 | -6.823 | -5.561 | 37.91% | 0 |
| H16 | CISD mới/retest/sweepbắt buộc/TPnâng 4R | -1.472 | -6.007 | -9.593 | 20.52% | 3/21 | -4.445 | -8.091 | 32.68% | 1 |

Không có đường trung bình >6R/tháng: 0. Tỷ lệ ngày ≥3 entry cao nhất 59.26%. Giữ nguyên 1,682 lượt lỗ vượt budget và 21 chu kỳ thủng sàn. Planned-risk violations 0.


Mỗi tháng reset$10000, sàn$9000 gồm floating; 1Rtháng=$100.
21 tháng đầy đủ:12tháng2025/9tháng2026; tháng10/2026chưa đủ giữ riêng.
Balance có tiền chốt; equity thêm floating. Ngày/tháng không lệnh và lệnh cuối
tháng mở vẫn giữ; không cộng lợi nhuận các profile với nhau.

## Báo cáo

- Tóm tắt: http://127.0.0.1:8765/runs/h1-cisd-monthly/results.html
- Từng trade/tháng: http://127.0.0.1:8765/runs/h1-cisd-monthly/report.html
- `monthly-money-averages.csv`: trung bình số lệnh, profit USD, balance/equity cuối tháng.
- `all-months-money.csv`: từng tháng của mọi bộ, bao gồm tháng chưa đầy đủ.
- Từng account CSV: entry/SL/TP, lý do, profit/outcome và tháng.

## Kiểm chứng và giới hạn

8 tests mới RED→GREEN;9targetedtests/929fullsuite đạt; scopedfivefilesRuff/format đạt.
Independent H1 timeline khớp10887snapshots/5772decisions, mọi closure/ATR/run/region;
8 nguồn M5/16 fullprefix/37285regionalchildren đạt. Post-primary logical source
payloads khớp toàn bộ pre-primary nguồn đã review. Shared M5/account code giữ hash.
Public/raw/CSV money đối soát toàn32account; UI/HTTP/summary/USD exports kiểm tra.
Audits độc lập toàn account, lifecycle/book/margin/quality/parity và publication
ghi phạm vi cụ thể trong artifact; softwarePASS không là strategyPASS.

Chẩn đoán H1 cũ trước nghiên cứu không cho thấy stale-age là nguyên nhân nhất quán
hai năm; không fit ngưỡng tuổi nhằm bỏ lệnh thua. Lịch sử đã tái dùng, chưa holdout.
Không tối ưu bắt chước2022OHLC cũ đáng ngờ. Recent đối chiếu M1 cùngprovider, giữ
40M5/958H1missing-minute flags; không chứng nhận markettruth độc lập.
Spreadfloor1,52/stress+2spread/+1slippage mỗi fill,commission0,swap/margin dùng proxy
chưa xác minh live. Gap/financing vượt risk giữ nguyên; OHLCequitybounds khôngtickpath.

Nguồn CISD archived LuxAlgoHTML/text/hash được reread; các threshold H1 là proxy
khai báo, không là performance claim của nguồn giáo dục. Mục tiêu vẫn ACTIVE/unmet;
không chọn một bộ đứng đầu hoặc thua ít khi chưa đáp ứng yêu cầu.
