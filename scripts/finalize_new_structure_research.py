"""Finalize reviewed research presentation; never resimulate or alter fills."""

import csv
import html
import json
from pathlib import Path

import run_activity_confirmed_zone
import run_av02_final_enhancements
import run_av02_opening_followthrough
import run_av02_opening_liquidity_sweep
import run_cash_session_value
import run_compression_break
import run_confirmed_pullback
import run_confirmed_zone_retest
import run_early_sweep
import run_failed_compression
import run_h1_liquidity_reclaim
import run_h1_trend_zone
import run_inside_expansion
import run_m15_break_entry
import run_m15_break_retest
import run_m15_context
import run_m15_failed_break
import run_m15_fvg_entry
import run_m15_fvg_formation_entry
import run_m15_fvg_m5_touch
import run_m15_protective_swing
import run_m15_structure_context
import run_minute_pullback
import run_new_zone_structure
import run_opening_local_protection
import run_opening_range
import run_pivot_wick_rejection
import run_presession_range_reclaim
import run_retained_h1_respect
import run_rsi_exhaustion
import run_shared_source_base_m5_protection
import run_shared_source_book
import run_shared_source_confirmation
import run_shared_source_m5_protection
import run_shared_source_protected_confirmation
import run_shared_source_protection
import run_shared_source_required_local_protection
import run_shared_source_retest
import run_shared_source_room
import run_shared_source_trend
import run_structure_campaign
import run_sweep_break_retest
import run_sweep_reversal
import run_target_liquidity_room
import run_trend_structure
import run_trend_value_pullback
import run_value_rejection
import run_value_reversion
from run_s04_refinement import digest, dump
from run_structure_campaign import render


