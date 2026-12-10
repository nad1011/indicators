"""Readable Vietnamese account and descriptive tier evidence for direct IFVG."""

# ruff: noqa: E501

import json

import plotly.graph_objects as go
from build_followup_reports import ROOT, read, render, table

FOLDER = "direct-ifvg-temporal-quality"


def label(config):
    parts = [f"Stop ×{config['stop_rule']['multiple']:g}", config["policy"], config["window"]]
    if config.get("raw_control"):
        return "; ".join(parts + ["mọi setup, không mô hình"])
    training = f"{config['training_months']} tháng" if config["training_months"] else "tích lũy"
    threshold = config["expected_r_threshold"]
    choice = "mọi dự báo" if threshold is None else f"dự báo ≥{threshold:g}R"
    return "; ".join(parts + [f"học {training}", f"ridge {config['penalty']}", choice])


def cells(name, row, days, months):
    s = row["stress"]
    return [
        name,
        s["trade_count"],
        f"{s['trade_count'] / days:.3f}",
        f"{s['total_r'] / months:+.3f}R",
        f"{s['max_equity_drawdown_pct_upper']:.2f}%",
        s["uncertain_trades"],
        s["risk_reserve_breaches"],
    ]


HEADERS = [
    "Phương pháp",
    "Lệnh",
    "Lệnh/ngày",
    "R/tháng",
    "Drawdown",
    "Chưa chắc chắn",
    "Vượt dự phòng",
]


