"""Vietnamese evidence for conditional TP2 accounts and the fixed initial floor."""

# ruff: noqa: E501

import json

import plotly.graph_objects as go
from build_followup_reports import ROOT, read, render, table

FOLDER = "supported-tp2-fixed-floor"


def label(config):
    rule = config["management_rule"]
    mode = {
        "none": "TP2 cố định",
        "breakout": "phá cấu trúc/nến mạnh",
        "continuation_fvg": "FVG tiếp diễn",
        "either": "một trong hai xác nhận",
    }[rule["mode"]]
    parts = [
        f"stop×{config['stop_rule']['multiple']:g}",
        config["body_rule"],
        config["window"],
        mode,
    ]
    if rule["mode"] != "none":
        parts += [
            f"N{rule['lookback']}",
            f"TP{rule['extended_target_r']} khi được hỗ trợ",
            f"hỗ trợ {rule['lease_bars']} nến",
            f"trail{rule['trail_lookback']} sau2R",
        ]
    parts.append("BE sau quét/rejection" if rule["defensive_be"] else "không BE")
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
    ]


HEADERS = [
    "Phương pháp",
    "Lệnh",
    "Lệnh/ngày",
    "R/tháng",
    "Giảm dưới vốn ban đầu",
    "DD từ đỉnh (chẩn đoán)",
    "Chưa chắc chắn",
    "Vượt dự phòng",
]


