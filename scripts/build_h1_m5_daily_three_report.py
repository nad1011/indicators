"""Vietnamese explanation of actual account controls and opportunity shortfalls."""

# ruff: noqa: E501

import gzip
import html
import json
from datetime import UTC, datetime
from pathlib import Path

import plotly.graph_objects as go
from run_h1_m5_capacity import write

from indicators.h1_m5_reporting import rows_for_report, summary

OUT = Path("reports/nas100/h1-m5-daily-three")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def table(rows, headers):
    def cells(xs, tag):
        return "".join(f"<{tag}>{html.escape(str(x))}</{tag}>" for x in xs)

    return (
        '<div class="table"><table><tr>'
        + cells(headers, "th")
        + "</tr>"
        + "".join("<tr>" + cells(r, "td") + "</tr>" for r in rows)
        + "</table></div>"
    )


def main():
    board, declaration = read(OUT / "scoreboard.corrected.json"), read(OUT / "declaration.json")
    management_folder = Path("reports/nas100/h1-m5-daily-three-management")
    management = read(management_folder / "scoreboard.corrected.json")
    for row in board["rows"]:
        row["account_folder"] = str(OUT)
    for row in management["rows"]:
        row["account_folder"] = str(management_folder)
    board["rows"] += management["rows"]
    details = summary(board)
    projected = rows_for_report(board)
    best = next(r for r in board["rows"] if r["id"] == details["best_stress_id"])
    freq = next(r for r in board["rows"] if r["id"] == details["highest_stress_daily_coverage_id"])
    with gzip.open(
        Path(best["account_folder"]) / f"{best['id']}.json.gz", "rt", encoding="utf-8"
    ) as f:
        account = json.load(f)["result"]
    caps = []
    source_names = {}
    for folder, name in (
        ("h1-m5-daily-three-capacity", "2 nến xác nhận H1"),
        ("h1-m5-daily-three-capacity-v2", "1 nến xác nhận H1"),
    ):
        for r in read(Path("reports/nas100") / folder / "goal_review.json")["rows"]:
            rule = r["rule"]
            source_names[r["id"]] = f"{name}; H1 {rule['h1_hours']}h; FVG {rule['zone_bars']} nến"
            caps.append(
                [
                    source_names[r["id"]],
                    "cần sweep" if rule["sweep_required"] else "ghi sweep",
                    rule["entry_mode"],
                    f"{r['average_opportunities_per_day']:.2f}",
                    f"{r['fraction_days_at_least_three']:.1%}",
                    len(r["deficient_days"]),
                ]
            )
    stops = dict(ifvg="Sau IFVG", sweep="Sau wick quét", origin="Sau vùng đẩy")

    def labels(r):
        config = r["config"]
        support = dict(
            none="TP cố định",
            breakout="Giữ theo phá cấu trúc",
            continuation_fvg="Giữ theo FVG tiếp diễn",
        )[config["support_mode"]]
        return (
            f"{source_names[config['source_id']]}; {stops[config['stop_mode']]}; "
            f"{config['maximum_positions']} vị thế; TP {config['target_r']:g}; {support}; "
            f"{'trailing vùng' if config['trailing'] else 'không trailing'}"
        )

    compare = []
    for r in (best, freq):
        result, goal = r["result"], r["goal"]
        compare.append(
            [
                labels(r),
                f"{result['total_r'] / 60:+.2f}",
                result["trade_count"],
                f"{goal['frequency']['average']:.2f}",
                f"{goal['frequency']['fraction_at_least_three']:.1%}",
                f"{result['return_pct']:+.2f}%",
                f"{result['max_loss_from_initial_pct']:.2f}%",
            ]
        )
    scatter = go.Figure(
        go.Scatter(
            x=[100 * r["daily_fraction"] for r in projected],
            y=[r["net_monthly_r"] for r in projected],
            mode="markers",
            text=[r["id"] for r in projected],
            marker=dict(
                color=[r["floor_loss"] for r in projected],
                colorscale="Reds",
                showscale=True,
                colorbar=dict(title="Giảm vốn đầu %"),
            ),
        )
    )
    scatter.add_hline(y=6, line_dash="dash", annotation_text="Mục tiêu >6R ròng/tháng")
    scatter.update_layout(
        xaxis_title="% ngày có ≥3 lệnh đã khớp",
        yaxis_title="R ròng/tháng",
        title="Càng gần góc trên bên phải càng gần yêu cầu",
        height=390,
    )
    book = account["equity_book"]
    equity = go.Figure(
        go.Scatter(
            x=[r["time"] for r in book], y=[r["equity"] for r in book], name="Equity sau phí"
        )
    )
    equity.add_trace(
        go.Scatter(
            x=[r["time"] for r in book],
            y=[r["lower_equity_bound"] for r in book],
            name="Biên dưới OHLC",
        )
    )
    equity.add_hline(y=9000, line_dash="dash", annotation_text="Sàn 90% vốn đầu")
    equity.update_layout(
        title="Tài khoản có R stress cao nhất; vốn nghiên cứu 10.000 USD", height=380
    )
    months = []
    year, month = 2021, 10
    while (year, month) <= (2026, 10):
        months.append(f"{year:04d}-{month:02d}")
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    monthly = [(m, account["monthly_r"].get(m, 0)) for m in months]
    returns = go.Figure(go.Bar(x=[m for m, _ in monthly], y=[v for _, v in monthly]))
    returns.add_hline(y=6, line_dash="dash")
    returns.update_layout(
        title="R đã chốt từng tháng; hai tháng đầu/cuối chỉ là phần kỳ", height=350
    )
    hist = best["goal"]["frequency"]["histogram"]
    histogram = go.Figure(go.Bar(x=[int(k) for k in hist], y=list(hist.values())))
    histogram.update_layout(
        title="Có bao nhiêu ngày chỉ có 0, 1, 2... lệnh?",
        height=320,
        xaxis_title="Lệnh đã khớp/ngày",
        yaxis_title="Số ngày",
    )
    charts = "".join(
        f'<div class="chart">{fig.to_html(full_html=False, include_plotlyjs=(True if i == 0 else False))}</div>'
        for i, fig in enumerate((scatter, equity, returns, histogram))
    )
    all_rows = [
        [
            r["id"],
            labels(next(item for item in board["rows"] if item["id"] == r["id"])),
            stops[r["stop_mode"]],
            r["maximum_positions"],
            "stress" if r["cost"] == "the5ers_stress" else "spread lịch sử",
            r["trades"],
            f"{r['net_monthly_r']:+.2f}",
            f"{r['daily_average']:.2f}",
            f"{r['daily_fraction']:.1%}",
            f"{r['floor_loss']:.2f}%",
            "Đạt" if r["numerical_passed"] else "Chưa đạt",
            "Đủ" if r["confidence_passed"] else "Còn hạn chế",
        ]
        for r in projected
    ]
    diagnostics = table(
        [
            ["Ngày có <3 lệnh", len(best["goal"]["frequency"]["deficient_days"])],
            ["Ngày 0 lệnh", best["goal"]["frequency"]["zero_trade_days"]],
            ["Lệnh gặp dữ liệu chưa xác minh", best["result"]["uncertain_trades"]],
            ["Lệnh vượt dự phòng phí giữ", best["result"]["risk_reserve_breaches"]],
            ["Vị thế chưa đóng cuối kỳ", best["result"]["unresolved_open_positions"]],
            ["Nến có áp lực margin", best["result"]["margin_breach_bars"]],
            ["Lý do bị bỏ qua", json.dumps(best["rejection_counts"], ensure_ascii=False)],
        ],
        ["Chỉ số", "Giá trị"],
    )
    headline = (
        f"{details['numerical_passes']}/{len(projected)} tài khoản đạt đầy đủ mục tiêu số học."
    )
    title = "H1/M5: nhiều lệnh hơn có đạt >6R/tháng không?"
    statistics = read(OUT / "statistical_advisory.json")
    advisory_rows = []
    for row in (best, freq):
        stat = statistics[row["id"]]
        interval = stat["bootstrap_mean_r_95"]
        advisory_rows.append(
            [
                labels(row),
                f"{stat['mean_r']:+.4f}" if stat["mean_r"] is not None else "Không có",
                f"{stat['positive_quarter_fraction_all']:.1%}",
                f"{sum(v > 0 for v in stat['yearly_r'].values())}/{len(stat['yearly_r'])}",
                f"[{interval[0]:+.4f}; {interval[1]:+.4f}]" if interval else "Chưa đủ mẫu",
            ]
        )
    body = f"""<h1>{title}</h1><p class="notice"><b>{headline}</b>
    R stress cao nhất: <b>{details["best_stress_r_per_month"]:+.2f}R/tháng</b>.
    Tỷ lệ ngày có ≥3 lệnh cao nhất sau tài trợ: <b>{details["highest_stress_daily_coverage"]:.1%}</b>.
    Đây là kết quả hồi cứu trên lịch sử đã xem, chưa phải phương pháp được chọn để giao dịch.</p>
    <h2>Rule đang dùng</h2><p>Ngân sách mỗi entry tối đa 1% equity hiện tại, lot làm tròn xuống;
    vốn không được xuống dưới 90% ban đầu. TP toàn bộ 2,25/2,5/3R trước phí, không chốt một phần.
    BE chỉ sau một nến đã đóng vượt +1R và có quét liquidity/rejection <b>hoặc</b> hồi FVG mạnh.
    Không đóng theo giờ. Hướng H1 dùng cấu trúc phá swing đã xác nhận; entry IFVG M5.
    SL sau IFVG, wick quét hoặc vùng đẩy M5. 54 tài khoản đối chứng giữ TP cố định;
    24 tài khoản bổ sung so sánh target 2,5/3R và kéo TP lên 4R khi có phá cấu trúc
    hoặc FVG tiếp diễn, có/không trailing vùng khóa &gt;2R gross.</p>
    <p>3 lệnh/ngày được báo bằng từng ngày và danh sách thiếu, không chỉ trung bình.
    Chưa tự đặt mức chấp nhận cho “gần như”. &gt;6R/tháng đang tính trung bình trên 60 tháng;
    biểu đồ vẫn giữ mọi tháng âm/không có lệnh. R/lệnh, quý/năm dương và thống kê không loại bộ.</p>
    <h2>Hai góc nhìn cần phân biệt</h2><p>R cao nhất và tần suất cao nhất có thể thuộc hai tài khoản khác nhau.
    Mỗi dòng là một phương án độc lập, không cộng lệnh/lợi nhuận giữa các dòng.</p>
    {table(compare, ["Phương án stress", "R ròng/tháng", "Lệnh", "Lệnh/ngày", "Ngày ≥3", "Lãi tài khoản", "Giảm vốn đầu"])}
    <p><b>Giảm vốn đầu</b> 9% nghĩa là biên equity thấp nhất bằng 91% vốn ban đầu, gồm lãi đã chốt
    và lãi/lỗ thả nổi. Khác với giảm từ đỉnh equity. Một tài khoản 100k dùng sàn cố định 90k.</p>
    {charts}<h2>Vì sao cơ hội nhiều mà lệnh ít?</h2><p>40 bộ tín hiệu gồm 36 bộ xác nhận H1 hai nến
    và 4 bộ nới còn một nến. Bộ nới tốt nhất có 7,74 cơ hội/ngày, 92% ngày ≥3 cơ hội.
    Sau entry còn phải có SL hợp lệ, đủ margin, chưa quá số vị thế và đủ khoảng vốn tới sàn.
    Các ngày bị dừng vì thua vẫn nằm trong mẫu. Giữ sàn có thể làm tài khoản dừng nhận lệnh
    khi chỉ còn ít hơn ngân sách 1%; không hạ risk hoặc xóa các ngày này để làm đẹp tần suất.</p>
    {diagnostics}<h2>Chi phí và phạm vi</h2><p>Spread lịch sử từ MT5; stress thêm 2 điểm giá spread,
    trượt 1 điểm mỗi fill, commission 0. Vốn nghiên cứu 10k; swap long 3,575/short 3,438 điểm,
    triple Friday và margin 4% là proxy hiện tại. Dự phòng phí giữ 7 ngày tại entry; thời gian giữ
    vẫn không bị giới hạn. Vượt dự phòng, dữ liệu trống, vị thế cuối kỳ và áp lực margin báo riêng.</p>
    <p>OHLC chỉ cho biên equity; tổng cực trị của lệnh trái chiều có thể không xảy ra đồng thời.
    SL short dùng lệnh đóng ở ask trên vùng xác định bằng bid. Gap có thể vượt sàn dù đã kiểm risk.</p>
    <p>Kiểm tra margin bổ sung giữ cả vị thế thoát trong nến khi tính áp lực margin.
    Đây là biên bảo thủ, chưa chứng minh broker đã thanh lý; số lệnh/lợi nhuận/mục tiêu số học giữ nguyên.
    <a href="margin_correction.json">Chi tiết hiệu chỉnh margin</a>.</p>
    <p><a href="../h1-m5-daily-three-management/declaration.json">Khai báo 24 nhánh quản lý</a>
    · <a href="../h1-m5-daily-three-management/margin_correction.json">Margin 24 nhánh quản lý</a>
    · <a href="../h1-m5-daily-three-management/scoreboard.corrected.json">Kết quả quản lý đã hiệu chỉnh</a>.</p>
    <h2>Thống kê chỉ để tham khảo</h2><p>Không dùng các số dưới đây để loại cấu hình.
    Kỳ thống kê theo UTC, bao gồm năm/quý biên một phần; khoảng lấy mẫu lại không hiệu chỉnh
    việc đã tìm nhiều mô hình trên cùng lịch sử. R đã chốt không phải phần trăm lãi tài khoản;
    vốn thay đổi và biến động lệnh làm hai con số khác nhau.</p>
    {table(advisory_rows, ["Phương án stress", "R/lệnh", "Quý dương", "Năm dương", "Khoảng tham khảo 95% R/lệnh"])}
    <details><summary>Toàn bộ {len(projected)} tài khoản sau phí</summary>
    {table(all_rows, ["ID", "Tín hiệu", "SL", "Vị thế", "Phí", "Lệnh", "R/tháng", "Lệnh/ngày", "Ngày ≥3", "Giảm vốn đầu", "Mục tiêu", "Dữ liệu"])}</details>
    <details><summary>40 bộ tín hiệu trước khi tài trợ</summary>
    {table(caps, ["Cấu trúc", "Sweep", "Entry", "Cơ hội/ngày", "Ngày ≥3 cơ hội", "Ngày thiếu"])}</details>
    <p><a href="report_metrics.json">Số liệu báo cáo</a> · <a href="scoreboard.combined.json">78 kết quả</a>
    · <a href="declaration.json">Rule khai báo trước khi chạy</a> · <a href="daily_deficits.json">Ngày thiếu lệnh</a>
    · <a href="monthly_results.json">Tháng/năm/quý (New York)</a>
    · <a href="statistical_advisory.json">Thống kê tham khảo, không phải cổng loại (UTC)</a></p>"""
    body += '<p><a href="../h1-m5-entry-quality/report.html">Thử thêm 36 nhánh lọc entry</a></p>'
    page = f"""<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>{title}</title><style>body{{margin:0;background:#f3f5f9;color:#1c2c3f;font:16px/1.6 system-ui}}
    main{{max-width:1150px;margin:auto;padding:24px}}.notice{{background:#fff0ce;padding:18px}}
    .table{{overflow:auto;background:white;margin:20px 0}}table{{border-collapse:collapse;width:100%}}
    td,th{{padding:12px;border-bottom:1px solid #ddd;text-align:left;white-space:nowrap}}
    .chart{{max-width:100%;overflow:hidden}}details{{margin:22px 0}}a{{color:#075baa}}
    @media(max-width:600px){{main{{padding:12px}}h1{{font-size:25px}}}}</style><main>{body}</main></html>"""
    (OUT / "report.html").write_text(page, encoding="utf-8")
    write(
        OUT / "report_metrics.json",
        dict(
            summary=details,
            rows=projected,
            margin_correction="exit-bar-margin-v2",
            control_paths=54,
            management_paths=24,
        ),
    )
    write(OUT / "scoreboard.combined.json", board)
    write(OUT / "daily_deficits.json", {r["id"]: r["goal"]["frequency"] for r in board["rows"]})
    aggregate = {}
    for r in board["rows"]:
        values = {m: r["result"]["monthly_r"].get(m, 0) for m in months}
        years, quarters = {}, {}
        for m, val in values.items():
            years[m[:4]] = years.get(m[:4], 0) + val
            quarter = f"{m[:4]}-Q{(int(m[5:]) - 1) // 3 + 1}"
            quarters[quarter] = quarters.get(quarter, 0) + val
        aggregate[r["id"]] = dict(
            monthly=values,
            yearly=years,
            quarterly=quarters,
            positive_year_fraction=sum(v > 0 for v in years.values()) / len(years),
            positive_quarter_fraction=sum(v > 0 for v in quarters.values()) / len(quarters),
            advisory_only=True,
        )
    write(OUT / "monthly_results.json", aggregate)
    write(
        OUT / "manifest.json",
        dict(
            run_id="nas100-h1-m5-daily-three-2026-10-07",
            created_at=datetime.now(UTC),
            start=declaration["start"],
            end=declaration["end"],
            source="mt5_cache",
            strategy_version="h1-m5-structure-v2",
            performance_status="research_incomplete",
            analysis_coverage=dict(trades=best["result"]["trade_count"], analyses=0),
            assumptions=dict(risk_fraction=0.01),
            warnings=["retrospective", "no candidate promoted"],
        ),
    )


if __name__ == "__main__":
    main()
