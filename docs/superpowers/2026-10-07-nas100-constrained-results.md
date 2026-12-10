# NAS100: nên chọn phương pháp nào?

Tôi chọn cấu hình dưới đây làm ứng viên để theo dõi demo tiếp: nó có lợi nhuận và drawdown lịch sử dưới 10% trong cả hai mức chi phí.

Đã so sánh 174.960 tổ hợp quy tắc khác nhau dựa trên Sweep → MSS → IFVG và IFVG đối chứng. Đây là số cấu hình, không phải 174.960 phương pháp độc lập hay giao dịch độc lập. Hai lượt chọn trên 3 năm đầu và lượt tìm kiếm trên 5 năm dùng lại các cấu hình trong cùng lưới; không cộng lượt chạy lặp thành phương pháp mới.

Dữ liệu: NAS100 M5/H1 và SP500 M5/H1 từ MT5 The5ers, từ 06/10/2021 17:20 UTC đến 06/10/2026 17:20 UTC, có thêm một tháng khởi động.

Mô phỏng tài khoản ban đầu 10.000 USD. Mỗi lệnh có ngân sách rủi ro 1% số dư trước lệnh, gồm chi phí dự kiến; khối lượng làm tròn xuống theo bước lot của broker nên rủi ro thực tế có thể thấp hơn một chút. Chỉ giữ một vị thế; vào ở giá mở nến M5 tiếp theo. Không giảm mức risk để làm đẹp drawdown.

Drawdown là mức giảm từ đỉnh giá trị tài khoản xuống đáy tiếp theo, gồm cả lỗ đang mở. Ví dụ, đỉnh 10.500 USD xuống 9.450 USD là drawdown 10%, dù vẫn chưa mất 10% vốn ban đầu. Giá trong nến chỉ có OHLC nên báo cáo dùng ước lượng biên trên bảo thủ.

## Ba lượt so sánh

| Lượt | Số cấu hình | Lệnh toàn kỳ (stress) | Lợi nhuận 5 năm | Drawdown gồm lỗ mở | Kết luận |
|---|---:|---:|---:|---:|---|
| Giữ stop ban đầu; chọn từ 3 năm đầu | 43,740 | 431 | +7.62% | 16.81% | Không đạt đủ yêu cầu |
| Dời stop hòa vốn; chọn từ 3 năm đầu | 131,220 | 219 | +8.21% | 14.27% | Không đạt đủ yêu cầu |
| Tìm kiếm hồi cứu trên cả 5 năm | 174,960 | 103 | +48.17% | 5.10% | Không đạt đủ yêu cầu |
| Hồi cứu: tốt nhất trong nhóm đủ ≥160 lệnh ở cả hai mức phí | cùng lưới trên | 166 | +19.28% | 7.41% | Ưu tiên demo mới |

Lưới hồi cứu có 77 cấu hình đạt cổng toàn kỳ với tối thiểu 100 lệnh; 49 cấu hình có tối thiểu 160 lệnh ở cả hai mức phí, tương ứng 48 đường giao dịch stress khác nhau. Ứng viên lợi nhuận cao nhất có 103 lệnh stress, chưa đủ ngưỡng 160 của báo cáo. Cấu hình đề xuất là cấu hình lãi stress cao nhất trong nhóm đủ mẫu và đạt giới hạn lịch sử. Đây là quyết định hồi cứu; không thay thế cấu hình đã khóa của hai lượt chọn từ 3 năm đầu.

Lợi nhuận trong bảng là tổng cả 5 năm, không phải mỗi năm. Các dòng là những cách giao dịch thay thế nhau; không cộng lợi nhuận hoặc số lệnh giữa các dòng.

## Quy tắc của ứng viên đề xuất cho demo

- Base: Sweep → MSS → IFVG.
- Hướng lệnh: mua và bán.
- Phiên: NY_cash — 09:30–16:00 giờ New York, tự đổi theo giờ mùa hè.
- Điểm tối thiểu: 65 sau khi bỏ điểm thưởng SMT; H1 phải cùng chiều lệnh; không bắt buộc phân kỳ SMT.
- Stop ban đầu: giữ cấu trúc stop của base, làm tròn theo tick broker.
- Chốt lời: 3.0R theo khoảng entry tín hiệu–stop ban đầu; RR khi khớp có thể thấp hơn vì chi phí.
- Đóng lệnh trước 16:00 New York cùng ngày, không giữ qua đêm.
- Dời stop để bù chi phí sau khi nến M5 đóng đạt +0.5R; stop mới có hiệu lực từ nến tiếp theo.
- Bỏ lệnh nếu dữ liệu tại tín hiệu không hợp lệ hoặc khối lượng đủ ngân sách risk không đáp ứng margin; không mở chồng vị thế.

