"""Stop/exit architecture results, with account risk held at one percent."""

# ruff: noqa: E501

import json

from build_followup_reports import ROOT, read, render, table


def label(config):
    stop = config["stop_rule"]
    geometry = (
        f"Stop gốc ×{stop['multiple']:g}"
        if stop["mode"] == "structural"
        else f"Stop {stop['multiple']:g} ATR"
    )
    body = {"none": "không lọc thân", "body0.5": "thân ≥0,5 ATR", "body1": "thân ≥1 ATR"}[
        config["rule"]
    ]
    hours = {"cash": "NY 09:30–16", "extended": "NY 06–16"}[config["window"]]
    rule = config["exit_rule"]
    management = f"TP{config['target_r']:g}R"
    if rule["breakeven_r"] is not None:
        management += f"; BE sau +{rule['breakeven_r']:g}R"
    if rule["trail_mode"]:
        management += f"; trailing {rule['trail_lookback']} nến"
    if rule["hours"] < 24:
        management += f"; tối đa {rule['hours']}h"
    return f"{geometry}; {body}; {hours}; {management}"


def row(r):
    stress = r["stress"]
    return [
        label(r["config"]),
        stress["trade_count"],
        f"{stress['trade_count'] / 1293:.3f}",
        f"{stress['total_r'] / 60:+.3f}R",
        f"{stress['max_equity_drawdown_pct_upper']:.2f}%",
        stress["uncertain_trades"],
        stress["risk_reserve_breaches"],
    ]


HEADERS = [
    "Phương pháp",
    "Lệnh trong 5 năm",
    "Lệnh/ngày",
    "R/tháng",
    "Drawdown",
    "Chưa chắc chắn",
    "Vượt dự phòng",
]