def attach_trade_forecasts(shortlist):
    """Join completed account trades to the separately retained entry forecasts."""
    by_profile = {}
    for row in shortlist:
        config = row["config"]
        if config.get("raw_control"):
            continue
        key = (row["architecture_id"], config["training_months"], config["penalty"])
        by_profile.setdefault(key, []).append(row["candidate_id"])
    by_trade = {}
    with (ROOT / FOLDER / "forecasts.jsonl").open(encoding="utf-8") as handle:
        for raw in handle:
            forecast = json.loads(raw)
            key = (forecast["architecture_id"], forecast["training_months"], forecast["penalty"])
            for candidate in by_profile.get(key, []):
                by_trade[(candidate, forecast["setup_id"])] = forecast
    trades = read(FOLDER, "shortlist_trades.json")
    enriched = []
    for trade in trades:
        forecast = by_trade.get((trade["candidate_id"], trade["setup_id"]))
        enriched.append(trade | dict(research_forecast=forecast))
    (ROOT / FOLDER / "shortlist_trade_forecasts.json").write_text(
        json.dumps(enriched, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8"
    )


def main():
    space = read(FOLDER, "search_space.json")
    board, controls = read(FOLDER, "scoreboard.json"), read(FOLDER, "controls.json")
    shortlist, review = read(FOLDER, "shortlist.json"), read(FOLDER, "goal_review.json")
    attach_trade_forecasts(shortlist)
    audit = read(FOLDER, "tier_audit.json")
    days, months = len(space["observed_market_days"]), space["months"]
    unique_paths = len(
        {
            tuple(row[c]["execution_signature"] for c in ["historical_spread", "stress"])
            for row in board
        }
    )
    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=[r["stress"]["trade_count"] / days for r in board],
            y=[r["stress"]["max_equity_drawdown_pct_upper"] for r in board],
            mode="markers",
            name="Mô hình",
            text=[label(r["config"]) for r in board],
            customdata=[[r["stress"]["total_r"] / months] for r in board],
            marker=dict(
                color=[r["stress"]["total_r"] / months for r in board],
                colorscale="RdYlGn",
                showscale=True,
                colorbar=dict(title="R/tháng"),
                size=7,
            ),
            hovertemplate="%{text}<br>%{x:.3f} lệnh/ngày<br>DD %{y:.2f}%<br>%{customdata[0]:+.3f}R/tháng<extra></extra>",
        )
    )
    figure.add_trace(
        go.Scatter(
            x=[r["stress"]["trade_count"] / days for r in controls],
            y=[r["stress"]["max_equity_drawdown_pct_upper"] for r in controls],
            mode="markers",
            name="Mọi setup",
            text=[label(r["config"]) for r in controls],
            marker=dict(symbol="diamond", color="#182637", size=9),
            hovertemplate="%{text}<br>%{x:.3f} lệnh/ngày<br>DD %{y:.2f}%<extra></extra>",
        )
    )
    figure.add_hline(y=10, line_dash="dash", line_color="red")
    figure.add_vrect(x0=1, x1=2, fillcolor="green", opacity=0.08, line_width=0)
    figure.update_layout(
        xaxis_title="Trung bình lệnh/ngày thị trường",
        yaxis_title="Floating drawdown stress (%)",
        height=440,
        margin=dict(l=50, r=25, t=30, b=60),
        legend=dict(orientation="h", y=1.12),
        autosize=True,
    )
    chart = figure.to_html(full_html=False, include_plotlyjs=True, config=dict(responsive=True))
    best = max(board, key=lambda r: r["stress"]["total_r"])
    lowest = min(board, key=lambda r: r["stress"]["max_equity_drawdown_pct_upper"])
    qualified = [r for r in board if r["both_cost_frequency_passed"]]
    lowest_qualified = (
        min(qualified, key=lambda r: r["stress"]["max_equity_drawdown_pct_upper"])
        if qualified
        else None
    )
    raw = max(controls, key=lambda r: r["stress"]["total_r"])
    paths = [("R cao nhất trong mô hình", best), ("DD thấp nhất trong mô hình", lowest)]
    if lowest_qualified:
        paths.append(("DD thấp nhất trong nhóm đủ lệnh", lowest_qualified))
    paths.append(("Đối chứng mọi setup có R cao nhất", raw))
    summary = table([cells(name, row, days, months) for name, row in paths], HEADERS)
    top = next(r for r in shortlist if r["candidate_id"] == best["candidate_id"])
    costs = table(
        [
            [
                name,
                top[cost]["trade_count"],
                f"{top[cost]['trade_count'] / days:.3f}",
                f"{top[cost]['total_r'] / months:+.3f}R",
                f"{top[cost]['max_equity_drawdown_pct_upper']:.2f}%",
                f"{100 * top[cost]['win_rate']:.1f}%" if top[cost]["win_rate"] is not None else "—",
            ]
            for name, cost in [
                ("Spread lịch sử", "historical_spread"),
                ("Chi phí stress", "stress"),
            ]
        ],
        ["Chi phí", "Lệnh", "Lệnh/ngày", "R/tháng", "Drawdown", "Thắng"],
    )
    cfg = best["config"]
    cohort = [
        r
        for r in audit
        if r["architecture_id"] == best["architecture_id"]
        and r["training_months"] == cfg["training_months"]
        and r["penalty"] == cfg["penalty"]
    ]
    tiers = table(
        [
            [
                "Gốc" if r["label_type"] == "original_tier" else "Hiệu chỉnh",
                r["tier"],
                r["forecast_count"],
                r["count"],
                f"{100 * r['win_rate']:.1f}%" if r["win_rate"] is not None else "—",
                f"{r['mean_r']:+.3f}R" if r["mean_r"] is not None else "—",
                f"{r['mean_win_r']:+.3f}R" if r["mean_win_r"] is not None else "—",
                f"{r['mean_loss_r']:+.3f}R" if r["mean_loss_r"] is not None else "—",
            ]
            for r in cohort
        ],
        [
            "Loại tier",
            "Tier",
            "Dự báo",
            "Kết quả dùng được",
            "Thắng",
            "R/lệnh",
            "Lãi TB lệnh thắng",
            "Lỗ TB lệnh thua",
        ],
    )
    years = table(
        [
            [year + (" (một phần năm)" if year in ("2022", "2026") else ""), f"{value:+.2f}R"]
            for year, value in top["stress"]["stability"]["yearly_r"].items()
        ],
        ["Năm", "R stress của đường R cao nhất"],
    )
    p = top["stress"]["frequency"]
    closed = top["stress"]["endpoint_exclusion_frequency"]
    conclusion = (
        "Chưa tìm được phương pháp đạt đủ yêu cầu."
        if not review["combined_historical_passers"]
        else "Có ứng viên đạt cổng lịch sử; cần kiểm tra độ bền trước khi chọn."
    )
    body = f"""<p class="notice"><b>{conclusion}</b>
540 cấu hình mô hình, 12 tài khoản đối chứng mọi setup. Có {review["both_cost_frequency_passers"]}
cấu hình đạt trung bình1–2 lệnh/ngày ở cả hai mức chi phí;
{review["combined_historical_passers"]} cấu hình đạt đồng thời tần suất, ≥3R/tháng, drawdown≤10%
và các cổng dữ liệu/chi phí. Chưa có phương pháp được chọn để chạy tài khoản thật.</p>
<p>540 cấu hình tạo{unique_paths} cặp đường giao dịch khác nhau; cấu hình có cùng lệnh/kết quả
không được coi là bằng chứng độc lập. Đặc biệt “mọi dự báo” có thể trùng giữa các penalty/cửa sổ học.</p>
<h2>Đọc kết quả theo yêu cầu của bạn</h2>{summary}
<h2>Tần suất và drawdown có đạt cùng nhau?</h2><div class="chart">{chart}</div>
<p>Vùng dọc màu xanh là1–2lệnh/ngày; đường đỏ là ngưỡngdrawdown10%.
Màu điểm biểu thịR/tháng, rê chuột để xem cấu hình. Đạt hình học vẫn phải qua≥3R/tháng
và cổng dữ liệu/chi phí ở cả hai kịch bản.</p>
<p>Risk 1% tài khoản mỗi lệnh được tính cả dự phòng chi phí, lot làm tròn xuống;
drawdown tính cả lệnh đang mở. Lệnh/ngày là số lệnh tài khoản thực sự nhận chia{days} ngày
thị trường, gồm ngày0lệnh. R/tháng = tổngR/{months} tháng; mức trung bình không chứng minh tháng nào cũng đạt3R.
Mỗi dòng là một tài khoản thay thế, không cộng kết quả giữa các dòng.</p>
<h2>Đường R cao nhất dùng gì?</h2><p>{label(cfg)}.</p>
<p>IFVG trực tiếp từ base đã lưu; vào mở nếnM5 tiếp theo, tối đa một vị thế,
cửa sổ cash09:30–16NY hoặc extended06–16NY, mọi hướngH1. TP3BE0.5: TP3R,
BE bù phí sau nến đóng đạt+0,5R. TP5bar7: TP5R, cùng BE, trailing7nến sau+1R,
đệm0,05R. Stop rộng hơn dùng lot nhỏ hơn, vẫn giữ risk1%.</p>{costs}
<h2>Lệnh phân bố thế nào?</h2>
<p>Đường R cao nhất có {p["zero_trade_days"]}/{days} ngày0lệnh
({100 * p["zero_trade_day_fraction"]:.1f}%). Trung bình{p["average_trades_per_market_day"]:.3f}
lệnh/ngày. Khi bỏ riêng hai ngày biên thiếu phiên, chỉ số là
{closed["average_trades_per_market_day"]:.3f} trên{closed["observed_market_days"]} ngày;
đây là chẩn đoán riêng, cổng chính vẫn dùng đủ{days}ngày.</p>
<h2>R có đều không?</h2>{years}
<p>Các năm đầu/cuối chỉ một phần. Các tài khoản qua cổng cơ bản đều được kiểm tra
ổn định quý, chuỗi20lệnh và bootstrap theo khối; có{review["stable_configs"]} cấu hình qua
cổng ổn định sơ bộ. Cổng này chưa thay thế yêu cầu tần suất và≥3R/tháng.</p>
<h2>Tier A có nghĩa là gì?</h2>{tiers}
<p>Bảng tier này dùng toàn bộ cơ hội có dự báo của mô hình R cao nhất trước lọc ngưỡng/giờ/overlap,
được mô phỏng từng cơ hội riêng, cùng quản lý và chi phí stress. Không phải số lệnh tài khoản.
Chỉ kết quả chắc chắn, không vượt dự phòng và có đặc trưng hợp lệ mới dùng tính thống kê;
dự báo chưa có nhãn tương lai vẫn được giữ.</p>
<p>Tier hiệu chỉnh C/B/A/S chia theo phân vị50/80/95 của dự báo trong tập huấn luyện.
Tier A/S là thứ hạng kỳ vọngR, không phải xác suất thắng. Vì BE/trailing thay đổi lãi/lỗ,
cần đọc tỷ lệ thắng cùng R/lệnh và lãi/lỗ trung bình. Những cơ hội chồng lấn có tương quan,
nên bảng chỉ mô tả lịch sử; chưa chứng minh tier mới tốt ngoài mẫu độc lập.
Tier và điểm gốc được lưu riêng; chưa thay cách chấm điểm Pine.</p>
<h2>Mô hình có nhìn tương lai không?</h2>
<p>18 đặc trưng dùng nếnM5/H1 đã đóng, spread trước đó và bid mở cửa tại entry;
không dùng high/low/close/spread nếnentry làm đặc trưng. Học từ lệnh stress độc lập
đã thoát và đã qua hạn giữ tối đa, cả hai phải trước thời điểm refit ít nhất24h.
Lệnh chưa chắc chắn/vượt dự phòng financing bị loại khỏi nhãn, không xóa dự báo entry.</p>
<p>Fit đầu06/10/2022 17:20UTC sau một năm khởi tạo; sau đó01/01,01/04,01/07,01/10
00UTC. Chuẩn hóa, trọng số và phân vịtier chỉ dùng dữ liệu quá khứ.
540 =3stop×2thoát×3cửa sổ học×3penalty×5ngưỡngR×2giờ.
Mẫu “mọi dự báo” vẫn cần đủ đặc trưng và mô hình;12đối chứng mọisetup hoàn toàn không cần chúng.</p>
<h2>Các đường đã lưu đầy đủ</h2>{table([cells(label(r["config"]), r, days, months) for r in shortlist], HEADERS)}
<h2>Giới hạn cần giữ khi đánh giá</h2>
<p>Lịch sử nguồn5năm; phần tài khoản được đánh giá48tháng06/10/2022–06/10/2026.
Spread lịch sử và stress thêm2điểm giá spread/+1điểm slippage mỗi fill, commission0;
margin4%/swap hiện tại và khớpOHLC là proxy. Lịch ngừng giao dịch CFD lịch sử chưa xác minh.
Khi không cóquote tại hạn đóng, account giữ lệnh đến quote mở lại và đánh dấu không chắc chắn;
không chứng minh flat16NY hoặc một mức lỗ thực tế tuyệt đối1%.</p>
<p>Lịch sử đã được xem nhiều lần; replay theo thời gian chưa là validation độc lập.
Chưa có kết luận bảo đảm drawdown tương lai≤10%.</p><p>"""
    for name in [
        "search_space.json",
        "entry_features.json",
        "models.json",
        "forecasts.jsonl",
        "opportunities.json",
        "rejected.json",
        "tier_audit.json",
        "signal_decisions.json",
        "execution_decisions.jsonl",
        "scoreboard.json",
        "controls.json",
        "eligible_stability.json",
        "shortlist.json",
        "shortlist_trades.json",
        "shortlist_trade_forecasts.json",
        "goal_review.json",
    ]:
        if name.endswith(".jsonl"):
            body += f"<span>{name} (file local)</span> · "
        else:
            body += f'<a href="{name}">{name}</a> · '
    body += (
        '</p><p><a href="../direct-ifvg-economics/report.html">Đợt lọc phí/biến động trước</a></p>'
    )
    audit_path = ROOT / FOLDER / "independent_audit.json"
    if audit_path.exists():
        numerical_audit = json.loads(audit_path.read_text(encoding="utf-8"))
        assert numerical_audit["status"] == "PASS"
        body += (
            "<p>Kiểm tra độc lập bằng GPT-6.1 Sol đã khớp918 mô hình,550.368 dự báo,"
            "1.104 tài khoản và12.825 lệnh đã lưu; không có lỗi nghiêm trọng cần sửa. "
            '<a href="independent_audit.json">Bằng chứng kiểm tra</a>. '
            "Đây là kiểm tra tính đúng của mô phỏng, chưa là xác nhận chiến lược ngoài lịch sử đã xem.</p>"
        )
    render(
        FOLDER,
        "IFVG daytrade: kiểm tra mô hình xếp hạng R theo thời gian",
        body,
        space["evaluation_start"],
        space["end"],
        review["shortlist_trades"],
    )
    path = ROOT / FOLDER / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest.update(
        candidate_id=best["candidate_id"],
        evaluation_months=months,
        performance_status="no_candidate_passes_full_daytrade_requirements",
    )
    path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    summary_path = ROOT / "adaptive-summary/report.html"
    summary = summary_path.read_text(encoding="utf-8")
    if 'id="direct-ifvg-temporal-quality"' not in summary:
        summary = summary.replace(
            "<h2>Phạm vi đã kiểm tra",
            '<p id="direct-ifvg-temporal-quality"><a href="../direct-ifvg-temporal-quality/report.html">'
            f"Xếp hạng IFVG:540 cấu hình, {review['combined_historical_passers']} cấu hình đạt đầy đủ cổng lịch sử"
            "</a></p><h2>Phạm vi đã kiểm tra",
        )
        summary_path.write_text(summary, encoding="utf-8")
    elif "Xếp hạng IFVG:540 mô hình" in summary:
        summary_path.write_text(
            summary.replace("Xếp hạng IFVG:540 mô hình", "Xếp hạng IFVG:540 cấu hình"),
            encoding="utf-8",
        )
    print("DIRECT_TEMPORAL_REPORT_READY", len(board), len(shortlist))


if __name__ == "__main__":
    main()
