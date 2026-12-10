# IFVG trực tiếp: lọc phí và biến động

Chưa có phương pháp đạt đủ yêu cầu. 864 cấu hình đã chạy trên nguồn IFVG trực tiếp;
490 cấu hình đạt trung bình 1–2 lệnh/ngày ở cả hai mức chi phí. Tất cả 864 có
floating drawdown stress vượt 10%. Không chọn cấu hình nào để giao dịch tài khoản quỹ.

Yêu cầu giữ nguyên: risk 1% sau ngân sách chi phí, lot làm tròn xuống; trung bình
1–2 lệnh/ngày thị trường, chấp nhận ngày không có setup; tối thiểu 3R ròng/tháng,
mong muốn 5R; floating drawdown tài khoản ≤10%. Phải đạt đồng thời ở hai chi phí.

## Ba kết quả chính

| Đường chẩn đoán | Lệnh stress | Trung bình/ngày | R/tháng | Floating DD |
| --- | ---: | ---: | ---: | ---: |
| R cao nhất: thân ≥1 ATR, TR12/TR72 ≥0,75, stop gốc | 1.400 | 1,082753 | +3,251162R | 24,612936% |
| DD thấp nhất: stop×2, ước tính phí≤0,1R, TR12/TR72 ≥1,25 | 631 | 0,488012 | +0,886637R | 11,392821% |
| DD thấp nhất trong nhóm đủ lệnh: stop×1,5 không lọc kinh tế | 1.299 | 1,004640 | +2,864574R | 13,792155% |

Đường đầu `6e6c59146aabf95933541315`: IFVG thân nến đảo chiều ≥1 ATR,
NY 09:30–16, H1 mọi hướng, stop gốc, TP5R/BE bù chi phí sau nến đóng +0,5R/
trailing7 sau +1R với đệm0,05R; thêm TR12/TR72 ≥0,75. Tổng stress +195,069715R,
ba kết quả chưa chắc chắn/ba lần vượt dự phòng. Spread lịch sử có 1.387 lệnh,
+370,463741R/6,174396R mỗi tháng/DD15,999223%, cũng ba kết quả chưa chắc chắn/breach.

Đường DD thấp nhất `eac0ab7896f58c18dfd5bd9f`: +53,198213R trong60 tháng,
một kết quả chưa chắc chắn/một breach; thiếu cả lệnh và R, DD vẫn cao hơn10%.
Đường DD thấp nhất khi vẫn đủ tần suất là đối chứng cũ được tái lập, không cải thiện mới.
Chỉ hai cấu hình đạt monthly và frequency ở cả hai chi phí; cả hai thất bại DD/data.

R cao nhất vẫn phụ thuộc năm2022: +118,10R. Năm2023 +16,01R,2024 +4,46R,
2025 +10,38R; phần2026 +9,88R, phần2021 +36,24R. Chỉ66,67% của21 quý lịch
có R dương; quý đầu/cuối chỉ một phần. R/tháng toàn kỳ không phải thu nhập đều
từng tháng, cũng không đồng nhất với phần trăm lãi tài khoản.

## Thiết kế và nguồn

24 bộ lọc: estimated friction R tối đa none/0,10/0,15/0,20/0,30/0,40 ×
volatility TR12/TR72 tối thiểu none/0,75/1/1,25. Thêm3 body filters none/≥0,5/≥1ATR
×2 cửa sổ NYcash/06–16 ×3 stop cấu trúc×1/1,5/2 ×2 exitTP3BE0,5/TP5bar7 =864.
36 no-economics fingerprint controls tham chiếu tài khoản có sẵn trong grid;
khớp đợt stop/exit ở cả hai chi phí, không phải36 cấu hình độc lập mới.

Features chỉ dùng spread nến đã đóng, bid mở nến entry, stop đã định trước,
ATR và72 true ranges đã đóng. Ước tính phí=(lagged spread+2spread+2×1slippage)
/signed bid-stop distance. Đây là proxy chọn lệnh, không dự báo actual spread,
commission hoặc financing. Không dùng opening high/low/close/spread hay outcome.

Wrapper mới từ chối các required economics filters khi72 true ranges có gap
chưa xác minh hoặc thiếu warmup/ATR/spread/entry liên tục/signed risk.
No-economics controls vẫn giữ tín hiệu gốc.36.759 snapshots theo stop,
36.222 available;429 unknown-gap contexts,66 entry không liên tục và42 signed
risk invalid. Snapshot được tính sau transformstop; không thay metadata nguồn.