H1 `not_opposed` nghĩa là H1 cùng chiều hoặc trung tính; `aligned` nghĩa là phải cùng chiều. SMT `any` không bắt buộc phân kỳ; `divergent` bắt buộc phân kỳ; `no_bonus` bỏ điểm thưởng SMT. Ngưỡng điểm không phải xác suất thắng.

## Kết quả ứng viên trên 5 năm

| Chi phí | Số lệnh | Lợi nhuận | Drawdown gồm lỗ mở | Tỷ lệ thắng | Profit factor | Lệnh không chắc chắn |
|---|---:|---:|---:|---:|---:|---:|
| Spread lịch sử | 166 | +31.46% | 7.58% | 44.0% | 1.54 | 0 |
| Stress: thêm spread/trượt giá | 166 | +19.28% | 7.41% | 42.2% | 1.34 | 0 |

Profit factor là tổng tiền lãi / tổng tiền lỗ: trên 1 nghĩa là có lãi trong mẫu. Tỷ lệ thắng thấp không tự nó nghĩa là phương pháp kém; cần xét lãi/lỗ và drawdown cùng nhau.

Stress dùng spread lịch sử cộng 2 điểm NAS100 và trượt giá bất lợi 1 điểm mỗi lần vào/thoát; commission chỉ số theo profile là 0. Swap và margin dùng snapshot hiện tại của MT5 để mô phỏng quá khứ, không phải lịch sử biểu phí đã xác minh. Rollover giả định 00:00 UTC, thứ Sáu tính ba ngày.

## Có ổn định qua từng giai đoạn không?

| Giai đoạn | Lệnh stress | Lợi nhuận | Drawdown |
|---|---:|---:|---:|
| 3 năm đầu | 78 | +6.35% | 6.82% |
| Năm thứ 4 | 44 | +8.36% | 5.27% |
| Năm thứ 5 | 44 | +3.49% | 6.56% |

Mỗi giai đoạn trong bảng bắt đầu lại ở 10.000 USD để so sánh. Lượt toàn kỳ chạy liên tục và lãi/lỗ được cộng vào số dư để tính risk lệnh sau; không cộng lợi nhuận các giai đoạn thành lợi nhuận toàn kỳ.

Thử quy tắc gần đó: TP 2R cho +12,62% / DD 6,82%; TP 2,5R cho +12,39% / DD 7,41%; dời stop ở +1R cho +14,18% / DD 8,01%. Tuy nhiên bộ lọc điểm khá nhạy: hạ ngưỡng từ 65 xuống 60 cho −2,26% / DD 11,98%; nâng lên 70 chỉ còn 45 lệnh và −1,41%. Kết quả chưa chứng minh một vùng tham số ổn định rộng.

**Toàn bộ 5 năm đã được dùng để chọn ứng viên này. Bảng giai đoạn trên chỉ phân tích lại dữ liệu đã xem, không phải kiểm chứng độc lập.** Việc chọn tốt nhất trong rất nhiều cấu hình có thể chọn trúng kết quả may mắn. Hai lượt chỉ chọn theo 3 năm đầu chưa tìm được phương pháp vượt toàn bộ các cổng kiểm tra; năm cuối còn có sáu tháng đã xem từ nghiên cứu trước.

Đề xuất: khóa cấu hình này cho demo quan sát sau ngày 06/10/2026, không chỉnh tham số sau từng lệnh. Ghi spread, trượt giá, chi phí, rủi ro và equity đang mở thực tế; đánh giá lại sau tối thiểu 100 lệnh. Đây là số mẫu để đánh giá, không phải cam kết sẽ đạt. Nếu drawdown chạm 8%, tạm dừng mở lệnh mới để kiểm tra; đây là biên vận hành đề xuất, chưa phải tính năng tự động đã được cài.

Không mô phỏng nào bảo đảm drawdown tương lai luôn dưới 10%: gap và trượt giá có thể vượt stop. Nghiên cứu này chưa kiểm tra toàn bộ quy tắc daily loss/reset của từng chương trình The5ers. Chưa gửi lệnh MT5 trong lượt nghiên cứu này.

## Các báo cáo chi tiết