def main():
    space = read(FOLDER, "search_space.json")
    board, controls = read(FOLDER, "scoreboard.json"), read(FOLDER, "controls.json")
    shortlist, review = read(FOLDER, "shortlist.json"), read(FOLDER, "goal_review.json")
    trades = read(FOLDER, "shortlist_trades.json")
    days, months = len(space["observed_market_days"]), space["months"]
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
    chart.add_vrect(x0=1, x1=2, fillcolor="green", opacity=0.08, line_width=0)
    chart.update_layout(
        xaxis_title="Lệnh/ngày thị trường",
        yaxis_title="R ròng/tháng stress",
        height=440,
        margin=dict(l=50, r=20, t=20, b=60),
    )
    graph = chart.to_html(full_html=False, include_plotlyjs=True, config=dict(responsive=True))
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
    actions = {}
    for t in primary:
        for u in t["management_updates"]:
            actions[u["kind"]] = actions.get(u["kind"], 0) + 1
    tiers = []
    for tier in ["S", "A", "B", "C"]:
        cohort = [t for t in primary if t["tier"] == tier and not t["outcome_uncertain"]]
        n = len(cohort)
        tiers.append(
            [
                tier,
                n,
                f"{100 * sum(t['net_r'] > 0 for t in cohort) / n:.1f}%" if n else "—",
                f"{sum(t['net_r'] for t in cohort) / n:+.3f}R" if n else "—",
            ]
        )
    body = f"""<p class="notice"><b>{title}</b>1.332 cấu hình,
{review["distinct_paired_account_paths"]} cặp đường tài khoản khác nhau.
{review["both_cost_frequency_passers"]} cấu hình đủ trung bình1–2lệnh/ngày ở cả hai chi phí;
{review["combined_historical_passers"]} cấu hình qua đồng thời sàn vốn cố định,
tần suất,≥3R/tháng và dữ liệu chắc chắn. Chưa có phương pháp được triển khai.</p>
<h2>Đọc kết quả theo yêu cầu của bạn</h2>{table([cells(n, r, days, months) for n, r in paths], HEADERS)}
<p>Cổng rủi ro: tài khoản100k không được xuống dưới90k, tính cả P&amp;Lđã đóng/thả nổi sau phí.
“Giảm dưới vốn ban đầu” là chỉ số quyết định sàn; “DD từ đỉnh” báo riêng, không loại mẫu chỉ
vì đỉnh từng tăng rồi giảm hơn10%. Các tài khoản mô phỏng dùng vốn10k/margin4%proxy;
không nhân kết quả tiền lên10lần để khẳng định tài khoản100k có cùng fills/lot.</p>
<h2>Tần suất và R có đạt cùng nhau?</h2><div class="chart">{graph}</div>
<p>Vùng dọc xanh=1–2lệnh/ngày, đường ngang xanh=3R/tháng. Điểm phía trên đường vẫn cần
giảm dưới vốn ban đầu≤10% ở cả hai chi phí và không có exposure chưa chắc chắn.
R/tháng=tổngR/{months}; không có nghĩa tháng nào cũng lãi3R.</p>
<h2>TP mặc định2R, chỉ giữ khi thị trường ủng hộ</h2>
<p>TP2 từ giá khớp và stop ban đầu; sau commission/slippage/swap, R ròng có thể thấp hơn2.
Breakout cần nến đóng phá priorNđỉnh/đáy, thân thuận≥0,5ATR và vị trí đóng≥75%biên hướng thuận.
FVG tiếp diễn cần ba nến đã đóng tạo gap thuận, thân nến giữa≥0,5ATR và vị trí đóng thuận.
Các dấu hiệu này là proxy giá, chưa chứng minh có lệnh thanh khoản thật hoặc sẽ tiếp diễn.</p>
<p>Xác nhận phải đến trước lúcTP2 đã chạm. Khi được hỗ trợ mới kéoTP3/4/5;
hỗ trợ có hạn6/12nến, chỉ gia hạn bằng xác nhận mới. Hết hỗ trợ thì đóng tại quote mở
nến kế tiếp. Trailing3/7nến chỉ khi hỗ trợ còn hiệu lực và nến đóng đạt≥2R.</p>
<p>BE chỉ khi quét priorNđỉnh(long)/đáy(short), rồi đóng ngược qua mức đó với thân ngược≥0,25ATR;
giá phải còn đủ để đặt stopBEbù phí hợp lệ. Không tựBEở+0,5R. Stop/TPcũ được xử lý trước
dấu hiệu nến hiện tại; mọi thay đổi chỉ khớp từnến kế tiếp.</p>
<h2>Đường R cao nhất dùng gì?</h2><p>{label(best["config"])}.</p>{costs}
<p>Các lần thay đổi trên tài khoản stress R cao nhất: {json.dumps(actions, ensure_ascii=False)}.
Đây là số sự kiện trên những lệnh đã nhận, không phải số cơ hội thô.</p>
<h2>R có đều không?</h2>{years}
<p>{len(basic)} cấu hình qua cổng cơ bản ở hai chi phí, tất cả được đo ổn định;
{review["stable_configs"]} qua cổng ổn định sơ bộ. Chưa thay thế tần suất/≥3R/tháng
hoặc kiểm tra chi phí/delay/bootstrap sau khi chọn.</p>
<h2>Tier gốc trong các lệnh tài khoản này</h2>
{table(tiers, ["Tier gốc", "Lệnh có kết quả chắc chắn", "Thắng", "R/lệnh"])}
<p>Bảng chỉ là lệnh chắc chắn của đường R cao nhất sau quản lý TP2 mới;
không là tập cơ hội độc lập hoặc tier đã được hiệu chỉnh. Không dùng tỷ lệ thắng riêng
để khẳng định tierA tốt. Phép chấm điểm Pine gốc chưa đổi.</p>
<h2>Các đường đã lưu đầy đủ</h2>{table([cells(label(r["config"]), r, days, months) for r in shortlist], HEADERS)}
<h2>Dữ liệu và giới hạn</h2>
<p>NguồnIFVG12.253setup trên60tháng06/10/2021–06/10/2026. Tần suất chia{days}ngày cash
quan sát gồm ngày0lệnh; hai ngày biên chỉ một phần, chẩn đoán loại biên được lưu riêng.
Một vị thế, vào nextopen, risk1%sau ngân sách phí/lotlàm tròn xuống. Spreadlịch sử và
stress+2điểmspread/+1slippagemỗi fill,commission0,margin/swaphiện tại làproxy.</p>
<p>Thay đổi quản lý được ghi bằng thời điểm nến đóng. Unknowngap/giờngừngCFDchưa xác minh
vẫn giữ uncertainty vàfinancingreservebreach, không xóa lệnh hoặc đóng hồi tố.
OHLCcho cận vốn thả nổi bảo thủ, chưa là đườngquote tick thực tế. Lịch sử đã xem nhiều lần;
không là xác nhận ngoài mẫu độc lập hoặc bảo đảm sàn vốn tương lai.</p><p>"""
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
    body += "</p><p>File local: execution_decisions.jsonl, management_decisions.jsonl.</p>"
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
    path = ROOT / FOLDER / "manifest.json"
    manifest = json.loads(path.read_text())
    manifest.update(
        risk_measure="fixed_initial_equity_floor",
        performance_status="no_candidate_selected_research_incomplete",
    )
    path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("SUPPORTED_TP2_REPORT_READY", len(board), len(shortlist), flush=True)


if __name__ == "__main__":
    main()
