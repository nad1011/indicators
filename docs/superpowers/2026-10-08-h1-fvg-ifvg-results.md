# IFVG M5 theo bối cảnh FVG H1

Đã chạy 8 bộ, 16 đường chi phí, 352 tài khoản tháng; 11,385 bản ghi entry qua các bộ. Không cộng mẫu hoặc profit giữa các bộ có chung cơ hội. Có 0 đường đạt trung bình >6R/tháng; tỷ lệ ngày có ít nhất 3 entry cao nhất 50.5%.

IFVG M5 đảo vùng cùng hướng FVG H1 đã đóng; so sánh entry sau đảo vùng đầu tiên hoặc chờ hồi xác nhận trong 3 nến M5. So sánh H1 kích hoạt ngay khi FVG mới hình thành, hoặc sau lần hồi đầu đóng giữ vùng. FVG H1 có thân nến giữa ít nhất 0,5 ATR biết trước nến; hủy khi đóng qua mép xa hoặc tuổi trên 24 giờ. Entry open M5 tiếp theo; SL ngoài union vùng IFVG/sweep/nguồn displacement M5 đã biết, buffer 0,05 ATR/tick. Reset 10.000 USD/tháng, sàn floating equity 9.000 USD, risk dự kiến 1% equity gồm chi phí SL. TP toàn bộ 2,25R trước phí. BE sau một nến trước đã đóng trên 1R rồi quét/reject liquidity. Giữ max3 vị thế; không chốt một phần, trailing, ép thoát theo thời gian hoặc chuyển lệnh sang tháng mới.

| Bộ | Phương pháp | R/tháng cơ sở | R/tháng stress | Trung vị stress | Win ròng stress | Tháng dương stress | 2025 stress | 2026 stress | Ngày ≥3 stress | Thủng sàn stress |
|---|---|---|---|---|---|---|---|---|---|---|
| I01 | fresh_inversion_advisory / TP2.25R | +0.31 | -8.22 | -9.42 | 27.8% | 2/21 | -8.16 | -8.30 | 39.7% | 0 |
| I02 | fresh_inversion_required / TP2.25R | +2.65 | -4.31 | -9.43 | 29.6% | 4/21 | -0.96 | -8.78 | 42.5% | 1 |
| I03 | fresh_retest_advisory / TP2.25R | -0.48 | -3.25 | -8.34 | 27.5% | 7/21 | -2.86 | -3.77 | 24.6% | 0 |
| I04 | fresh_retest_required / TP2.25R | -0.56 | -2.43 | -7.56 | 28.1% | 9/21 | -2.14 | -2.80 | 14.4% | 0 |
| I05 | respected_inversion_advisory / TP2.25R | +3.79 | +0.53 | +0.15 | 33.0% | 12/21 | +0.82 | +0.14 | 18.3% | 1 |
| I06 | respected_inversion_required / TP2.25R | +3.07 | +1.06 | +3.10 | 34.2% | 12/21 | +1.22 | +0.85 | 16.1% | 1 |
| I07 | respected_retest_advisory / TP2.25R | +0.06 | -0.46 | -0.81 | 28.8% | 9/21 | -0.62 | -0.24 | 3.9% | 0 |
| I08 | respected_retest_required / TP2.25R | +0.33 | +0.09 | +0.12 | 31.8% | 11/21 | +0.19 | -0.06 | 1.5% | 0 |

21 tháng đầy đủ: 12 tháng 2025, 9 tháng 2026; tháng 10/2026 chỉ tới 06/10 được giữ riêng. Profit gồm floating; balance là vốn sau lãi/lỗ đã thực hiện. Dữ liệu đối chiếu M1 cùng nhà cung cấp, giữ 40 M5/958 H1 thiếu phút. Lịch sử đã dùng để nghiên cứu, chưa có holdout. Phí/slippage/swap lịch sử còn là mô hình. Các khoản gap/financing vượt risk và thủng sàn được giữ nguyên. Kết quả 2022 có lỗi dữ liệu nên không dùng làm chuẩn. Win/loss giải thích diễn biến đã quan sát, không khẳng định nguyên nhân thị trường đã được chứng minh.

Mục tiêu chưa đạt. Không khuyến nghị bộ ít thua hoặc ít lệnh.

Report: http://127.0.0.1:8765/runs/h1-fvg-ifvg-monthly/results.html
