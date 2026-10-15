# BTCUSD · AZ03 giữ nguyên, kết quả chẩn đoán

User chọn BTCUSD trên MT5 FivePercentOnline-Real. Hai bài test FIXED2/FIXED3 chạy một lần mỗi bài; không tối ưu, không đổi Pine/NAS/XAU. TP2,25R, structural SL, liquidity BE, risk1%, khóa vùng, monthly reset/admission và margin nghiên cứu4% giữ nguyên.

| Giả định giờ | R ròng/tháng | Win ròng | Entry/tháng | Tháng dương | Entry thiếu margin broker50% |
|---|---:|---:|---:|---:|---:|
| Native trừ cố định2h | −2,85521 | 25,56291% | 36,19048 | 8/21 | 460/760 |
| Native trừ cố định3h | −3,58613 | 25,09804% | 36,57143 | 5/21 | 427/768 |

21 tháng đủ Jan2025–Sep2026, warmupDec2024. October13 partial riêng: FIXED2 8entry/−2,76436R, FIXED3 7entry/−2,27961R. R tháng dùng equity đánh dấu, bao gồm PnL chưa đóng; full-month unresolved5/3, partial0/1. Win ròng chỉ lệnh đã đóng, kể cả BE dương.

968.862M1/193.797M5/16.283H1 native đã đóng, 69archiveSHA; đủ phút khớpOHLC. Giữ56M5/1.322H1 thiếu phút, không repair/drop; không có observedpartialconflict/orphan/signature. Same-provider consistency không chứng nhận giá độc lập.

BinanceBTCUSDT chỉ đối chiếu clock, không thay input. Mười ngày độc lập hỗ trợ seasonalUTC+2/+3 theo DST Mỹ, nhưng nến chuyển giờ có thể là stub/ambiguous. FIXED2 và FIXED3 đều sai một phần lịch sử, không chọn theo profit; số liệu là chẩn đoán chưa xác minh lịch thực tế.

1USD/price-unit/lot; contract1BTC, spreadnative×.01. Swapmode4 là USD deposit:68,8long/60short/lot/day snapshot. Rawrollover7 ngoài enum0..6 chưa giải thích; mô phỏng một charge mỗi midnightUTC giả định đủ7ngày, không suy đoán triple. Zero commission/slippage là giả định. Runtimefinanceadapter scoped/restored; frozenmodules giữ nguyên.

MT5 hiện margin50% giá trị danh nghĩa, khác engine4%: full-period broker close failures9975/10420, maxentrydeficit48.774,45/50.359,93USD. Book không broker-executable; không suy ra book50% thật bằng loại các fill thất bại.

FIXED2 July30 03:15 UTC giả định, FLAT8991,5365USD, dưới floor8,4635USD; 18bookrows là một chu kỳ bị ảnh hưởng. FIXED3 không quan sát floorbreach. Zero plannedrisk/region/researchmarginviolation; closedlossbudgetoverruns36/51, maxexcess62,77/71,87USD vẫn giữ. Ngày có PnL realized dương121/113; ngày weekday không entry141/153. 2025 meanR−7,99167/−8,30294; Jan–Sep2026 +3,99341/+2,70295. Không dùng riêng2026 để kết luận edge.

Independent savedinput/account/fee/margin/quality/hash audit và primary savedpath/structuralstop/TP/BE replay PASS, không chạy tài khoản lần hai. Browser46filter/184tablecounts/12links, desktop/mobile, khôngJSerror. Fullpytest1595PASS22,15s; scopedRuffPASS.

Kết luận: hai chẩn đoán đều không đạt lợi nhuận/winrate mong muốn; chưa có cơ sở dùng AZ03 hiện tại trên BTCUSD. Không thay strategy hoặc mở thêm optimization.

Report: `reports/btcusd/az03-transfer-test-20261013/report.html`.
Evidence: `reports/btcusd/az03-cross-asset-review/`.
