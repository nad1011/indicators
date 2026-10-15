# H1 impulse và pullback: so sánh tháng độc lập

12 phương pháp, hai mức chi phí: 24 đường tài khoản, 1.464 chu kỳ tháng,
75,169 bản ghi entry. Đây là kết quả nghiên cứu; chưa chứng minh phương pháp
đạt đủ mục tiêu người dùng.

Mỗi tháng New York bắt đầu lại 10.000 USD; sàn 9.000 USD gồm cả floating.
Risk mỗi entry là 1% equity hiện tại cho SL và phí fill mô hình; lot làm tròn
xuống theo broker. Không chuyển vốn hoặc vị thế sang tài khoản tháng sau.
Lệnh còn mở cuối tháng được ghi riêng và mark theo giá cuối quan sát, không
tạo exit giả. R tháng=(equity cuối−10.000)/100; khác R riêng mỗi lệnh.
Trung bình chỉ dùng 59 tháng đầy đủ; hai tháng biên thiếu dữ liệu vẫn hiển thị.
Giữ toàn bộ 2026 và 1.301 ngày quan sát, gồm ngày không entry/thiếu ba entry.

Giả thuyết: cấu trúc H1 giữ nguyên nhưng chuyển động H1 gần nhất có thể là
impulse cùng hướng hoặc pullback ngược hướng. So sánh thân nến H1 cuối hoàn
tất, hoặc close cuối trừ close thứ ba trước đó (bốn nến H1 liên tục). Signed
motion strictly dương/âm; bằng0 không thuộc cả hai. Latest close không muộn
hơn inversion, phải khớp snapshot H1 hiện tại; structure cùng hướng và age
0–24h. Không dùng H1 đang hình thành hoặc kết quả giao dịch để chọn entry.

J01/J02 giữ exact controls C04/C05; J03/J04 giữ A05/A06 cả hai mức chi phí.
J05–J12 thêm H1-motion và protected-same-direction: chỉ thêm entry cùng hướng
khi active SL mọi lệnh cùng hướng đang mở bảo vệ net≥0 sau phí/financing đã
biết tại OPEN. Không giảm risk và không đóng sớm lệnh trước.

IFVG inversion body≥.5ATR; SL ngoài vùng sáu nến M5 hoàn tất+.05ATR inversion.
TP toàn bộ2.25R gross; nửa bộ chỉ nâng4R sau breakout hỗ trợ với completed
executable close>1R. BE chỉ liquidity rejection sau một nến riêng trước đã
đóng>1R. Không partial TP, hạn giữ lệnh hay trailing mới. Mục tiêu vẫn net>6R
đều/tháng, gần như mỗi ngày≥3 actual entries và floor90%; không thêm cổng
thống kê hoặc nới mục tiêu để gọi một bộ là pass.

