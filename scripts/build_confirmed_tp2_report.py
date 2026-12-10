"""Explain confirmed TP2 daytrade accounts under the user's expanded capacity."""

# ruff: noqa: E501

import json

import plotly.graph_objects as go
from build_followup_reports import ROOT, read, render, table
from build_supported_tp2_report import HEADERS, MODES, cells

FOLDER = "confirmed-tp2-daytrade"
REASONS = {
    "initial_account_floor_breached": "vốn xuống dưới sàn 90% ban đầu",
    "nonpositive_return": "tài khoản chưa có lợi nhuận",
    "nonpositive_total_r": "tổng R chưa dương",
    "insufficient_trades": "chưa đủ số lệnh",
    "unresolved_data_exposure": "còn lệnh gặp dữ liệu hoặc giờ đóng cửa chưa xác minh",
    "financing_reserve_exceeded": "phí giữ qua đêm vượt dự phòng",
    "mean_r_below_provisional_0.15": "R trung bình mỗi lệnh dưới 0,15",
    "nonpositive_median_rolling20_r": "trung vị cửa sổ 20 lệnh chưa dương",
    "less_than_60pct_positive_rolling20": "dưới 60% cửa sổ 20 lệnh có R dương",
    "less_than_60pct_positive_active_quarters": "dưới 60% quý có lệnh đạt R dương",
    "fewer_than_four_positive_calendar_years": "chưa có ít nhất bốn năm dương",
    "block_bootstrap_mean_r_95_includes_nonpositive": "khoảng ước lượng R/lệnh còn bao gồm giá trị âm",
    "block_bootstrap_mean_r_includes_nonpositive": "khoảng ước lượng R/lệnh còn bao gồm giá trị âm",
}


def label(config):
    entry = config["entry_rule"]
    entry_name = {
        "immediate": "vào ngay ở nến kế tiếp",
        "progress": "giá đi thuận",
        "breakout": "phá biên nến IFVG",
        "pullback": "hồi và đóng thuận",
        "zone": "hồi vùng IFVG và đóng lấy lại vùng",
    }[entry["mode"]]
    if entry["mode"] != "immediate":
        entry_name += f"; ngưỡng {entry['threshold_atr']:g} ATR, chờ ≤ {entry['maximum_bars']} nến"
    body = {"none": "không lọc thân", "body0.5": "thân ≥ 0,5 ATR", "body1": "thân ≥ 1 ATR"}[
        config["body_rule"]
    ]
    clock = {"cash": "09:30–16:00", "broad": "00:00–16:00", "morning": "00:00–12:00"}[
        config["window"]
    ]
    return f"{entry_name}; stop × {config['stop_rule']['multiple']:g}; {body}; {clock} New York; giữ ≤ {config['hours']}h, đóng trước {config['flat_hour']}:00; {MODES[config['management_rule']['mode']]}"


