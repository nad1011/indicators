# Sweep trước entry: kết quả từng chu kỳ tháng

Lượt trước đã hoàn tất H1 value-location; các bộ lọc vị trí giảm số lệnh và
không cải thiện stress. Lượt này so sánh 18 phương pháp × 2 mức phí = 36 đường
tài khoản, 2.196 chu kỳ tháng, 143,505 bản ghi entry. Mục tiêu vẫn chưa đạt.

Mỗi tháng New York bắt đầu lại ở 10.000 USD, sàn 9.000 USD tính cả floating.
Risk dự kiến 1% equity tại entry cho khoảng entry–SL và chi phí khớp; không
dự phòng swap tương lai. SL sau vùng 6 nến M5 đã đóng, buffer .05 ATR gốc,
tối đa 3 vị thế. Lãi/lỗ và lệnh còn mở không mang sang chu kỳ sau. Lệnh chưa
đóng vẫn có profit đã chốt để trống, equity ghi floating cuối quan sát.
R tháng = (equity cuối − 10.000)/100; R lệnh chia ngân sách risk riêng lúc entry.
59 tháng đầy đủ dùng cho trung bình/trung vị; giữ hai tháng thiếu đầu/cuối,
2026 và toàn bộ 1.301 ngày trong tuần quan sát, gồm ngày zero/dưới 3 entry.

## Sáu nhóm entry

- P01–P03 đối chứng IFVG cùng hướng H1.
- P04–P06 đối chứng thêm thân inversion ≥.5 ATR gốc.
- P07–P09 pivot M5 được sweep/rejection không quá 3 nến trước inversion.
- P10–P12 như trên, nới sweep không quá 6 nến.
- P13–P15 sweep/rejection biên vùng 6 nến M5 trước sweep, tuổi không quá 6 nến.
- P16–P18 chấp nhận pivot hoặc vùng 6 nến, thêm thân inversion ≥.5 ATR gốc.

Pivot M5 phải là extrema nghiêm ngặt so với hai nến mỗi phía, confirmation
được biết trước open nến sweep. Không nối pivot qua khoảng trống M5. Long
quét xuống ít nhất một tick và đóng trên level; short phản chiếu. Range dùng
chỉ 6 nến đã đóng trước sweep, loại nến vừa quét cả hai biên và đóng bên trong.
Chọn sweep mới nhất; nếu cùng thời điểm trong bộ either, ưu tiên pivot.
Sweep ngay nến inversion có thể đủ điều kiện sau khi nến đó đóng; không
khẳng định thứ tự intrabar. Entry luôn ở open M5 quan sát liền sau inversion.
Các bộ mới yêu cầu thân cùng hướng, H1 hoàn tất cùng hướng/đúng snapshot giờ
hiện tại, cấu trúc không quá 24h. Giữ nguyên parent ID, không fit Tier A từ
kết quả thắng/thua, không thay các tín hiệu cũ bằng dữ liệu tương lai.

Trong mỗi nhóm: TP toàn bộ 2.25R trước phí; hoặc nâng TP lên 4R sau completed
close >1R và breakout ủng hộ; hoặc nâng TP khi breakout/FVG ủng hộ rồi trailing
sau vùng continuation mới chỉ khi khóa >2R trước phí. BE cần nến trước đã
đóng >1R, rồi sweep/rejection liquidity OR pullback FVG mạnh. Không TP một phần
hay hạn giữ lệnh. Mục tiêu net >6R/tháng, lợi nhuận đều, gần như mỗi ngày ≥3
entry và sàn 90% không thay đổi; không thêm cổng thống kê để loại bộ.

## So sánh

| Bộ | R/tháng lịch sử | R/tháng stress | Trung vị stress | Entry/tháng stress | Tháng dương stress | Ngày ≥3 entry | Chu kỳ thủng sàn stress |
|---|---:|---:|---:|---:|---:|---:|---:|
| P01 | +9.109 | -4.129 | -9.458 | 67.37 | 7/59 | 33.44% | 2 |
| P02 | +10.589 | -3.346 | -9.587 | 67.31 | 8/59 | 35.28% | 2 |
| P03 | +8.837 | -3.530 | -9.587 | 68.80 | 9/59 | 35.20% | 2 |
| P04 | +11.252 | -0.287 | -9.429 | 61.69 | 11/59 | 36.66% | 2 |
| P05 | +12.524 | +0.411 | -9.460 | 61.90 | 11/59 | 38.20% | 2 |
| P06 | +12.104 | +0.856 | -9.438 | 67.02 | 12/59 | 40.58% | 2 |
| P07 | +0.684 | -4.295 | -9.353 | 44.66 | 12/59 | 31.51% | 0 |
| P08 | +2.883 | -2.282 | -9.351 | 44.49 | 17/59 | 31.82% | 0 |
| P09 | +2.844 | -3.635 | -9.412 | 46.41 | 15/59 | 32.90% | 0 |
| P10 | +1.669 | -4.288 | -9.505 | 47.59 | 11/59 | 31.44% | 2 |
| P11 | +4.514 | -2.549 | -9.435 | 52.47 | 15/59 | 35.20% | 2 |
| P12 | +3.831 | -2.749 | -9.396 | 55.78 | 15/59 | 36.43% | 0 |
| P13 | +4.741 | -3.377 | -9.437 | 53.22 | 12/59 | 34.67% | 0 |
| P14 | +6.194 | -2.406 | -9.433 | 54.29 | 13/59 | 35.90% | 1 |
| P15 | +5.765 | -3.552 | -9.514 | 55.75 | 11/59 | 36.36% | 2 |
| P16 | +5.905 | -2.348 | -9.379 | 52.81 | 11/59 | 35.74% | 0 |
| P17 | +6.421 | +0.124 | -9.329 | 56.69 | 19/59 | 38.59% | 1 |
| P18 | +8.078 | -1.605 | -9.309 | 55.90 | 16/59 | 37.43% | 0 |