def main():
    folder = "direct-ifvg-risk-architecture"
    space = read(folder, "search_space.json")
    board = read(folder, "scoreboard.json")
    review = read(folder, "goal_review.json")
    shortlist = read(folder, "shortlist.json")
    nearest = min(board, key=lambda r: r["stress"]["max_equity_drawdown_pct_upper"])
    same_base = [
        r
        for r in board
        if r["config"]["rule"] == "body1"
        and r["config"]["window"] == "cash"
        and r["config"]["policy"] == "tp5_bar7"
        and r["config"]["stop_rule"]["mode"] == "structural"
    ]
    same_base.sort(key=lambda r: r["config"]["stop_rule"]["multiple"])
    stop_groups = []
    for stop in space["stops"]:
        group = [r for r in board if r["config"]["stop_rule"] == stop]
        qualified = [r for r in group if r["both_cost_frequency_passed"]]
        best = max(qualified or group, key=lambda r: r["stress"]["total_r"])
        stop_groups.append(row(best) + [len(qualified)])
    stress = nearest["stress"]
    counts = table(
        [
            [
                len(board),
                review["both_cost_frequency_passers"],
                review["historical_passers"],
                review["combined_historical_passers"],
            ]
        ],
        ["Cấu hình khác nhau", "Đủ tần suất cả hai chi phí", "Qua tài khoản", "Đạt đầy đủ yêu cầu"],
    )
    same_table = table([row(r) for r in same_base], HEADERS)
    groups = table(stop_groups, HEADERS + ["Cấu hình đủ tần suất trong nhóm"])
    comparison = table([row(r) for r in shortlist], HEADERS)
    n = next(r for r in shortlist if r["candidate_id"] == nearest["candidate_id"])
    stability = n["stress"]["stability"]
    years = table(
        [
            [year + (" (một phần năm)" if year in ("2021", "2026") else ""), f"{value:+.2f}R"]
            for year, value in stability["yearly_r"].items()
        ],
        ["Năm lịch", "R stress của stop gốc ×1,5"],
    )
    body = f"""<p class="notice"><b>Chưa có phương pháp đạt đủ mục tiêu.</b>
420 cấu hình stop/thoát bổ sung: {review["both_cost_frequency_passers"]} cấu hình đủ trung bình
1–2 lệnh/ngày ở cả hai chi phí, nhưng không cấu hình nào có drawdown stress ≤10%.
Stop gốc ×1,5 là đường có drawdown thấp nhất: {stress["trade_count"]} lệnh,
{stress["trade_count"] / 1293:.3f} lệnh/ngày, {stress["total_r"] / 60:.3f}R/tháng,
drawdown {stress["max_equity_drawdown_pct_upper"]:.2f}%.
<b>Vẫn thiếu mức 3R/tháng và vượt trần 10%, nên chưa chọn.</b></p>
<h2>Mục tiêu và kết quả</h2>{counts}
<p>Risk giữ 1% tài khoản sau ngân sách chi phí cho mỗi lệnh, lot làm tròn xuống.
Yêu cầu trung bình 1–2 lệnh/ngày thị trường, chấp nhận ngày không có setup;
R ròng ít nhất 3R/tháng, mong muốn 5R; drawdown tính cả lệnh đang mở ≤10%.
Tất cả mục tiêu phải đạt đồng thời ở spread lịch sử và chi phí stress.</p>
<h2>Nới stop thay đổi điều gì?</h2>{same_table}
<p>Ba dòng cùng IFVG trực tiếp, thân nến đảo chiều ≥1 ATR, NY 09:30–16,
H1 mọi hướng, TP5R/BE sau +0,5R/trailing 7 nến sau +1R. Chỉ đổi khoảng stop ban đầu.
Stop ×1,5 rộng hơn 50%; lot giảm để ngân sách risk vẫn 1%, nên mục tiêu TP/BE tính
theo khoảng rủi ro mới. Số lệnh giảm do giữ vị thế lâu hơn và từ chối setup chồng lấn.</p>
<p>Stop ×1,5 giảm drawdown từ 24,45% xuống 13,79%, nhưng còn 2,865R/tháng.
Stop ×2 giảm tần suất xuống 0,940 lệnh/ngày và R/tháng còn 1,98R;
drawdown lại tăng lên 16,30%. Vì vậy mở rộng stop mãi không giải quyết yêu cầu.</p>
<h2>So sánh từng kiến trúc stop</h2>{groups}
<p>Mỗi dòng chọn cấu hình có R stress cao nhất trong nhóm đã đủ tần suất cả hai chi phí.
Đây là chọn theo lịch sử để chẩn đoán, chưa là xác nhận độc lập. Các stop ATR ngắn
rất nhạy với spread/slippage và phần lớn có R âm. Chưa có cấu hình đạt đủ cổng tài khoản.</p>
<h2>R có đều hơn không?</h2>{years}
<p>Với stop ×1,5, {100 * stability["positive_quarter_fraction_all"]:.1f}% quý lịch có R dương;
quý đầu/cuối chỉ một phần. Chuỗi 20 lệnh xấu nhất −{abs(stability["worst_rolling_r"]):.2f}R.
Toàn kỳ vẫn có {stress["uncertain_trades"]} kết quả chịu khoảng dữ liệu chưa xác minh
và {stress["risk_reserve_breaches"]} lần vượt dự phòng. Không xóa các lệnh này để làm đẹp số liệu.</p>
<h2>Các đường giao dịch đã lưu đầy đủ</h2>{comparison}
<p>Mỗi dòng là một tài khoản thay thế; không cộng lệnh hoặc R giữa dòng.
R/tháng = tổng R ròng /60, không có nghĩa tháng nào cũng đạt mức đó.
Drawdown là mức giảm từ đỉnh xuống đáy, gồm lãi/lỗ đang mở, dùng biên thận trọng từ OHLC.</p>
<h2>Thiết kế và giới hạn</h2>
<p>3 bộ lọc thân nến ×2 cửa sổ NYcash/06–16 ×7 stop ×10 cách thoát =420 cấu hình.
Hai đối chứng fingerprint tham chiếu hai tài khoản có sẵn trong grid, không phải hai
cấu hình mới độc lập. Chúng khớp kết quả của đợt IFVG trực tiếp trước;
đường 3,096R/tháng/DD24,446% là kết quả cũ được tái lập, không phải cải thiện mới.</p>
<p>Stop: cấu trúc gốc ×1/1,5/2 hoặc ATR đã đóng ×0,75/1/1,5/2.
Thoát: TP2/TP3 không BE hoặc BE sau +0,5/+1R; TP5/BE0,5/trailing3 hoặc7;
TP3/BE0,5 đóng tối đa1 hoặc2h. Mọi stop mới chỉ tác động sau nến quyết định đã đóng.
Tối đa một vị thế, vào mở nến tiếp theo, đóng hết16NY; margin4% proxy.</p>
<p>Chi phí: spread lịch sử và stress cộng2 điểm giá spread/+1 điểm slippage mỗi fill,
commission0. Economics/margin/swap hiện tại và OHLC/spread là proxy.
12.253 annotation dùng lại sau khi kiểm tra toàn bộ hash và feature nguồn;
H1/ATR chỉ từ nến đã đóng. Chưa chứng minh khớp vòng đời Pine hoặc feed.
Tần suất chia1.293 ngày quan sát gồm ngày0lệnh, hai ngày biên chỉ một phần phiên;
chưa đối chiếu lịch nghỉ lễ. Lịch sử đã xem nhiều lần, chưa là validation độc lập.</p>
<p>Đợt này không thay cấu hình đối chứng đã khóa, không hạ risk và không có ứng viên
đủ điều kiện chuyển sang xác nhận. Nghiên cứu tiếp tục; chưa chạy thêm bootstrap
cho các cấu hình đã thất bại mục tiêu.</p><p>"""
    for name in [
        "search_space.json",
        "signal_decisions.json",
        "execution_decisions.jsonl",
        "scoreboard.json",
        "controls.json",
        "eligible_stability.json",
        "shortlist.json",
        "shortlist_trades.json",
        "goal_review.json",
    ]:
        body += f'<a href="{name}">{name}</a> · '
    body += '</p><p><a href="../direct-ifvg-daytrade/report.html">Đợt IFVG trực tiếp trước</a></p>'
    render(
        folder,
        "IFVG daytrade: stop rộng hơn giảm drawdown, vẫn chưa đạt mục tiêu",
        body,
        space["start"],
        space["end"],
        review["shortlist_trades"],
    )
    path = ROOT / folder / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest |= dict(
        candidate_id=nearest["candidate_id"],
        performance_status="no_candidate_passes_full_daytrade_requirements",
    )
    path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    summary_path = ROOT / "adaptive-summary/report.html"
    summary = summary_path.read_text(encoding="utf-8")
    if 'id="direct-ifvg-risk"' not in summary:
        summary = summary.replace(
            "<h2>Phạm vi đã kiểm tra",
            '<p id="direct-ifvg-risk"><a href="../direct-ifvg-risk-architecture/report.html">'
            "Stop IFVG rộng hơn: 2,86R/tháng, drawdown13,79%, chưa đạt</a></p><h2>Phạm vi đã kiểm tra",
        )
        summary_path.write_text(summary, encoding="utf-8")
    print("DIRECT_RISK_REPORT_READY", len(board), len(shortlist))


if __name__ == "__main__":
    main()
