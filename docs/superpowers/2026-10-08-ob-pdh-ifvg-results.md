# Order block, PDH/PDL và IFVG

Đã chạy 8 bộ, 16 đường chi phí, 352 tài khoản tháng; 13,220 bản ghi entry qua các bộ. Không cộng mẫu hoặc profit giữa các bộ có chung cơ hội. Có 0 đường đạt trung bình >6R/tháng; tỷ lệ ngày có ít nhất 3 entry cao nhất 50.8%.

So sánh 8 bộ: mỗi bối cảnh H1 FVG fresh/respected có IFVG pivot-required đối chứng; IFVG pivot hoặc PDH/PDL; order block near reclaim có sweep; và union IFVG/order block, một signal mỗi hướng/thời điểm, ưu tiên IFVG. PDH/PDL lấy high/low M5 quan sát của ngày kết thúc 17h New York đã hoàn tất; wick quét ít nhất tick rồi close trở lại mức. Mức giữ qua gap, mức đã quét không phục hồi, hết hạn 96h hoặc thay thế khi công bố ngày mới. Recent sweeps/pivots reset khi gap. Order block là nến ngược trước body displacement >=0,5 ATR trước nến và phá range 6 bars; chờ hồi giữ mép near trong 12 M5 bars. Sweep pivot hoặc PDH/PDL trong 12 bars là bắt buộc. Entry open M5 kế tiếp, SL ngoài union IFVG hoặc block/sweep/displacement origin, buffer 0,05 ATR/tick. Reset 10.000 USD/tháng, sàn floating equity 9.000, risk dự kiến 1% equity gồm chi phí SL. TP toàn bộ 2,25R trước phí; BE sau nến trước đã đóng >1R rồi liquidity rejection. Max3 vị thế admission control, không partial/trailing/time exit/month carry. Các bộ cùng cơ hội không là mẫu độc lập.

| Bộ | Phương pháp | R/tháng cơ sở | R/tháng stress | Trung vị stress | Win ròng stress | Tháng dương stress | 2025 stress | 2026 stress | Ngày ≥3 stress | Thủng sàn stress |
|---|---|---|---|---|---|---|---|---|---|---|
| P01 | fresh_ifvg_pivot / TP2.25R | +2.65 | -4.31 | -9.43 | 29.6% | 4/21 | -0.96 | -8.78 | 42.5% | 1 |
| P02 | fresh_ifvg_external / TP2.25R | +2.77 | -4.27 | -9.43 | 29.6% | 4/21 | -0.88 | -8.78 | 42.5% | 1 |
| P03 | fresh_ob_external / TP2.25R | +1.44 | -3.12 | -2.96 | 27.7% | 6/21 | -2.99 | -3.29 | 16.8% | 0 |
| P04 | fresh_combined / TP2.25R | +3.58 | -4.98 | -9.37 | 28.8% | 2/21 | -3.69 | -6.70 | 39.9% | 1 |
| P05 | respected_ifvg_pivot / TP2.25R | +3.07 | +1.06 | +3.10 | 34.2% | 12/21 | +1.22 | +0.85 | 16.1% | 1 |
| P06 | respected_ifvg_external / TP2.25R | +3.07 | +1.17 | +3.10 | 34.4% | 12/21 | +1.41 | +0.85 | 16.1% | 1 |
| P07 | respected_ob_external / TP2.25R | +1.27 | +0.64 | -0.33 | 35.5% | 8/21 | -0.08 | +1.60 | 1.3% | 0 |
| P08 | respected_combined / TP2.25R | +2.92 | +0.80 | +1.55 | 33.9% | 11/21 | +0.50 | +1.19 | 19.0% | 0 |

21 tháng đầy đủ: 12 tháng 2025, 9 tháng 2026; tháng 10/2026 chỉ tới 06/10 được giữ riêng. Profit gồm floating; balance là vốn sau lãi/lỗ đã thực hiện. Dữ liệu đối chiếu M1 cùng nhà cung cấp, giữ 40 M5/958 H1 thiếu phút. Lịch sử đã dùng để nghiên cứu, chưa có holdout. Phí/slippage/swap lịch sử còn là mô hình. Các khoản gap/financing vượt risk và thủng sàn được giữ nguyên. Kết quả 2022 có lỗi dữ liệu nên không dùng làm chuẩn. Win/loss giải thích diễn biến đã quan sát, không khẳng định nguyên nhân thị trường đã được chứng minh.

Mục tiêu chưa đạt. Không khuyến nghị bộ ít thua hoặc ít lệnh.

Report: http://127.0.0.1:8765/runs/ob-pdh-ifvg-monthly/results.html
