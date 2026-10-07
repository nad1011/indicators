"""Explain why reaching daytrade frequency has not established a profitable edge."""

# ruff: noqa: E501

from build_followup_reports import ROOT, read, render, table


def label(config):
    gate = config["gate"]["atoms"]
    condition = (
        "Mọi tín hiệu"
        if not gate
        else "Thân MSS ≥0,6 ATR" + (" + sweep chuẩn" if "penetration" in gate else "")
    )
    window = "NY 00–16" if config["universe"].startswith("midnight") else "NY 02–16"
    h1 = "không lọc H1" if config["universe"].endswith("_any") else "H1 không ngược hướng"
    stop = "stop gốc" if config["stop_rule"]["mode"] == "structural" else "stop sweep"
    return f"{config['definition']}; {condition}; {window}/{h1}; {stop}; {config['policy']}"


def main():
    folder = "daytrade-sessions"
    space = read(folder, "search_space.json")
    review = read(folder, "goal_review.json")
    board = read(folder, "scoreboard.json")
    shortlist = read(folder, "shortlist.json")
    qualified = sorted(
        [r for r in board if r["both_cost_frequency_passed"]],
        key=lambda r: r["stress"]["total_r"],
        reverse=True,
    )
    top = next(r for r in shortlist if r["candidate_id"] == qualified[0]["candidate_id"])
    comparison = table(
        [
            [
                label(r["config"]),
                r["stress"]["trade_count"],
                f"{r['stress']['frequency']['average_trades_per_market_day']:.2f}",
                f"{r['stress']['total_r'] / 60:+.2f}R",
                f"{r['stress']['max_equity_drawdown_pct_upper']:.2f}%",
                r["stress"]["uncertain_trades"],
                r["stress"]["risk_reserve_breaches"],
            ]
            for r in shortlist
        ],
        [
            "Phương pháp",
            "Lệnh trong 5 năm",
            "Lệnh/ngày",
            "R/tháng",
            "Drawdown gồm lỗ đang mở",
            "Kết quả chưa chắc chắn",
            "Vượt chi phí dự phòng",
        ],
    )
    counts = table(
        [
            [
                review["configs"],
                review["both_cost_frequency_passers"],
                review["old_historical_passers"],
                review["combined_historical_passers"],
            ]
        ],
        ["Cấu hình", "Đủ 1–2 lệnh/ngày ở cả hai mức chi phí", "Qua kiểm tra tài khoản", "Đạt đầy đủ yêu cầu"],
    )
    body = f"""<p class="notice"><b>Đã đạt 1–2 lệnh/ngày, nhưng chưa tìm được phương pháp đạt cả lợi nhuận và drawdown.</b>
Mở rộng giờ giao dịch tạo 126 cấu hình đủ tần suất. Nhóm này có mức R báo cáo tốt nhất khoảng
{top["stress"]["frequency"]["average_trades_per_market_day"]:.2f} lệnh/ngày, nhưng chỉ
{top["stress"]["total_r"] / 60:.2f}R/tháng và drawdown {top["stress"]["max_equity_drawdown_pct_upper"]:.2f}%.
Các số này có kết quả chịu khoảng dữ liệu chưa chắc chắn, nên chỉ là chẩn đoán.
Không đáp ứng yêu cầu 3–5R/tháng, risk 1%/lệnh, drawdown ≤10%. Chưa có ứng viên để chọn.</p>
<h2>Đã thay gì?</h2>
<p>Giữ nguyên baseSweep→MSS→IFVG, dùng7nguồn tín hiệu đã kiểm tra. Mở giờ entry sang00:00–16:00
hoặc02:00–16:00NewYork, thay vì chỉ09:30–16:00. Thử mọi tín hiệu, thân nếnMSS≥0,6ATR,
hoặc thêm điều kiện sweep xuyên0,05–0,50ATR. Thử H1mọi hướng/H1không ngược,2stop và3cáchthoát.
7×3×4×2×3=504cấu hình. Tất cả entry ở mởnếnM5 tiếp theo, tối đa1vị thế,đóng hết16NY.</p>
<h2>Kết quả theo đúng yêu cầu của bạn</h2>{counts}
<p>Tính trên1.293ngày thị trường có nến phiêncash, gồm ngày0lệnh. Target trung bình1–2lệnh/ngày,
chấp nhận ngày không có setup tốt. Cần tối thiểu180R trong60tháng để đạt3R/tháng.
504cấu hình đều có phơi nhiễm khoảng dữ liệu chưa xác minh;500cấu hình vượt10%DDstress.
Không bỏ các lệnh này sau khi biết kết quả để làm đẹp hiệu suất.</p>
<h2>So sánh10đường giao dịch khác nhau</h2>{comparison}
<p>Mỗi dòng là một tài khoản thay thế, không cộng sốlệnh/R giữa dòng. R/tháng là trung bình toàn kỳ,
khác%lãi tài khoản vì lot phụ thuộc số dư. FloatingDD tính cả lỗ/lãi đang mở.
Các dòng có dữ liệu chưa chắc chắn hoặc breach dự phòng không được chọn.</p>
<h2>Vì sao chưa chọn được?</h2>
<p>Tần suất cao nhất là 2.328 lệnh trong 5 năm, trung bình 1,80 lệnh/ngày;
kết quả báo cáo −76,24R và drawdown 76,60%.
Trong nhóm đủ tần suất, phương pháp có R cao nhất có 1.305 lệnh, +25,45R trong 5 năm,
tức 0,42R/tháng, drawdown 51,12%, sáu kết quả chưa chắc chắn và bốn lần vượt chi phí dự phòng.
Đạt số lệnh không chứng minh có lợi thế. Nới lọc đã đưa thêm nhiều cơ hội chất lượng thấp.</p>
<p>Risk vẫn1%ngân sách mỗi lệnh sau costbudget vàlot làm tròn xuống. Không giảmrisk đểvượtDD.
Chi phí lịch sử vàstress+2điểmspread/+1điểmslippage mỗi fill;commission0.
Margin4%,economics vàfinancing hiện tại làproxy; nếnbid/spread làproxy khớplệnh.
Nguồn có gap/đóng cửa không xác minh đượcgiữ nguyên. Lịch sử đã đượcxem;không là validationđộc lập.</p>
<h2>Hướng tiếp theo</h2>
<p>Chỉ mở rộng giờ vànới điều kiện chưa giải quyết mục tiêu. Tiếp tục kiểm tra cơ chế entry/thoát
vànguồn cơ hội phù hợpdaytrade, giữ cảbacổng:1–2lệnh/ngày,≥3R/tháng,DD≤10% ởrisk1%.
Không chạy thêmbootstrapcho những thiết kế đãthấtbại cổng lợi nhuận/tài khoản.
Báo cáo được kiểm tra số học độc lập;reviewkhông dùngGPT-6Astra.</p><p>"""
    for filename in [
        "search_space.json",
        "source_provenance.json",
        "scoreboard.json",
        "eligible_stability.json",
        "shortlist.json",
        "shortlist_trades.json",
        "goal_review.json",
    ]:
        body += f'<a href="{filename}">{filename}</a> · '
    body += '</p><p><a href="../signal-architecture/report.html">Đợt cấu trúc tín hiệu</a> · <a href="../component-selection/report.html">Đợt lọc thành phần</a></p>'
    render(
        folder,
        "Đủ tần suất daytrade, chưa đạt lợi nhuận vàdrawdown",
        body,
        space["start"],
        space["end"],
        review["shortlist_trades"],
    )
    summary_path = ROOT / "adaptive-summary/report.html"
    summary = summary_path.read_text(encoding="utf-8")
    if 'id="daytrade-research"' not in summary:
        summary = summary.replace(
            "<h2>Phạm vi đã kiểm tra",
            '<p id="daytrade-research"><a href="../daytrade-sessions/report.html">Daytrade1–2lệnh/ngày: chưa qua lợi nhuận/DD</a></p><h2>Phạm vi đã kiểm tra',
        )
        summary_path.write_text(summary, encoding="utf-8")
    print("DAYTRADE_SESSION_REPORT_READY", len(board), len(shortlist))


if __name__ == "__main__":
    main()