Nguồn NAS1005năm giữ nguyên,12.253 annotated setups; source cache SHA256
`f828075dbb66584aa793c00d805988ddef4fbb0c44e43c58182745f202ade484`.
UTC2021-10-06 17:20 đến2026-10-06 17:20,60 tháng.39 hashes annotation và40 hashes
đợt stop/exit được kiểm tra;42 file hashes implementation hiện tại lưu trước outcome.
Exact snapshots/cachekey/closed body features khớp. Chưa có Pine/feed/lifecycle parity.

One position, next-open, flat16NY khi quote có sẵn,1%costbudget/rounddown/margin4%proxy.
Spread lịch sử và stress+2 điểm giá spread/+1slippage mỗi fill,commission0;
economics/swap hiện tại và OHLC/spread là proxy. Tần suất chia1.293 ngày cash quan sát,
gồm ngày0lệnh; hai ngày biên chỉ một phần phiên; lịch nghỉ chính thức chưa xác minh.

## Các khoảng giữ qua giờ đóng

Audit đường stop×1,5 trước đây (`6f06cc15ee1fab5df9bd82e9`) tái lập5 case:
07/04/2023,15/01/2024,28/11/2024,09/01/2025,27/11/2025. Cả NAS100/SP500 M5/H1
có gap đồng thời ở mỗi case, tổng20 stream gaps. Các ngày gần lịch nghỉ Mỹ,
nhưng exact historical CFD schedule của broker chưa xác minh.

Cả5 entry không có unresolved gap trong72 TR trước entry; guard lịch sử không
dự báo được các lần đóng cửa sau đó. Dự phòng financing ban đầu0 vì deadline cùng
ngày; quote tiếp theo sau deadline gây actual financing và uncertainty. Mô phỏng
đóng ở quote mở lại, không chứng minh flat16NY hoặc lỗ thực tế tối đa1%.

Không xóa lệnh sau khi biết outcome hoặc đóng giả ở bar cuối trước gap.
Một remedy đúng cần lịch broker riêng được công bố trước entry và quote thực hiện;
NYSE calendar chỉ có thể làm một bộ lọc riêng khai báo trước, không chứng minh giờ CFD.
Đợt này giữ nguyên calendar và tất cả gap-affected trades.

Đã kiểm tra [trang giờ/lịch NYSE](https://www.nyse.com/trade/hours-calendars)
và [The5ers asset specifications](https://the5ers.com/asset-specifications/) ngày07/10/2026.
NYSE hiện hiển thị2026–2028, không xác minh các case2023–2025. Trang The5ers nêu
thông số có thể đổi và cần kiểm tra platform; nguồn vừa đọc không cung cấp lịch CFD
lịch sử. URL thử `/holiday-schedule/` trả404. Snapshot/fetch logs dưới
`reports/nas100/session-calendar-research/`; không dùng trang hiện tại làm lịch quá khứ.

## Artifact và kiểm tra

```powershell
.venv\Scripts\python.exe scripts/run_direct_ifvg_economics_search.py
.venv\Scripts\python.exe scripts/audit_direct_ifvg_sessions.py
.venv\Scripts\python.exe scripts/build_direct_ifvg_economics_report.py
```

Dashboard `direct-ifvg-economics`; báo cáo
`reports/nas100/direct-ifvg-economics/report.html`.
Artifact: `search_space.json`, `economics_features.json`, `economics_decisions.json`,
`signal_decisions.json`, `execution_decisions.jsonl`, `scoreboard.json`, `controls.json`,
`eligible_stability.json`, `shortlist.json`, `shortlist_trades.json`, `goal_review.json`,
`source_session_review.json`.9 paths khác nhau/21.960 lệnh theo từng cost account;
không cộng các tài khoản thay thế.856 stress configs có uncertain exposure,
848 có financing reserve breaches.

TDD RED→GREEN cho transformed-stop economics, future opening intrabar invariance,
unknown72-gap context và required/unfiltered availability; fullsuite210passed, Ruffclean.
Edge desktop1440/mobile390:4tables/16links, không lỗi trang hoặc tràn ngang.
GPT-6.1 Sol independently matched864configs/1.728costaccounts,36.759snapshots,
413.352gate permissions,432memberships,68.892execution decisions và21.960fulltrades
với risk budgets/daily frequency/stability/IDs. Hai chuỗi hash và36 references khớp;
audit closure5cases/20gaps và report/docs đúng; không còn Important/Critical findings.

Không có fullcombinedpasser nên không chạy thêm cost/delay/bootstrap.
Toàn bộ lịch sử đã xem nhiều lần, chưa là validation độc lập. Goal vẫn active;
chưa có phương pháp được chọn hoặc triển khai.