Trung bình stress cao nhất toàn lượt: P06 +0.855995R /
+85.60 USD/tháng. Trung vị -9.438223R;
12/59 tháng dương; 67.02 entry/tháng;
40.58% ngày ≥3 entry;
2 chu kỳ thủng sàn. 2026 đầy đủ trung bình
-4.186161R.

Trong các bộ sweep mới, cao nhất là P17: trung bình
+0.124042R/tháng, trung vị -9.328804R,
19/59 tháng dương,
38.59% ngày ≥3 entry,
1 chu kỳ thủng sàn.

Không bộ nào chứng minh đồng thời các mục tiêu. Không đề xuất dùng bộ chỉ vì
trung bình đứng đầu. Các tháng lời lớn có thể kéo trung bình lên dù nhiều
tháng lỗ gần sàn. Mục tiêu nghiên cứu còn active/unmet.

## Kiểm tra và giới hạn

487 test toàn repository qua, 22 test mới RED→GREEN, scoped Ruff/format qua.
Ruff toàn repository còn 8 lỗi E501 có sẵn ở script cũ ngoài phạm vi, giữ
nguyên file đã đóng băng. Author và reviewer kiểm tra độc lập toàn bộ 110.850
quyết định chọn entry. Author kiểm tra các trade/reset/risk/SL/TP/P&L/BE/
extension/trailing/CSV/hashes. Reviewer account audit tái dựng equity/risk/lot/
SL/TP/P&L/reset/ngày zero; 12 đường P01–P06 khớp hoàn toàn V01–V06 ở cả hai mức
phí. Phạm vi chính xác và giới hạn trong reviewer_account_audit.json và
reviewer_code_review.json: không replay độc lập mọi intrabar hay mọi admission
tài khoản bị từ chối, không tái dựng độc lập toàn bộ scanner gốc. Terminalmarks
và minimumequity có sử dụng book/path đã xuất. Browser kiểm tra 18 bộ, 61 tháng,
2026, lệnh mở, chi tiết sweep, 12 cột lệnh, distribution và desktop/mobile.

Signalcapacity_bound chỉ là giới hạn trước xét vị thế/margin/risk/sàn. Pivot6
có ≥3 clock ở 84.01% ngày, range6 ở 84.17%, eitherstrong ở 86.47%; không thay
thế số entry thực tế của tài khoản. Các ngày không có setup tốt không bị xóa.

Phân tích descriptive trong management_diagnostic.json: P17 stress có 6.162
quyết định từ chối do sàn vốn, 750 lần thoát BE bình thường với R ròng trung
bình −.00225, 1.972 SL và 643 TP. Không xem các cohort đã vào lệnh là kết quả
của tài khoản nếu bỏ BE/thay rule; cần mô phỏng lại đầy đủ mới kết luận được.
Việc tăng frequency đòi hỏi cải thiện chuỗi lời/lỗ, không chỉ nới số tín hiệu.

Dữ liệu MT5 đã dùng lại cho nghiên cứu, không phải holdout mới. Spreadfloor
1.52 điểm là giả định độ nhạy; stress thêm 2 điểm spread và 1 điểm mỗi fill.
Commission 0, swap long3.575/short3.438 điểm/tripleFriday và margin4% là proxy
chưa xác minh live/lịch sử độc lập. Mất nhiều hơn 1% do gap/financing/spread
thực tế vẫn được ghi, không cắt lỗ mô phỏng về −1R hoặc che lần thủng sàn.
OHLC không xác định đầy đủ thứ tự tick; không đặt lệnh/thay Pine/push/merge.

Báo cáo: http://127.0.0.1:8765/runs/pre-entry-sweep-monthly/report.html
