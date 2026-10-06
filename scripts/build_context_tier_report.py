"""Render entry-context ablations, realistic friction, and retrospective DD stress."""

# ruff: noqa: E501

import json

import plotly.graph_objects as go
from build_followup_reports import HEADERS, ROOT, metric_row, read, render, table
from plotly.subplots import make_subplots


def label(config):
    if "schema" not in config:
        return f"Điểm gốc≥{config['filter']['threshold']}; {config['policy']}"
    window = "24 tháng" if config["training_months"] == 24 else "tích lũy"
    filt = "NY+H1" if config["filter"]["session"] == "NY_cash" else "H1 mọi phiên"
    return f"{config['schema']}; {config['policy']}; {window}; λ{config['penalty']}; {filt}"


def main():
    space = read("context-tiers", "search_space.json")
    shortlist = read("context-tiers", "shortlist.json")
    eligible = read("context-tiers", "eligible.json")
    board = read("context-tiers", "scoreboard.json")
    controls = read("context-tiers", "controls.json")
    boot = read("context-tiers", "bootstrap_results.json")
    robustness = read("context-tiers", "robustness.json")
    models = read("context-tiers", "models.json")
    forecasts = read("context-tiers", "forecasts.json")
    trades = read("context-tiers", "shortlist_trades.json")
    frames = read("context-tiers", "feature_snapshots.json")
    selected = next(r for r in shortlist if r["candidate_id"] == eligible[0]["candidate_id"])
    stress = selected["stress"]
    stability = stress["stability"]
    selected_ids = list(boot["results"])
    by_id = {r["candidate_id"]: r for r in shortlist}
    comparison = [metric_row(label(by_id[i]["config"]), by_id[i]["stress"]) for i in selected_ids]
    tp3_control = next(
        r
        for r in controls
        if r["config"]["policy"] == "tp3_be" and r["config"]["filter"]["threshold"] == 65
    )
    comparison.append(metric_row(label(tp3_control["config"]), tp3_control["stress"]))
    counts = [
        [
            schema,
            len(next(iter(frames[schema].values()))),
            sum(r["config"]["schema"] == schema for r in board),
            sum(r["config"]["schema"] == schema for r in eligible),
        ]
        for schema in space["feature_schemas"]
    ]
    stress_rows = []
    for name, result in robustness["results"][selected["candidate_id"]]["scenarios"].items():
        parts = name.rsplit("_delay", 1)
        stress_rows.append(metric_row(f"{parts[0]}; vào trễ {parts[1]} nến", result))
    boot_rows = [
        [
            label(by_id[i]["config"]),
            f"{r['drawdown_quantiles_pct']['0.95']:.2f}%",
            f"{100 * r['fraction_paths_above10pct']:.2f}%",
            f"{r['median_trades']:g}",
        ]
        for i, r in boot["results"].items()
    ]
    audits = read("context-tiers", "tier_audit.json")
    tier_rows = [
        [
            "Gốc" if r["label_type"] == "original_tier" else "Hiệu chỉnh",
            r["tier"],
            r["forecasts"],
            r["certain_outcomes"],
            f"{100 * r['win_rate']:.1f}%",
            f"{r['mean_r']:+.3f}R",
        ]
        for r in audits
        if r["schema"] == "regime"
        and r["policy"] == "tp3_be"
        and r["training_months"] == 24
        and r["penalty"] == 300
        and r["tier"] in ["A", "S"]
    ]
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.16,
        subplot_titles=["Số dư sau đóng lệnh; chưa gồm lỗ đang mở", "R ròng cộng dồn"],
    )
    for identity in selected_ids:
        cohort = [
            t for t in trades if t["candidate_id"] == identity and t["cost_scenario"] == "stress"
        ]
        xs = [t["exit_time"] for t in cohort]
        name = label(by_id[identity]["config"])
        cumulative, total = [], 0
        for trade in cohort:
            total += trade["net_r"]
            cumulative.append(total)
        fig.add_trace(
            go.Scatter(x=xs, y=[t["equity_after"] for t in cohort], name=name), row=1, col=1
        )
        fig.add_trace(go.Scatter(x=xs, y=cumulative, name=name, showlegend=False), row=2, col=1)
    fig.update_layout(
        height=740,
        autosize=True,
        margin=dict(l=45, r=15, t=45, b=160),
        legend=dict(orientation="h", y=-0.15),
    )
    chart = fig.to_html(
        full_html=False, include_plotlyjs=True, config=dict(responsive=True, displaylogo=False)
    )
    mean_gate_count = sum(
        r["stress"]["stability"]["mean_r"] >= 0.15
        for r in shortlist
        if "schema" in r["config"] and r["historical_passed"]
    )
    body = f"""<p class="notice"><b>Kết luận: bối cảnh phiên/biến động giúp TP3BE đều hơn đối chứng TP3BE,
nhưng chưa đạt R cao và chưa giữ chắc drawdown 10%.</b> Ứng viên mới có {stress["trade_count"]} lệnh,
{stress["total_r"]:+.2f}R stress, floating DD {stress["max_equity_drawdown_pct_upper"]:.2f}%.
Giữ nguyên ứng viên TP5R đã khóa làm đối chứng demo.</p>
<h2>Tôi đã thử thêm gì?</h2><p>4 bộ đặc trưng ×3 quy tắc thoát ×2 cửa sổ huấn luyện ×3penalty
×4 quy tắc chọn ×3 nhóm tín hiệu = {space["count"]:,} tổ hợp, thêm {space["control_count"]} đối chứng.
Đây là tổ hợp nghiên cứu có nhiều trường hợp trùng, không phải từng ấy phương pháp độc lập.</p>
{table(counts, ["Bộ đặc trưng", "Số đặc trưng", "Tổ hợp", "Qua cổng lịch sử"])}
<p><b>base:</b> điểm thành phần gốc và stop/ATR, gap, spread trước đó.
<b>geometry:</b> độ sâu sweep, thân MSS, khoảng phá cấu trúc, IFVGwidth, thân nến đảo,
vị trí đóng, khoảng entry–zone và tuổi setup.
<b>regime:</b> giờ New York, cash-session, tỷ lệ true range12/72, momentum12/72 và hiệu suất đường giá12nến.
<b>combined:</b> kết hợp và7tương tác cố định. Chỉ đọc nến đã đóng và bid mở nến kế tiếp.</p>
<h2>So sánh trong cùng giai đoạn</h2><p>06/04/2023–06/10/2026. Chi phí stress, risk1% số dư trước
mỗi lệnh, một vị thế. TP3BE = TP3R + BE0,5R; TP4bar5/TP5bar7 thêm trailing từ+1R.
Bộ lọc gốc có146–147lệnh, dưới cổng160lệnh, nhưng vẫn là đối chứng hữu ích.</p>
{table(comparison, HEADERS)}<div class="chart">{chart}</div>
<h2>R có đều và cao chưa?</h2><p>Ứng viên regime/24tháng/λ300/TP3BE chọn dự báoR≥0,
NYcash +H1aligned, không đặt ngưỡng điểm gốc. R trung bình {stability["mean_r"]:.3f}R/lệnh;
{100 * stability["positive_rolling_fraction"]:.1f}% cửa sổ20lệnh và
{100 * stability["positive_quarter_fraction_active"]:.1f}% quý hoạt động có lời.
Cửa sổ20lệnh xấu nhất {stability["worst_rolling_r"]:.2f}R; chuỗi thua dài nhất
{stability["max_losing_streak"]}lệnh. Có4quý âm; năm2023không đủ12tháng cũng âm.</p>
<p>Khoảng bootstrap cho R trung bình [{stability["bootstrap_mean_r_95"][0]:+.3f},
{stability["bootstrap_mean_r_95"][1]:+.3f}]R chỉ nhỉnh hơn0 ở cận dưới;
chưa điều chỉnh việc chọn sau nhiều phép thử. {mean_gate_count}/{len(eligible)} ứng viên qua cổng lịch sử
đạt mốcR trung bình≥0,15R/lệnh đã đặt trong nghiên cứu trước.</p>
<p>So với điểm65/TP3BE, cửa sổ20lệnh dương tăng từ73,4% lên76,4% và quý dương từ57,1% lên73,3%.
Tuy nhiên đối chứng điểm65/TP5bar7 vẫn đạt78,7% cửa sổ dương,78,6% quý dương và+28,02R
trong cùng giai đoạn. Vì vậy chưa có bằng chứng mô hình mới đều hơn hoặc lời hơn ứng viên TP5R.</p>
<h2>Chi phí cao hơn và vào trễ</h2>{table(stress_rows, HEADERS)}
<p>historical_spread dùng spread nến lịch sử. stress cộng2điểm spread +1điểm slippage mỗi fill;
double_stress cộng4điểm spread +2điểm slippage, không nhân đôi toàn spread lịch sử.
CommissionNAS100=0 theo giả định hiện tại. Cùng dự báo và tín hiệu gốc được giữ cố định;
chỉ giá khớp/thời điểm/chi phí đổi. Một số dòng còn159lệnh nên không qua cổng mẫu160.</p>
<p>Double stress không trì hoãn còn khoảng+1,61R: lợi thế khá mỏng trước chi phí.
Vào trễ đôi khi tốt hơn do đường giá cụ thể, không phải bằng chứng nên cố tình chờ5phút.</p>
<h2>Stress drawdown khi chuỗi cơ hội đổi</h2>
{table(boot_rows, ["Thiết kế", "DD phân vị95", "Đường vượt10%", "Lệnh trung vị"])}
<p>Mỗi dòng2.000đường, block10cơ hội, giữ khoảng cách ngày trong khối và giờ NY;
có thể thêm ngày tại ranh giới khối để giữ thứ tự. Các nhóm có tập cơ hội khác nhau nên
không paired từng trial. Giữ dự báo, giá và cách thoát lịch sử, không fit lại mô hình trên đường giả lập.
Ngày trong tuần/lịch tín hiệu là giả lập. Tỷ lệ vượt10% là chẩn đoán hồi cứu, không phải xác suất vi phạm tương lai.</p>
<h2>Tier A/S vẫn chưa đáng tin như xác suất thắng</h2><p>Audit độc lập mọi phiên cho
regime/24tháng/λ300/TP3BE, chưa áp NY/H1 như tài khoản ở trên:</p>
{table(tier_rows, ["Chấm điểm", "Tier", "Dự báo", "Nhãn chắc chắn", "Thắng", "R trung bình"])}
<p>A/S là thứ hạng dự báo theo phân vị từ mẫu huấn luyện, không bảo đảm R dương hoặc win rate cao.
S hiệu chỉnh vẫn chưa tốt hơn A. Những nhãn chưa có/không chắc chắn không vào audit thắng,
nhưng dự báo vẫn được giữ. Chưa đổi tier trong Pine.</p>
<h2>Giới hạn và bằng chứng</h2><p>{len(models):,} lần fit theo quý,
{len(forecasts):,} dự báo. Chỉ học kết quả chắc chắn đã đóng và hết hạn tối đa ít nhất24h
trước quyết định. Dữ liệu5năm đã được xem trước; toàn bộ vẫn là nghiên cứu hồi cứu.
Các dòng lời cao đi qua dữ liệu không chắc chắn hoặc vượt dự phòng financing bị loại;
không xóa riêng lệnh đó để làm đẹp kết quả.</p>
<p><a href="search_space.json">Khai báo864cấu hình</a> · <a href="scoreboard.json">Toàn bộ kết quả</a> ·
<a href="eligible.json">8ứng viên lịch sử</a> · <a href="controls.json">Đối chứng</a> ·
<a href="feature_snapshots.json">Đặc trưng lúc entry</a> · <a href="models.json">Mô hình</a> ·
<a href="forecasts.json">Mọi dự báo</a> · <a href="rejected.json">Rejection ledger</a> ·
<a href="tier_audit.json">Tier audit</a> · <a href="shortlist_trades.json">Lệnh shortlist</a> ·
<a href="validation_space.json">Thiết kế stress đã khóa</a> · <a href="robustness.json">Chi phí/độ trễ</a> ·
<a href="robustness_trades.json">Mọi lệnh stress</a> · <a href="bootstrap_results.json">Đảo chuỗi</a></p>"""
    render(
        "context-tiers",
        "Tier có bối cảnh: TP3BE khá hơn, lợi thế còn mỏng",
        body,
        space["evaluation_start"],
        space["end"],
        len(trades),
    )
    summary = ROOT / "adaptive-summary/report.html"
    text = summary.read_text(encoding="utf-8")
    if 'id="context-research"' not in text:
        text = text.replace(
            "<h2>Phạm vi đã kiểm tra",
            '<p id="context-research"><a href="../context-tiers/report.html">Kết quả mới:864tổ hợp tier có bối cảnh +stress chi phí/drawdown</a></p><h2>Phạm vi đã kiểm tra',
        )
        summary.write_text(text, encoding="utf-8")
    manifest_path = ROOT / "context-tiers/manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["candidate_id"] = selected["candidate_id"]
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("CONTEXT_REPORT_READY", selected["candidate_id"], len(trades))


if __name__ == "__main__":
    main()
