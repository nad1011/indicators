"""Vietnamese evidence for conditional TP2 accounts and the fixed initial floor."""

# ruff: noqa: E501

import json

import plotly.graph_objects as go
from build_followup_reports import ROOT, read, render, table
from reclassify_daytrade_capacity import reclassify

FOLDER = "supported-tp2-fixed-floor"
MODES = {
    "none": "TP 2R cố định",
    "breakout": "Phá cấu trúc và nến mạnh",
    "continuation_fvg": "FVG tiếp diễn",
    "either": "Một trong hai dấu hiệu",
}


def label(config):
    rule = config["management_rule"]
    mode = MODES[rule["mode"]]
    body = {"none": "không lọc thân nến", "body0.5": "thân ≥ 0,5 ATR", "body1": "thân ≥ 1 ATR"}[
        config["body_rule"]
    ]
    window = {"cash": "09:30–16:00 New York", "extended": "06:00–16:00 New York"}[config["window"]]
    parts = [
        f"stop × {config['stop_rule']['multiple']:g}",
        body,
        window,
        mode,
    ]
    if rule["mode"] != "none":
        parts += [
            f"xét {rule['lookback']} nến trước",
            f"TP {rule['extended_target_r']}R khi được hỗ trợ",
            f"hỗ trợ {rule['lease_bars']} nến",
            f"trailing {rule['trail_lookback']} nến sau 2R",
        ]
    parts.append("BE sau quét và từ chối giá" if rule["defensive_be"] else "không BE")
    return "; ".join(parts)


def cells(name, row, days, months):
    r = row["stress"]
    return [
        name,
        r["trade_count"],
        f"{r['trade_count'] / days:.3f}",
        f"{r['total_r'] / months:+.3f}R",
        f"{r['max_loss_from_initial_pct']:.2f}%",
        f"{r['max_equity_drawdown_pct_upper']:.2f}%",
        r["uncertain_trades"],
        r["risk_reserve_breaches"],
        status(row),
    ]


def status(row):
    reasons = []
    for cost in ("historical_spread", "stress"):
        r = row[cost]
        if r["max_loss_from_initial_pct"] > 10:
            reasons.append("thủng sàn vốn")
        if not r["frequency_gate"]["passed"]:
            reasons.append("sai tần suất")
        if not r["monthly_goal"]["passed"]:
            reasons.append("dưới 3R/tháng")
        if r["uncertain_trades"] or r["risk_reserve_breaches"]:
            reasons.append("dữ liệu/chi phí chưa chắc chắn")
        if not r["acceptance"]["passed"] and not reasons:
            reasons.append("chưa qua cổng cơ bản")
    return "; ".join(dict.fromkeys(reasons)) if reasons else "Qua cổng lịch sử; cần kiểm tra độ bền"


HEADERS = [
    "Phương pháp",
    "Lệnh",
    "Lệnh/ngày",
    "R/tháng",
    "Giảm dưới vốn ban đầu",
    "DD từ đỉnh (chẩn đoán)",
    "Chưa chắc chắn",
    "Vượt dự phòng",
    "Lý do chưa chọn",
]


