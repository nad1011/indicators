# H1 CISD với liquidity reclaim M5: kết quả 2025–2026

Giả thuyết: entry sau sweep/reclaim có thể cải thiện entry phá delivery-open M5.
So sánh cùng scanner liquidity reclaim dưới hướng swing hoặc CISD H1 đã đóng.
16 cấu hình,32 paths,704 chu kỳ; 26,229 entry qua các bộ,
26,179 đóng và 50 còn mở.
Các cấu hình dùng lại nhiều cơ hội; không cộng lợi nhuận hay gọi là mẫu độc lập.

## Rule

M5 quét pivot width2 đã biết trước open/age≤72 nến hoặc high/low12nến trước,
đóng ≥1tick về trong; cùng hướng H1 và close ở nửa favorable của nến quét.
Entry khi reclaim đóng hoặc chờ ≤6nến có displacement≥0,5priorATR phá extreme
nến sweep. Khớp openM5 tiếp; SL ngoài toàn nến sweep+.05ATR/tick, không ép lỗ đủ1%.
H1 dùng nguyên completed swing hoặc CISD đã kiểm chứng; không tune năm/outcome.
FullTP2,25R gross; earned4R cần quoted confirmation close>1R+supportingbreakout.
BE sau separateearlierquotedclose>1R rồi liquidity rejection. Không partial/trailing/timeexit.
Reset$10000/tháng, floor floating$9000; risk1%entryequity gồm fillfees/lotsrounddown;
control/max3 giữ nguyên. Monthend mark, không fakeexit/carry sang account độc lập.

## Kết quả

| Bộ | H1/level/confirmation/TP | R/tháng cơ sở | R/tháng stress | Trung vị stress | Win ròng stress | Tháng dương stress | 2025 stress | 2026 stress | Ngày≥3 stress | Thủng sàn stress |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| T01 | swing/pivot/reclaim/TP2,25R | -2.093 | -6.953 | -9.424 | 23.87% | 3/21 | -7.988 | -5.574 | 24.62% | 1 |
| T02 | swing/pivot/reclaim/TPnâng 4R | -1.539 | -6.744 | -9.454 | 18.36% | 4/21 | -6.716 | -6.781 | 21.57% | 0 |
| T03 | swing/pivot/breakout/TP2,25R | +0.195 | -2.207 | -4.959 | 29.20% | 8/21 | -1.456 | -3.208 | 10.24% | 0 |
| T04 | swing/pivot/breakout/TPnâng 4R | -1.130 | -2.299 | -3.394 | 23.05% | 6/21 | -1.447 | -3.436 | 9.15% | 0 |
| T05 | swing/range/reclaim/TP2,25R | -6.034 | -9.173 | -9.499 | 24.10% | 0/21 | -9.498 | -8.741 | 27.89% | 0 |
| T06 | swing/range/reclaim/TPnâng 4R | -5.424 | -9.275 | -9.572 | 18.86% | 0/21 | -9.037 | -9.592 | 26.36% | 0 |
| T07 | swing/range/breakout/TP2,25R | -1.717 | -5.980 | -9.337 | 26.51% | 4/21 | -6.969 | -4.662 | 40.52% | 0 |
| T08 | swing/range/breakout/TPnâng 4R | -0.495 | -4.901 | -9.587 | 20.85% | 4/21 | -6.703 | -2.498 | 38.34% | 2 |
| T09 | CISD mới/pivot/reclaim/TP2,25R | -2.463 | -8.139 | -9.419 | 23.65% | 1/21 | -8.179 | -8.085 | 23.97% | 1 |
| T10 | CISD mới/pivot/reclaim/TPnâng 4R | -1.965 | -7.614 | -9.438 | 17.97% | 2/21 | -7.596 | -7.639 | 24.18% | 1 |
| T11 | CISD mới/pivot/breakout/TP2,25R | -0.031 | -1.620 | -2.163 | 29.08% | 6/21 | -1.338 | -1.996 | 7.63% | 0 |
| T12 | CISD mới/pivot/breakout/TPnâng 4R | -1.038 | -2.633 | -4.344 | 21.24% | 8/21 | -3.524 | -1.444 | 6.97% | 0 |
| T13 | CISD mới/range/reclaim/TP2,25R | -5.708 | -9.396 | -9.385 | 24.90% | 0/21 | -9.237 | -9.609 | 34.20% | 0 |
| T14 | CISD mới/range/reclaim/TPnâng 4R | -5.151 | -9.547 | -9.527 | 19.59% | 0/21 | -9.563 | -9.526 | 33.77% | 0 |
| T15 | CISD mới/range/breakout/TP2,25R | -1.493 | -5.409 | -9.399 | 26.30% | 3/21 | -5.554 | -5.216 | 33.55% | 1 |
| T16 | CISD mới/range/breakout/TPnâng 4R | -1.578 | -4.405 | -9.230 | 20.40% | 4/21 | -4.385 | -4.432 | 33.77% | 0 |

Số paths trung bình>6R/tháng: 0; ngày≥3actualentries cao nhất
51.85%. Giữ 862
lossbudgetovershoots và 10 floorcycles; plannedriskviolations
0. Không suy luận nguồn gần8setup/ngày là actualentry gần8.

21 tháng đầy đủ:12 tháng2025/9 tháng2026; tháng10/2026 giữ riêng. Equity có floating,
balance có realizedprofit; cảzero days/months/open positions giữ. 1Rtháng=$100.

## Báo cáo và giới hạn

- http://127.0.0.1:8765/runs/h1-cisd-liquidity-monthly/results.html
- http://127.0.0.1:8765/runs/h1-cisd-liquidity-monthly/report.html
- monthly-money-averages.csv: số lệnh/profitUSD/balance/equity trung bình tháng.
- all-months-money.csv: toàn704tháng/account, cảpartial/open/floor.
- Từng account CSV/JSON: mọientry/SL/TP/lýdo/profit/outcome/management/quality.

Hai test mới RED→GREEN;47targetedtests/931fullsuitePASS13.55s;3scopedRuffformatPASS.
Source8streams/16allfieldprefix/13347regionalchildren; nguồn giữ nguyên và primary
nạp đúng dataclass từ gzip đã review, không tái sinh container. Account/software
review được ghi phạm vi riêng; PASS phép tính không chứng minh lợi thế giao dịch.

Recent cache đối chiếu M1 cùngprovider, giữ40M5/958H1missing-minute flags; không
independentmarkettruth/tickpath. Không tối ưu theo kết quả2022đángngờ. History tái
dùng, chưa holdout. ArchivedFXOpenconcept đọc lại/hashchecked, không là performanceclaim.
Chi phí historicalspreadfloor1,52/stress+2spread/+1slippage/fill,commission0,swap/margin
proxy lịch sử. Read-onlyMT5 hiện tại xác nhận28NAS100fillscommission0 và swap tương
ứng3,575/3,438pricepoints, nhưng không xác minh phí/slippage/marginhistorical. Không
đổi costgrid từ quan sát này. Gap/financinglossovershoots/floorfailures vẫn giữ.

Goal winrate/profitđều vẫn active/unmet; không chọn sparse hoặc leastlosingmethod.
