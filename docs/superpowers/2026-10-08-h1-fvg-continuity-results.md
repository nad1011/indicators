# H1 giữ vùng: IFVG và order block

Đã chạy 6 bộ, 12 đường chi phí, 264 tài khoản tháng; 5,456 lượt entry qua các bộ có thể trùng cơ hội. Mục tiêu mới: trung bình >4R/tháng, trung vị không âm, khoảng 50 lệnh/tháng; giữ risk dự kiến 1% và sàn 90%.

So sánh H1 reset mỗi FVG mới với H1 giữ vùng đã respect khi FVG mới cùng chiều đang chờ xác nhận. Vùng cũ giữ mép bảo vệ và tuổi tối đa 24 giờ; vùng mới chỉ thay sau lần hồi đầu đóng giữ vùng. Đóng phá mép xa, hết tuổi, FVG ngược đủ điều kiện hoặc gap chưa nhận diện hủy hướng; không phục hồi vùng cũ. M5 so sánh IFVG, order block near reclaim và kết hợp ưu tiên IFVG theo mỗi hướng/thời điểm. Sweep pivot hoặc PDH/PDL trong 12 M5 bars là bắt buộc; PDH/PDL dùng extrema quan sát của ngày kết thúc 17h New York đã hoàn tất. Entry open M5 kế tiếp; SL ngoài union vùng IFVG hoặc block/sweep/nguồn displacement, buffer 0,05 ATR/tick. TP toàn bộ 2,25R trước phí. BE sau nến trước riêng đã đóng >1R rồi liquidity rejection. Không partial, trailing hay thoát theo thời gian.

| Bộ | Phương pháp | R/tháng cơ sở | R/tháng stress | Trung vị stress | Lệnh/tháng stress | Win ròng stress | Tháng dương stress | Độ rộng 25%–75% stress (R) | Thủng sàn stress |
|---|---|---|---|---|---|---|---|---|---|
| C01 | reset_ifvg_external / TP2.25R | +3.07 | +1.17 | +3.10 | 21.5 | 34.4% | 12/21 | 8.49 | 1 |
| C02 | reset_ob_external / TP2.25R | +1.27 | +0.64 | -0.33 | 5.2 | 35.5% | 8/21 | 5.30 | 0 |
| C03 | reset_combined / TP2.25R | +2.92 | +0.80 | +1.55 | 24.1 | 33.9% | 11/21 | 7.91 | 0 |
| C04 | continuity_ifvg_external / TP2.25R | +4.93 | +2.12 | +1.64 | 34.1 | 33.8% | 12/21 | 12.15 | 1 |
| C05 | continuity_ob_external / TP2.25R | +2.46 | +1.18 | +0.36 | 8.8 | 36.8% | 12/21 | 5.32 | 0 |
| C06 | continuity_combined / TP2.25R | +5.75 | +2.39 | +2.31 | 37.0 | 34.5% | 12/21 | 12.99 | 0 |

Mỗi tháng reset 10.000 USD, sàn floating equity 9.000 USD. Profit tháng gồm floating; balance giữ riêng. 21 tháng đủ: 12 tháng 2025 và 9 tháng 2026; tháng 10/2026 tới 06/10 giữ riêng. 40–60 lệnh chỉ là khoảng tham khảo quanh 50, không phải ngưỡng chính xác người dùng đặt. Spread cơ sở có sàn 1,52 điểm; stress thêm 2 điểm spread và 1 điểm slippage mỗi fill; phí giữ lệnh/margin theo mô hình. Giữ mọi gap/financing vượt risk, tháng thủng sàn và cờ thiếu phút 40 M5/958 H1. Dữ liệu recent đối chiếu M1 cùng nhà cung cấp, chưa chứng nhận độc lập về giá; lịch sử đã tái dùng, chưa có holdout mới. Không dùng 2022 làm chuẩn. Giải thích win/loss theo diễn biến quan sát, không khẳng định nguyên nhân thị trường.

Report: http://127.0.0.1:8765/runs/h1-fvg-continuity-monthly/results.html
