"""Plain Vietnamese account results for the direct IFVG daytrade study."""

# ruff: noqa: E501

import json

import plotly.graph_objects as go
from build_followup_reports import ROOT, read, render, table


def label(config):
    filters = {
        "none": "Không lọc thân/zone",
        "body0.5": "Thân đảo chiều ≥0,5 ATR",
        "body1": "Thân đảo chiều ≥1 ATR",
        "zone0.1": "Zone ≥0,1 ATR",
        "zone0.25": "Zone ≥0,25 ATR",
    }
    hours = {"cash": "09:30–16", "extended": "06–16", "london": "02–16"}
    biases = {"any": "mọi H1", "aligned": "H1 cùng hướng", "not_opposed": "H1 không ngược"}
    stop = "stop gốc" if config["stop_rule"]["mode"] == "structural" else "stop biên zone +0,1 ATR"
    exits = {
        "original_tp": "TP gốc",
        "tp2_be": "TP2R/BE",
        "tp3_be": "TP3R/BE",
        "tp5_bar7": "TP5R/BE/trailing 7 nến",
    }
    return (
        f"{filters[config['rule']]}; NY {hours[config['window']]}; "
        f"{biases[config['h1']]}; {stop}; {exits[config['policy']]}"
    )


def main():
    folder = "direct-ifvg-daytrade"
    space = read(folder, "search_space.json")
    review = read(folder, "goal_review.json")
    shortlist = read(folder, "shortlist.json")
    board = read(folder, "scoreboard.json")
    qualified = sorted(
        [r for r in board if r["both_cost_frequency_passed"]],
        key=lambda r: r["stress"]["total_r"],
        reverse=True,
    )
    top = next(r for r in shortlist if r["candidate_id"] == qualified[0]["candidate_id"])
    stress = top["stress"]
    history = top["historical_spread"]
    stability = stress["stability"]
    daily = stress["frequency"]
    requirements = table(
        [
            ["Trung bình lệnh/ngày", "1–2", f"{daily['average_trades_per_market_day']:.2f}", "Đạt"],
            [
                "R ròng trung bình/tháng",
                "Ít nhất 3R; mong muốn 5R",
                f"{stress['total_r'] / 60:.2f}R",
                "Đạt 3R, chưa đạt 5R",
            ],
            [
                "Drawdown tài khoản, gồm lệnh đang mở",
                "≤10%",
                f"{stress['max_equity_drawdown_pct_upper']:.2f}%",
                "Không đạt",
            ],
            [
                "Dữ liệu và chi phí dự phòng",
                "Không có kết quả chưa xác minh hoặc vượt dự phòng",
                f"{stress['uncertain_trades']} lệnh chưa chắc chắn; {stress['risk_reserve_breaches']} vượt dự phòng",
                "Không đạt",
            ],
        ],
        ["Yêu cầu", "Mục tiêu", "Cấu hình R stress cao nhất", "Kết luận"],
    )
    cost_comparison = table(
        [
            [
                name,
                result["trade_count"],
                f"{result['frequency']['average_trades_per_market_day']:.2f}",
                f"{result['total_r'] / 60:+.2f}R",
                f"{result['max_equity_drawdown_pct_upper']:.2f}%",
                f"{100 * result['win_rate']:.1f}%",
            ]
            for name, result in [("Spread lịch sử", history), ("Chi phí stress", stress)]
        ],
        ["Chi phí", "Lệnh trong 5 năm", "Lệnh/ngày", "R/tháng", "Drawdown", "Tỷ lệ thắng"],
    )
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
            "Drawdown",
            "Chưa chắc chắn",
            "Vượt dự phòng",
        ],
    )
    years = table(
        [
            [year + (" (một phần năm)" if year in ("2021", "2026") else ""), f"{value:+.2f}R"]
            for year, value in stability["yearly_r"].items()
        ],
        ["Năm lịch", "R ròng stress"],
    )
    histogram = table(
        [
            [n, count, f"{100 * count / daily['observed_market_days']:.1f}%"]
            for n, count in daily["daily_count_histogram"].items()
        ],
        ["Số lệnh trong ngày", "Số ngày thị trường", "Tỷ lệ ngày"],
    )
    quarters = stability["quarters"]
    fig = go.Figure(
        go.Bar(
            x=list(quarters),
            y=list(quarters.values()),
            marker_color=["#187a57" if value > 0 else "#ba3547" for value in quarters.values()],
            hovertemplate="%{x}: %{y:.2f}R<extra></extra>",
        )
    )
    fig.update_layout(
        title="R ròng stress theo quý — cấu hình tốt nhất theo R",
        xaxis_title="Quý lịch (quý đầu/cuối chỉ một phần)",
        yaxis_title="R ròng",
        height=390,
        margin=dict(l=50, r=20, t=70, b=85),
    )
    chart = fig.to_html(full_html=False, include_plotlyjs=True, config=dict(responsive=True))
    body = f"""<p class="notice"><b>Chưa có phương pháp đạt đủ yêu cầu của bạn.</b>
Đã chạy 360 cấu hình IFVG trực tiếp và 3 đối chứng trên lịch sử 5 năm.
{review["both_cost_frequency_passers"]} cấu hình đạt trung bình 1–2 lệnh/ngày ở cả hai mức chi phí,
nhưng không cấu hình nào qua đầy đủ lợi nhuận, drawdown và chất lượng dữ liệu.
Cấu hình có R stress cao nhất đạt {daily["average_trades_per_market_day"]:.2f} lệnh/ngày,
{stress["total_r"] / 60:.2f}R/tháng, drawdown {stress["max_equity_drawdown_pct_upper"]:.2f}%.
<b>Drawdown vượt 10%, nên chưa chọn để giao dịch tài khoản quỹ.</b></p>
<h2>Cách đọc kết quả theo yêu cầu của bạn</h2>{requirements}
<p>1R là ngân sách rủi ro của một lệnh. Với risk 1%, mất 1R tương ứng khoảng 1% tài khoản
trước lệnh, tùy lot làm tròn và chi phí thực tế. R/tháng là tổng R ròng chia 60 tháng;
3,10R/tháng không có nghĩa tháng nào cũng kiếm được 3,10R. Drawdown là mức giảm từ
đỉnh vốn xuống đáy, tính cả lãi/lỗ đang mở. Đọc cùng cả ba cột lệnh/ngày, R/tháng và drawdown.</p>
<h2>Cấu hình có R stress cao nhất làm gì?</h2>
<p>{label(top["config"])}. Tín hiệu là nến M5 đã đóng đảo chiều xuyên FVG;
thân nến theo hướng giao dịch phải ≥1 ATR. Không bắt buộc Sweep/MSS.
Vào ở mở nến M5 tiếp theo, tối đa một vị thế; risk vẫn 1% sau ngân sách chi phí,
lot làm tròn xuống. Khi nến đóng vượt +0,5R, stop chuyển về mức bù chi phí cho các nến sau;
khi vượt +1R, trailing theo 7 nến đã đóng, đệm 0,05R. TP5R, đóng hết vị thế lúc 16:00 New York.</p>
{cost_comparison}
<p>Các số lợi nhuận là chẩn đoán: đường giao dịch vẫn có ba kết quả chịu khoảng dữ liệu chưa
xác minh và ba lần vượt chi phí dự phòng. Không bỏ các lệnh này sau khi biết kết quả.
Chi phí stress cộng 2 điểm giá spread và 1 điểm trượt giá bất lợi mỗi lần khớp;
commission giả định 0. Chênh lệch lớn giữa hai dòng cho thấy thiết kế nhạy với chi phí.</p>
<h2>R có đều không?</h2>{years}<div class="chart">{chart}</div>
<p>Trong 21 quý lịch, chỉ {100 * stability["positive_quarter_fraction_all"]:.1f}% có R dương;
các quý đầu/cuối là một phần quý. Chuỗi 20 lệnh xấu nhất mất
{abs(stability["worst_rolling_r"]):.2f}R. Năm 2022 tạo phần lớn lợi nhuận;
các năm gần đây thấp hơn rõ rệt. Vì vậy trung bình toàn kỳ đủ 3R/tháng chưa chứng minh R đều.</p>
<h2>Tần suất được tính thế nào?</h2>{histogram}
<p>{daily["trades"]:,} lệnh / {daily["observed_market_days"]:,} ngày thị trường =
{daily["average_trades_per_market_day"]:.2f} lệnh/ngày. Có {daily["zero_trade_days"]} ngày không có lệnh,
vẫn được giữ trong mẫu số đúng như yêu cầu của bạn. Một số ngày có hơn hai lệnh;
yêu cầu là trung bình, không phải giới hạn mỗi ngày. Hai ngày đầu/cuối chỉ có một phần phiên.
Ngày mở lấy từ nến NAS100 trong phiên 09:30–16:00 New York, chưa đối chiếu lịch nghỉ lễ chính thức.</p>
<h2>So sánh các đường giao dịch khác nhau</h2>{comparison}
<p>Mỗi dòng là một tài khoản thay thế, không cộng lệnh hoặc R giữa dòng.
Những dòng đạt tần suất nhưng drawdown vượt 10% đều bị loại.
Không hạ risk xuống dưới 1% để làm đạt drawdown.</p>
<h2>Phạm vi kiểm tra và bước tiếp theo</h2>
<p>12.253 cơ hội IFVG gốc; 5 bộ lọc ×3 khung giờ ×3 cách dùng H1 ×2 stop ×4 cách thoát
=360 cấu hình, thêm 3 đối chứng không lọc. ATR/H1 chỉ dùng nến đã đóng;
annotation toàn kỳ khớp prefix một năm, giữ nguyên ID và entry/SL/TP gốc.
Đây là mô phỏng nghiên cứu từ luồng IFVG quan sát; chưa chứng minh khớp hoàn toàn
vòng đời vị thế hoặc dữ liệu của Pine. Margin 4%, thông số hợp đồng/swap hiện tại
và khớp lệnh từ OHLC/spread là proxy. Lịch sử đã được xem nhiều lần, chưa là kiểm chứng độc lập.</p>
<p>Tần suất đã đủ trên IFVG trực tiếp. Bước tiếp theo là kiểm tra stop và quản lý thoát
trên chính nguồn này để giảm độ nhạy chi phí và chuỗi lỗ, giữ risk 1% và cùng cả ba mục tiêu.
Chưa có cấu hình đạt đủ cổng để đưa sang kiểm tra xác nhận độc lập hoặc lựa chọn tài khoản quỹ.</p><p>"""
    for name in [
        "search_space.json",
        "causality_audit.json",
        "annotated_setups.json",
        "feature_availability.json",
        "features.json",
        "signal_decisions.json",
        "execution_decisions.json",
        "scoreboard.json",
        "controls.json",
        "shortlist.json",
        "shortlist_trades.json",
        "goal_review.json",
    ]:
        body += f'<a href="{name}">{name}</a> · '
    body += '</p><p><a href="../daytrade-sessions/report.html">Đợt mở rộng phiên Sweep/MSS</a></p>'
    render(
        folder,
        "IFVG daytrade: đủ số lệnh, drawdown còn vượt 10%",
        body,
        space["start"],
        space["end"],
        review["shortlist_trades"],
    )
    path = ROOT / folder / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["candidate_id"] = top["candidate_id"]
    manifest["performance_status"] = "no_candidate_passes_full_daytrade_requirements"
    path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    summary_path = ROOT / "adaptive-summary/report.html"
    summary = summary_path.read_text(encoding="utf-8")
    if 'id="direct-ifvg-research"' not in summary:
        summary = summary.replace(
            "<h2>Phạm vi đã kiểm tra",
            '<p id="direct-ifvg-research"><a href="../direct-ifvg-daytrade/report.html">'
            "IFVG trực tiếp: 1,11 lệnh/ngày và 3,10R/tháng, drawdown 24,45% nên bị loại"
            "</a></p><h2>Phạm vi đã kiểm tra",
        )
        summary_path.write_text(summary, encoding="utf-8")
    print("DIRECT_IFVG_REPORT_READY", len(board), len(shortlist))


if __name__ == "__main__":
    main()