def main():
    space = read(FOLDER, "search_space.json")
    board, controls = read(FOLDER, "scoreboard.json"), read(FOLDER, "controls.json")
    shortlist, review = read(FOLDER, "shortlist.json"), read(FOLDER, "goal_review.json")
    trades = read(FOLDER, "shortlist_trades.json")
    days, months = len(space["observed_market_days"]), space["months"]
    limit = 2
    if (ROOT / FOLDER / "goal_review_cap6.json").exists():
        board, review = read(FOLDER, "scoreboard_cap6.json"), read(FOLDER, "goal_review_cap6.json")
        controls = [reclassify(r, days, months) for r in controls]
        shortlist = [reclassify(r, days, months) for r in shortlist]
        limit = 6
    best = max(board, key=lambda r: r["stress"]["total_r"])
    enough = [r for r in board if r["both_cost_frequency_passed"]]
    basic = [r for r in board if r["historical_passed"]]
    combined = [r for r in board if r["combined_historical_passed"]]
    paths = [("R cao nhất toàn bộ grid", best)]
    if enough:
        paths.append(
            ("R cao nhất khi đủ tần suất", max(enough, key=lambda r: r["stress"]["total_r"]))
        )
    paths.append(("TP2 cố định R cao nhất", max(controls, key=lambda r: r["stress"]["total_r"])))
    if combined:
        paths.append(
            ("Qua đầy đủ cổng lịch sử", max(combined, key=lambda r: r["stress"]["total_r"]))
        )
    anchor = [
        r
        for r in board
        if all(
            r["config"][key] == best["config"][key] for key in ("stop_rule", "body_rule", "window")
        )
    ]
    comparison = []
    for mode, name in MODES.items():
        cohort = [r for r in anchor if r["config"]["management_rule"]["mode"] == mode]
        if mode == "none":
            comparison.extend(
                (
                    name
                    + (
                        "; BE phòng vệ"
                        if r["config"]["management_rule"]["defensive_be"]
                        else "; không BE"
                    ),
                    r,
                )
                for r in cohort
            )
        else:
            comparison.append((name, max(cohort, key=lambda r: r["stress"]["total_r"])))
    top = next(r for r in shortlist if r["candidate_id"] == best["candidate_id"])
    chart = go.Figure(
        go.Scatter(
            x=[r["stress"]["trade_count"] / days for r in board],
            y=[r["stress"]["total_r"] / months for r in board],
            mode="markers",
            text=[label(r["config"]) for r in board],
            customdata=[
                [
                    r["stress"]["max_loss_from_initial_pct"],
                    r["stress"]["max_equity_drawdown_pct_upper"],
                ]
                for r in board
            ],
            marker=dict(
                color=[r["stress"]["max_loss_from_initial_pct"] for r in board],
                colorscale="YlOrRd",
                showscale=True,
                colorbar=dict(title="Giảm vốn đầu (%)"),
                size=7,
            ),
            hovertemplate="%{text}<br>%{x:.3f} lệnh/ngày<br>%{y:+.3f}R/tháng<br>Giảm vốn ban đầu %{customdata[0]:.2f}%<br>DD đỉnh %{customdata[1]:.2f}%<extra></extra>",
        )
    )
    chart.add_hline(y=3, line_dash="dash", line_color="green")
    chart.add_vrect(x0=1, x1=limit, fillcolor="green", opacity=0.08, line_width=0)
    chart.update_layout(
        xaxis_title="Lệnh/ngày thị trường",
        yaxis_title="R ròng/tháng stress",
        height=440,
        margin=dict(l=50, r=20, t=20, b=60),
    )
    graph = chart.to_html(full_html=False, include_plotlyjs=False, config=dict(responsive=True))
    title = (
        "Chưa có mẫu đạt đủ yêu cầu."
        if not combined
        else "Có mẫu qua cổng lịch sử; chưa chọn chạy thật."
    )
    costs = table(
        [
            [
                name,
                top[c]["trade_count"],
                f"{top[c]['total_r'] / months:+.3f}R",
                f"{top[c]['max_loss_from_initial_pct']:.2f}%",
                f"{top[c]['max_equity_drawdown_pct_upper']:.2f}%",
            ]
            for name, c in [("Spread lịch sử", "historical_spread"), ("Stress", "stress")]
        ],
        ["Chi phí", "Lệnh", "R/tháng", "Giảm dưới vốn ban đầu", "DD từ đỉnh"],
    )
    years = table(
        [
            [year + (" (một phần năm)" if year in ("2021", "2026") else ""), f"{r:+.2f}R"]
            for year, r in top["stress"]["stability"]["yearly_r"].items()
        ],
        ["Năm", "R stress của đường R cao nhất"],
    )
    primary = [
        t
        for t in trades
        if t["candidate_id"] == best["candidate_id"] and t["cost_scenario"] == "stress"
    ]
    equity_chart = go.Figure()
    equity_chart.add_scatter(
        x=[space["start"]] + [t["exit_time"] for t in primary],
        y=[100] + [100 * t["equity_after"] / space["initial_equity"] for t in primary],
        mode="lines",
        name="Vốn sau khi đóng lệnh",
    )
    equity_chart.add_scatter(
        x=[t["exit_time"] for t in primary],
        y=[100 * t["equity_trough_bound"] / space["initial_equity"] for t in primary],
        mode="markers",
        marker=dict(size=3),
        name="Cận đáy thả nổi của từng lệnh",
    )
    equity_chart.add_hline(y=90, line_color="red", line_dash="dash")
    equity_chart.update_layout(
        height=400,
        yaxis_title="% vốn ban đầu",
        xaxis_title="Ngày đóng lệnh",
        margin=dict(l=50, r=20, t=20, b=70),
        legend=dict(orientation="h", y=1.15),
    )
    equity_graph = equity_chart.to_html(
        full_html=False, include_plotlyjs=True, config=dict(responsive=True)
    )
    actions = {}
    for t in primary:
        for u in t["management_updates"]:
            actions[u["kind"]] = actions.get(u["kind"], 0) + 1
    action_names = {
        "supported_target_extension": "Kéo dài TP vì có xác nhận",
        "support_renewed": "Gia hạn hỗ trợ",
        "support_expiry_pending_exit": "Hết hỗ trợ, chờ đóng ở nến kế tiếp",
        "liquidity_rejection_be": "Dời BE sau quét và từ chối giá",
        "supported_trailing": "Trailing khi được hỗ trợ và đã đạt 2R",
    }
    action_table = table(
        [
            [
                name,
                actions.get(kind, 0),
                sum(any(u["kind"] == kind for u in t["management_updates"]) for t in primary),
            ]
            for kind, name in action_names.items()
        ],
        ["Hành động", "Số lần", "Số lệnh có hành động"],
    )
    tiers = []
    for tier in ["S", "A", "B", "C", None]:
        cohort = [t for t in primary if t["tier"] == tier and not t["outcome_uncertain"]]
        n = len(cohort)
        tiers.append(
            [
                tier if tier is not None else "Chưa chấm tier",
                n,
                f"{100 * sum(t['net_r'] > 0 for t in cohort) / n:.1f}%" if n else "—",
                f"{sum(t['net_r'] for t in cohort) / n:+.3f}R" if n else "—",
            ]
        )
    body = f"""<p class="notice"><b>{title}</b> Đã so sánh 1.332 cấu hình,
{review["distinct_paired_account_paths"]} cặp đường tài khoản khác nhau.
{review["both_cost_frequency_passers"]} cấu hình đạt trung bình 1–{limit} lệnh/ngày ở cả hai mức chi phí;
{review["combined_historical_passers"]} cấu hình đạt đồng thời sàn vốn cố định, tần suất,
≥ 3R/tháng và kết quả đủ chắc chắn. Chưa có phương pháp được chọn để chạy thật.</p>
<h2>Đọc kết quả theo yêu cầu của bạn</h2>
<p>Các số R bên dưới đã trừ chi phí stress. 1R là ngân sách rủi ro của lệnh;
R/tháng là tổng R chia {months} tháng, không có nghĩa tháng nào cũng lãi 3R.
Mỗi dòng là một tài khoản riêng, không cộng các dòng với nhau.</p>
{table([cells(n, r, days, months) for n, r in paths], HEADERS)}
<p>“Chưa chắc chắn” là số lệnh gặp khoảng trống dữ liệu hoặc giờ đóng cửa chưa xác minh.
“Vượt dự phòng” là số lệnh có phí giữ qua đêm vượt ngân sách ban đầu.
Các lệnh này vẫn được tính vào kết quả và khiến phương pháp chưa đủ điều kiện để chọn.</p>
<h2>So sánh hai dấu hiệu hỗ trợ</h2>
<p>Bảng giữ cùng bộ lọc vào lệnh, stop và khung giờ của đường R cao nhất:
{label(best["config"])}. Mỗi nhóm có xác nhận hiển thị cấu hình R stress cao nhất trong nhóm;
tham số kéo TP và trailing có thể khác nhau, nên đây chưa chứng minh riêng tác dụng của dấu hiệu.</p>
{table([cells(n, r, days, months) for n, r in comparison], HEADERS)}
<h2>Sàn vốn cố định khác drawdown từ đỉnh thế nào?</h2>
<p>Với vốn ban đầu 100.000, sàn là 90.000. Nếu tài khoản tăng lên 120.000 rồi giảm về 105.000,
drawdown từ đỉnh là 12,5% nhưng vẫn ở trên sàn. Nếu xuống 89.000 thì đã vi phạm sàn,
dù các lệnh sau có thắng lại. Lãi/lỗ đã chốt và P&amp;L thả nổi sau phí đều được tính.</p>
<p>“Giảm dưới vốn ban đầu” quyết định sàn; “DD từ đỉnh” chỉ báo riêng.
Biểu đồ đường R cao nhất dùng % vốn ban đầu; đường đỏ 90% là sàn.
Các chấm là cận đáy thả nổi bảo thủ của mỗi lệnh, đặt tại ngày đóng lệnh,
không phải giá tick hay thời điểm chính xác của đáy.</p><div class="chart">{equity_graph}</div>
<p>Tài khoản nghiên cứu dùng vốn 10.000 với margin 4% là giả định.
Tài khoản 100.000 cần mô phỏng lại hạn mức lot và margin, không tự nhân kết quả tiền lên 10 lần.</p>
<h2>Tần suất và R có đạt cùng nhau?</h2><div class="chart">{graph}</div>
<p>Vùng dọc xanh là 1–{limit} lệnh/ngày; đường ngang xanh là 3R/tháng.
Các điểm đạt cả hai vẫn cần giữ trên sàn vốn ở cả hai mức chi phí và có kết quả đủ chắc chắn.</p>
<h2>TP mặc định 2R, chỉ giữ khi thị trường ủng hộ</h2>
<p>TP 2R tính từ giá khớp và stop ban đầu; R ròng có thể thấp hơn 2 sau phí.
Phá cấu trúc cần nến đóng vượt đỉnh/đáy của 6 hoặc 12 nến trước, thân thuận ≥ 0,5 ATR
và vị trí đóng ở 25% biên cuối theo hướng lệnh. FVG tiếp diễn cần ba nến đã đóng tạo gap thuận,
thân nến giữa ≥ 0,5 ATR và vị trí đóng thuận tương tự. Đây là dấu hiệu giá để kiểm tra,
chưa chứng minh có lệnh thanh khoản thật hoặc giá sẽ tiếp diễn.</p>
<p>Xác nhận phải đến trước khi TP 2R đã chạm. Khi có hỗ trợ mới kéo TP lên 3/4/5R;
hỗ trợ có hạn 6/12 nến, chỉ gia hạn bằng xác nhận mới. Hết hỗ trợ thì đóng ở giá mở nến kế tiếp.
Trailing theo 3/7 nến chỉ khi hỗ trợ còn hiệu lực và nến đóng đạt ≥ 2R.</p>
<p>BE chỉ sau khi giá quét đỉnh trước đối với long hoặc đáy trước đối với short,
rồi đóng ngược qua mức đó với thân ngược ≥ 0,25 ATR. Giá phải còn đủ để đặt stop BE bù phí.
Stop và TP cũ được xử lý trước dấu hiệu của nến hiện tại; thay đổi chỉ có hiệu lực từ nến kế tiếp.</p>
<h2>Đường R cao nhất: chi phí và quản lý lệnh</h2>{costs}{action_table}
<p>Số lần có thể lớn hơn số lệnh vì một lệnh được gia hạn hoặc trailing nhiều lần.</p>
<h2>R có đều không?</h2>{years}
<p>{len(basic)} cấu hình qua cổng cơ bản ở hai mức chi phí, tất cả được đo độ ổn định;
{review["stable_configs"]} qua cổng ổn định sơ bộ. Điều này chưa thay thế yêu cầu tần suất,
≥ 3R/tháng hoặc kiểm tra độ bền sau khi chọn phương pháp.</p>
<h2>Tier gốc trong các lệnh tài khoản này</h2>
{table(tiers, ["Tier gốc", "Lệnh có kết quả chắc chắn", "Thắng", "R/lệnh"])}
<p>Bảng chỉ chứa lệnh chắc chắn của đường R cao nhất. Nguồn direct IFVG của đợt này
chưa có điểm hoặc tier: các dòng A/S bằng 0 không phải bằng chứng rằng bộ lọc đã loại hết lệnh.
Dòng “Chưa chấm tier” giữ các lệnh không có nhãn; tỷ lệ thắng riêng chưa đủ để kết luận
tier A tốt hơn. Đợt này chưa đánh giá khả năng phân loại của tier.</p>
<h2>Các đường đã lưu đầy đủ</h2>{table([cells(label(r["config"]), r, days, months) for r in shortlist], HEADERS)}
<h2>Dữ liệu và giới hạn</h2>
<p>Nguồn gồm 12.253 quan sát IFVG trong 60 tháng, 06/10/2021–06/10/2026.
Tần suất chia {days} ngày thị trường quan sát, gồm ngày không có lệnh và hai ngày biên một phần.
Chỉ một vị thế; vào ở nến kế tiếp; ngân sách rủi ro 1% vốn hiện tại gồm phí,
khối lượng làm tròn xuống. Chi phí gồm spread lịch sử và stress thêm 2 điểm spread,
1 điểm trượt giá mỗi lần khớp; commission bằng 0. Margin và swap hiện tại là giả định lịch sử.</p>
<p>Khoảng trống dữ liệu và giờ nghỉ CFD chưa xác minh vẫn giữ cờ chưa chắc chắn;
không xóa lệnh sau khi biết kết quả hoặc đóng hồi tố. OHLC cho cận vốn thả nổi bảo thủ,
chưa là đường giá tick thực tế. Lịch sử đã xem nhiều lần; kết quả này chưa là xác nhận
ngoài mẫu độc lập hoặc bảo đảm sàn vốn tương lai.</p><p>"""
    for name in [
        "search_space.json",
        "signal_decisions.json",
        "scoreboard.json",
        "controls.json",
        "eligible_stability.json",
        "shortlist.json",
        "shortlist_trades.json",
        "goal_review.json",
    ]:
        body += f'<a href="{name}">{name}</a> · '
    if limit == 6:
        body += '<a href="scoreboard_cap6.json">Kết quả với giới hạn 6 lệnh/ngày</a> · '
        body += '<a href="goal_review_cap6.json">Tái phân loại theo yêu cầu mới</a> · '
        body += (
            "</p><p>Đợt mô phỏng gốc khai báo 1–2 lệnh/ngày. Yêu cầu mới cho phép tối đa "
            "6 lệnh/ngày được áp dụng bằng tái phân loại riêng; các giá khớp, P&amp;L và "
            "cờ chưa chắc chắn đều giữ nguyên. Mốc 1–2 lệnh mỗi phiên là mục tiêu phân bố, "
            "chưa là điều kiện bắt buộc. Đợt này mới thử giờ 06:00–16:00 hoặc 09:30–16:00 New York."
        )
    body += "</p><p>File local: execution_decisions.jsonl, management_decisions.jsonl.</p>"
    body = (
        '<p class="notice"><b>Đợt này dùng mục tiêu cũ:</b> ≥3R ròng/tháng, '
        f'trung bình 1–{limit} lệnh/ngày và các cổng nghiên cứu đã khai báo. '
        'Yêu cầu mới là &gt;6R/tháng, ít nhất 3 lệnh/ngày, cấu trúc H1, entry/stop vùng M5, '
        'không TP từng phần; thời gian giữ không phải mục tiêu tối ưu. Phương pháp mới chưa được chạy. '
        '<a href="../h1-structure-design-review/prior_grid_screen.json">'
        'Đối chiếu số học với mục tiêu mới</a>: không cấu hình trong đợt này '
        'vượt 6R/tháng ở cả hai mức chi phí.</p>'
    ) + body
    body += '<p><a href="../funded-floor-audit/report.html">Giải thích sàn vốn cố định</a></p>'
    audit = ROOT / FOLDER / "independent_audit.json"
    if audit.exists():
        body += '<p><a href="independent_audit.json">Kiểm tra độc lập bằng GPT-6.1 Sol</a></p>'
    render(
        FOLDER,
        "IFVG TP2: giữ lệnh theo xác nhận, BE theo quét thanh khoản",
        body,
        space["start"],
        space["end"],
        review["shortlist_trades"],
    )
    report_path = ROOT / FOLDER / "report.html"
    page = report_path.read_text(encoding="utf-8")
    page = page.replace(
        "Nghiên cứu chưa hoàn tất mục tiêu R đều, cao và bảo vệ drawdown 10%.",
        "Nghiên cứu chưa hoàn tất mục tiêu R đều, cao và giữ vốn trên sàn cố định 90% vốn ban đầu.",
    )
    report_path.write_text(page, encoding="utf-8")
    path = ROOT / FOLDER / "manifest.json"
    manifest = json.loads(path.read_text())
    manifest.update(
        risk_measure="fixed_initial_equity_floor",
        performance_status="no_candidate_selected_research_incomplete",
        warnings=["retrospective", "live fixed initial-equity floor unproven"],
        maximum_average_trades_per_day=limit,
    )
    path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("SUPPORTED_TP2_REPORT_READY", len(board), len(shortlist), flush=True)


if __name__ == "__main__":
    main()
