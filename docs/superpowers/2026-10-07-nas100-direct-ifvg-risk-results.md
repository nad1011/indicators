# IFVG daytrade: stop và cách thoát

Chưa có phương pháp đạt đủ yêu cầu. Đợt này chạy 420 cấu hình khác nhau;
207 cấu hình đủ trung bình 1–2 lệnh/ngày ở cả hai chi phí. Tất cả 420 có
floating drawdown stress vượt 10%, nên không chọn để giao dịch tài khoản quỹ.

Risk giữ 1% sau ngân sách chi phí, lot làm tròn xuống. Yêu cầu còn gồm
ít nhất 3R ròng/tháng, mong muốn 5R, và chất lượng dữ liệu/financing đủ tin cậy.

## So sánh trên cùng nguồn IFVG

Ba dòng cùng thân nến đảo chiều ≥1 ATR, NY 09:30–16, H1 mọi hướng,
TP5R, BE bù chi phí sau nến đóng +0,5R, trailing 7 nến sau +1R với đệm
0,05R. Chỉ thay khoảng stop ban đầu. Entry mở nến M5 tiếp theo, tối đa
một vị thế, đóng hết16NY. Số lệnh giảm do giữ vị thế lâu hơn/chồng lấn.

| Stop | Lệnh stress | Trung bình/ngày | R/tháng stress | Floating DD | Kết luận |
| --- | ---: | ---: | ---: | ---: | --- |
| Gốc ×1 | 1.432 | 1,1075 | +3,096R | 24,45% | Drawdown quá cao |
| Gốc ×1,5 | 1.299 | 1,0046 | +2,865R | 13,79% | Thiếu R, drawdown quá cao |
| Gốc ×2 | 1.216 | 0,9404 | +1,980R | 16,30% | Thiếu lệnh/R, drawdown quá cao |

Stop ×1,5 là DD stress thấp nhất trong toàn bộ grid. ID
`6f06cc15ee1fab5df9bd82e9`: +171,874430R trong60 tháng, DD13,792155%,
5 kết quả chưa chắc chắn/5 vượt chi phí dự phòng. Spread lịch sử:
1.316 lệnh/+288,662928R/4,811049R mỗi tháng/DD13,216508%, cũng có
5 kết quả chưa chắc chắn/5 vượt dự phòng. Đây là chẩn đoán, chưa đủ chấp nhận.

R có đều hơn nhưng còn yếu gần đây: năm2022 +92,34R;2023 +15,80R;
2024 +11,80R;2025 +12,89R; phần2026 +12,96R. Phần2021 +26,08R.
85,71% của21 quý lịch có R dương, quý đầu/cuối chỉ một phần;
chuỗi20 lệnh xấu nhất −9,345R. Trung bình toàn kỳ không phải mức kiếm
đều mỗi tháng; gần đây chưa đạt3R/tháng.

## Các kiến trúc đã kiểm tra

3 bộ lọc thân none/≥0,5ATR/≥1ATR ×2 giờ NYcash/06–16 ×7 stop
×10 cách thoát =420 cấu hình. Stop: cấu trúc gốc×1/1,5/2;
ATR đóng×0,75/1/1,5/2. Thoát: TP2/TP3 khôngBE hoặc BE+0,5/+1R;
TP5/BE0,5/trailing3 hoặc7; TP3/BE0,5/tối đa1 hoặc2h.

Hai fingerprint controls tham chiếu hai tài khoản có sẵn trong grid,
không phải hai cấu hình độc lập mới. Cả hai khớp kết quả đợt IFVG trực tiếp
ở cả hai chi phí. Kết quả stress cao nhất +185,760220R/3,096Rtháng/
DD24,446231% là đối chứng cũ tái lập, không phải cải thiện mới.
Chỉ một cấu hình đủ cả monthly/frequency ở hai chi phí, nhưng thất bại DD/data.
387 cấu hình stress có exposure chưa chắc chắn;373 vượt dự phòng.

Spread lịch sử và stress+2 điểm giá spread/+1 điểm slippage mỗi lần khớp,
commission0. Margin4%, economics/swap hiện tại và OHLC/spread là proxy.
Không thay nguyên tắc 1% risk để đạt drawdown, không bỏ lệnh xấu/uncertain.

## Nguồn và artifact

Giữ nguồn NAS100 năm năm và12.253 annotation của đợt trước. Kiểm tra39
file hashes của nguồn annotation và40 hashes implementation hiện tại;
cache key, snapshots và closed features khớp. Tần suất dùng1.293 ngày quan sát
gồm ngày0lệnh, hai ngày biên chỉ một phần phiên; chưa xác minh lịch nghỉ lễ.
H1/ATR từ nến đã đóng; stop mới chỉ tác động nến tiếp theo. Không khẳng định
khớp hoàn toàn vòng đời vị thế Pine hoặc feed khác.

```powershell
.venv\Scripts\python.exe scripts/run_direct_ifvg_risk_search.py
.venv\Scripts\python.exe scripts/build_direct_ifvg_risk_report.py
```

Dashboard `direct-ifvg-risk-architecture`; báo cáo
`reports/nas100/direct-ifvg-risk-architecture/report.html`.
Khai báo hashes trước kết quả trong `search_space.json`;6 nhóm memberships
trong `signal_decisions.json`; đầy đủ permission/executable/rejection reason
theo opportunity/stop/policy/cost trong `execution_decisions.jsonl`.
`scoreboard.json`, `controls.json`, `eligible_stability.json`, `shortlist.json`,
`shortlist_trades.json`, `goal_review.json` giữ số liệu; shortlist7 đường khác
nhau với32.262 lệnh theo riêng từng tài khoản/chi phí.

Đã chạy lại sau sửa chống trùng ID ở danh sách review; board giống lượt đầu.
Hai lượt không phải bằng chứng độc lập mới. Browser Edge desktop1440px/mobile390px:
5 bảng/14links, không tràn ngang/lỗi trang. Suite208tests passed;Ruff clean.
GPT-6.1 Sol kiểm tra độc lập toàn bộ420 cấu hình/840 tài khoản theo chi phí,
803.740 execution decisions,6 memberships,32.262 lệnh shortlist cùng risk budget,
tần suất/stability/ID,40hashes hiện tại và39hashes nguồn. Số liệu báo cáo và
record khớp; không còn lỗi Important/Critical. Hai reference controls khớp
kết quả gốc, không được đếm thành cấu hình mới.
Không chạy thêm cost/delay/bootstrap cho các thiết kế đã thất bại mục tiêu.

Lịch sử đã xem nhiều lần, chưa là validation độc lập. Goal vẫn active;
không có cấu hình nào được chọn hoặc triển khai.
