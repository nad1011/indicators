"""Explain conditional exit research and its remaining account DD weakness."""

# ruff: noqa: E501

import json
from collections import Counter

import plotly.graph_objects as go
from build_followup_reports import HEADERS, ROOT, metric_row, read, render, table
from plotly.subplots import make_subplots


def label(config):
    stop = "stop gốc" if config["stop_rule"]["mode"] == "structural" else "stop sweep0,20ATR"
    if config["condition"] is None:
        return config["true_policy"] + " cố định; " + stop
    c = config["condition"]
    feature = dict(
        momentum12_atr="Động lượng12/ATR",
        directional_efficiency12="Hiệu suất hướng12",
        volatility_ratio="TR12/TR72",
        inversion_body_atr="Thân inversion/ATR",
    )[c["feature"]]
    return f"{feature}≥{c['threshold']}: {config['true_policy']}; khác: {config['false_policy']}; {stop}"


def main():
    folder = "regime-management"
    space = read(folder, "search_space.json")
    controls = read(folder, "controls.json")
    eligible = read(folder, "eligible_stability.json")
    shortlist = read(folder, "shortlist.json")
    trades = read(folder, "shortlist_trades.json")
    validation = read(folder, "robustness.json")
    boot = read(folder, "bootstrap_results.json")
    neighbors = read(folder, "volatility_neighbors.json")
    paired = read(folder, "paired_diagnostic.json")
    ids = [r["candidate_id"] for r in validation["cases"]]
    by_id = {r["candidate_id"]: r for r in shortlist}
    conditional = [r for r in eligible if r["config"]["condition"]]
    control_eligible = [r for r in eligible if not r["config"]["condition"]]
    stablepaths = {
        tuple(r[c]["execution_signature"] for c in ["historical_spread", "stress"])
        for r in eligible
        if r["provisional_stability_passed"]
    }
    count_table = table(
        [
            [
                space["count"],
                len(controls),
                len(conditional),
                sum(r["provisional_stability_passed"] for r in conditional),
                len(control_eligible),
                sum(r["provisional_stability_passed"] for r in control_eligible),
                len(stablepaths),
            ]
        ],
        [
            "Tổ hợp có điều kiện",
            "Đối chứng cố định",
            "Có điều kiện qua lịch sử",
            "Có điều kiện ổn định tạm",
            "Đối chứng qua lịch sử",
            "Đối chứng ổn định tạm",
            "Đường ổn định khác nhau",
        ],
    )
    comparison = table(
        [metric_row(label(by_id[i]["config"]), by_id[i]["stress"]) for i in ids], HEADERS
    )
    top = by_id[ids[0]]
    baseline = by_id[ids[-1]]
    top_ts = {
        t["setup_id"]: t
        for t in trades
        if t["candidate_id"] == ids[0] and t["cost_scenario"] == "stress"
    }
    baseline_ts = {
        t["setup_id"]: t
        for t in trades
        if t["candidate_id"] == ids[-1] and t["cost_scenario"] == "stress"
    }
    assert top_ts.keys() == baseline_ts.keys()
    changed = [
        dict(
            setup_id=k,
            entry_time=top_ts[k]["entry_time"],
            chosen_policy=top_ts[k]["chosen_policy"],
            old_r=baseline_ts[k]["net_r"],
            new_r=top_ts[k]["net_r"],
            delta_r=top_ts[k]["net_r"] - baseline_ts[k]["net_r"],
        )
        for k in top_ts
        if abs(top_ts[k]["net_r"] - baseline_ts[k]["net_r"]) > 1e-9
    ]
    assert len(changed) == 16
    assert (
        abs(
            sum(t["delta_r"] for t in changed)
            - (top["stress"]["total_r"] - baseline["stress"]["total_r"])
        )
        < 1e-9
    )
    (ROOT / folder / "changed_top_trades.json").write_text(
        json.dumps(changed, indent=2), encoding="utf-8"
    )
    routes = Counter(t["chosen_policy"] for t in top_ts.values())
    route_table = table(
        [[name, n] for name, n in routes.items()], ["Chính sách đã chọn trước entry", "Lệnh stress"]
    )
    names = dict(
        historical_spread="Spread lịch sử",
        stress="Stress",
        double_stress="Tăng thêm friction gấp đôi",
    )
    stress_table = table(
        [
            metric_row(
                label(by_id[i]["config"])
                + "; "
                + names[key.rsplit("_delay", 1)[0]]
                + ("; trễ thêm5phút" if key.endswith("1") else ""),
                r,
            )
            for i in ids
            for key, r in validation["results"][i].items()
        ],
        HEADERS,
    )
    neighbor_table = table(
        [
            [
                r["volatility_threshold"],
                r["stress"]["trade_count"],
                f"{r['stress']['total_r']:+.2f}R",
                f"{r['stress']['max_equity_drawdown_pct_upper']:.2f}%",
            ]
            for r in neighbors["results"]
        ],
        ["Ngưỡng TR12/TR72", "Lệnh", "R stress", "Floating DD"],
    )
    boot_table = table(
        [
            [
                label(by_id[i]["config"]),
                r["opportunities"],
                f"{r['drawdown_quantiles_pct']['0.95']:.2f}%",
                f"{100 * r['fraction_paths_above10pct']:.2f}%",
                "Dùng lại đối chứng" if r["reused"] else "2.000đường mới",
            ]
            for i, r in boot["results"].items()
        ],
        ["Quy tắc", "Cơ hội nguồn", "DD phân vị95", "Đường vượt10%", "Nguồn"],
    )
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.16,
        subplot_titles=["Số dư sau đóng lệnh<br>Chưa gồm lỗ đang mở", "R ròng cộng dồn"],
    )
    chart_names = {
        ids[0]: "Biến động cao: TP2; sweep",
        ids[1]: "Biến động cao: trail3; sweep",
        ids[-2]: "TP5 cố định; stop gốc",
        ids[-1]: "TP5 cố định; sweep",
    }
    # Keep chart readable: leading TP2, leading tightertrail, and both fixed controls.
    for identity in [ids[0], ids[1], ids[-2], ids[-1]]:
        ts = [t for t in trades if t["candidate_id"] == identity and t["cost_scenario"] == "stress"]
        assert len(ts) == by_id[identity]["stress"]["trade_count"]
        total, cumulative = 0, []
        for t in ts:
            total += t["net_r"]
            cumulative.append(total)
        xs = [t["exit_time"] for t in ts]
        name = chart_names[identity]
        fig.add_trace(go.Scatter(x=xs, y=[t["equity_after"] for t in ts], name=name), row=1, col=1)
        fig.add_trace(go.Scatter(x=xs, y=cumulative, name=name, showlegend=False), row=2, col=1)
    fig.update_layout(
        height=850,
        autosize=True,
        margin=dict(l=45, r=15, t=45, b=240),
        legend=dict(orientation="h", y=-0.16),
    )
    chart = fig.to_html(
        full_html=False, include_plotlyjs=True, config=dict(responsive=True, displaylogo=False)
    )
    d = top["stress"]["stability"]
    body = f"""<p class="notice"><b>Kết luận: chưa đạt mục tiêu 3–5R/tháng và DD≤10%.</b>
Yêu cầu của bạn: tối thiểu trung bình3R ròng/tháng sau chi phí, mong muốn5R/tháng;
risk1% mỗi lệnh và floatingDD≤10%. Trong5năm cần ít nhất180R, mong muốn300R.
Ứng viên đứng đầu chỉ khoảng{top['stress']['total_r'] / 60:.2f}R/tháng. Đây là trung bình toàn kỳ, không phải lợi nhuận đều mỗi tháng.
Ứng viên R cao nhất đạt165lệnh,+38,46R,floatingDD7,68% trong5năm. Khi TR12/TR72≥1,25 chọnTP2R+BE,
còn lạiTP5R+trailing7nến; dùng stop sweep0,20ATR. DD phân vị95 vẫn12,16%.
Biến thể trailing3nến khi biến động cao đạt+37,67R,DD7,69%,DD phân vị95=11,79%.
Chưa thay ứng viên demo đã khóa.</p>
<p><a href="../entry-confirmation/report.html">Entry chờ không vượt đối chứng</a> · <a href="../stop-architecture/report.html">Đợt stop</a></p>
<h2>Đã kiểm tra gì?</h2>{count_table}
<p>15điều kiện ×30cặp chính sách khác nhau có thứ tự ×2stop ×2mức điểm=1.800tổ hợp, cộng24đối chứng cố định.
Đây là nhiều tổ hợp tham số với nhiều đường giao dịch trùng nhau, không phải1.800ý tưởng độc lập.
200thiết kế shortlist chứa66.134lệnh theo từng cost, không được cộng các tài khoản này với nhau.</p>
<h2>So sánh cùng5năm, cùng risk1%</h2>{comparison}<div class="chart">{chart}</div>
<p>06/10/2021–06/10/2026, dữ liệu MT5NAS100 đã xem; điểm60/65 không thưởngSMT, H1đồng thuận,
NY09:30–16:00, đóng hết16NY. Bảy thiết kế trong bảng đều điểm65. Risk1% số dư trước entry,
cost-budgeted lot làm tròn xuống; tối đa một vị thế. FloatingDD tính cả đỉnh/lỗ đang mở.
1R là ngân sách rủi ro của lệnh; TotalR khác%lãi tài khoản vì lot thay đổi theo số dư.</p>
<h2>Cách chọn chính sách trước entry</h2><p>TR12/TR72 là trung bình true range12nến gần nhất chia cho72nến;
true range tính cả gap so với close trước. Ngưỡng1,25 nghĩa là biến động gần đây cao hơn nền25%.
Các điều kiện khác thử động lượng có hướng12nến/ATR, hiệu suất có hướng (thay đổi giá ròng/tổng đường đi),
và thân nến inversion/ATR. Chỉ đọc nến đã đóng; không dùng openinghigh/low/close/spread hoặc kết quả sau entry.</p>
<p>Sáu chính sách:TP2BE,TP3BE,TP4bar5,TP5bar7,TP5bar3vàTP5bar7+thoát khi sau12nến chưa đạt0,5R
ở mức đóng tốt nhất. BE tại đóng+0,5R; trailing bắt đầu sau mức đóng tốt nhất+1R;
bar3/5buffer0,1R,bar7buffer0,05R. Tính stop mới sau đóng nến, chỉ có thể thực thi từ nến tiếp theo;
thoát do chậm tiến triển tại mở nến tiếp theo. Chính sách được chọn một lần ở tín hiệu gốc.</p>
<p>3.007snapshot,221thiếu context:195có gap trong13closes gần nhất,26có gap chưa xác minh trong72nến.
Các lần thiếu context nằm ngoài hai tập entry cash60/65 trong đợt này; không làm thay đổi tập entry của ứng viên.
Khoảng72nến có thể chứa nghỉ thị trường đã biết, còn13closes để đo lực giá phải liên tục.
Tập tín hiệu vẫn chịu geometry/RR gốc của core; economics/margin4%/swap hiện tại và spread nến là proxy lịch sử.</p>
<h2>Ứng viên đứng đầu cải thiện từ đâu?</h2>{route_table}
<p>Cùng165lệnh với đối chứng stop sweep0,20ATR, không thêm/bỏ entry.98lệnh chọnTP2BE,67chọnTP5bar7.
Chỉ16lệnh có kết quảR thay đổi, tổng tăng+2,611R. Lợi nhuận tăng từ+35,85R lên+38,46R,
không phải một lợi thế mới lớn đã được xác nhận. Winrate giảm từ48,5% xuống45,5%.
MeanR{d["mean_r"]:.3f};{100 * d["positive_rolling_fraction"]:.1f}%cửa sổ20lệnh có lời,
{100 * d["positive_quarter_fraction_active"]:.0f}%quý hoạt động dương; vẫn4quý âm.
BootstrapmeanCI chưa hiệu chỉnh cho tìm kiếm nhiều cấu hình;2021/2026là năm không đủ12tháng.</p>
<p>So sánh cặp với cùng165entry: phần R tăng thêm của TP2 chủ yếu đến từ2024/2025;
2022/2023/2026 giảm. Khoảng95% của mức tăng R/lệnh khi lấy lại block20 là
[{paired['results'][ids[0]]['bootstrap']['20']['mean_delta_r_95'][0]:+.4f},
{paired['results'][ids[0]]['bootstrap']['20']['mean_delta_r_95'][1]:+.4f}], chứa0.
Đây là chẩn đoán sau lựa chọn, chưa hiệu chỉnh nhiều phép thử; không chứng minh lợi thế mới.
Bootstrap phần chênh R này không được tính vào số đường mô phỏng drawdown tài khoản.</p>
<h2>Chi phí và trễ entry</h2>{stress_table}
<p>42kịch bản,6.880giao dịch mô phỏng. Stress cộng2điểm spread+1điểm slippage/fill;
tăng thêm gấp đôi là cộng4+2 vào spread lịch sử, không nhân đôi toàn spread. NAS100commission0.
Khi trễ5phút, context/chính sách/stop/target đã khóa; actualfillRR≥1,2 vẫn bắt buộc.
TP2ở entry trễ còn159/155mẫu nên không qua cổng160dùR tốt. Chọn chi phí/trễ cho R cao hơn sẽ thiên lệch;
mức giáfill và khả năng khớp làm các kịch bản khác nhau.</p>
<h2>Ngưỡng biến động có ổn định không?</h2>{neighbor_table}
<p>Đây là độ nhạy hồi cứu của ứng viên TP2/sweep.1,20–1,50có R gần nhau;1,05–1,10thấp hơn.
Không nâng ngưỡng lên1,40chỉ vì R hơi cao hơn. Dải này giữ cùng thiết kế khác, không là kiểm chứng độc lập.</p>
<h2>Drawdown khi chuỗi cơ hội thay đổi</h2>{boot_table}
<p>Năm thiết kế mới:10.000đường mới,2.000/design,block10,giữ khoảng ngày/giờNY trong block.
Hai đối chứng dùng lại4.000đường đã kiểm tra sau khi SHA256 toàn bộ episode nguồn khớp;hash đường nguồn được lưu.
Mỗi tập nguồn166cơ hội,zero uncertain/financing. Giá/thoát lệnh cố định; lịch giả lập, biên block có thể thêm ngày.
Tỷ lệ vượt10% là chẩn đoán stress hồi cứu, không phải xác suất vi phạm của tài khoản tương lai.
Không thiết kế nào trong bảy dòng đạtDD phân vị95≤10%.</p>
<h2>Nên chọn gì?</h2><p>Giữ cấu hình gốc đã khóa làm đối chứng demo. Nếu nghiên cứu tiếp quản lý theo bối cảnh,
ưu tiên so sánh trailing3nến khiTR12/TR72≥1,25: R thấp hơn ứng viênTP2 một chút nhưng đủ mẫu dưới latency và tailDD thấp hơn.
Nó vẫn chỉ khoảng0,63R/tháng và chưa đáp ứng risk1%/DD10%/trung bình3–5R mỗi tháng;
chưa có cơ sở đổi tierA/S hoặc bật giao dịch thật.</p>
<p>Mục tiêu trung bình ít nhất3R/tháng, mong muốn5R/tháng, vàdrawdown≤10% vẫn chưa hoàn tất. Toàn bộ lựa chọn dựa trên lịch sử đã xem;
không giảm risk1% hoặc bỏ lệnh thua để vượt cổng.</p><p>"""
    for filename, description in [
        ("search_space.json", "Khai báo và hash từng file"),
        ("features.json", "Context lúc entry"),
        ("feature_rejections.json", "Thiếu context"),
        ("signal_decisions.json", "Điểm/H1/giờ entry"),
        ("routing_decisions.json", "Mọi nhánh quản lý"),
        ("execution_decisions.json", "Khớp/deadline"),
        ("scoreboard.json", "1.800cấu hình và lý do loại"),
        ("controls.json", "24đối chứng"),
        ("eligible_stability.json", "Ổn định mọi passer"),
        ("shortlist_trades.json", "Lệnh và chính sách thật"),
        ("changed_top_trades.json", "16lệnh thay đổi"),
        ("paired_diagnostic.json", "Chênh R trên cùng entry"),
        ("validation_space.json", "Stress đã khóa"),
        ("robustness.json", "42kịch bản"),
        ("robustness_trades.json", "Lệnh stress"),
        ("volatility_neighbors.json", "Ngưỡng lân cận"),
        ("bootstrap_results.json", "Stress chuỗi và provenance"),
    ]:
        body += f'<a href="{filename}">{description}</a> · '
    body += "</p>"
    render(
        folder,
        "Quản lý theo biến động: chưa đạt 3–5R/tháng và DD10%",
        body,
        space["start"],
        space["end"],
        len(trades),
    )
    summary = ROOT / "adaptive-summary/report.html"
    text = summary.read_text(encoding="utf-8")
    if 'id="regime-research"' not in text:
        text = text.replace(
            "<h2>Phạm vi đã kiểm tra",
            '<p id="regime-research"><a href="../regime-management/report.html">1.800quy tắc thoát theo bối cảnh: tăngR nhẹ,DD10% chưa đạt</a></p><h2>Phạm vi đã kiểm tra',
        )
        summary.write_text(text, encoding="utf-8")
    manifest_path = ROOT / folder / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["candidate_id"] = ids[0]
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("REGIME_REPORT_READY", len(shortlist), len(trades), len(changed))


if __name__ == "__main__":
    main()