def read_csv(path):
    with path.open(encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    for row in rows:
        for k, v in row.items():
            if v == "":
                row[k] = None
            elif v in ("True", "False"):
                row[k] = v == "True"
            else:
                try:
                    row[k] = float(v) if any(c in v for c in ".eE") else int(v)
                except ValueError:
                    pass
    return rows


def declared_target(module, profile):
    if profile in ("S04", "M01"):
        return 2.25
    if hasattr(module, "TARGETS"):
        return module.TARGETS[profile]
    rule = getattr(module, "RULES", {}).get(profile)
    return getattr(rule, "target_r", 2.25)


def main():
    overview = Path("reports/nas100/new-structure-research-20261009")
    overview.mkdir(parents=True, exist_ok=True)
    all_profiles = []
    units = [
        (
            run_structure_campaign,
            "Cấu trúc M5 mới và retest",
            "S04 có SL toàn nhịp; vùng trùng cần hai pivot mới hình thành sau entry trước.",
        ),
        (
            run_trend_structure,
            "Xu hướng H1 và cấu trúc M5",
            "H1 EMA20/50 dùng 100 giờ đã quan sát. Entry sau phá cấu trúc hoặc pullback phục hồi.",
        ),
        (
            run_confirmed_pullback,
            "Swing pullback đã xác nhận",
            "H1 thuận hướng; M5 đóng phá swing cũ rồi xác nhận pullback. "
            "P04 giữ mức bằng giá đóng, cho phép wick xuyên mức và đưa wick vào vùng SL.",
        ),
        (
            run_opening_range,
            "Vùng đầu phiên cố định",
            "Vùng từ ba nến M5 đầu cửa sổ New York 03:00,09:30,14:00; "
            "một cơ hội trong 90 phút. 03:00 và14:00 là proxy nghiên cứu. "
            "Cực trị vùng có thời điểm hình thành thực; không là pivot.",
        ),
        (
            run_sweep_reversal,
            "Sweep và giữ mức",
            "Quét pivot M5 đã xác nhận; một đến ba nến sau giữ cực trị và đóng vượt "
            "mép sweep. Cực trị cấu trúc là giá quan sát, không là pivot mới đã xác nhận.",
        ),
        (
            run_early_sweep,
            "Sweep đảo chiều sớm",
            "Không cần hướng H1. E01/E02/E03 đóng vượt cực trị nến trước ngay trên "
            "nến sweep; E04 chờ giữ mức một đến ba nến sau. SL bao toàn đoạn xác nhận.",
        ),
        (
            run_new_zone_structure,
            "IFVG/OB hình thành mới",
            "IFVG hoặc OB mới là cấu trúc mới nếu cả hai cực trị vùng hình thành "
            "sau entry trước. Giữ vùng khóa là toàn bộ vùng risk và cấm trùng vị thế mở.",
        ),
        (
            run_minute_pullback,
            "Entry hồi vùng tại open M1",
            "Giá thực thi tại open M1 phải hồi về giữa vùng; râu nến không tạo entry. "
            "M01 là đối chứng độ phân giải, không áp dụng khóa vùng. "
            "H1 được lọc lúc nguồn xác nhận; pending hết hạn sau 30 phút, thiếu phút hủy pending.",
        ),
        (
            run_value_reversion,
            "Hồi về giá trung bình sau stretch",
            "Close lệch hai độ lệch chuẩn khỏi trung bình 20 close trước; "
            "chờ một đến ba nến xác nhận đảo chiều. Một cơ hội mỗi đợt giá; "
            "source và giá open thực thi phải còn đủ khoảng cho toàn TP tới giá trung bình.",
        ),
        (
            run_value_rejection,
            "Quét biên và rút chân sớm",
            "Biên từ trung bình 20 close và hai ATR đã biết trước nến quét. "
            "Rút chân xác nhận cùng nến hoặc hai nến sau; SL bao toàn đoạn quét tới xác nhận. "
            "Source và giá open thực thi phải đủ khoảng cho toàn TP tới mean đã khóa.",
        ),
        (
            run_compression_break,
            "Phá vùng tích lũy",
            "Hộp sáu nến đã hoàn tất, rộng tối đa hai ATR đã biết trước nến phá. "
            "Close đầu xuyên mép phải có thân ít nhất 0,5 ATR và ở một phần tư ngoài cùng. "
            "Entry tại open sau; SL bao toàn hộp và đoạn tới nến phá.",
        ),
        (
            run_failed_compression,
            "Phá tích lũy thất bại · TP cố định 2,25R",
            "Close đầu ra ngoài hộp rồi trong một đến ba nến sau đóng lấy lại mép vùng. "
            "Thân đảo chiều ít nhất 0,5 ATR, close ở một phần tư ngoài cùng. "
            "SL ngoài toàn hộp, phá và reclaim; tất cả TP cố định 2,25R.",
        ),
        (
            run_trend_value_pullback,
            "Pullback xu hướng M5 · TP cố định 2,25R",
            "EMA20/50 M5 đã biết trước nến chạm, warmup 100 nến liên tục. "
            "Chạm EMA20 rồi một đến ba nến sau đóng phục hồi qua cực trị nến trước. "
            "SL ngoài sáu nến tham chiếu và toàn pullback; tất cả TP cố định 2,25R.",
        ),
        (
            run_inside_expansion,
            "Inside bar sau expansion · TP cố định 2,25R",
            "Nến mother rộng ít nhất ATR trước nó, nến kế tiếp nằm hoàn toàn bên trong. "
            "Trong ba nến sau, close đầu vượt mép cần thân 0,25 ATR và ở phần tư ngoài cùng. "
            "SL ngoài toàn mother, inside và đoạn xác nhận; TP cố định 2,25R.",
        ),
        (
            run_rsi_exhaustion,
            "RSI2 exhaustion phục hồi · TP cố định 2,25R",
            "Wilder RSI2 đóng tới 10/90, một đến ba nến sau phục hồi qua 30/70. "
            "Thân thuận hướng ít nhất 0,25 ATR, close ở nửa ngoài; SL ngoài ba nến "
            "tham chiếu và toàn exhaustion/phục hồi. TP cố định 2,25R.",
        ),
        (
            run_m15_context,
            "M15 respect và M5 IFVG/OB · TP cố định 2,25R",
            "M15 từ đúng ba nến M5 liên tục, FVG đã được respect ở nến sau. "
            "Entry M5 vẫn cần sweep và IFVG/OB; R01 SL union, R02 toàn đoạn sweep, "
            "R03 giờ cash, R04 H1 EMA20 đã đóng thuận hướng. TP cố định 2,25R.",
        ),
        (
            run_h1_trend_zone,
            "H1 xu hướng và M5 sweep IFVG/OB · TP cố định 2,25R",
            "H1 đã đóng với EMA20 thuận hướng, không cần H1 FVG respect. "
            "M5 vẫn cần sweep và IFVG/OB; D01 SL union, D02 toàn đoạn sweep, "
            "D03 thêm EMA50 cùng hướng, D04 giờ cash. TP cố định 2,25R.",
        ),
        (
            run_confirmed_zone_retest,
            "Retest midpoint xác nhận · TP cố định 2,25R",
            "Sau sweep và IFVG/OB, chờ lần chạm midpoint đầu trong sáu nến M5 "
            "liên tục. Nến phải đóng từ chối và giá khớp sau phí vẫn tốt hơn "
            "close tham chiếu ít nhất một tick. SL bao toàn vùng gốc và đoạn retest; "
            "G01 H1 FVG respect, G02 H1 EMA20, G03 giờ cash, G04 chỉ IFVG.",
        ),
        (
            run_pivot_wick_rejection,
            "Quét pivot rút chân · TP cố định 2,25R",
            "Lần quét đầu của pivot M5 đã biết; nến đóng phục hồi, thân cùng hướng, "
            "râu ngược ít nhất hai lần thân và 0,25 ATR, close ở phần tư thuận hướng. "
            "SL ngoài pivot và cả nến trước/nến quét. H01 không H1, H02 H1 EMA20, "
            "H03 H1 FVG respect, H04 giờ cash; vào open kế tiếp.",
        ),
        (
            run_sweep_break_retest,
            "Sweep, phá pivot đối diện và retest đầu · TP cố định 2,25R",
            "Hai pivot phải đã biết trước sweep. X01 vào sau displacement phá "
            "pivot đối diện; X02 chờ lần retest đầu giữ mức, X03 thêm H1 EMA20, "
            "X04 giờ cash. Mỗi bước tối đa sáu nến, không chuyển cùng nến. "
            "SL bao đoạn sweep tới xác nhận và cả hai mức pivot; vào open kế tiếp.",
        ),
        (
            run_cash_session_value,
            "Pullback giá trung bình phiên cash · TP cố định 2,25R",
            "Hướng khóa sau sáu nến đầu từ 09:30 New York. Giá trung bình là "
            "mean close M5 đã hoàn thành trong phiên. Lần touch đầu phải phục hồi; "
            "Y01 trực tiếp, Y02 H1 EMA20, Y03 chỉ long, Y04 giữ thêm đúng một nến. "
            "SL bao swing bảo vệ và toàn đoạn tới xác nhận; vào open cash kế tiếp.",
        ),
        (
            run_activity_confirmed_zone,
            "Hoạt động tick xác nhận IFVG/OB · TP cố định 2,25R",
            "Z01 đối chứng nguồn H1 EMA20 với SL toàn đoạn sweep. Z02 cần tick count "
            "nến xác nhận ít nhất 1,5 lần mean 20 nến trước, cửa sổ liên tục. "
            "Z03 chỉ IFVG; Z04 nguồn và entry giờ cash New York. "
            "Tick count đo hoạt động feed, không phải volume sàn; giữ cấu trúc SL gốc.",
        ),
        (
            run_presession_range_reclaim,
            "Quét vùng trước phiên và phục hồi · TP cố định 2,25R",
            "Vùng gồm 12 nến M5 trước 03:00/09:30/14:00 New York. Lần quét đầu "
            "tiêu thụ cơ hội dù xác nhận yếu. F01 đóng phục hồi; F02 thêm đúng "
            "nến sau giữ mức; F03 H1 EMA20; F04 cửa sổ cash. SL ngoài toàn đoạn "
            "quét tới xác nhận và biên đã quét, với buffer ATR gốc.",
        ),
        (
            run_retained_h1_respect,
            "Giữ vùng H1 đã respect · TP cố định 2,25R",
            "Vùng đã respect giữ tới khi close phá mép xa hoặc quá 24 giờ từ formation. "
            "Formation ngược chưa respect không xóa vùng cũ; hai hướng đã respect "
            "cùng còn hợp lệ thì trung tính. AA01 pending mới nhất; AA02 nhiều pending; "
            "AA03 H1 EMA20; AA04 giờ cash. M5 vẫn cần sweep và IFVG/OB.",
        ),
        (
            run_h1_liquidity_reclaim,
            "H1 quét thanh khoản rồi phục hồi · TP cố định 2,25R",
            "AB01 quét cực trị sáu H1 đã đóng; AB02 quét pivot H1 đã xác nhận; "
            "AB03 thêm H1 EMA20; AB04 giờ cash. Lần xuyên mức đầu tiêu thụ cơ hội, "
            "quét hai hướng hủy bias. SL M5 bao toàn đoạn sweep; TP cố định 2,25R.",
        ),
        (
            run_target_liquidity_room,
            "Khoảng trống TP tới thanh khoản đối diện · TP cố định 2,25R",
            "AC01 đối chứng H1 EMA20 và SL toàn sweep. AC02 cần TP nằm trước "
            "pivot M5/ngày trước chưa bị quét; AC03 thêm pivot H1; AC04 chỉ IFVG. "
            "Ước tính tại open thực thi với spread hiện tại; không di chuyển TP hoặc SL.",
        ),
        (
            run_m15_protective_swing,
            "Swing M15 bảo vệ SL · TP cố định 2,25R",
            "AD01 đối chứng H1 EMA20 và SL toàn sweep. AD02 thêm swing M15 còn "
            "hiệu lực và toàn nhịp từ tâm swing tới setup; AD03 bắt buộc có swing; "
            "AD04 giữ context S04. Swing cần hai nến xác nhận mỗi phía, không quá "
            "ba giờ từ tâm; dùng nến M15 đã đóng, không suy diễn nến thiếu.",
        ),
        (
            run_shared_source_book,
            "Hai nguồn entry trong một tài khoản · TP cố định 2,25R",
            "AE01 S04 khóa vùng; AE02 opening range với H1 EMA20; AE03 ghép hai "
            "nguồn trong cùng book; AE04 thêm bảo vệ toàn nhịp sweep cho S04. "
            "Dùng chung equity, admission và khóa vùng; không cộng profit riêng. "
            "Audit xác nhận margin tại close vượt equity: AE01 năm nến, "
            "AE03/AE04 bốn nến mỗi bộ. AE03/AE04 có gap làm balance dưới sàn. "
            "Chưa bộ nào đạt đủ yêu cầu để thay S04.",
        ),
        (
            run_m15_structure_context,
            "M15 phá pivot đã xác nhận · TP cố định 2,25R",
            "AF01 cần M15 đóng phá pivot đã xác nhận với displacement; AF02 thêm "
            "higher-low/lower-high, AF03 H1 EMA20, AF04 giờ cash. Lần close phá "
            "đầu tiêu thụ pivot dù yếu; context tối đa ba giờ. SL bắt buộc ngoài "
            "swing M15 còn hiệu lực và toàn nhịp tới setup, giữ nguyên cực trị "
            "M5 dùng khóa vùng. BE giữ điều kiện sweep/rejection đã xác nhận.",
        ),
        (
            run_m15_break_retest,
            "Retest trực tiếp pivot M15 vừa phá · TP cố định 2,25R",
            "AG01 lần M5 chạm lại đầu tiên sau M15 phá pivot; AG02 thêm "
            "higher-low/lower-high, AG03 H1 EMA20, AG04 giờ cash. Chạm yếu "
            "tiêu thụ cơ hội, không thử lại. SL ngoài cả hai pivot và toàn nhịp "
            "từ tâm swing bảo vệ tới xác nhận; token giữ thời điểm M15 gốc. "
            "Một số bộ tăng win rate nhưng chỉ còn vài entry mỗi tháng.",
        ),
        (
            run_m15_break_entry,
            "Entry trực tiếp sau M15 phá pivot · TP cố định 2,25R",
            "AH01 entry open sau M15 phá pivot đã xác nhận; AH02 thêm "
            "higher-low/lower-high, AH03 H1 EMA20, AH04 giờ cash. Giữ SL "
            "ngoài cả hai pivot và toàn nhịp từ tâm swing bảo vệ tới BOS, "
            "ATR M5 biết trước nến xác nhận. Entry trực tiếp tăng tần suất "
            "so với retest nhưng chưa giữ profit và win rate của S04.",
        ),
        (
            run_m15_failed_break,
            "M15 phá thất bại rồi đóng lấy lại pivot · TP cố định 2,25R",
            "AI01 đóng M5 lấy lại pivot sau M15 displacement; AI02 giữ thêm "
            "đúng một nến, AI03 H1 thuận hướng fade, AI04 giờ cash. SL ngoài "
            "hai pivot và toàn nhịp từ tâm swing gốc tới reclaim; token giữ "
            "thời điểm M15 gốc. Cả bốn bộ profit trung bình âm. AI01 có gap "
            "làm equity xuống 8.884,53 USD dù planned risk lúc vào đúng 1%.",
        ),
        (
            run_m15_fvg_entry,
            "Entry trực tiếp lần respect đầu của FVG M15 · TP cố định 2,25R",
            "AJ01 entry open sau M15 retest FVG rồi đóng từ chối; AJ02 giữ "
            "thêm đúng một nến M5, AJ03 H1 EMA20, AJ04 giờ cash. SL ngoài "
            "toàn đoạn từ nến formation đầu tới xác nhận; token là hai cực "
            "trị M5 gốc hình thành gap. Ngày trống ít hơn S04 nhưng profit, "
            "win và số tháng dương chưa đủ để thay thế.",
        ),
        (
            run_m15_fvg_formation_entry,
            "Entry sau FVG M15 vừa hình thành · TP cố định 2,25R",
            "AK01 vào open sau formation FVG M15 đã đóng; AK02 H1 EMA20, "
            "AK03 H1 EMA20/50, AK04 giờ cash. SL ngoài cả ba nến formation "
            "và giữ thời điểm hai cực trị M5 gốc. Tần suất AK01/02 khoảng "
            "48–57 entry/tháng nhưng profit âm. AK01/02/03 có equity dưới "
            "sàn và margin tại close vượt equity; không chọn để thay S04.",
        ),
        (
            run_m15_fvg_m5_touch,
            "M5 rút chân lần chạm đầu FVG M15 · TP cố định 2,25R",
            "AL01 M5 chạm đầu FVG M15 rồi đóng từ chối; AL02 giữ thêm một nến, "
            "AL03 H1 EMA20, AL04 giờ cash. SL ngoài toàn formation tới touch, "
            "khóa vùng bằng hai cực trị M5 gốc. Không đủ profit và tần suất; "
            "đã kiểm toán đủ lệnh, BE, cờ chất lượng và account.",
        ),
        (
            run_shared_source_confirmation,
            "AE03 lọc chất lượng nến theo nguồn · TP cố định 2,25R",
            "AN01 đối chứng AE03 chính xác; AN02 lọc opening range, AN03 lọc S04, "
            "AN04 cả hai. Nến cần thân thuận hướng ít nhất 0,25 ATR gốc và close "
            "ở phần tư ngoài cùng. AN03 chỉ tăng win từ 33,80% lên 34,00%; "
            "profit 4,60R/tháng, 43,10 entry, vẫn có gap xuyên sàn và margin. "
            "So sánh với AE03 do người dùng chọn, giữ S04 làm tham chiếu.",
        ),
        (
            run_shared_source_room,
            "AE03 khoảng tới thanh khoản đối diện · TP cố định 2,25R",
            "AO01 AE03 chính xác; AO02 lọc opening range, AO03 lọc S04, AO04 cả hai. "
            "Chỉ nhận khi TP 2,25R không vượt mức thanh khoản M5/ngày đối diện "
            "đã biết và chưa bị xuyên. Dùng open/spread thực thi, giữ nguyên "
            "nguồn, SL, TP, BE và khóa vùng. AO02 win 34,79%/4,05R nhưng chỉ còn "
            "31,81 entry/tháng; AO04 mất nhiều lệnh và profit gần bằng 0.",
        ),
        (
            run_shared_source_retest,
            "AE03 thay breakout bằng retest · TP cố định 2,25R",
            "AP01 đối chứng AE03 chính xác; AP02 retest gốc, AP03 H1 tại retest, "
            "AP04 H1 tại cả break và retest. Giữ ATR break, toàn vùng SL và "
            "hai cực trị formation gốc. Scanner gốc chờ qua các touch yếu. "
            "Profit 3,47–3,74R/tháng, win 33,70–34,36%, chỉ 31–35 entry; "
            "các bộ retest còn năm close vượt margin. Chưa chọn thay thế.",
        ),
        (
            run_opening_local_protection,
            "AE03 SL theo cấu trúc retest gần entry · TP cố định 2,25R",
            "AQ01 AE03 chính xác; AQ02 SL ngoài mép đã phá, râu retest và "
            "nến gốc đối hướng sau break trong ba nến trước. AQ03 giữ đúng "
            "một nến, AQ04 thêm H1 tại nến giữ. Hai cực trị opening range "
            "gốc chỉ là token khóa vùng, không mô tả bảo vệ SL gần entry. "
            "Profit 2,15–2,67R, win 32,65–33,11%, 28–32 entry; không cải thiện.",
        ),
        (
            run_shared_source_trend,
            "AE03 đồng thuận H1 theo từng nguồn · TP cố định 2,25R",
            "AR01 AE03 chính xác; AR02 lọc opening, AR03 S04, AR04 cả hai. "
            "H1 đã đóng cần giá, slope EMA20 và EMA50 thuận hướng, warmup 100 giờ. "
            "Giữ nguyên entry/SL/token/ID của nguồn được nhận. AR02 đạt 4,84R, "
            "34,29% win, 41,76 entry và 15/21 tháng dương; cải thiện nhỏ, "
            "số ngày trống tăng và chín close vượt margin. Chưa chọn thay thế.",
        ),
        (
            run_shared_source_protection,
            "AR02 thêm swing M15 bảo vệ SL · TP cố định 2,25R",
            "AS01 AR02 chính xác; AS02 swing M15 tùy có cho S04, AS03 bắt buộc "
            "swing cho S04, AS04 tùy có cho cả hai. Swing đã xác nhận với hai "
            "nến mỗi phía, còn hiệu lực và không quá ba giờ; SL bao vùng gốc "
            "và toàn đoạn từ swing tới source, buffer ATR gốc. Token khóa vùng "
            "và ưu tiên gốc giữ nguyên. AS03 win 35,35% nhưng chỉ còn 30,81 entry "
            "và 13 tháng dương; chưa đạt yêu cầu đồng thời.",
        ),
        (
            run_shared_source_m5_protection,
            "AR02 thêm swing M5 bảo vệ SL · TP cố định 2,25R",
            "AT01 AR02 chính xác; AT02 swing M5 tùy có cho S04, AT03 bắt buộc "
            "cho S04, AT04 tùy có cho cả hai. Swing width2 đã xác nhận, còn "
            "hiệu lực, tuổi tối đa 60 phút; SL bao union gốc và toàn đoạn "
            "từ tâm swing tới source. ATR, token khóa vùng và ưu tiên gốc "
            "giữ nguyên. AT04 đạt 5,69R, 35,21% win và 39,05 entry; chỉ "
            "14 tháng dương, 125 ngày trống. Chưa đạt yêu cầu đồng thời.",
        ),
        (
            run_shared_source_base_m5_protection,
            "AE03 thêm swing M5 bảo vệ SL · TP cố định 2,25R",
            "AU01 AE03 chính xác; AU02 swing M5 tùy có cho S04, AU03 bắt buộc "
            "cho S04, AU04 tùy có cho cả hai. Không thêm bộ lọc H1 AR02; "
            "giữ H1 slope gốc của O02. Swing M5 và union/token/ATR như AT. "
            "AU03 đạt 5,33R, 34,36% win, 40,43 entry, 14 tháng dương và "
            "109 ngày trống; chưa cải thiện độ đều. AU04 có 15 tháng dương "
            "nhưng gap xuyên sàn. Chưa chọn thay thế.",
        ),
        (
            run_shared_source_required_local_protection,
            "S04 bắt buộc swing M5, opening tùy có · TP cố định 2,25R",
            "AV01 AU03 chính xác; AV02 giữ yêu cầu bảo vệ S04, rồi bảo vệ "
            "opening khi có swing. Hai bước dùng parent gốc từ journal chưa "
            "merge, giữ token/ATR/priority gốc. AV02 đạt 5,80R, 34,90% win, "
            "39,81 entry và 15 tháng dương; 109 ngày trống, có chạm dưới sàn. "
            "Chưa đạt yêu cầu đồng thời.",
        ),
        (
            run_shared_source_protected_confirmation,
            "SL swing M5 và chất lượng nến S04 · TP cố định 2,25R",
            "AW01 AV02 chính xác; AW02 lọc nến S04 có thân thuận hướng ít nhất "
            "0,25 ATR gốc và close trong một phần tư thuận hướng của nến. "
            "Lọc parent gốc trước bảo vệ SL và ghép nguồn; opening không lọc "
            "chất lượng. AW02 đạt 4,46R, 34,21% win, 38,38 entry; "
            "15 tháng dương, 104 ngày trống nhưng còn vi phạm sàn. Hai cảnh báo "
            "margin là bound bảo thủ; không có vi phạm margin thực. "
            "Giữ token, ưu tiên, TP và BE; chưa chọn thay thế.",
        ),
        (
            run_av02_opening_followthrough,
            "AV02 chờ một nến giữ breakout opening · TP cố định 2,25R",
            "AX01 AV02 chính xác; AX02 chỉ nhận opening khi nến M5 kế tiếp "
            "đóng thuận hướng và vượt biên gốc ít nhất một tick. Không cần "
            "touch, không thử lại. SL bao cả nến giữ; token cấu trúc gốc "
            "không đổi. AX02 còn 3,61R, 33,55% win, 29,86 entry và "
            "12 tháng dương; không thay AV02 được người dùng chọn.",
        ),
        (
            run_av02_opening_liquidity_sweep,
            "AV02 opening sau sweep thanh khoản · TP cố định 2,25R",
            "AY01 AV02 chính xác; AY02 yêu cầu opening có sweep thanh khoản "
            "đã biết và đóng phục hồi, còn trong 12 nến. SL bao toàn nhịp "
            "sweep tới tín hiệu, entry không trì hoãn. AY02 đạt 4,85R, "
            "35,14% win, 31,86 entry và 13 tháng dương; mức tăng win nhỏ "
            "đổi lấy giảm profit và số lệnh, chưa thay AV02.",
        ),
        (
            run_av02_final_enhancements,
            "Năm lượt cải thiện AV02 cuối · TP cố định 2,25R",
            "AZ01 AV02 chính xác; năm lượt độc lập kiểm tra chất lượng nến "
            "opening, đồng thuận H1, swing M5 bắt buộc cho opening, toàn nhịp "
            "sweep bảo vệ S04 và hoạt động tick opening. Mỗi lượt phải tăng "
            "cả win ròng và R/tháng so với AV02; không yêu cầu mức tăng tối thiểu "
            "hoặc win trên 40%. AZ03 đạt 6,23R, 35,87% win và 16 tháng dương, "
            "tăng cả win và R so với AV02. Số lệnh và ngày chốt lãi giảm; "
            "không mở thêm lượt tối ưu.",
        ),
    ]
    counts = dict(cycles=0, trades=0, source_candidates=0)
    for module, title, description in units:
        root = module.OUT
        for name in ("manifest.json", "summary.json", "declaration.json", "report.html"):
            target = root / ("primary-run-" + name)
            if not target.exists():
                target.write_bytes((root / name).read_bytes())
        if module in (
            run_shared_source_m5_protection,
            run_shared_source_base_m5_protection,
            run_shared_source_required_local_protection,
            run_shared_source_protected_confirmation,
            run_av02_opening_followthrough,
            run_av02_opening_liquidity_sweep,
            run_av02_final_enhancements,
        ):
            target = root / "primary-run-implementation-snapshots.json"
            primary = json.loads((root / "primary-run-manifest.json").read_text())
            expected = primary["files"]["implementation-snapshots.json"]
            if not target.exists():
                original_metadata = root / "implementation-snapshots.json"
                assert digest(original_metadata) == expected
                target.write_bytes(original_metadata.read_bytes())
            assert digest(target) == expected
        summary = json.loads((root / "summary.json").read_text())
        for p in summary["profiles"]:
            p["label"] = module.LABELS[p["profile"]]
            p["campaign_policy_applied"] = p["profile"] not in ("S04", "M01")
            p["declared_target_r"] = declared_target(module, p["profile"])
            p["fixed_target_compatible"] = p["declared_target_r"] == 2.25
            if p["profile"] != "S04" or not all_profiles:
                all_profiles.append(
                    p | dict(family=root.name, report="../" + root.name + "/report.html")
                )
        assert not any(p["promotion_eligible"] for p in summary["profiles"])
        data = {
            name: read_csv(root / (name + ".csv"))
            for name in ("monthly", "trades", "daily", "weekly", "decisions")
        }
        counts["cycles"] += len(data["monthly"])
        counts["trades"] += len(data["trades"])
        counts["source_candidates"] += len(data["decisions"])
        output = render(
            summary,
            data["monthly"],
            data["trades"],
            data["daily"],
            data["weekly"],
            data["decisions"],
            module.LABELS,
        )
        output = output.replace(
            "Một lệnh mỗi vùng: cấu trúc M5 mới và retest", "Một lệnh mỗi vùng: " + title
        )
        output = output.replace(
            "<title>Cấu trúc mới và retest</title>", "<title>" + title + "</title>"
        )
        output = output.replace("</h1>", "</h1><p>" + description + "</p>", 1)
        if module is run_opening_range:
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có vùng mới hoàn tất\n"
                "và hai cực trị vùng mới hình thành sau entry trước.",
            )
            assert "hai pivot hình thành" not in output
        if module in (run_sweep_reversal, run_early_sweep):
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có reversal mới hoàn tất\n"
                "và cả hai cực trị cấu trúc hình thành sau entry trước.",
            )
        if module is run_early_sweep:
            output = output.replace("TP 2,25R.", "TP 1,5R cho E01/E02/E04; 2,25R cho S04/E03.")
        if module is run_new_zone_structure:
            output = output.replace("TP 2,25R.", "TP 2,25R; riêng B04 dùng 1,5R.")
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có IFVG hoặc OB mới\n"
                "với cả hai cực trị vùng hình thành sau entry trước.",
            )
            output = output.replace(
                "SL bao toàn nhịp đã biết, buffer 0,25 ATR gốc.",
                "B01 dùng SL gốc làm đối chứng; B02/B04 bao toàn đoạn sweep, "
                "B03 thêm swing đã xác nhận. Buffer 0,25 ATR gốc.",
            )
        if module is run_minute_pullback:
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Các bộ L khóa vùng sau thoát; cả hai cực trị cấu trúc mới phải hình thành "
                "sau entry thực tế trước. Vùng khóa là toàn khoảng risk; "
                "reset theo tháng nghiên cứu.",
            )
            output = output.replace("r.profile==='S04'", "['S04','M01'].includes(r.profile)")
            output = output.replace(
                "SL bao toàn nhịp đã biết, buffer 0,25 ATR gốc.",
                "L01: SL bao toàn đoạn sweep; L02/L03/L04: SL bao ba nến hình thành FVG, "
                "buffer 0,25 ATR gốc. M01 giữ SL S04 gốc. "
                "Bid OHLC + spread M1, sàn spread 1,52 điểm; không có lịch sử tick bid/ask.",
            )
        if module is run_value_reversion:
            output = output.replace("TP 2,25R.", "TP 1,5R cho Q01/Q03/Q04; 2,25R cho S04/Q02.")
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Vùng trùng cần stretch và cấu trúc đảo chiều mới, cả hai nến tạo "
                "cực trị cấu trúc sau entry trước. Đợt giá cũ khóa tới khi close về giá "
                "trung bình đã đóng băng; gap thật xóa state và chờ warmup. "
                "Q03 chỉ nhận source/entry trong giờ cash 09:30–16:00 New York, "
                "không tạo fill thoát giả khi phiên kết thúc. Chạm bằng râu trước "
                "close xác nhận cũng tiêu thụ cơ hội; không vào đuổi sau chạm mục tiêu.",
            )
        if module is run_value_rejection:
            output = output.replace("TP 2,25R.", "TP 1,5R cho W01/W03/W04; 2,25R cho S04/W02.")
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Vùng trùng cần đợt quét biên mới và cả hai nến tạo cực trị sau entry trước. "
                "Cơ hội đã dùng khóa tới khi close về mean cũ hoặc 20 nến tham chiếu hoàn toàn "
                "mới và close vượt mean mới. Reset tham chiếu không xóa khóa vùng có entry. "
                "Gap thật xóa source state và chờ warmup. Chạm mean bằng râu cũng tiêu thụ "
                "cơ hội. W03 chỉ nhận source/entry giờ cash 09:30–16:00 New York; "
                "đóng phiên không mở khóa hoặc tạo fill thoát giả.",
            )
        if module is run_compression_break:
            output = output.replace("TP 2,25R.", "TP 2,25R cho S04/C01/C03/C04; C02 dùng 1,5R.")
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Vùng trùng cần hộp tích lũy mới và hai cực trị cấu trúc sau entry trước. "
                "Hộp cố định có một cơ hội phá, kể cả bị loại vì nến yếu, quét hai mép, "
                "open ngoài hộp hoặc ngoài giờ. Không nâng cấp cơ hội cũ. "
                "Hộp hết hạn sau sáu nến; hộp tiếp theo cần sáu nến tham chiếu bắt đầu "
                "hoàn toàn sau lần thử trước. C03 chỉ nhận source/entry giờ cash New York; "
                "đóng phiên không mở khóa hoặc tạo fill thoát giả. "
                "Cực trị hộp là giá quan sát, không là pivot mới đã xác nhận.",
            )
        if module is run_failed_compression:
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Vùng trùng cần hộp mới và cả hai cực trị cấu trúc sau entry trước. "
                "Mỗi hộp một lần thử, reclaim yếu đầu tiên cũng tiêu thụ cơ hội. "
                "Hộp tiếp theo cần sáu nến tham chiếu hoàn toàn mới. "
                "TP luôn 2,25R, không kéo hoặc chốt từng phần. BE chỉ sau close trước >1R "
                "và quét cực trị sáu nến đã biết rồi đóng từ chối, thân ngược ít nhất 0,25 ATR. "
                "Stop BE hiệu lực từ nến sau. SL ngoài toàn đoạn giá đã biết và buffer ATR; "
                "risk 1% chỉ tính lot. K02 giờ cash NY; K04 H1 EMA20 đã đóng thuận hướng.",
            )
        if module is run_trend_value_pullback:
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Vùng trùng cần pullback mới và cả hai cực trị cấu trúc sau entry trước. "
                "Một cơ hội phục hồi mỗi lần chạm; nến xác nhận yếu đầu tiên cũng khóa cơ hội. "
                "Tham chiếu sáu nến mới hoàn toàn sau lần thử trước. Close xuyên EMA50 đã "
                "khóa hủy setup. TP luôn 2,25R; không kéo hoặc chốt từng phần. "
                "BE cần close trước >1R và quét cực trị sáu nến đã biết rồi đóng từ chối, "
                "thân ngược ít nhất 0,25 ATR; hiệu lực từ nến sau. "
                "SL ngoài toàn đoạn giá với buffer ATR/tick, risk 1% chỉ tính lot. "
                "U02 giờ cash NY; U04 H1 EMA20 đã đóng thuận hướng. "
                "Token cực trị là quan sát, không là pivot hoặc giá đã bị break tại recovery.",
            )
        if module is run_inside_expansion:
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Một cơ hội mỗi cụm inside, quét hai phía hoặc breakout yếu đầu tiên khóa cụm. "
                "Mother mới phải mở sau lần thử trước; vùng trùng cần cả hai cực trị mới "
                "hình thành sau entry trước. Token là cực trị quan sát, không là pivot. "
                "TP luôn 2,25R. BE cần close trước >1R và sweep/rejection thanh khoản sáu nến; "
                "hiệu lực từ nến sau. I02 H1 EMA20; I03 giờ cash; I04 chỉ BUY.",
            )
        if module is run_rsi_exhaustion:
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Một cơ hội phục hồi mỗi đợt RSI cực đoan; xác nhận yếu cũng khóa cơ hội. "
                "Cần RSI trung tính ở nến sau và ba nến tham chiếu hoàn toàn mới. "
                "Vùng trùng cần cả hai cực trị sau entry trước. Token là cực trị quan sát, "
                "không khẳng định có phá mức giá tham chiếu. TP luôn 2,25R. "
                "BE cần close trước >1R và sweep/rejection thanh khoản sáu nến; "
                "hiệu lực từ nến sau. J02 H1 EMA20; J03 giờ cash; J04 chỉ BUY.",
            )
        if module is run_m15_context:
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Vùng trùng cần IFVG hoặc OB mới với cả hai cực trị hình thành sau "
                "entry trước; vùng khóa bao toàn khoảng risk. M15 là ba nến M5 thật "
                "đã hoàn tất; thiếu slot xóa ATR và bối cảnh, không suy diễn nến. "
                "M15 dùng ATR 14 nến trước, pending tối đa ba giờ và active sáu giờ "
                "từ formation. Sau gap M5 cần một M15 hoàn tất thật sau gap. "
                "TP luôn 2,25R. BE cần close trước >1R và sweep/rejection thanh khoản "
                "sáu nến; hiệu lực từ nến sau. SL ngoài cấu trúc và buffer ATR/tick.",
            )
            output = output.replace(
                "SL bao toàn nhịp đã biết, buffer 0,25 ATR gốc.",
                "R01 giữ union IFVG/OB, sweep và origin; R02/R03/R04 thêm toàn đoạn "
                "sweep tới xác nhận. Buffer max(tick, 0,25 ATR M5 gốc).",
            )
        if module in (run_h1_trend_zone, run_activity_confirmed_zone):
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Vùng trùng cần IFVG hoặc OB mới với cả hai cực trị hình thành sau "
                "entry trước; vùng khóa bao toàn khoảng risk. H1 EMA20/50 từ nến "
                "đã đóng, warmup 100 giờ quan sát. Bối cảnh cần mới ở đầu giờ UTC "
                "và một H1 thật hoàn tất sau gap M5. Clock xu hướng không phải "
                "clock respect FVG. TP luôn 2,25R. BE cần close trước >1R và "
                "sweep/rejection thanh khoản sáu nến; hiệu lực từ nến sau.",
            )
            output = output.replace(
                "SL bao toàn nhịp đã biết, buffer 0,25 ATR gốc.",
                "D01 giữ union IFVG/OB, sweep và origin; D02/D03/D04 thêm toàn "
                "đoạn sweep tới xác nhận. Buffer max(tick, 0,25 ATR M5 gốc)."
                if module is run_h1_trend_zone
                else "Z01..Z04 giữ union IFVG/OB, sweep, origin và toàn đoạn sweep tới "
                "xác nhận; bộ lọc hoạt động không tạo cấu trúc mới. "
                "Buffer max(tick, 0,25 ATR M5 gốc).",
            )
        if module is run_confirmed_zone_retest:
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Vùng trùng cần IFVG hoặc OB mới với cả hai cực trị hình thành sau "
                "entry trước; retest không tạo token cấu trúc mới. Lần chạm midpoint "
                "đầu tiêu thụ cơ hội, kể cả nến yếu. Gap, mất H1, hết sáu nến hoặc "
                "chạm stop vùng gốc hủy pending. Giá khớp sau spread/slippage phải "
                "tốt hơn close tham chiếu ít nhất một tick. TP luôn 2,25R. "
                "BE cần close trước >1R và sweep/rejection thanh khoản sáu nến; "
                "hiệu lực từ nến sau. Risk 1% chỉ tính lot.",
            )
            output = output.replace(
                "SL bao toàn nhịp đã biết, buffer 0,25 ATR gốc.",
                "SL ngoài union IFVG/OB, sweep, origin, toàn đoạn sweep tới "
                "setup gốc và mọi nến tới retest. Buffer max(tick, 0,25 ATR gốc).",
            )
        if module is run_presession_range_reclaim:
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Vùng trùng cần biên tham chiếu và cực trị sweep gốc đều hình thành "
                "sau entry trước; nến giữ mức không tạo token mới. Vùng trước phiên "
                "cần đủ 12 nến liên tục, lần xuyên một tick đầu khóa cả cửa sổ. "
                "Quét hai phía, xác nhận yếu, gap hoặc hold thất bại đều tiêu thụ "
                "cơ hội. 03:00 và 14:00 là mốc nghiên cứu. TP luôn 2,25R; "
                "BE cần close trước >1R và sweep/rejection thanh khoản sáu nến, "
                "hiệu lực từ nến sau. Risk 1% chỉ tính lot.",
            )
            output = output.replace(
                "SL bao toàn nhịp đã biết, buffer 0,25 ATR gốc.",
                "SL ngoài biên đã quét và toàn đoạn sweep tới xác nhận. "
                "Buffer max(tick, 0,25 ATR của 14 nến trước sweep).",
            )
        if module is run_retained_h1_respect:
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Vùng trùng cần IFVG/OB mới với cả hai cực trị hình thành sau entry "
                "trước; context H1 không tạo token M5 mới. Vùng H1 giữ tuổi từ "
                "formation gốc, first touch thất bại không thử lại. Pending tối đa "
                "12 giờ; active tối đa 24 giờ. Gap chưa được nhận diện xóa mọi vùng. "
                "TP luôn 2,25R; BE cần close trước >1R và sweep/rejection thanh khoản "
                "sáu nến, hiệu lực từ nến sau. Risk 1% chỉ tính lot.",
            )
            output = output.replace(
                "SL bao toàn nhịp đã biết, buffer 0,25 ATR gốc.",
                "SL ngoài union IFVG/OB, sweep, origin và toàn đoạn sweep tới "
                "xác nhận; buffer max(tick, 0,25 ATR M5 gốc).",
            )
        if module is run_h1_liquidity_reclaim:
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Vùng trùng cần IFVG/OB mới với cả hai cực trị hình thành sau entry "
                "trước. Bias H1 không tạo token M5 mới. Lần xuyên mức H1 đầu tiêu "
                "thụ mức dù xác nhận yếu; quét hai hướng hủy bias. Mức cực trị bằng "
                "nhau giữ token gốc khi cửa sổ dịch chuyển. TP luôn 2,25R; BE cần "
                "close trước >1R và sweep/rejection thanh khoản sáu nến, hiệu lực "
                "từ nến sau. Risk 1% chỉ tính lot.",
            )
            output = output.replace(
                "SL bao toàn nhịp đã biết, buffer 0,25 ATR gốc.",
                "SL ngoài union IFVG/OB, sweep, origin và toàn đoạn sweep tới "
                "xác nhận; buffer max(tick, 0,25 ATR M5 gốc).",
            )
        if module is run_target_liquidity_room:
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Vùng trùng cần IFVG/OB mới với cả hai cực trị hình thành sau entry "
                "trước; barrier thanh khoản không tạo token mới. Chỉ dùng giá và "
                "mức đã biết tại open, spread sau phí giống tài khoản. SELL chuyển "
                "barrier bid sang ask theo spread hiện tại; spread tương lai chưa biết. "
                "Không có barrier phía trước được ghi rõ, không suy ra mức giả. "
                "TP luôn 2,25R; BE cần close trước >1R và sweep/rejection thanh khoản "
                "sáu nến, hiệu lực từ nến sau. Risk 1% chỉ tính lot.",
            )
            output = output.replace(
                "SL bao toàn nhịp đã biết, buffer 0,25 ATR gốc.",
                "SL ngoài union IFVG/OB, sweep, origin và toàn đoạn sweep tới "
                "xác nhận; buffer max(tick, 0,25 ATR M5 gốc).",
            )
        if module in (
            run_shared_source_confirmation,
            run_shared_source_room,
            run_shared_source_retest,
            run_opening_local_protection,
            run_shared_source_trend,
            run_shared_source_protection,
            run_shared_source_m5_protection,
            run_shared_source_base_m5_protection,
            run_shared_source_required_local_protection,
            run_shared_source_protected_confirmation,
            run_av02_opening_followthrough,
            run_av02_opening_liquidity_sweep,
            run_av02_final_enhancements,
        ):
            control = {
                run_shared_source_confirmation: "AN01",
                run_shared_source_room: "AO01",
                run_shared_source_retest: "AP01",
                run_opening_local_protection: "AQ01",
                run_shared_source_trend: "AR01",
                run_shared_source_protection: "AS01",
                run_shared_source_m5_protection: "AT01",
                run_shared_source_base_m5_protection: "AU01",
                run_shared_source_required_local_protection: "AV01",
                run_shared_source_protected_confirmation: "AW01",
                run_av02_opening_followthrough: "AX01",
                run_av02_opening_liquidity_sweep: "AY01",
                run_av02_final_enhancements: "AZ01",
            }[module]
            output = output.replace(
                f"<option>{control}</option>", f"<option selected>{control}</option>"
            )
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Mọi nguồn dùng chung khóa toàn vùng risk; muốn dùng lại vùng trùng "
                "cần cả hai cực trị cấu trúc gốc hình thành sau entry trước. "
                "Không đổi token, ưu tiên nguồn hoặc đặt lại vùng khóa khi lọc entry.",
            )
            output = output.replace(
                "SL bao toàn nhịp đã biết, buffer 0,25 ATR gốc.",
                "SL ngoài union gốc S04 hoặc toàn nhịp opening range, buffer "
                "max(tick, 0,25 ATR gốc); risk 1% chỉ tính lot. TP luôn 2,25R; "
                "BE cần close trước >1R và sweep/rejection thanh khoản đã biết.",
            )
            output = output.replace(
                "<p>Win ròng dùng",
                "<p>Đối chứng tái tạo AE03 chính xác; các thay đổi được so với AE03. "
                "S04 giữ làm tham chiếu. Chưa chọn bộ thay thế; gap có thể làm lỗ "
                "vượt risk dự kiến và xuyên sàn.</p><p>Win ròng dùng",
            )
            if module is run_shared_source_confirmation:
                output = output.replace(
                    "<p>Win ròng dùng",
                    "<p>Kiểm toán: AN03 có gap làm equity xuống 8.889,57 USD "
                    "(AE03: 8.985,34) và 5 close có margin vượt equity (AE03: 4). "
                    "Mức tăng win 0,20 điểm phần trăm chưa đủ để chọn thay thế.</p>"
                    "<p><a href='diagnostic.html'>Phân rã lệnh thực AE03</a></p><p>Win ròng dùng",
                )
            elif module is run_shared_source_room:
                output = output.replace(
                    "<p>Win ròng dùng",
                    "<p>Kiểm toán: AO02 không xuyên sàn nhưng có 9 close margin "
                    "vượt equity, so với 4 ở AE03. AO03 xuyên sàn hai tháng; "
                    "AO04 profit trung bình gần 0. Không chọn bộ thay thế.</p><p>Win ròng dùng",
                )
            elif module is run_shared_source_retest:
                output = output.replace(
                    "<p>Win ròng dùng",
                    "<p>Kiểm toán: AP02–AP04 không xuyên sàn nhưng có năm close "
                    "margin vượt equity; đối chứng AE03 có bốn và gap xuống "
                    "8.985,34 USD. Win tăng ít, profit và số lệnh giảm.</p><p>Win ròng dùng",
                )
            elif module is run_opening_local_protection:
                output = output.replace(
                    "SL ngoài union gốc S04 hoặc toàn nhịp opening range, buffer ",
                    "AQ01 giữ union gốc S04/opening; AQ02–AQ04 giữ SL gốc S04 "
                    "và dùng union retest/nến gốc cho opening. Buffer ",
                )
                output = output.replace(
                    "<p>Win ròng dùng",
                    "<p>Kiểm toán: AQ02–AQ04 không xuyên sàn nhưng còn năm close "
                    "margin vượt equity; đối chứng AE03 có bốn và gap xuống "
                    "8.985,34 USD. SL dựa vào cấu trúc gần entry làm giảm cả "
                    "profit và win. Không chọn thay thế.</p><p>Win ròng dùng",
                )
            elif module is run_shared_source_trend:
                output = output.replace(
                    "<p>Win ròng dùng",
                    "<p>AR02 tăng win từ 33,80% lên 34,29%, profit 4,58R lên "
                    "4,84R và số tháng dương 14 lên 15. Entry giảm 44,76 xuống "
                    "41,76; ngày trống tăng 108 lên 117. Có chín close với margin "
                    "vượt equity so với bốn ở AE03; "
                    "kết quả thăm dò chưa đủ chọn thay thế.</p><p>Win ròng dùng",
                )
            elif module is run_shared_source_protection:
                output = output.replace(
                    "SL ngoài union gốc S04 hoặc toàn nhịp opening range, buffer ",
                    "SL ngoài union gốc S04/opening và toàn đoạn swing M15 còn "
                    "hiệu lực tới source khi áp dụng bảo vệ. Buffer ",
                )
                output = output.replace(
                    "Đối chứng tái tạo AE03 chính xác; các thay đổi được so với AE03.",
                    "Đối chứng tái tạo AR02 chính xác; giữ AE03 làm mốc ban đầu.",
                )
                output = output.replace(
                    "<p>Win ròng dùng",
                    "<p>AS03 tăng win lên 35,35% và giữ 4,20R/tháng; số lệnh "
                    "chỉ 30,81/tháng, 13 tháng dương. SL rộng hơn theo swing "
                    "không tự tạo đủ cơ hội hoặc ổn định tháng. Kiểm toán không "
                    "ghi nhận xuyên sàn hoặc vượt margin ở AS03; AS02 và AS04 "
                    "còn năm close vượt margin mỗi bộ, AS01 có chín.</p><p>Win ròng dùng",
                )
            elif module is run_shared_source_m5_protection:
                output = output.replace(
                    "SL ngoài union gốc S04 hoặc toàn nhịp opening range, buffer ",
                    "SL ngoài union gốc S04/opening và toàn đoạn swing M5 còn "
                    "hiệu lực tới source khi áp dụng bảo vệ. Buffer ",
                )
                output = output.replace(
                    "Đối chứng tái tạo AE03 chính xác; các thay đổi được so với AE03.",
                    "Đối chứng tái tạo AR02 chính xác; giữ AE03 làm mốc ban đầu.",
                )
                output = output.replace(
                    "<p>Win ròng dùng",
                    "<p>AT04 đạt 5,69R/tháng, win 35,21% và 39,05 entry/tháng. "
                    "So với AE03, profit và win tăng nhưng entry giảm, tháng "
                    "dương vẫn 14/21 và ngày trống tăng 108 lên 125. AT03 "
                    "đạt 5,56R, 35,00%, 36,43 entry. Chưa chọn bộ thay thế; "
                    "kiểm toán không ghi nhận xuyên sàn, vượt margin tại close, "
                    "vi phạm planned risk hoặc khóa vùng ở AT03/AT04. Đây là "
                    "quan sát trong mẫu. AT02 còn bốn close vượt margin, AT01 "
                    "có chín.</p><p>Win ròng dùng",
                )
            elif module is run_shared_source_base_m5_protection:
                output = output.replace(
                    "SL ngoài union gốc S04 hoặc toàn nhịp opening range, buffer ",
                    "SL ngoài union gốc S04/opening và toàn đoạn swing M5 còn "
                    "hiệu lực tới source khi áp dụng bảo vệ. Buffer ",
                )
                output = output.replace(
                    "<p>Win ròng dùng",
                    "<p>AU03 giữ nguồn AE03, thêm swing M5 bắt buộc cho S04: "
                    "5,33R/tháng, 34,36% win, 40,43 entry; 14 tháng dương và "
                    "109 ngày trống. Không ghi nhận xuyên sàn hoặc vượt margin "
                    "tại close trong mẫu. AU04 có 15 tháng dương nhưng gap "
                    "làm equity xuống 8.882,12 USD; AU02 xuống 8.882,00 USD. "
                    "AU01/AU02 còn bốn close vượt margin mỗi bộ. Chưa đạt "
                    "yêu cầu đồng thời.</p><p>Win ròng dùng",
                )
            elif module is run_shared_source_required_local_protection:
                output = output.replace(
                    "SL ngoài union gốc S04 hoặc toàn nhịp opening range, buffer ",
                    "SL ngoài union gốc và toàn đoạn swing M5 tới source: "
                    "S04 bắt buộc có swing, opening tùy có. Buffer ",
                )
                output = output.replace(
                    "Đối chứng tái tạo AE03 chính xác; các thay đổi được so với AE03.",
                    "Đối chứng tái tạo AU03 chính xác; giữ AE03 làm mốc ban đầu.",
                )
                output = output.replace(
                    "<p>Win ròng dùng",
                    "<p>AV02 đạt 5,80R/tháng, 34,90% win, 39,81 entry và "
                    "15 tháng dương. Có 109 ngày trống, dispersion tháng tăng "
                    "so với AE03. Ngày 18/06/2025 04:05 UTC, sau SL thường "
                    "và phí giữ lệnh, tài khoản đã hết vị thế còn 8.999,77549 "
                    "USD, dưới sàn 0,22451 USD. Đây là equity thực theo "
                    "mô phỏng, không phải chỉ bound bảo thủ. Không ghi nhận "
                    "vượt margin tại close hoặc vi phạm planned risk/khóa vùng "
                    "trong hai bộ. Người dùng chọn AV02 làm nền phát triển, "
                    "chấp nhận khoản hụt 0,22451 USD; giữ nguyên admission sàn "
                    "9.000 USD và risk 1%. Mục tiêu tiếp theo là winrate trên "
                    "40%; chưa đạt mục tiêu này.</p><p>Win ròng dùng",
                )
            elif module is run_shared_source_protected_confirmation:
                output = output.replace(
                    "SL ngoài union gốc S04 hoặc toàn nhịp opening range, buffer ",
                    "SL ngoài union gốc và toàn đoạn swing M5 tới source: "
                    "S04 bắt buộc có swing, opening tùy có. Buffer ",
                )
                output = output.replace(
                    "Đối chứng tái tạo AE03 chính xác; các thay đổi được so với AE03.",
                    "Đối chứng AW01 tái tạo AV02 chính xác; giữ AE03 làm mốc ban đầu.",
                )
                output = output.replace(
                    "<p>Win ròng dùng",
                    "<p>AW02 lọc chất lượng nến S04 trước bảo vệ SL và ghép nguồn. "
                    "Opening không lọc chất lượng; journal chưa ghép giữ mọi parent "
                    "được phép qua từng bước. TP cố định 2,25R, ATR và cấu trúc gốc "
                    "giữ nguyên. AW02 đạt 4,46R/tháng, win 34,21% và 38,38 entry; "
                    "15 tháng dương, 104 ngày trống, dispersion 9,95R. Profit và "
                    "win giảm so với đối chứng AV02. Gap ngày 12/05/2025 "
                    "01:05 UTC làm tài khoản đã hết vị thế còn 8.678,25156 USD, "
                    "dưới sàn 321,74844 USD. Không có close vượt margin thực; "
                    "hai cảnh báo margin trong bảng là bound bảo thủ. "
                    "Chưa chọn bộ thay thế.</p><p>Win ròng dùng",
                )
            elif module is run_av02_opening_followthrough:
                output = output.replace(
                    "SL ngoài union gốc S04 hoặc toàn nhịp opening range, buffer ",
                    "SL ngoài union gốc, toàn nến follow-through opening và "
                    "toàn đoạn swing M5 tới source khi áp dụng bảo vệ. Buffer ",
                )
                output = output.replace(
                    "Đối chứng tái tạo AE03 chính xác; các thay đổi được so với AE03.",
                    "Đối chứng AX01 tái tạo AV02 chính xác, nền được người dùng chọn.",
                )
                output = output.replace(
                    "<p>Win ròng dùng",
                    "<p>AX02 chờ đúng nến M5 kế tiếp giữ breakout opening; nến "
                    "yếu tiêu thụ cơ hội, gap hủy, không thử lại. Entry từ open "
                    "sau xác nhận. Giữ ATR gốc, hai cực trị cấu trúc gốc và ưu "
                    "tiên nguồn; nến giữ không mở lại vùng đã tiêu thụ. S04 "
                    "không trì hoãn. TP cố định 2,25R, BE giữ sweep/rejection. "
                    "AX02 còn 3,61R/tháng, 33,55% win, 29,86 entry và 12/21 "
                    "tháng dương; 157 ngày trống. Không cải thiện AV02, chưa "
                    "đạt winrate trên 40%. Kiểm toán không ghi nhận vi phạm "
                    "sàn, margin tại close, planned risk hoặc khóa vùng ở AX02 "
                    "trong mẫu này; lỗ thực vẫn có thể vượt risk do phí. "
                    "AV02 vẫn là nền được người dùng chọn.</p><p>Win ròng dùng",
                )
            elif module is run_av02_opening_liquidity_sweep:
                output = output.replace(
                    "SL ngoài union gốc S04 hoặc toàn nhịp opening range, buffer ",
                    "SL ngoài union gốc, toàn nhịp sweep tới tín hiệu opening "
                    "và đoạn swing M5 tới source khi áp dụng bảo vệ. Buffer ",
                )
                output = output.replace(
                    "Đối chứng tái tạo AE03 chính xác; các thay đổi được so với AE03.",
                    "Đối chứng AY01 tái tạo AV02 chính xác, nền được người dùng chọn.",
                )
                output = output.replace(
                    "<p>Win ròng dùng",
                    "<p>AY02 yêu cầu opening có sweep thanh khoản cùng hướng "
                    "theo chính sách S04 hiện có: mức đã biết trước nến quét, "
                    "xuyên ít nhất một tick, đóng phục hồi và còn trong 12 nến. "
                    "SL bao toàn bộ nhịp sweep tới source, entry giữ thời điểm "
                    "gốc. Giữ ATR, token cấu trúc, ưu tiên nguồn, TP 2,25R và BE. "
                    "AY02 đạt 4,85R/tháng, win 35,14%, 31,86 entry và 13/21 "
                    "tháng dương; 140 ngày trống. Win chỉ tăng 0,24 điểm phần "
                    "trăm, profit và tần suất giảm; chưa đạt trên 40%. "
                    "Kiểm toán không ghi nhận vi phạm sàn, margin tại close, "
                    "planned risk hoặc khóa vùng ở AY02 trong mẫu này. "
                    "Giữ AV02 làm nền nghiên cứu.</p><p>Win ròng dùng",
                )
            else:
                output = output.replace(
                    "<th>Đủ tiêu chí</th>", "<th>Tiêu chí S04 cũ (lưu)</th>"
                )
                output = output.replace(
                    "SL ngoài union gốc S04 hoặc toàn nhịp opening range, buffer ",
                    "SL ngoài union gốc và toàn đoạn swing M5 tới source: "
                    "S04 bắt buộc có swing, opening tùy có; AZ04 bắt buộc cả hai. "
                    "AZ05 bao thêm toàn nhịp sweep tới source S04. Buffer ",
                )
                output = output.replace(
                    "Đối chứng tái tạo AE03 chính xác; các thay đổi được so với AE03.",
                    "Đối chứng AZ01 tái tạo AV02 chính xác, nền được người dùng chọn.",
                )
                enhancements = [p for p in summary["profiles"] if p["profile"] in module.RULES]
                comparison = (
                    "<h2>Năm lượt cuối so với AV02</h2><p>Tiêu chí: win ròng và "
                    "R/tháng cùng tăng, không yêu cầu mức tăng tối thiểu hoặc "
                    "win trên 40%. Ngày thắng tính tổng PnL ròng các lệnh thoát "
                    "cùng ngày UTC, chỉ gồm 21 tháng đủ; số ngày thắng không gồm "
                    "floating. Năm lượt độc lập, không ghép bộ lọc hoặc thử lượt "
                    "thứ sáu.</p><div class='scroll'><table><tr><th>Bộ</th>"
                    "<th>R/tháng</th><th>Win ròng</th><th>Entry/tháng</th>"
                    "<th>Ngày thắng</th><th>Tháng dương</th><th>Độ lệch tháng R</th>"
                    "<th>Tăng cả win và R</th></tr>"
                    + "".join(
                        f"<tr><td>{p['profile']}</td><td>{p['mean_monthly_r']:.3f}</td>"
                        f"<td>{100 * p['net_win_rate']:.3f}%</td>"
                        f"<td>{p['mean_monthly_entries']:.2f}</td>"
                        f"<td>{p['winning_realized_days_utc']}</td>"
                        f"<td>{p['positive_months']}/21</td>"
                        f"<td>{p['monthly_std_r']:.3f}</td>"
                        f"<td>{'Có' if p['improves_user_criteria'] else 'Không'}</td></tr>"
                        for p in enhancements
                    )
                    + "</table></div>"
                )
                improving = summary["improving_profiles"]
                comparison += (
                    "<p>Bộ tăng cả win và R: "
                    + ", ".join(improving)
                    + ". Xem kiểm toán và rủi ro thực trước khi chọn.</p>"
                    if improving
                    else "<p><strong>Đã thử đủ 5/5 lượt; không bộ nào tăng cả win và R. "
                    "Dừng tối ưu và giữ AV02.</strong></p>"
                )
                comparison += (
                    "<p>AZ03 giữ nền AV02 và yêu cầu opening có giá H1 đóng "
                    "trên EMA20 đang tăng và EMA20 trên EMA50 cho BUY; SELL "
                    "đối xứng. Chỉ dùng H1 đã đóng, S04 không thêm bộ lọc này. "
                    "AZ03: 6,22563R/tháng, win 35,8667%, 35,95 entry, 16 tháng "
                    "dương, dispersion 10,36R. AV02: 5,80438R, 34,8977%, "
                    "39,81 entry, 15 tháng dương, dispersion 10,78R. Ngày chốt "
                    "lãi giảm 171 xuống 158, ngày không entry tăng 109 lên 125 "
                    "và median tháng giảm 8,28 xuống 7,62R. Năm 2026 riêng AZ03 "
                    "còn 5,76R/tháng so với AV02 6,30R; mức tăng tổng mẫu chủ yếu "
                    "đến từ năm 2025. Đây là cải thiện trong mẫu, chưa xác nhận "
                    "lợi thế ngoài mẫu. Không ghi nhận vi phạm sàn hoặc margin "
                    "thực ở AZ03; 37 lỗ thực vượt risk dự kiến do phí còn giữ "
                    "nguyên trong kết quả.</p>"
                    "<p>Kiểm toán ghi nhận AZ02 và AZ04 cùng gap ngày "
                    "12/05/2025 01:05 UTC, tài khoản hết vị thế còn "
                    "8.669,12856 USD, dưới sàn 330,87144 USD. AZ05 còn "
                    "8.999,97509 USD sau SL thường và phí; AV02 đối chứng "
                    "còn 8.999,77549 USD. AZ03 và AZ06 không ghi nhận "
                    "xuyên sàn trong mẫu. Không có vi phạm margin tại close "
                    "thực ở cả sáu bộ; không suy ra gap tương lai sẽ an toàn.</p>"
                )
                output = output.replace(
                    "S04 giữ làm tham chiếu. Chưa chọn bộ thay thế; gap có thể làm lỗ ",
                    "S04 giữ làm tham chiếu. AZ03 cải thiện cả win và R trong mẫu; "
                    "gap có thể làm lỗ ",
                )
                output = output.replace("<p>Win ròng dùng", comparison + "<p>Win ròng dùng")
        if module is run_m15_fvg_m5_touch:
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Vùng trùng cần gap M15 mới với cả hai cực trị M5 gốc hình thành "
                "sau entry trước. Lần chạm yếu đầu tiên cũng tiêu thụ cơ hội.",
            )
            output = output.replace(
                "SL bao toàn nhịp đã biết, buffer 0,25 ATR gốc.",
                "SL ngoài toàn đoạn formation M15 tới xác nhận M5, buffer "
                "max(tick, 0,25 ATR M5 gốc). TP luôn 2,25R; BE cần quét thanh khoản "
                "đã biết rồi đóng từ chối, áp dụng từ open sau.",
            )
        if module is run_shared_source_book:
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Mọi nguồn dùng chung một khóa toàn vùng risk; vùng trùng cần "
                "cả hai cực trị cấu trúc gốc hình thành sau entry trước. Đổi nguồn "
                "không mở lại vùng; vị thế mở trùng vùng bị chặn cả hai hướng. "
                "Cùng hướng/thời điểm chọn physical priority gốc, ghi rõ nguồn bị "
                "loại. AE02 đối chiếu nguồn O02, không tuyên bố account cũ giống "
                "manager hiện tại. TP luôn 2,25R; BE cần close trước >1R và "
                "sweep/rejection thanh khoản sáu nến, hiệu lực từ nến sau.",
            )
            output = output.replace(
                "SL bao toàn nhịp đã biết, buffer 0,25 ATR gốc.",
                "SL ngoài union gốc S04 hoặc toàn nhịp opening range; AE04 thêm "
                "toàn đoạn sweep tới xác nhận cho S04. Buffer max(tick, 0,25 ATR "
                "gốc); risk 1% chỉ tính lot. Không cộng profit của hai account riêng.",
            )
        if module is run_m15_protective_swing:
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Vùng trùng cần IFVG/OB mới với cả hai cực trị M5 gốc hình thành "
                "sau entry trước. Swing M15 bảo vệ không tạo token entry mới. "
                "Toàn union SL là vùng khóa; vị thế mở trùng vùng bị chặn cả hai "
                "hướng. TP luôn 2,25R; BE cần close trước >1R và sweep/rejection "
                "thanh khoản sáu nến, hiệu lực từ nến sau. Risk 1% chỉ tính lot.",
            )
            output = output.replace(
                "SL bao toàn nhịp đã biết, buffer 0,25 ATR gốc.",
                "SL ngoài union IFVG/OB, sweep, origin, toàn đoạn sweep và nhịp "
                "từ tâm swing M15 tới xác nhận khi có swing hợp lệ. Buffer "
                "max(tick, 0,25 ATR M5 gốc); nến đóng xuyên swing hủy bảo vệ, "
                "râu nến được tính vào toàn nhịp. Không có swing: AD02/AD04 dùng "
                "bảo vệ M5; AD03 loại nguồn. SL không siết lại.",
            )
        if module is run_pivot_wick_rejection:
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Pivot M5 width2 phải đã biết trước nến quét. Lần xuyên ít nhất "
                "một tick tiêu thụ pivot dù reclaim, hình nến hay H1 bị loại. "
                "Quét hai phía bị loại; không thử lại cùng pivot. Vùng trùng cần "
                "pivot gốc và cực trị nến quét đều hình thành sau entry trước. "
                "Không coi nến quét là pivot đã xác nhận. TP luôn 2,25R. "
                "BE cần close trước >1R và sweep/rejection thanh khoản sáu nến; "
                "hiệu lực từ nến sau. Risk 1% chỉ tính lot.",
            )
            output = output.replace(
                "SL bao toàn nhịp đã biết, buffer 0,25 ATR gốc.",
                "SL ngoài union mức pivot đã biết và toàn bộ nến trước/nến quét. "
                "Buffer max(tick, 0,25 ATR của 14 nến trước nến quét).",
            )
        if module is run_sweep_break_retest:
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Hai pivot M5 width2 phải đã biết trước sweep. Lần xuyên một tick "
                "tiêu thụ liquidity pivot; lần close phá đầu và lần retest đầu "
                "tiêu thụ cơ hội dù thân nến yếu. Không thay campaign đang chờ. "
                "Vùng trùng cần cả hai pivot gốc hình thành sau entry trước; "
                "thời điểm break/retest không tạo token mới. TP luôn 2,25R. "
                "BE cần close trước >1R và sweep/rejection thanh khoản sáu nến; "
                "hiệu lực từ nến sau. Risk 1% chỉ tính lot.",
            )
            output = output.replace(
                "SL bao toàn nhịp đã biết, buffer 0,25 ATR gốc.",
                "SL ngoài toàn đoạn sweep tới xác nhận và cả hai mức pivot. "
                "Buffer max(tick, 0,25 ATR của 14 nến trước sweep).",
            )
        if module is run_cash_session_value:
            output = output.replace(
                "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
                "và hai pivot hình thành sau entry trước.",
                "Hai pivot cash M5 width2 phải đã biết trước nến arm. Mean chỉ "
                "dùng close đã hoàn thành từ 09:30; hướng khóa sau 30 phút. "
                "Touch đầu tiêu thụ attempt; gap hủy cả phần còn lại của phiên. "
                "Recovery mean không được coi là phá pivot. Vùng trùng cần cả "
                "hai pivot gốc hình thành sau entry trước. TP luôn 2,25R. "
                "BE cần close trước >1R và sweep/rejection thanh khoản sáu nến; "
                "hiệu lực từ nến sau. Risk 1% chỉ tính lot.",
            )
            output = output.replace(
                "SL bao toàn nhịp đã biết, buffer 0,25 ATR gốc.",
                "SL ngoài toàn đoạn từ wing trái swing bảo vệ tới xác nhận "
                "và cả hai mức pivot. Buffer max(tick, 0,25 ATR đã khóa lúc arm).",
            )
        declaration = json.loads((root / "declaration.json").read_text())
        declaration["labels"] = module.LABELS
        assert all(digest(Path(p)) == h for p, h in declaration["original_files"].items())
        (root / "report.html").write_text(output, encoding="utf-8")
        dump(root / "summary.json", summary)
        dump(root / "declaration.json", declaration)
        dump(
            root / "presentation-finalization.json",
            dict(
                account_results_changed=False,
                open_pnl_remains_null=True,
                utf8_labels_corrected=True,
                review_important_fixes=True,
                range_levels_are_not_pivots=True,
                verification_file="../new-structure-research-20261009/verification.json",
            ),
        )
    rows = "".join(
        "<tr data-family='"
        + p["family"]
        + "' data-fixed-target='"
        + str(p["fixed_target_compatible"]).lower()
        + "'>"
        + "".join(
            "<td>" + html.escape(str(v)) + "</td>"
            for v in (
                p["profile"],
                p["label"],
                f"{p['declared_target_r']:.2f}R",
                "Phù hợp TP" if p["fixed_target_compatible"] else "Lưu trữ: TP cũ",
                f"{p['mean_monthly_r']:.2f}",
                f"{100 * p['net_win_rate']:.2f}%",
                f"{p['mean_monthly_entries']:.2f}",
                f"{p['positive_months']}/21",
                p["zero_entry_days"],
                p["floor_breach_months"],
            )
        )
        + "<td><a href='"
        + p["report"]
        + "'>Xem lệnh</a></td></tr>"
        for p in all_profiles
    )
    page = (
        """<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Nghiên cứu vùng mới</title>
<style>body{font:15px/1.5 system-ui;margin:24px;background:#f5f7fa;color:#243246}
table{border-collapse:collapse;width:100%;background:white;font-size:13px}
td,th{padding:9px;border-bottom:1px solid #ccd4dd;text-align:left}.scroll{overflow:auto}
a{color:#165796}select{padding:8px}h1{font-size:24px}</style>
<h1>Phát triển AV02: hướng tới winrate trên 40%</h1>
<p><strong>Đã chọn AV02 làm nền nghiên cứu theo quyết định của người dùng:</strong>
5,80R/tháng, 34,90% win, 39,81 entry/tháng, 15/21 tháng dương.
Khoản hụt sàn 0,22451 USD được chấp nhận cho bộ này; vẫn giữ rule admission
9.000 USD và risk 1%. Mục tiêu mới là cải thiện winrate lên trên 40%, đồng thời
đo profit, số entry và độ đều theo tháng. Chưa đạt winrate 40%.</p>
<p>AE03 ghép S04 và opening range trong một tài khoản: 4,58R/tháng, 33,80% win,
44,76 entry/tháng. AN03 lọc chất lượng nến S04 đạt 4,60R, 34,00% và 43,10 entry;
mức tăng nhỏ, còn vi phạm sàn/margin. AO02 lọc thanh khoản opening range đạt
34,79% win và 4,05R nhưng chỉ còn 31,81 entry/tháng, giảm gần 29% số lệnh.
AP thay breakout bằng retest chỉ còn 3,47–3,74R và 31–35 entry. AQ dùng
SL ngoài cấu trúc retest gần entry đạt 2,15–2,67R, win 32,65–33,11%; không tốt hơn.
AR02 lọc đồng thuận H1 cho opening đạt 4,84R, 34,29% win, 41,76 entry và
15/21 tháng dương; tăng ít, ngày trống tăng và chín close vượt margin.
AS thêm swing M15 bảo vệ: AS03 win 35,35%, 4,20R nhưng chỉ còn 30,81 entry
và 13 tháng dương; chưa đạt yêu cầu đồng thời.
AT dùng swing M5: AT04 đạt 5,69R, 35,21% win, 39,05 entry và 14 tháng dương;
ngày trống tăng lên 125, chưa cải thiện đồng thời tần suất và độ đều theo tháng.
AU bảo vệ trực tiếp AE03: AU03 đạt 5,33R, 34,36% win, 40,43 entry nhưng vẫn
14 tháng dương và 109 ngày trống. AU04 có 15 tháng dương nhưng gap xuyên sàn.
AV02 yêu cầu swing cho S04 và tùy có cho opening: 5,80R, 34,90% win,
39,81 entry, 15 tháng dương; 109 ngày trống và có chạm dưới sàn.
AW02 thêm lọc chất lượng nến S04: 4,46R, 34,21% win, 38,38 entry,
15 tháng dương và 104 ngày trống; profit/win giảm so với AV02, vẫn xuyên sàn.
AX02 chờ một nến giữ breakout opening: 3,61R, 33,55% win, 29,86 entry,
12 tháng dương và 157 ngày trống; xác nhận muộn làm giảm cả profit/win/tần suất.
AY02 yêu cầu opening sau sweep thanh khoản: 4,85R, 35,14% win, 31,86 entry,
13 tháng dương và 140 ngày trống; win tăng ít nhưng profit và tần suất giảm.
AW02 không thay AV02. <a href="../shared-source-confirmation-20261012/diagnostic.html">
Phân rã lệnh AE03 theo nguồn</a>. Các nghiên cứu trước giữ làm tham chiếu.</p>
<p><strong>Yêu cầu từ 12/10/2026: TP cố định 2,25R; không kéo TP hoặc chốt từng phần.
BE cần quét thanh khoản đã biết và từ chối giá có nguy cơ quay về entry.
SL ngoài cấu trúc bảo vệ với buffer ATR/tick; risk 1% chỉ tính lot.</strong>
Các bộ TP khác được lưu làm lịch sử, loại khỏi lựa chọn hiện tại.</p>
<p>PROFILE_COUNT bộ mới, CYCLE_COUNT chu kỳ tháng, TRADE_COUNT bản ghi lệnh
gồm đối chứng S04 lặp FAMILY_COUNT lần và một đối chứng S04 M1. Các mẫu có trùng cơ hội;
không cộng profit hoặc coi các bản ghi là mẫu độc lập.</p>
<p>Chi phí cơ sở, risk 1%, reset tháng 10.000 USD, sàn 9.000 USD.
21 tháng đủ 01/2025–09/2026; tháng 10 thiếu giữ riêng. Pine và S04 chưa thay đổi.</p>
<p>Bộ xu hướng đạt khoảng 50 lệnh/tháng nhưng profit/win thấp hơn S04 và có chạm dưới sàn.
Khóa vùng, SL rộng hơn và nhiều entry hơn chưa đồng thời tạo lợi thế đủ tốt.
AV02 là nền được người dùng chọn; các cột đánh giá cũ giữ làm lịch sử.
Việc chọn nền chưa chứng minh mục tiêu winrate trên 40% hoặc lợi thế ngoài mẫu.</p>
<p><strong>Chỉ dẫn mới 13/10: tối đa năm lượt nữa sau AY; tốt hơn là tăng cả
win ròng và R/tháng so với AV02, không yêu cầu tăng tối thiểu hoặc đạt 40%.
FINAL_FIVE_OUTCOME</strong></p>
<p>AZ03 cải thiện cả hai: 6,23R/tháng và 35,87% win; tháng dương tăng
15 lên 16/21. Số lệnh giảm 39,81 xuống 35,95/tháng và ngày chốt lãi giảm
171 xuống 158. TP 2,25R, SL bảo vệ và BE không đổi; chưa chuyển Pine.
Đã hoàn tất năm lượt, không mở thêm vòng tối ưu.</p>
<select id="family"><option value="">Tất cả bộ</option>"""
        + "".join(
            "<option value='" + m.OUT.name + "'>" + title + "</option>" for m, title, _ in units
        )
        + """</select>
<label><input id="fixedTarget" type="checkbox" checked> Chỉ TP cố định 2,25R</label>
<div class="scroll"><table><thead><tr><th>Bộ</th><th>Quy tắc</th><th>TP</th>
<th>Yêu cầu hiện tại</th><th>R/tháng</th>
<th>Win ròng</th><th>Entry/tháng</th><th>Tháng dương</th><th>Ngày trống /455</th>
<th>Tháng chạm dưới sàn</th><th>Chi tiết</th></tr></thead><tbody>"""
        + rows
        + """</tbody></table></div>
<p>Giữ 40 M5/958 H1 cờ thiếu phút; đối chiếu M1 cùng nhà cung cấp chỉ chứng minh
nhất quán độ phân giải. Lịch sử đã nghiên cứu nhiều lần, không có holdout mới hoặc
xác minh giá thị trường độc lập. Kết quả chỉ mang tính thăm dò.</p>
<script>function filterRows(){
const family=document.getElementById('family').value;
const fixed=document.getElementById('fixedTarget').checked;
document.querySelectorAll('tbody tr').forEach(
r=>r.hidden=Boolean((family&&r.dataset.family!==family)||(fixed&&r.dataset.fixedTarget!=='true')));
}document.getElementById('family').onchange=filterRows;
document.getElementById('fixedTarget').onchange=filterRows;filterRows();</script></html>"""
    )
    for key, value in dict(
        PROFILE_COUNT=sum(p["profile"] not in ("S04", "M01") for p in all_profiles),
        CYCLE_COUNT=counts["cycles"],
        TRADE_COUNT=counts["trades"],
        FAMILY_COUNT=len(units),
        FINAL_FIVE_OUTCOME=(
            "Đã thử đủ 5/5; bộ tăng cả hai: "
            + ", ".join(
                json.loads((run_av02_final_enhancements.OUT / "summary.json").read_text())[
                    "improving_profiles"
                ]
            )
            if json.loads((run_av02_final_enhancements.OUT / "summary.json").read_text())[
                "improving_profiles"
            ]
            else "Đã thử đủ 5/5, không bộ nào tăng cả win và R; dừng tối ưu và giữ AV02."
        ),
    ).items():
        page = page.replace(key, str(value))
    (overview / "report.html").write_text(page, encoding="utf-8")
    dump(
        overview / "summary.json",
        dict(
            status="FIVE_TRIALS_COMPLETE_AZ03_IMPROVES_AV02",
            selected="AV02",
            research_recommendation="AZ03",
            selection_basis="explicit user decision; accept AV02 floor deficit0.22451USD",
            profiles=all_profiles,
            counts=counts,
            current_constraints=dict(
                target_r=2.25,
                immutable_target=True,
                improvement_criteria="higher net win rate AND mean monthly net account R vs AV02",
                winrate40_aspirational_not_required=True,
                enhancement_trial_cap=5,
                enhancement_trials_completed=5,
                be="liquidity sweep and confirmed rejection",
                stop="structural",
            ),
        ),
    )
    print(counts)


if __name__ == "__main__":
    main()
