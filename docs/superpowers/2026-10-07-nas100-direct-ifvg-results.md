# Kết quả IFVG trực tiếp cho daytrade

Chưa tìm được phương pháp đạt đủ yêu cầu. Trong 360 cấu hình và 3 đối chứng,
120 cấu hình đạt trung bình 1–2 lệnh/ngày ở cả hai mức chi phí. Tất cả 360
cấu hình chính có floating drawdown stress vượt 10%; thấp nhất cũng 18,02%.
Không chọn cấu hình nào để giao dịch tài khoản quỹ.

Yêu cầu giữ nguyên: trung bình 1–2 lệnh mỗi ngày thị trường, chấp nhận ngày
không có setup; ít nhất 3R ròng/tháng, mong muốn 5R; risk 1% sau ngân sách
chi phí và lot làm tròn xuống; floating drawdown tài khoản ≤10%.

## Phương pháp có R stress cao nhất

ID `c05997c1e20dec35922aa391`: IFVG trực tiếp, thân nến đảo chiều theo hướng
giao dịch ≥1 ATR; entry NY 09:30–16:00, không lọc H1; stop cấu trúc gốc;
TP5R, stop bù chi phí sau nến đóng +0,5R, trailing 7 nến sau +1R với đệm
0,05R. Vào mở nến M5 tiếp theo, tối đa một vị thế, đóng hết 16:00 New York.

| Chi phí | Lệnh | Trung bình/ngày | R ròng toàn kỳ | R/tháng | Floating DD |
| --- | ---: | ---: | ---: | ---: | ---: |
| Spread lịch sử | 1.418 | 1,0967 | +364,58R | +6,076R | 17,21% |
| Stress | 1.432 | 1,1075 | +185,76R | +3,096R | 24,45% |

Cả hai dòng có ba kết quả chưa chắc chắn và ba lần vượt chi phí dự phòng.
Đây là hiệu suất chẩn đoán, chưa đủ điều kiện chấp nhận. Không bỏ các lệnh
chưa chắc chắn sau khi biết kết quả. Một cấu hình duy nhất đủ tần suất và
R/tháng ở cả hai chi phí, nhưng thất bại drawdown/chất lượng dữ liệu.

Stress: spread lịch sử cộng 2 điểm giá, slippage bất lợi 1 điểm mỗi lần khớp,
commission giả định 0. Margin 4%, thông số hợp đồng/swap hiện tại và
khớp lệnh từ nến OHLC/spread là proxy.

R chưa đều: stress năm 2022 +118,08R, năm 2023 +17,28R, năm 2024 +2,70R,
năm 2025 +5,83R, phần năm 2026 +5,82R. Phần năm 2021 +36,05R.
Chỉ 57,14% trong 21 quý lịch có R dương; quý đầu/cuối là một phần quý.
Chuỗi 20 lệnh xấu nhất −10,865R. R/tháng trung bình không phải thu nhập
đều mỗi tháng và không đồng nhất với phần trăm lãi tài khoản.

## Nguồn, thiết kế và tính nhân quả

Cache `data/processed/nas100-five-year.sqlite`, SHA256
`f828075dbb66584aa793c00d805988ddef4fbb0c44e43c58182745f202ade484`.
Khoảng UTC 2021-10-06 17:20 đến 2026-10-06 17:20, 60 tháng.
12.253 IFVG observations gốc trong khoảng nghiên cứu; không bắt buộc
Sweep/MSS như nhánh thưa lệnh. Đây là luồng cơ hội độc lập với trạng thái
vị thế tài khoản; chưa chứng minh khớp hoàn toàn vòng đời Pine hoặc feed.

Grid: 5 bộ lọc thân/zone ×3 giờ NY cash/06–16/02–16 ×3 H1
mọi/cùng hướng/không ngược ×2 stop gốc/biên zone +0,1ATR ×4 cách thoát
TP gốc/TP2BE/TP3BE/TP5 trailing7 =360. Thêm 3 đối chứng không lọc/H1any/
stop gốc/TP5 trailing7. Đối chứng khớp execution signatures với cấu hình
không lọc tương ứng ở cả hai chi phí, không phải bằng chứng độc lập mới.

Annotation chỉ dùng nến M5/H1 đã đóng. ATR cần đủ 14 true ranges; H1
cần warmup 100 nến và freshness theo reducer hiện tại. Giữ nguyên ID,
entry/SL/TP/zone gốc. Prefix 1 năm có 1.922 annotation khớp chính xác
với các annotation tương ứng trong toàn kỳ.

Mẫu số 1.293 ngày có nến cash NAS100, gồm cả 349 ngày không có lệnh
của đường stress đứng đầu. Hai ngày biên chỉ có một phần phiên;
lịch ngày mở là quan sát dữ liệu, chưa đối chiếu lịch nghỉ lễ chính thức.
Không lấy riêng ngày có lệnh để tăng tần suất. Mỗi dòng là tài khoản
thay thế, không cộng số lệnh/R giữa các dòng hoặc hai chi phí.

## Artifact và cách chạy lại

```powershell
.venv\Scripts\python.exe scripts/run_direct_ifvg_daytrade_search.py
.venv\Scripts\python.exe scripts/build_direct_ifvg_report.py
```

Báo cáo `reports/nas100/direct-ifvg-daytrade/report.html`, dashboard
`direct-ifvg-daytrade`. Khai báo/hashes lưu trước mô phỏng trong
`search_space.json`. Các file `causality_audit.json`, `annotated_setups.json`,
`features.json`, `feature_availability.json`, `signal_decisions.json`,
`execution_decisions.json`, `scoreboard.json`, `controls.json`,
`shortlist.json`, `shortlist_trades.json`, `goal_review.json` giữ bằng chứng.
Shortlist có 9 đường khác nhau, 44.207 lệnh tính riêng từng tài khoản/chi phí.

Cache annotation kiểm tra nguồn và implementation hash trước khi dùng lại.
Nếu thay code được hash, lưu cache cũ sang tên khác và tạo lại annotation;
không đổi nhãn hash trên cache cũ. Lần chạy xác nhận sau sửa format cho kết quả
giống lần chạy đầu; hai lượt không được tính là bằng chứng độc lập.

Không chạy thêm bootstrap drawdown cho các đường đã thất bại mục tiêu.
GPT-6.1 Sol đã kiểm tra độc lập toàn bộ 12.253 annotation, prefix 1.922,
726 tài khoản theo chi phí, 128.224 execution decisions, 45 nhóm membership,
44.207 lệnh shortlist và số liệu báo cáo: không còn lỗi Important/Critical.
Suite: 208 tests passed; Ruff clean. Browser Edge desktop 1440px và mobile
390px: 5 bảng, 1 trace, 18 link mở được, không có lỗi trang hoặc tràn ngang.
Toàn bộ lịch sử đã được xem nhiều lần; chưa có validation độc lập hoặc
bảo đảm drawdown tương lai. Goal vẫn active; tiếp tục stop/quản lý thoát
trên nguồn IFVG đủ cơ hội, giữ nguyên risk và cả ba mục tiêu.