| Bộ | Entry | TP | R/tháng lịch sử | R/tháng stress | Trung vị stress | Entry/tháng stress | Tháng dương | Tháng >6R | Ngày ≥3 entry | Thủng sàn stress |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| J01 | body_control / control | 2.25R | +11.884 | -0.363 | -9.424 | 63.41 | 10/59 | 9/59 | 38.66% | 3 |
| J02 | body_control / control | 2.25R; hỗ trợ mới nâng4R | +13.575 | +1.951 | -9.589 | 61.90 | 13/59 | 12/59 | 39.74% | 3 |
| J03 | body_control / protected_same_direction | 2.25R | +7.593 | -1.277 | -9.404 | 57.93 | 13/59 | 10/59 | 48.65% | 2 |
| J04 | body_control / protected_same_direction | 2.25R; hỗ trợ mới nâng4R | +10.275 | +1.118 | -9.267 | 56.76 | 18/59 | 14/59 | 49.42% | 0 |
| J05 | h1_body_aligned / protected_same_direction | 2.25R | +2.832 | -3.118 | -9.107 | 42.85 | 16/59 | 10/59 | 38.20% | 0 |
| J06 | h1_body_aligned / protected_same_direction | 2.25R; hỗ trợ mới nâng4R | +4.722 | -1.131 | -6.583 | 40.98 | 21/59 | 14/59 | 35.74% | 0 |
| J07 | h1_body_opposed / protected_same_direction | 2.25R | +5.276 | -1.707 | -9.418 | 43.86 | 14/59 | 11/59 | 40.97% | 1 |
| J08 | h1_body_opposed / protected_same_direction | 2.25R; hỗ trợ mới nâng4R | +6.422 | -0.215 | -9.425 | 40.51 | 16/59 | 15/59 | 37.36% | 2 |
| J09 | h1_displacement3_aligned / protected_same_direction | 2.25R | +3.171 | -2.738 | -9.285 | 44.17 | 16/59 | 11/59 | 40.20% | 1 |
| J10 | h1_displacement3_aligned / protected_same_direction | 2.25R; hỗ trợ mới nâng4R | +4.648 | -1.578 | -9.196 | 42.17 | 17/59 | 13/59 | 38.20% | 0 |
| J11 | h1_displacement3_opposed / protected_same_direction | 2.25R | +2.836 | -2.430 | -6.694 | 34.78 | 20/59 | 10/59 | 25.06% | 1 |
| J12 | h1_displacement3_opposed / protected_same_direction | 2.25R; hỗ trợ mới nâng4R | +3.869 | -1.696 | -9.145 | 32.83 | 19/59 | 16/59 | 23.52% | 2 |

Mean stress cao nhất: J02 +1.950934R/tháng,
trung vị -9.588773R, 13/59 tháng dương,
39.74% ngày≥3entry, 3 chu kỳ thủng sàn.

Bộ H1-motion mới có mean stress cao nhất: J08
-0.214594R / -21.46 USD/tháng;
40.51 entry/tháng, equity cuối trung bình
9978.54 USD. Trung vị -9.425012R,
16/59 tháng dương, 15/59 tháng>6R,
37.36% ngày≥3entry, 2 chu kỳ thủng sàn.
2026 đầy đủ mean -4.081267R/tháng.
Mean riêng lẻ không chứng minh khả thi; mục tiêu vẫn chưa đạt.

549 tests toàn repository /15 tests mới qua, scoped Ruff và format qua.
Author và Sol reviewer dựng riêng 92.375 quyết định từ immutable M5/H1,
kể cả reject, evidence/strict signs/contiguity/current snapshot/original order.
Kiểm tra 24 tài khoản/1.464 cycles/trades/risk/SL/TP/BE/earned extension/P&L/
monthly reset/actual daily counts/CSV và tám exact control paths.
Admission audit kiểm tra 153,853 predicate calls,
gồm reject; candidate FVG clock join immutable parent bằng original child ID.
Supplement admission-predicate-evidence.jsonl.gz giữ source ID/clocks/direction/
OPEN/active stop/financing/fillfees và actual account result. Không sửa frozen
production hay rerun primary. Bảy artifact kiểm tra PASS; phạm vi chi tiết nằm
trong artifact. Không tuyên bố replay mọi original floor/margin skip, full
intrabar path hoặc scanner gốc. Browser12 methods/61months/2026/open/entry
details/H1-motion/capacity reasons/CSV/desktop/mobile qua.

Lịch sử MT5 tái dùng, chưa là holdout mới. Spread floor1.52điểm là sensitivity
assumption; stress+2spreadpoints/+1adversepoint mỗi fill. Commission0,
swaplong3.575/short3.438points/tripleFriday/margin4% chưa xác minh độc lập live.
Gap/financing có thể làm lỗ vượt1% và overshoot sàn; giữ nguyên, không clip.
OHLC chưa xác định mọi thứ tựtick. Không đặt lệnh thật.

Report: http://127.0.0.1:8765/runs/h1-motion-monthly/report.html