def main():
    space, board, review, shortlist, trades = [
        read(FOLDER, name)
        for name in (
            "search_space.json",
            "scoreboard.json",
            "goal_review.json",
            "shortlist.json",
            "shortlist_trades.json",
        )
    ]
    days, months = len(space["observed_market_days"]), space["months"]
    best = max(board, key=lambda r: r["stress"]["total_r"])
    enough = [r for r in board if r["both_cost_frequency_passed"]]
    top = next(r for r in shortlist if r["candidate_id"] == best["candidate_id"])
    examples = [("R cao nhất", best)]
    if enough:
        examples.append(
            ("R cao nhất khi đủ tần suất", max(enough, key=lambda r: r["stress"]["total_r"]))
        )
    controls = [r for r in board if r["config"]["entry_rule"]["mode"] == "immediate"]
    examples.append(("Vào ngay: R cao nhất", max(controls, key=lambda r: r["stress"]["total_r"])))
    basic = [r for r in board if r["historical_passed"]]
    if basic:
        examples.append(
            (
                "Giữ sàn và dữ liệu chắc chắn: R cao nhất",
                max(basic, key=lambda r: r["stress"]["total_r"]),
            )
        )
    qualified = [
        r
        for r in shortlist
        if r["combined_historical_passed"] and r["provisional_stability_passed"]
    ]
    if qualified:
        examples.append(
            (
                "Qua cổng lịch sử và ổn định sơ bộ",
                max(qualified, key=lambda r: r["stress"]["total_r"]),
            )
        )
    primary = [
        t
        for t in trades
        if t["candidate_id"] == best["candidate_id"] and t["cost_scenario"] == "stress"
    ]
    scatter = go.Figure(
        go.Scatter(
            x=[r["stress"]["trade_count"] / days for r in board],
            y=[r["stress"]["total_r"] / months for r in board],
            mode="markers",
            text=[label(r["config"]) for r in board],
            customdata=[
                [r["stress"]["max_loss_from_initial_pct"], r["stress"]["uncertain_trades"]]
                for r in board
            ],
            marker=dict(
                size=6,
                color=[r["stress"]["max_loss_from_initial_pct"] for r in board],
                colorscale="YlOrRd",
                colorbar=dict(title="Giảm vốn đầu (%)"),
            ),
            hovertemplate="%{text}<br>%{x:.3f} lệnh/ngày<br>%{y:+.3f}R/tháng<br>Giảm vốn ban đầu %{customdata[0]:.2f}%<br>Lệnh chưa chắc chắn %{customdata[1]}<extra></extra>",
        )
    )
    scatter.add_hline(y=3, line_color="green", line_dash="dash")
    scatter.add_vrect(x0=1, x1=6, fillcolor="green", opacity=0.08, line_width=0)
    scatter.update_layout(
        height=440,
        xaxis_title="Lệnh/ngày",
        yaxis_title="R ròng/tháng stress",
        margin=dict(l=50, r=20, t=20, b=60),
    )
    graph = scatter.to_html(full_html=False, include_plotlyjs=True, config=dict(responsive=True))
    equity = go.Figure()
    equity.add_scatter(
        x=[space["start"]] + [t["exit_time"] for t in primary],
        y=[100] + [100 * t["equity_after"] / space["initial_equity"] for t in primary],
        mode="lines",
        name="Vốn đã chốt",
    )
    equity.add_scatter(
        x=[t["exit_time"] for t in primary],
        y=[100 * t["equity_trough_bound"] / space["initial_equity"] for t in primary],
        mode="markers",
        marker=dict(size=3),
        name="Cận đáy thả nổi",
    )
    equity.add_hline(y=90, line_color="red", line_dash="dash")
    equity.update_layout(
        height=400,
        yaxis_title="% vốn ban đầu",
        xaxis_title="Ngày đóng lệnh",
        margin=dict(l=50, r=20, t=20, b=70),
        legend=dict(orientation="h", y=1.15),
    )
    equity_graph = equity.to_html(
        full_html=False, include_plotlyjs=False, config=dict(responsive=True)
    )
    anchor = [
        r
        for r in board
        if all(
            r["config"][k] == best["config"][k]
            for k in (
                "entry_rule",
                "stop_rule",
                "body_rule",
                "window",
                "hours",
                "flat_hour",
            )
        )
    ]
    compare = [
        (MODES[mode], next(r for r in anchor if r["config"]["management_rule"]["mode"] == mode))
        for mode in MODES
    ]
    title = (
        "Chưa có phương pháp đạt đủ yêu cầu."
        if not qualified
        else "Có ứng viên qua cổng lịch sử; còn kiểm tra độ bền và thực thi."
    )
    costs = table(
        [
            [
                name,
                top[c]["trade_count"],
                f"{top[c]['total_r'] / months:+.3f}R",
                f"{top[c]['max_loss_from_initial_pct']:.2f}%",
                top[c]["uncertain_trades"],
                top[c]["risk_reserve_breaches"],
            ]
            for name, c in (("Spread lịch sử", "historical_spread"), ("Stress", "stress"))
        ],
        ["Chi phí", "Lệnh", "R/tháng", "Giảm dưới vốn đầu", "Chưa chắc chắn", "Vượt dự phòng"],
    )
    years = table(
        [
            [year + (" (một phần năm)" if year in ("2021", "2026") else ""), f"{r:+.2f}R"]
            for year, r in top["stress"]["stability"]["yearly_r"].items()
        ],
        ["Năm", "R ròng stress"],
    )
    sessions = top["stress"]["sessions"]
    session_table = table(
        [
            [name, count, f"{sessions['membership_average_per_observed_day'][name]:.3f}"]
            for name, count in sessions["membership_counts"].items()
        ],
        ["Phiên", "Lệnh có thuộc phiên", "Trung bình/ngày thị trường"],
    )
    daily = top["stress"]["frequency"]
    maximum_daily = max(map(int, daily["daily_count_histogram"]), default=0)
    stability_status = "Đạt" if top["stress"]["stability_gate"]["passed"] else "Chưa đạt"
    stability_reasons = (
        "; ".join(REASONS.get(r, r) for r in top["stress"]["stability_gate"]["reasons"])
        or "không có ở cổng sơ bộ"
    )
    body = f"""<p class="notice"><b>Đợt này kiểm mục tiêu cũ:</b> trung bình 1–6 lệnh/ngày,
≥3R ròng/tháng, TP giá 2R và các cổng dữ liệu/ổn định đã khai báo.
Yêu cầu mới là &gt;6R/tháng, ít nhất 3 lệnh/ngày, cấu trúc H1, entry/stop vùng M5,
không TP từng phần; thời gian giữ không phải mục tiêu tối ưu. Người dùng đã chốt:
ưu tiên 3 lệnh từng ngày, TP &gt;2R trước phí và BE dùng một trong hai dấu hiệu;
chưa chạy phương pháp mới.
<a href="../h1-structure-design-review/prior_grid_screen.json">Đối chiếu số học với mục tiêu mới</a>:
không cấu hình trong đợt này vượt 6R/tháng ở cả hai mức chi phí.</p>
<p class="notice"><b>{title}</b> {review["configs"]:,} cấu hình;
{review["both_cost_frequency_passers"]} đạt trung bình 1–6 lệnh/ngày ở cả hai mức chi phí;
{review["combined_historical_passers"]} đạt đồng thời tần suất, ≥ 3R/tháng, sàn vốn cố định và kết quả đủ chắc chắn;
{review["combined_and_stable_configs"]} qua thêm kiểm tra ổn định sơ bộ. Chưa chọn phương pháp để chạy thật.</p>
<h2>Kết quả theo yêu cầu của bạn</h2>
<p>Risk 1% vốn hiện tại mỗi lệnh, gồm ngân sách chi phí và khối lượng làm tròn xuống.
TP mặc định 2R; có xác nhận mới kéo dài. R bên dưới đã trừ chi phí stress.
R/tháng là tổng R chia {months} tháng, không bảo đảm tháng nào cũng lãi 3–5R.</p>
{table([cells(n, r, days, months) for n, r in examples], HEADERS)}
<p>“Chưa chắc chắn” là lệnh gặp dữ liệu hoặc giờ đóng cửa chưa xác minh;
“vượt dự phòng” là phí giữ qua đêm vượt ngân sách ban đầu. Các lệnh vẫn nằm trong kết quả.</p>
<h2>Tần suất và lợi nhuận</h2><div class="chart">{graph}</div>
<p>Vùng xanh là trung bình 1–6 lệnh/ngày, đường ngang là 3R/tháng. Điểm trong vùng và trên đường
vẫn cần giữ vốn trên sàn ở cả hai mức chi phí và có đủ dữ liệu để kết luận.</p>
<h2>Hai dấu hiệu hỗ trợ, cùng điều kiện vào lệnh</h2>
<p>Giữ cùng xác nhận vào lệnh, bộ lọc, stop, giờ giao dịch và thời gian giữ của đường R cao nhất.
Ba cách quản lý có hỗ trợ đều kéo TP lên 4R, dùng 6 nến để xét dấu hiệu, hiệu lực 12 nến,
trailing theo 7 nến chỉ khi đóng đạt 2R; BE chỉ sau quét và từ chối giá. Đối chứng giữ TP 2R, không BE.</p>
{table([cells(n, r, days, months) for n, r in compare], HEADERS)}
<h2>Đường R cao nhất dùng gì?</h2><p>{label(best["config"])}.</p>{costs}
<h2>Vốn có thủng sàn không?</h2><div class="chart">{equity_graph}</div>
<p>Sàn đỏ là 90% vốn ban đầu: ví dụ 100.000 thì không được dưới 90.000.
Lãi/lỗ đã chốt và vốn thả nổi sau phí đều được tính. Drawdown từ đỉnh báo riêng, không phải cổng 10%.
Chấm biểu diễn cận đáy của lệnh tại ngày đóng, chưa phải giá tick hoặc giờ chính xác của đáy.
Tài khoản nghiên cứu dùng 10.000; tài khoản khác cần kiểm tra lại giới hạn lot và margin.</p>
<h2>R có đều không?</h2>{years}
<p>Đường cao nhất: {top["stress"]["stability"]["max_losing_streak"]} lệnh thua liên tiếp dài nhất;
{100 * (top["stress"]["stability"]["positive_rolling_fraction"] or 0):.1f}% cửa sổ 20 lệnh có R dương.
Cổng ổn định sơ bộ: {stability_status}. Lý do: {stability_reasons}.</p>
<h2>Phân bố theo phiên</h2>{session_table}
<p>Đây là chẩn đoán của đường R cao nhất. Có {sessions["trades_in_overlapping_sessions"]} lệnh
thuộc nhiều phiên khi giờ phiên chồng nhau; không cộng các dòng để tính tổng số lệnh.
Mốc 1–2 lệnh/phiên là mục tiêu so sánh, không ép vào lệnh mỗi phiên.
Có {daily["zero_trade_days"]} ngày không có lệnh; ngày nhiều nhất có {maximum_daily} lệnh.
Giới hạn trung bình 6 lệnh/ngày chưa phải giới hạn cứng cho từng ngày.</p>
<h2>Các tài khoản lưu đầy đủ</h2>{table([cells(label(r["config"]), r, days, months) for r in shortlist], HEADERS)}
<h2>Cách thử và giới hạn</h2>
<p>12.253 quan sát IFVG gốc, lịch sử 06/10/2021–06/10/2026. Mười cách vào gồm vào ngay,
chờ giá đi thuận, phá biên nến, hồi và lấy lại vùng IFVG. Chỉ dùng nến đã đóng;
thân nến, ATR, score và tier gốc giữ nguyên. Cả thời điểm tín hiệu và xác nhận phải nằm trong giờ cho phép.
Stop bị phá khi chờ thì hủy cơ hội chưa vào; các lệnh đã vào không được xóa sau khi biết kết quả.</p>
<p>Ba khung giờ New York: 09:30–16:00, 00:00–16:00, 00:00–12:00.
Giữ tối đa 1/2/24 giờ, nhưng luôn có giờ đóng cố định 16:00 hoặc 12:00 theo cấu hình.
Giờ đóng là giả thuyết khai báo trước, chưa chứng minh lịch nghỉ của broker.
Chỉ một vị thế; các xác nhận được xếp theo thời điểm vào thực tế trước khi xử lý chồng lệnh.</p>
<p>Tần suất chia {days} ngày có dữ liệu trong 00:00–16:00 New York, gồm ngày không có lệnh
và hai ngày biên một phần. Chẩn đoán loại ngày biên được lưu riêng.
Spread lịch sử và stress thêm 2 điểm spread, 1 điểm trượt mỗi lần khớp;
commission 0, margin 4% và swap hiện tại là giả định lịch sử.
Lịch sử đã xem nhiều lần; đây chưa là xác nhận ngoài mẫu độc lập hoặc bảo đảm sàn vốn tương lai.</p><p>"""
    for name in (
        "search_space.json",
        "scoreboard.json",
        "controls.json",
        "shortlist.json",
        "shortlist_trades.json",
        "goal_review.json",
    ):
        body += f'<a href="{name}">{name}</a> · '
    if (ROOT / FOLDER / "independent_audit.json").exists():
        body += '<a href="independent_audit.json">Kiểm tra độc lập bằng Sol</a> · '
    body += '</p><p><a href="../supported-tp2-fixed-floor/report.html">Đợt TP 2R trước</a> · <a href="../funded-floor-audit/report.html">Giải thích sàn vốn</a></p>'
    render(
        FOLDER,
        "IFVG daytrade: thêm phiên, xác nhận vào lệnh và TP 2R",
        body,
        space["start"],
        space["end"],
        review["shortlist_trades"],
    )
    report = ROOT / FOLDER / "report.html"
    report.write_text(
        report.read_text(encoding="utf-8").replace(
            "Nghiên cứu chưa hoàn tất mục tiêu R đều, cao và bảo vệ drawdown 10%.",
            "Nghiên cứu chưa hoàn tất mục tiêu R đều, cao và giữ vốn trên sàn 90% vốn ban đầu.",
        ),
        encoding="utf-8",
    )
    path = ROOT / FOLDER / "manifest.json"
    manifest = json.loads(path.read_text())
    manifest.update(
        risk_measure="fixed_initial_equity_floor",
        maximum_average_trades_per_day=6,
        performance_status="no_candidate_selected_research_incomplete",
        warnings=["retrospective", "live fixed initial-equity floor unproven"],
    )
    path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("CONFIRMED_TP2_REPORT_READY", len(board), len(shortlist), flush=True)


if __name__ == "__main__":
    main()
