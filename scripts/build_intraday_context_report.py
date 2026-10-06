"""Plain Vietnamese intraday research with whole-history falsification evidence."""

# ruff: noqa: E501

import json

import plotly.graph_objects as go
from build_followup_reports import HEADERS, ROOT, metric_row, read, render, table
from plotly.subplots import make_subplots


def label(config):
    source = (
        f"{config['schema']}/λ{config['penalty']}"
        if "schema" in config
        else f"Điểm≥{config.get('threshold', config.get('filter', {}).get('threshold'))}"
    )
    window = config.get("window", "cash")
    hours = config.get("hours", config["exit_rule"]["hours"])
    return f"{source}; {config['policy']}; {window}; ≤{hours}h"


def main():
    folder = "intraday-context"
    space = read(folder, "search_space.json")
    rows = read(folder, "scoreboard.json")
    eligible = read(folder, "eligible_stability.json")
    shortlist = read(folder, "shortlist.json")
    original = read(folder, "original_control.json")
    robustness = read(folder, "robustness.json")
    five = read(folder, "five_year_results.json")
    boot = read(folder, "bootstrap_results.json")
    trades = read(folder, "shortlist_trades.json")
    top = shortlist[0]
    by_id = {r["candidate_id"]: r for r in shortlist}
    original["candidate_id"] = "original_score65_cash_tp5_bar7"
    by_id[original["candidate_id"]] = original
    candidate_ids = [r["candidate_id"] for r in robustness["candidates"]]
    comparison = [metric_row(label(by_id[i]["config"]), by_id[i]["stress"]) for i in candidate_ids]
    schema_rows = [
        [
            schema or "Điểm gốc",
            sum(r["config"].get("schema") == schema for r in rows),
            sum(r["config"].get("schema") == schema for r in eligible),
            sum(
                r["config"].get("schema") == schema and r["provisional_stability_passed"]
                for r in eligible
            ),
        ]
        for schema in ["base", "geometry", "regime", "combined", None]
    ]
    five_rows = [
        metric_row(label(by_id[i]["config"]), scenarios["stress_delay0"])
        for i, scenarios in five["results"].items()
    ]
    stress_rows = [
        metric_row(name.replace("_delay", "; trễ ") + " nến", r)
        for name, r in robustness["results"][top["candidate_id"]].items()
    ]
    best_model = next(r for r in shortlist if "schema" in r["config"])
    model_stress = robustness["results"][best_model["candidate_id"]]["double_stress_delay0"]
    boot_rows = [
        [
            label(by_id[i]["config"]),
            f"{r['drawdown_quantiles_pct']['0.95']:.2f}%",
            f"{100 * r['fraction_paths_above10pct']:.2f}%",
            r["opportunities"],
        ]
        for i, r in boot["results"].items()
    ]
    d = top["stress"]["stability"]
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.15,
        subplot_titles=[
            "Số dư đã đóng, 5 năm; chưa biểu diễn lỗ đang mở",
            "R ròng cộng dồn, 5 năm",
        ],
    )
    ft = read(folder, "five_year_trades.json")
    for identity in five["results"]:
        cohort = [
            t for t in ft if t["candidate_id"] == identity and t["scenario"] == "stress_delay0"
        ]
        xs = [t["exit_time"] for t in cohort]
        cumulative, total = [], 0
        for t in cohort:
            total += t["net_r"]
            cumulative.append(total)
        name = label(by_id[identity]["config"])
        fig.add_trace(
            go.Scatter(x=xs, y=[t["equity_after"] for t in cohort], name=name), row=1, col=1
        )
        fig.add_trace(go.Scatter(x=xs, y=cumulative, name=name, showlegend=False), row=2, col=1)
    fig.update_layout(
        height=730,
        autosize=True,
        margin=dict(l=45, r=15, t=45, b=150),
        legend=dict(orientation="h", y=-0.15),
    )
    chart = fig.to_html(
        full_html=False, include_plotlyjs=True, config=dict(responsive=True, displaylogo=False)
    )
    full_top = five["results"][top["candidate_id"]]["stress_delay0"]
    body = f"""<p class="notice"><b>Kết luận: chưa thay ứng viên đã khóa.</b>
Mở rộng giờ cho kết quả khá trong 3,5năm, nhưng khi kiểm tra đủ5năm thì floating DD lên
{full_top["max_equity_drawdown_pct_upper"]:.2f}%, vượt giới hạn10%.
Mô hình tier tốt nhất còn mỏng trước chi phí.</p>
<h2>Thử thêm 2.800 tổ hợp</h2><p>32nhóm dự báo đã khóa ×2quy tắc chọn ×2H1 ×5khung giờ ×4thời hạn
=2.560tổ hợp mô hình; thêm240tổ hợp điểm gốc và một đối chứng TP5R ban đầu.
Khung giờ theo New York và tự đổi DST: london02:00–09:30,premarket06:00–09:30,
extended06:00–16:00,cash09:30–16:00,morning09:30–12:00.
Nhận entry từ giờ bắt đầu, không nhận ở giờ kết thúc; giữ tối đa1/2/4/6giờ và flat16NY.</p>
{table(schema_rows, ["Nguồn chọn tín hiệu", "Tổ hợp", "Qua cổng lịch sử", "Qua ổn định tạm"])}
<p>Chọn giờ và thời hạn ngay lúc có tín hiệu; không xóa lệnh vì kết quả hoặc khoảng thiếu dữ liệu về sau.
Mô hình dự báo R của quy tắc thoát gốc, chưa được hiệu chỉnh lại nhãn cho thời hạn ngắn hơn.
Đây là nghiên cứu mới trên cùng dữ liệu đã xem.</p>
<h2>Giai đoạn 3,5năm: có một ứng viên trông khá</h2><p>06/04/2023–06/10/2026,
stress chi phí, risk1% số dư trước mỗi lệnh và chỉ một vị thế.</p>
{table(comparison, HEADERS)}
<p>Điểm65/H1/extended6h có R trung bình {d["mean_r"]:.3f}R,
{100 * d["positive_rolling_fraction"]:.1f}% cửa sổ20lệnh và {100 * d["positive_quarter_fraction_active"]:.1f}%quý dương.
Chuỗi20lệnh xấu nhất {d["worst_rolling_r"]:.2f}R. Đây là tổ hợp duy nhất qua mốc ổn định tạm;
không đồng nghĩa đáp ứng tài khoản tương lai.</p>
<h2>Kiểm tra đủ5năm đã loại nó</h2><p>06/10/2021–06/10/2026, cùng quy tắc đã khóa,
không fit thêm hay đổi tham số sau khi xem kết quả:</p>{table(five_rows, HEADERS)}
<div class="chart">{chart}</div>
<p>Khi đưa thêm giai đoạn trước2023 vào, drawdown toàn tài khoản tăng vượt10%.
Lãi trong giai đoạn sau không đủ cứu drawdown của toàn tài khoản.
Toàn bộ5năm cũng đã được xem trong nghiên cứu trước, nên đây là phép phản chứng hồi cứu,
không phải kiểm chứng độc lập. Không kéo mô hình học từ tương lai về2021.</p>
<h2>Chi phí và trễ một nến: extended6h</h2>{table(stress_rows, HEADERS)}
<p>Stress cộng2điểm spread+1điểm slippage/fill; double_stress cộng4+2 lên spread lịch sử,
không nhân đôi toàn spread. Trong3,5năm, tăng chi phí đưa DD lên10,23%; tăng chi phí và trễ một
nến đưa DD lên12,03%. Đủ5năm stress không trễ đã vượt10%.</p>
<h2>Mô hình ít drawdown hơn, nhưng R còn thấp</h2><p>Regime24tháng/λ300, chọn dự báoR≥0,
NYcash/H1,TP3R+BE0,5R,giữ tối đa4h:163lệnh,+20,27R,DD6,13% trong3,5năm.
MeanR0,124R/lệnh chưa đạt mốc0,15R. Double stress không trễ còn
{model_stress["total_r"]:+.2f}R,DD{model_stress["max_equity_drawdown_pct_upper"]:.2f}%.
Không chạy mô hình này vào2021 vì dự báo chỉ được fit nhân quả từ2023trở đi.</p>
<h2>Stress chuỗi cơ hội</h2>{table(boot_rows, ["Thiết kế", "DD phân vị95", "Đường vượt10%", "Cơ hội nguồn"])}
<p>Mỗi dòng2.000đường,block10cơ hội. Giữ khoảng cách ngày trong block và giờ vào NY;
ở biên block có thể thêm ngày để giữ thứ tự. Dự báo/giá/cách thoát gốc giữ cố định,
không fit lại mô hình trên đường giả lập. Các tập nguồn khác nhau không paired theo trial.
Tỷ lệ vượt10% là chẩn đoán hồi cứu, không phải xác suất tương lai.</p>
<h2>Cách đọc và dữ liệu kiểm tra</h2><p>1R là ngân sách ban đầu của một lệnh.
Floating DD gồm lỗ đang mở từ đỉnh equity toàn tài khoản, không reset theo ngày/tháng.
Mọi lệnh risk1% trước làm tròn lot xuống; gap vẫn có thể vượt ngân sách stop.
Các bảng là tài khoản thay thế nhau, không cộng R/lệnh giữa dòng.</p>
<p>Ledger quyết định chia theo yếu tố: signal_decisions ghi permission giờ/H1/điểm,
model_decisions ghi dự báo có sẵn và r0/A+,execution_decisions ghi khả năng khớp/deadline.
Ghép theo setup/cohort/config để tái tạo mọi lý do bỏ tín hiệu mà không lặp chúng4lần theo lifespan.
Shortlist chỉ giữ một phần cấu hình; mọi46passer được đo stability trong eligible_stability.</p>
<p><a href="search_space.json">Khai báo2.800tổ hợp</a> · <a href="scoreboard.json">Mọi kết quả và lý do loại</a> ·
<a href="signal_decisions.json">Giờ/H1/điểm từng tín hiệu</a> · <a href="model_decisions.json">Permission mô hình</a> ·
<a href="execution_decisions.json">Khả năng entry/deadline</a> · <a href="eligible_stability.json">Stability46passer</a> ·
<a href="shortlist_trades.json">Lệnh shortlist</a> · <a href="original_control.json">Đối chứng gốc</a> ·
<a href="validation_space.json">Thiết kế kiểm tra đã khóa</a> · <a href="robustness.json">Chi phí/độ trễ</a> ·
<a href="robustness_trades.json">Mọi lệnh stress3,5năm</a> · <a href="five_year_results.json">Kết quả5năm</a> ·
<a href="five_year_trades.json">Mọi lệnh5năm</a> · <a href="bootstrap_results.json">Đảo chuỗi</a></p>"""
    render(
        folder,
        "Giờ vào và thời hạn giữ: ứng viên mới chưa bền",
        body,
        space["start"],
        space["end"],
        len(trades),
    )
    summary = ROOT / "adaptive-summary/report.html"
    text = summary.read_text(encoding="utf-8")
    if 'id="intraday-research"' not in text:
        text = text.replace(
            "<h2>Phạm vi đã kiểm tra",
            '<p id="intraday-research"><a href="../intraday-context/report.html">Kết quả mới:2.800tổ hợp giờ vào/thời hạn giữ +kiểm tra đủ5năm</a></p><h2>Phạm vi đã kiểm tra',
        )
        summary.write_text(text, encoding="utf-8")
    manifest_path = ROOT / folder / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["candidate_id"] = top["candidate_id"]
    manifest["performance_status"] = "short_period_candidate_failed_five_year_drawdown"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("INTRADAY_REPORT_READY", top["candidate_id"], len(trades))


if __name__ == "__main__":
    main()