- [Lượt giữ stop ban đầu](../../reports/nas100/constrained-search/report.html)
- [Lượt dời stop hòa vốn](../../reports/nas100/constrained-search-breakeven/report.html)
- [Lượt tìm kiếm toàn bộ 5 năm](../../reports/nas100/constrained-exploratory-five-year/report.html)
- [Cấu hình để khóa cho demo quan sát](../../reports/nas100/method-search-summary/forward_demo_candidate.json)
- [332 bản ghi lệnh của cấu hình đề xuất: 166 lệnh × 2 mức phí](../../reports/nas100/method-search-summary/recommended_trades.csv)
- [Nhật ký mọi lệnh ứng viên trong shortlist](../../reports/nas100/constrained-exploratory-five-year/trade_journal.md)
- [Toàn bộ 174.960 cấu hình CSV](../../reports/nas100/constrained-exploratory-five-year/scoreboard.csv)

## Acceptance evidence — 2026-10-07

Research outcome: completed historical search; a retrospective forward-demo candidate exists. Independent validation of that candidate remains incomplete. The original development-selected winners still fail and were not replaced in their phase artifacts.

Candidate `e9ba7f0b4bc28d8f4b9d583a` is the highest stress-return configuration among all full-grid candidates with positive returns, conservative floating DD <=10%, no uncertain exposure/reserve failures, and at least160 trades in BOTH scenarios. A streaming check of all174960 scoreboard rows confirms49 eligible configurations and48 distinct stress trajectories. The raw frozen full-fit leader `ebc936548231107e0c2a32a1` has103 stress trades and remains recorded as failing the160-trade full gate. The recommended candidate is recorded separately; no phase winner is silently rewritten. Its first3years have only78 trades, below the100-trade development minimum, so it did not qualify for development-only selection. Its later44+44 trades are reused descriptive splits, not independent validation.

Artifact verification: all3 phases have exact declared row counts, valid coverage/warmup, matching source/implementation hashes, exact frozen selection identities, unique trade IDs and full journal ID coverage. All shortlist trades obey1% pre-trade risk budget,0.01 lot step and modeled margin feasibility. There are2508/5352/21644 scenario/split trade rows respectively; these overlap and are not independent samples. Recommended full-period exports contain332 rows (166 trades ×2 scenarios), with no uncertainty or financing-reserve breach.

Data coverage including warmup: NAS100 M5356576 / H130017; SP500 M5356212 / H129993. Unresolved history gaps are50/18/116/19 respectively; endpoint coverage does not certify a gap-free feed. Exposed uncertain outcomes are rejected. Current margin and swap snapshots are historical proxies; NAS100/MT5-to-Pine parity and all The5ers program-specific daily-loss rules remain unvalidated.

Independent review on the simulator prototype found5Important issues: financing reserve/deadline overruns, split contamination, pre-rollover equity peaks, audit-driven winner switching, and coverage/warmup omissions. Each was reproduced RED→GREEN; corrected results were rerun on122d34b. Additional tested fixes include full-risk margin feasibility, causal breakeven activation, tick rounding, and execution-path deduplication. No prototype performance is accepted; no claim of a second independent code review is made.

Fresh verification: `.venv/Scripts/python.exe -m pytest -q` →117passed in10.37s; `.venv/Scripts/python.exe -m ruff check .` →All checks passed. Artifact verification →ARTIFACT_VERIFICATION_OK. Recommended trade verification →RECOMMENDED_VERIFICATION_OK: actual reserved risk0.96076%–0.99997%, maximum modeled realized loss0.99997%, all H1 aligned and adjusted scores>=65, zero financing, no position held past its New York date. Playwright Edge browser check selected all3 research reports (30/2/4 shortlist rows), checked linked artifacts and charts, and rendered the combined report on desktop/mobile with no JavaScript errors. Mobile overflow reproduced at390px before fixing select intrinsic width and grid card min-width; afterward dashboard width390/scroll390 and report width354/no persistent horizontal overflow. Screenshots: `reports/nas100/method-search-summary/dashboard-summary.png` and `dashboard-summary-mobile.png`.

Research used next-M5-open execution, one position,10,000USD initial simulated equity and1% cost-reserved stop budget; lower actual risk from lot rounding is disclosed. Recommended intraday flat rule avoids modeled overnight swap. A suggested8% pause buffer is a manual operating suggestion, not an implemented protection guarantee or part of these backtests. No terminal orders or external notifications were sent. Feature branch retained, no merge/push.

Source SHA256: `f828075dbb66584aa793c00d805988ddef4fbb0c44e43c58182745f202ade484`.

Implementation SHA256 (Python models + search script): `e5e84b20f61c09eeac60257155429b84d9af26eee067ff1b366d12dd5afec2e4`.
