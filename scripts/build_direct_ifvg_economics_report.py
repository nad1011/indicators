"""Plain Vietnamese results for direct IFVG friction and volatility selection."""

# ruff: noqa: E501

import json

from build_direct_ifvg_risk_report import label as base_label
from build_followup_reports import ROOT, read, render, table


def label(config):
    gate = config["economics_gate"]
    parts = [base_label(config)]
    if gate["maximum_friction_r"] is not None:
        parts.append(f"ước tính phí ≤{gate['maximum_friction_r']:g}R")
    if gate["minimum_volatility_ratio"] is not None:
        parts.append(f"TR12/TR72 ≥{gate['minimum_volatility_ratio']:g}")
    return "; ".join(parts)


def cells(name, r):
    s = r["stress"]
    return [
        name,
        s["trade_count"],
        f"{s['trade_count'] / 1293:.3f}",
        f"{s['total_r'] / 60:+.3f}R",
        f"{s['max_equity_drawdown_pct_upper']:.2f}%",
        s["uncertain_trades"],
        s["risk_reserve_breaches"],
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
    folder = "direct-ifvg-economics"
    space = read(folder, "search_space.json")
    board = read(folder, "scoreboard.json")
    shortlist = read(folder, "shortlist.json")
    review = read(folder, "goal_review.json")
    session = read(folder, "source_session_review.json")
    best = max(board, key=lambda r: r["stress"]["total_r"])
    lowest = min(board, key=lambda r: r["stress"]["max_equity_drawdown_pct_upper"])
    qualified = [r for r in board if r["both_cost_frequency_passed"]]
    lowest_qualified = min(qualified, key=lambda r: r["stress"]["max_equity_drawdown_pct_upper"])
    top = next(r for r in shortlist if r["candidate_id"] == best["candidate_id"])
    summary = table(
        [
            cells("R cao nhất: thân ≥1 ATR, TR12/TR72 ≥0,75, stop gốc", best),
            cells("DD thấp nhất: lọc phí ≤0,1R, TR12/TR72 ≥1,25, stop ×2", lowest),
            cells(
                "DD thấp nhất trong nhóm đủ lệnh: stop ×1,5, không lọc phí/biến động",
                lowest_qualified,
            ),
        ],
        HEADERS,
    )
    costs = table(
        [
            [
                name,
                top[cost]["trade_count"],
                f"{top[cost]['trade_count'] / 1293:.3f}",
                f"{top[cost]['total_r'] / 60:+.3f}R",
                f"{top[cost]['max_equity_drawdown_pct_upper']:.2f}%",
            ]
            for name, cost in [
                ("Spread lịch sử", "historical_spread"),
                ("Chi phí stress", "stress"),
            ]
        ],
        ["Chi phí", "Lệnh", "Lệnh/ngày", "R/tháng", "Drawdown"],
    )
    years = table(
        [
            [year + (" (một phần năm)" if year in ("2021", "2026") else ""), f"{value:+.2f}R"]
            for year, value in top["stress"]["stability"]["yearly_r"].items()
        ],
        ["Năm lịch", "R ròng stress của đường R cao nhất"],
    )
    path_table = table([cells(label(r["config"]), r) for r in shortlist], HEADERS)
    body = f"""<p class="notice"><b>Chưa tìm được phương pháp đạt đủ yêu cầu.</b>
864 cấu hình lọc phí/biến động: {review["both_cost_frequency_passers"]} cấu hình đạt trung bình
1–2 lệnh/ngày ở cả hai chi phí; không cấu hình nào có drawdown stress ≤10%.
R cao nhất là {best["stress"]["total_r"] / 60:.2f}R/tháng với
{best["stress"]["trade_count"] / 1293:.2f} lệnh/ngày, nhưng drawdown
{best["stress"]["max_equity_drawdown_pct_upper"]:.2f}%. Đường drawdown thấp nhất
{lowest["stress"]["max_equity_drawdown_pct_upper"]:.2f}% lại chỉ có
{lowest["stress"]["trade_count"] / 1293:.2f} lệnh/ngày và {lowest["stress"]["total_r"] / 60:.2f}R/tháng.
<b>Các đường này đều bị loại.</b></p>
<h2>Ba kết quả cần đọc cùng nhau</h2>{summary}
<p>Yêu cầu: risk 1% tài khoản mỗi lệnh sau ngân sách chi phí, trung bình1–2 lệnh/ngày
thị trường gồm ngày không có setup; ít nhất3R ròng/tháng, mong muốn5R;
drawdown tính cả lệnh đang mở ≤10%. Mỗi dòng là một tài khoản thay thế, không cộng lệnh/R.
R/tháng là tổng R ròng chia60 tháng, không phải mức thu nhập đều từng tháng.</p>
<p>Bộ lọc có thể giảm drawdown khi bỏ nhiều cơ hội, nhưng làm thiếu lệnh và lợi nhuận.
Trong nhóm vẫn đủ tần suất, drawdown tốt nhất còn13,79% — chính đối chứng stop×1,5
không lọc kinh tế của đợt trước. Không có cải thiện mới đáp ứng tất cả mục tiêu.</p>
<h2>Đường R cao nhất thay gì?</h2>
<p>IFVG trực tiếp, thân nến đảo chiều ≥1ATR, NY09:30–16, mọi hướng H1, stop gốc;
TP5R, BE bù chi phí sau nến đóng +0,5R, trailing7nến sau +1R với đệm0,05R.
Thêm điều kiện biến động TR12/TR72 ≥0,75. Vào ở mở nếnM5 tiếp theo, tối đa một vị thế,
lot làm tròn xuống, đóng hết16NY khi có quote cho phép thực hiện.</p>{costs}
<p>So với đối chứng không lọc biến động, R/tháng stress tăng3,096→3,251 nhưng drawdown
24,446→24,613%, vẫn có ba kết quả chưa chắc chắn/ba lần vượt dự phòng.
Spread lịch sử và stress khác nhau mạnh; hiệu suất vẫn nhạy với chi phí.</p>
<h2>R có đều hơn không?</h2>{years}
<p>Năm2022 vẫn tạo phần lớn R. Năm2024 chỉ +4,46R và2025 +10,38R trong cả năm;
trung bình toàn kỳ ≥3R/tháng chưa chứng minh đạt3R đều mỗi tháng.
{100 * top["stress"]["stability"]["positive_quarter_fraction_all"]:.1f}% trong21 quý lịch có R dương;
quý đầu/cuối chỉ một phần.</p>
<h2>Bộ lọc phí được tính bằng dữ liệu nào?</h2>
<p>Ước tính phí theoR = (spread của nến đã đóng +2điểm giá spread +2×1điểm slippage)
/khoảng bid entry đến stop. Dùng bid mở nến, không dùng high/low/close/spread của nến
entry hoặc kết quả lệnh tương lai. Đây là proxy chọn lệnh, không phải dự báo phí khớp thực tế.
TR12/TR72 là mức trung bình true range12nến gần nhất so với72nến đã đóng.</p>
<p>Thiếu ATR/spread/entry liên tục/warmup hoặc gặp gap chưa xác minh trong72 true ranges
thì các lọc kinh tế bắt buộc từ chối. Đối chứng không lọc kinh tế vẫn giữ tín hiệu gốc;
36 đối chứng fingerprint khớp tài khoản đợt stop/exit, không là cấu hình độc lập mới.</p>
<h2>Vì sao có lệnh vượt giờ đóng cửa?</h2>
<p>Kiểm tra đường stop×1,5 trước đây thấy cả5 lệnh chưa chắc chắn băng qua các khoảng ngừng
giao dịch cùng xuất hiện ở NAS100/SP500 M5/H1:07/04/2023,15/01/2024,28/11/2024,
09/01/2025 và27/11/2025. Các ngày gần lịch nghỉ Mỹ; lịch đóng cửa CFD của broker
trong quá khứ chưa được xác minh. Dữ liệu hiện chỉ hỗ trợ chẩn đoán, chưa chứng minh lịch.</p>
<p>Khi không có quote tại hạn đóng, mô phỏng đóng ở quote mở lại và đánh dấu không chắc chắn.
Đường này không chứng minh đã thực hiện flat16NY hoặc giữ lỗ thực tế ≤1%.
Dự phòng financing ban đầu là0 vì dự kiến đóng cùng ngày, nhưng các lệnh phát sinh swap.
Lọc gap trong72nến quá khứ không dự báo được5 lần đóng cửa này: cả5 đều không có gap
chưa xác minh trong cửa sổ trước entry. Không xóa chúng hoặc đóng hồi tố ở nến cuối trước gap.</p>
<p>Muốn xử lý cần lịch phiên/nghỉ riêng của broker được công bố trước entry để quyết định
cutoff/đóng sớm. Lịch NYSE có thể là bộ lọc riêng được khai báo trước, chưa chứng minh giờ CFD.
Đợt này giữ nguyên calendar và các lệnh chịu gap. Chi tiết trong
<a href="source_session_review.json">kiểm tra khoảng đóng cửa nguồn</a>.</p>
<h2>Các đường giao dịch đã lưu đầy đủ</h2>{path_table}
<h2>Phạm vi và giới hạn</h2>
<p>24 bộ lọc phí/biến động ×3 bộ lọc thân ×2 cửa sổ cash/06–16 ×3stop cấu trúc×1/1,5/2
×2cách thoátTP3BE/TP5bar7 =864. Giữ1%risk, margin4%proxy, oneposition/nextopen/flat16NY.
12.253 annotation gốc và nguồn5năm được kiểm tra hash; chưa chứng minh khớp vòng đời Pine/feed.
Tần suất chia1.293 ngày thị trường quan sát gồm ngày0lệnh; hai ngày biên chỉ một phần phiên;
chưa xác minh lịch nghỉ lễ chính thức.</p>
<p>Spread lịch sử và stress+2điểm giá spread/+1slippage mỗi fill, commission0;
economics/margin/swap hiện tại và khớp OHLC/spread là proxy. Toàn bộ lịch sử đã xem nhiều lần,
chưa là validation độc lập. Không có ứng viên qua đủ cổng để chọn hoặc chuyển sang xác nhận.</p><p>"""
    for name in [
        "search_space.json",
        "economics_features.json",
        "economics_decisions.json",
        "signal_decisions.json",
        "execution_decisions.jsonl",
        "scoreboard.json",
        "controls.json",
        "shortlist.json",
        "shortlist_trades.json",
        "goal_review.json",
    ]:
        body += f'<a href="{name}">{name}</a> · '
    body += (
        '</p><p><a href="../direct-ifvg-risk-architecture/report.html">Đợt stop/thoát trước</a></p>'
    )
    render(
        folder,
        "IFVG daytrade: lọc phí chưa giải quyết drawdown và tần suất",
        body,
        space["start"],
        space["end"],
        review["shortlist_trades"],
    )
    path = ROOT / folder / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest |= dict(
        candidate_id=best["candidate_id"],
        performance_status="no_candidate_passes_full_daytrade_requirements",
        session_review_cases=session["uncertain_trades"],
    )
    path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    summary_path = ROOT / "adaptive-summary/report.html"
    summary = summary_path.read_text(encoding="utf-8")
    if 'id="direct-ifvg-economics"' not in summary:
        summary = summary.replace(
            "<h2>Phạm vi đã kiểm tra",
            '<p id="direct-ifvg-economics"><a href="../direct-ifvg-economics/report.html">'
            "Lọc phí IFVG: 864 cấu hình, chưa đạt đầy đủ daytrade/R/DD</a></p><h2>Phạm vi đã kiểm tra",
        )
        summary_path.write_text(summary, encoding="utf-8")
    print("DIRECT_ECONOMICS_REPORT_READY", len(board), len(shortlist))


if __name__ == "__main__":
    main()
