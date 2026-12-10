"""Render causal entry-friction/volatility experiment and its remaining DD weakness."""

# ruff: noqa: E501

import json

import plotly.graph_objects as go
from build_followup_reports import HEADERS, ROOT, metric_row, read, render, table
from plotly.subplots import make_subplots


def label(config):
    gate = config["gate"]
    base = f"Điểm≥{config['filter']['threshold']}; {config['policy']}"
    if gate is None:
        return base + "; không lọc"
    pieces = []
    for key, name in [
        ("minimum_risk_atr", "stop/ATR≥"),
        ("maximum_risk_atr", "stop/ATR≤"),
        ("maximum_friction_r", "costR≤"),
        ("minimum_volatility_ratio", "TR12/TR72≥"),
    ]:
        if gate[key] is not None:
            pieces.append(name + str(gate[key]))
    return base + "; " + (", ".join(pieces) if pieces else "chỉ kiểm tra dữ liệu")


def main():
    folder = "entry-economics"
    space = read(folder, "search_space.json")
    eligible = read(folder, "eligible_stability.json")
    shortlist = read(folder, "shortlist.json")
    trades = read(folder, "shortlist_trades.json")
    validation = read(folder, "robustness.json")
    boot = read(folder, "bootstrap_results.json")
    neighbors = read(folder, "volatility_neighbors.json")
    top = shortlist[0]
    by_id = {r["candidate_id"]: r for r in shortlist}
    ids = [r["candidate_id"] for r in validation["cases"]]
    baseline = by_id[ids[-1]]
    counts = table(
        [
            [
                space["count"],
                space["unfiltered_control_count"],
                len(eligible),
                sum(r["provisional_stability_passed"] for r in eligible),
                len(
                    {
                        tuple(r[c]["execution_signature"] for c in ["historical_spread", "stress"])
                        for r in eligible
                        if r["provisional_stability_passed"]
                    }
                ),
            ]
        ],
        [
            "Tổ hợp",
            "Đối chứng không lọc",
            "Qua lịch sử",
            "Qua ổn định tạm",
            "Đường ổn định khác nhau",
        ],
    )
    comparisons = table(
        [metric_row(label(by_id[i]["config"]), by_id[i]["stress"]) for i in ids], HEADERS
    )
    stress_table = table(
        [
            metric_row(name.replace("_delay", "; trễ ") + " nến", r)
            for name, r in validation["results"][top["candidate_id"]].items()
        ],
        HEADERS,
    )
    boot_table = table(
        [
            [
                label(by_id[i]["config"]),
                f"{r['drawdown_quantiles_pct']['0.95']:.2f}%",
                f"{100 * r['fraction_paths_above10pct']:.2f}%",
                r["opportunities"],
            ]
            for i, r in boot["results"].items()
        ],
        ["Thiết kế", "DD phân vị95", "Đường vượt10%", "Cơ hội nguồn"],
    )
    neighbor_table = table(
        [
            [
                "Không lọc"
                if r["minimum_volatility_ratio"] is None
                else r["minimum_volatility_ratio"],
                r["stress"]["trade_count"],
                f"{r['stress']['total_r']:+.2f}R",
                f"{r['stress']['max_equity_drawdown_pct_upper']:.2f}%",
                "Qua"
                if r["stress"]["acceptance"]["passed"]
                else "; ".join(r["stress"]["acceptance"]["reasons"]),
            ]
            for r in neighbors["results"]
        ],
        ["TR12/TR72 tối thiểu", "Lệnh", "R stress", "Floating DD", "Cổng stress"],
    )
    new_ids = {
        t["setup_id"]
        for t in trades
        if t["candidate_id"] == top["candidate_id"] and t["cost_scenario"] == "stress"
    }
    removed = [
        t
        for t in trades
        if t["candidate_id"] == baseline["candidate_id"]
        and t["cost_scenario"] == "stress"
        and t["setup_id"] not in new_ids
    ]
    assert len(removed) == 4
    removed_table = table(
        [
            [
                t["entry_time"][:10],
                f"{t['entry_features']['volatility_ratio']:.3f}",
                f"{t['net_r']:+.3f}R",
            ]
            for t in removed
        ],
        ["Ngày entryUTC", "TR12/TR72", "Kết quả gốc bị bỏ"],
    )
    (ROOT / folder / "removed_incumbent_trades.json").write_text(
        json.dumps(removed, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.16,
        subplot_titles=["Số dư sau đóng lệnh; chưa gồm lỗ đang mở", "R ròng cộng dồn"],
    )
    for identity in [top["candidate_id"], baseline["candidate_id"]]:
        cohort = [
            t for t in trades if t["candidate_id"] == identity and t["cost_scenario"] == "stress"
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
        height=720,
        autosize=True,
        margin=dict(l=45, r=15, t=45, b=130),
        legend=dict(orientation="h", y=-0.15),
    )
    chart = fig.to_html(
        full_html=False, include_plotlyjs=True, config=dict(responsive=True, displaylogo=False)
    )
    d = top["stress"]["stability"]
    body = f"""<p class="notice"><b>Kết luận: bộ lọc biến động cải thiện nhẹ mẫu5năm, chưa giải quyết DD10%.</b>
TP5R+lọcTR12/TR72≥0,75 đạt161lệnh,+34,77R,DD6,03%; khi tăng chi phí và trễ một nến vẫn+13,61R,
DD9,20%. Nhưng14,65%đường đảo chuỗi vượt10%;DD95=12,05%.
Chưa thay cấu hình demo đã khóa.</p>
<h2>Đã thử2.592tổ hợp và6đối chứng</h2>{counts}
<p>Kiểm tra5năm06/10/2021–06/10/2026, risk1% trước làm tròn lot xuống, tối đa một vị thế.
Tổ hợpminstop/ATR None/0,5/1;maxNone/2,5/5;costRmaxNone/0,05/0,10/0,15;
minTRratioNone/0,75/1,25;điểm0/55/60/65,H1aligned;NYcashhoặcextended;TP3BE/TP4bar5/TP5bar7.
Đây là tổ hợp tham số có nhiều kết quả trùng, không phải hàng nghìn ý tưởng độc lập.</p>
<h2>Bộ lọc dùng dữ liệu nào?</h2><p>Spread của nến đã đóng trước entry, bid mở nến kế tiếp,
stop cấu trúc,ATR tại tín hiệu,72nến đã đóng. Costước tính=(spreadtrước+2điểm+2×1điểm slippage)
/khoảngbid–stop theo hướng lệnh. Không đọc high/low/close/spread của nến đang vào để quyết định.
Chi phí thực thi trong simulator dùng spread entry lịch sử riêng;ước tính chọn lệnh giữ cố định khi stress.</p>
<p>TR là true range, tính cả khoảng gap so với close trước. TR12/TR72 là tỷ lệ trung bình12nến gần nhất
so với72nến. Ngưỡng0,75loại lúc biến động gần đây quá thấp so với nền.
Các72nến quan sát có thể đi qua giờ nghỉ thị trường;đây chưa phải dữ liệu tick.</p>
<h2>So sánh trên cùng5năm</h2>{comparisons}<div class="chart">{chart}</div>
<p>TP5R giữ BE sau+0,5R,bar7trailing sau+1R,buffer0,05R,flat16NY;điểm≥65không thưởngSMT,
H1đồng thuận,09:30–16:00NY. Bộ lọc mới không đặt ngưỡngcost hoặcstop/ATR vì các tổ hợp đó không
vượt kết quả đứng đầu. MeanR{d["mean_r"]:.3f}R;{100 * d["positive_rolling_fraction"]:.1f}% cửa sổ20lệnh
và{100 * d["positive_quarter_fraction_active"]:.0f}%quý hoạt động dương.
Cửa sổ20xấu nhất{d["worst_rolling_r"]:.2f}R;vẫn có5quý âm.2021/2026là năm không đủ12tháng.</p>
<h2>Mức cải thiện chỉ đến từ4lệnh</h2>{removed_table}
<p>Hai lệnh−1R và hai lệnh thắng nhỏ bị bỏ. Tổng R gốc của chúng là−1,422R, đúng phần tăng TotalR.
Không có dữ liệu độc lập chứng minh4trường hợp này đại diện cho thị trường tương lai.
Bộ không lọc và bộ chỉ kiểm tra dữ liệu tạo cùng đường giao dịch của incumbent trong2cost.</p>
<h2>Chi phí cao hơn và trễ entry</h2>{stress_table}
<p>historical_spread dùng spread nến lịch sử;stresscộng2điểm spread+1slippage/fill;
double_stresscộng4+2,không nhân đôi toàn spread. CommissionNAS100=0;metadata/margin4%/swap hiện tại
dùng làm proxy quá khứ. Khi trễ một nến, điều kiện lọc vẫn ở tín hiệu gốc,entry thực thi trễ5phút.
Historicalspread trễ còn159lệnh nên không qua cổng mẫu160 dù có lời.</p>
<h2>Ngưỡng0,75có ổn định quanh nó không?</h2>{neighbor_table}
<p>0,65–0,85cho kết quả có lời gần nhau, nhưng0,80trở lên thiếu160mẫu;1,25âm.
Đây là độ nhạy hồi cứu sau lựa chọn, không phải kiểm chứng mới. Không chọn ngưỡng0,80chỉ vì R cao nhất.</p>
<h2>Drawdown khi chuỗi cơ hội thay đổi</h2>{boot_table}
<p>Mỗi dòng2.000đường,block10cơ hội,giữ khoảng cách ngày trong khối và giờ NY;
biên block có thể thêm ngày để giữ thứ tự. Giá/chi phí/thoát lệnh gốc cố định;không fit lại gì.
Tập cơ hội khác nhau khôngpaired từng trial;ngày trong tuần và lịch tín hiệu giả lập.
Tỷ lệ vượt ngưỡng là chẩn đoán stress hồi cứu, không phải xác suất tài khoản tương lai vi phạm.</p>
<h2>Bằng chứng và giới hạn</h2><p>Toàn bộ5năm đã được xem trước,nhãn và cấu hình được lựa chọn trên cùng lịch sử.
CổngmeanR≥0,15,rolling/quarter≥60%,≥4năm lịch dương chỉ là mốc nghiên cứu tạm;
không chứng minh DD luôn≤10%.Chưa sửa tier Pine hoặc bật đặt lệnh MT5.</p>
<p><a href="search_space.json">Khai báo</a> · <a href="features.json">Dữ liệu biết lúc entry</a> ·
<a href="feature_rejections.json">Thiếu dữ liệu/stop sai hướng</a> · <a href="gate_decisions.json">Permission từng gate</a> ·
<a href="signal_decisions.json">Giờ/H1/điểm từng tín hiệu</a> · <a href="execution_decisions.json">Khả năng khớp</a> ·
<a href="scoreboard.json">Mọi cấu hình và lý do loại</a> · <a href="eligible_stability.json">Stabilitymọipasser</a> ·
<a href="shortlist_trades.json">Lệnh shortlist</a> · <a href="removed_incumbent_trades.json">4lệnh bị bỏ</a> ·
<a href="controls.json">Đối chứng không lọc</a> · <a href="validation_space.json">Thiết kế stress đã khóa</a> ·
<a href="robustness.json">Chi phí/độ trễ</a> · <a href="robustness_trades.json">Mọi lệnh stress</a> ·
<a href="volatility_neighbors.json">Ngưỡng lân cận</a> · <a href="bootstrap_results.json">Stress chuỗi cơ hội</a></p>"""
    render(
        folder,
        "Bộ lọc biến động: cải thiện nhỏ, DD10% vẫn chưa chắc",
        body,
        space["start"],
        space["end"],
        len(trades),
    )
    summary = ROOT / "adaptive-summary/report.html"
    text = summary.read_text(encoding="utf-8")
    if 'id="economics-research"' not in text:
        text = text.replace(
            "<h2>Phạm vi đã kiểm tra",
            '<p id="economics-research"><a href="../entry-economics/report.html">Kết quả mới:2.592bộ lọc chi phí/stop/biến động</a></p><h2>Phạm vi đã kiểm tra',
        )
        summary.write_text(text, encoding="utf-8")
    manifest_path = ROOT / folder / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["candidate_id"] = top["candidate_id"]
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("ECONOMICS_REPORT_READY", top["candidate_id"], len(trades))


if __name__ == "__main__":
    main()
