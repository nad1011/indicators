"""Plain Vietnamese component-selection results, including the monthly goal gap."""

# ruff: noqa: E501

import json
from collections import Counter

import plotly.graph_objects as go
from build_followup_reports import HEADERS, ROOT, metric_row, read, render, table
from plotly.subplots import make_subplots


def label(config):
    names = dict(
        anchor="sweep anchor",
        local="sweep M5",
        penetration="sweep0,05–0,50ATR",
        reclaim="reclaim mạnh",
        mss_body="MSSbody≥0,6ATR",
        mss_full_body="MSSbody≥1ATR",
        mss_range="MSSbody/range≥70%",
        mss_break="MSSbreak≥0,1ATR",
        distance="risk0,5–2,5ATR",
        rr="RRgốc≥2",
    )
    gate = config["gate"]
    entry = " + ".join(names[a] for a in gate["atoms"]) if gate else f"Điểm≥{config['threshold']}"
    if gate and not gate["atoms"]:
        entry = "Mọi tín hiệu"
    stop = "stop sweep" if config["stop_rule"]["mode"] == "sweep" else "stop gốc"
    universe = dict(
        cash_aligned="NYcash/H1cùng hướng",
        cash_not_opposed="NYcash/H1không ngược",
        cash_any="NYcash/mọiH1",
    ).get(config["universe"], config["universe"])
    return f"{entry}; {universe}; {stop}; {config['policy']}"


def main():
    folder = "component-selection"
    space = read(folder, "search_space.json")
    review = read(folder, "goal_review.json")
    validation = read(folder, "robustness.json")
    bootstrap = read(folder, "bootstrap_results.json")
    shortlist = read(folder, "shortlist.json")
    trades = read(folder, "shortlist_trades.json")
    by_id = {r["candidate_id"]: r for r in shortlist}
    ids = [r["candidate_id"] for r in validation["cases"]]
    top = by_id[ids[0]]
    ts = [t for t in trades if t["candidate_id"] == ids[0] and t["cost_scenario"] == "stress"]
    base_ts = [t for t in trades if t["candidate_id"] == ids[-1] and t["cost_scenario"] == "stress"]
    a, b = {t["setup_id"]: t for t in ts}, {t["setup_id"]: t for t in base_ts}
    comparison = dict(
        candidate_id=ids[0],
        comparator_id=ids[-1],
        common_ids=sorted(a.keys() & b.keys()),
        added_ids=sorted(a.keys() - b.keys()),
        omitted_ids=sorted(b.keys() - a.keys()),
        added_r=sum(a[k]["net_r"] for k in a.keys() - b.keys()),
        omitted_r=sum(b[k]["net_r"] for k in b.keys() - a.keys()),
        common_delta_r=sum(a[k]["net_r"] - b[k]["net_r"] for k in a.keys() & b.keys()),
        h1_counts=dict(Counter(t["h1_status"] for t in ts)),
        no_smt_score_counts=dict(
            Counter(t["total"] - (20 if t["smt_status"] == "divergent" else 0) for t in ts)
        ),
    )
    assert (
        abs(
            comparison["added_r"]
            - comparison["omitted_r"]
            + comparison["common_delta_r"]
            - (top["stress"]["total_r"] - by_id[ids[-1]]["stress"]["total_r"])
        )
        < 1e-9
    )
    (ROOT / folder / "entry_comparison.json").write_text(
        json.dumps(comparison, indent=2), encoding="utf-8"
    )
    counts = table(
        [
            [
                review[k]
                for k in [
                    "conditional_configs",
                    "controls",
                    "historical_passers",
                    "stable_configs",
                    "requested_goal_historical_passers",
                ]
            ]
        ],
        [
            "Lọc thành phần",
            "Đối chứng tổng điểm",
            "Qua cổng lịch sử cũ",
            "Ổn định tạm",
            "Đạt mục tiêu mới",
        ],
    )
    headers = HEADERS + ["R/tháng trung bình", "Đạt≥3R/tháng?"]
    comparison_table = table(
        [
            metric_row(label(by_id[i]["config"]), by_id[i]["stress"])
            + [f"{by_id[i]['stress']['monthly_goal']['average_r_per_month']:.2f}", "Chưa đạt"]
            for i in ids
        ],
        headers,
    )
    stress_table = table(
        [
            metric_row(label(by_id[i]["config"]) + "; " + scenario, result)
            + [
                f"{result['monthly_goal']['average_r_per_month']:.2f}",
                "Đạt" if result["monthly_goal"]["passed"] else "Chưa đạt",
            ]
            for i in ids
            for scenario, result in validation["results"][i].items()
        ],
        headers,
    )
    boot_table = table(
        [
            [
                label(by_id[i]["config"]),
                r["opportunities"],
                f"{r['drawdown_quantiles_pct']['0.95']:.2f}%",
                f"{100 * r['fraction_paths_above10pct']:.2f}%",
                "Dùng lại đối chứng" if r["reused"] else "2.000 đường mới",
            ]
            for i, r in bootstrap["results"].items()
        ],
        ["Quy tắc", "Cơ hội nguồn", "DD phân vị95", "Đường vượt10%", "Nguồn"],
    )
    yearly = table(
        [
            [year] + [f"{by_id[i]['stress']['stability']['yearly_r'][year]:+.2f}R" for i in ids]
            for year in top["stress"]["stability"]["yearly_r"]
        ],
        ["Năm"] + [label(by_id[i]["config"]) for i in ids],
    )
    shortlist_table = table(
        [
            [
                label(r["config"]),
                r["stress"]["trade_count"],
                f"{r['stress']['total_r']:+.2f}R",
                f"{r['stress']['monthly_goal']['average_r_per_month']:.2f}",
                f"{r['stress']['max_equity_drawdown_pct_upper']:.2f}%",
                ", ".join(r["stress"]["acceptance"]["reasons"]) or "Qua cổng cũ; chưa đạt3R/tháng",
            ]
            for r in shortlist
        ],
        ["Shortlist", "Lệnh", "R báo cáo", "R/tháng", "Floating DD", "Giới hạn"],
    )
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.16,
        subplot_titles=["Số dư sau đóng lệnh<br>Chưa gồm lỗ đang mở", "R ròng cộng dồn"],
    )
    names = {
        ids[0]: "MSS+sweep chuẩn; stop sweep",
        ids[1]: "MSS+sweep chuẩn; stop gốc",
        ids[2]: "MSS+body/range; stop sweep",
        ids[3]: "Điểm65/H1; stop gốc",
    }
    colors = ["#3168e0", "#e07b25", "#159f82", "#d64d83"]
    for identity, color in zip(ids[:4], colors, strict=True):
        account = [
            t for t in trades if t["candidate_id"] == identity and t["cost_scenario"] == "stress"
        ]
        total, cumulative = 0, []
        for t in account:
            total += t["net_r"]
            cumulative.append(total)
        assert abs(total - by_id[identity]["stress"]["total_r"]) < 1e-9
        xs = [t["exit_time"] for t in account]
        fig.add_trace(
            go.Scatter(x=xs, y=[t["equity_after"] for t in account], name=names[identity], line=dict(color=color)),
            row=1,
            col=1,
        )
        fig.add_trace(
            go.Scatter(x=xs, y=cumulative, name=names[identity], showlegend=False, line=dict(color=color)), row=2, col=1
        )
    fig.update_layout(
        height=850,
        autosize=True,
        margin=dict(l=45, r=15, t=45, b=240),
        legend=dict(orientation="h", y=-0.16),
    )
    chart = fig.to_html(
        full_html=False, include_plotlyjs=True, config=dict(responsive=True, displaylogo=False)
    )
    st = top["stress"]["stability"]
    frequency_rows = read("daytrade-frequency", "shortlist_daily_counts.json")
    freq = next(r for r in frequency_rows if r["study"] == folder and r["candidate_id"] == ids[0])
    body = f"""<p class="notice"><b>Kết luận: lọc thành phần cải thiện kết quả, nhưng chưa đạt3–5R/tháng.</b>
Tốt nhất qua kiểm tra lịch sử:166lệnh,+47,91R trong5năm, tức0,80R/tháng, floatingDD5,79%.
Yêu cầu của bạn là tối thiểu trung bình3R ròng/tháng, mong muốn5R; risk1%/lệnh,DD≤10%.
Trong60tháng cần180–300R. Không cấu hình nào trong2.478cấu hình đạt yêu cầu mới.
DD phân vị95 của ứng viên tốt nhất vẫn10,25%, nên giới hạn10% cũng chưa được xác nhận.</p>
<p class="notice"><b>Yêu cầu daytrade mới: trung bình1–2lệnh/ngày thị trường mở.</b>
Tính cả ngày không có setup, ứng viên chỉ{freq['average_trades_per_market_day']:.2f}lệnh/ngày
trên{freq['observed_market_days']}phiên quan sát;{100 * freq['zero_trade_day_fraction']:.1f}%phiên không giao dịch.
Nó cũng không đạt yêu cầu tần suất. Ngày không có setup tốt được chấp nhận, nhưng không bỏ ngày đó khỏi mẫu số.</p>
<h2>Đã thử gì?</h2>{counts}
<p>55bộ lọc empty/một/hai điều kiện ×7nhóm giờ/H1 ×2stop ×3chính sách=2.310tổ hợp;
168đối chứng dùng tổng điểm0/55/60/65, bỏ bonusSMT. Các bộ lọc có thể tạo cùng đường giao dịch;
đây không phải2.478ý tưởng độc lập.42cấu hình qua cổng lịch sử cũ đều được đo ổn định;
16cấu hình ổn định,20đường khác nhau trong shortlist,8.154lệnh theo từng cost.
Nhãn qua cổng cũ chỉ kiểm tra mẫu/lời/DD/dữ liệu; không đồng nghĩa đạt3R/tháng.</p>
<h2>So sánh cùng5năm, cùng risk1%</h2>{comparison_table}<div class="chart">{chart}</div>
<p>06/10/2021–06/10/2026, cùng cacheMT5 đã xem. 1R là ngân sách rủi ro của từng lệnh;
TotalR khác%lãi tài khoản do số dư vàlot thay đổi. R/tháng=TotalR/60, không phải mỗi tháng đều đạt số đó.
FloatingDD gồm lỗ/lãi đang mở và chi phí thanh lý, không chỉ số dư sau đóng lệnh.</p>
<h2>Quy tắc nào đang tốt nhất?</h2>
<p>MSS có thân nến≥1ATR tạiMSS; sweep xuyên mức0,05–0,50ATR tại sweep; H1cùng hướng hoặc trung tính;
NY09:30–16:00; nextM5open; stop ngoài cực trị sweep+0,20ATR tại signal; TP5R.
BE bù chi phí sau đóng nến+0,5R; trailing7nến sau bestclosed+1R,buffer0,05R; đóng hết16NY.
Điều kiện dùng điểm thành phần gốc, không cộng tổng điểm hay dùng kết quả tương lai.
Tối đa1vị thế, risk1% số dư trướcentry có dự phòngcost,lot làm tròn xuống; margin4% là proxy hiện tại.</p>
<p>So với score65/H1aligned/stop sweep,95entry trùng, thêm71và bỏ70entry.
71entry thêm mang+24,80R;70entry bỏ từng mang+12,73R; R của entry trùng gần như không đổi.
Tổng tăng+12,07R là hiệu ứng đổi tập entry, không phải so sánh cặp toàn bộ lệnh.
Ứng viên có109H1aligned,57neutral;winrate42,2% thấp hơn đối chứng48,5%.
Vì vậy chưa có cơ sở gọi nó là tierA có xác suất thắng cao.</p>
<h2>R có đều không?</h2>{yearly}
<p>{100 * st["positive_rolling_fraction"]:.1f}%cửa sổ20lệnh dương;{100 * st["positive_quarter_fraction_active"]:.0f}%quý hoạt động dương;
vẫn5quý âm. KhoảngmeanR95%[{st["bootstrap_mean_r_95"][0]:+.3f},{st["bootstrap_mean_r_95"][1]:+.3f}] chưa hiệu chỉnh nhiều phép thử.
2021/2026là năm không đủ12tháng; toàn bộ60tháng vẫn là mẫu số của trung bìnhR/tháng.</p>
<h2>Chi phí và trễ khớp</h2>{stress_table}
<p>30kịch bản,5.350giao dịch mô phỏng. Stress=spreadlịch sử+2điểm,+1điểm slippage/fill;
double_stress=spreadlịch sử+4điểm,+2điểm/fill;commission0. Không nhân đôi toàn bộspread.
Thêm5phút trễ giữ nguyên bộ lọc/context/stop/target. Ứng viên đứng đầu giữ≥160mẫu vàDD&lt;10%
trong cả6kịch bản;doublefriction+delay còn+27,50R/0,46Rtháng/DD5,88%.
Biến thể nhiều mẫu235lệnh thất bại:stressdelayDD10,05%,doublecostDD12,19%.</p>
<h2>Drawdown khi đổi chuỗi cơ hội</h2>{boot_table}
<p>Ba thiết kế mới tạo6.000đường,2.000/design,block10; giữ giờNY và khoảngngày trongblock.
Hai đối chứng dùng lại4.000đường sau kiểm traSHA256 toàn bộepisode vàfileđường nguồn.
Nguồn mới169/169/239cơ hội,zero uncertain/financing. Giá/thoát cố định;biênblock có thể thêm ngày.
Ứng viên đứng đầuDD95=10,25%;6,2%đường vượt10% là chẩn đoán hồi cứu, không phải xác suất tương lai.</p>
<h2>Các ứng viên khác và lý do loại</h2>{shortlist_table}
<p>Dòng R cao nhất+84,46R/1,41Rtháng có unresolved_data_exposure vàfinancing_reserve_exceeded.
Số R đó gồm kết quả có dữ liệu chưa chắc chắn; chỉ là chẩn đoán không đủ điều kiện chọn.
Ngay cả mức báo cáo này cũng thấp hơn180R cần thiết. Hạn chế dữ liệu được giữ nguyên;
không bỏ lệnh sau khi biết kết quả để vượt cổng.</p>
<h2>Nên chọn gì?</h2><p>Chưa có phương pháp đạt trọn yêu cầu để khuyến nghị.
Giữ đối chứng demo đã khóa. Nhóm MSS+sweep chuẩn là hướng nghiên cứu có tiến bộ,
nhưng0,80R/tháng chỉ khoảng27% mục tiêu tối thiểu vàDDtail vẫn vượt10%.
Cần kiểm tra một thay đổi làm tăng cơ hội hoặc cải thiện tỷ lệ lợi nhuận/rủi ro;
thêm vài điều kiệnthoát không đủ bù khoảngcách này. Nghiên cứu vẫn tiếp tục.</p><p>"""
    for filename, description in [
        ("search_space.json", "Khai báo/hash"),
        ("features.json", "Thành phần từng signal"),
        ("component_membership.json", "Bộ lọc vàsetupIDs"),
        ("signal_decisions.json", "Giờ/H1/điểm"),
        ("execution_decisions.json", "Khớp/lý do loại"),
        ("scoreboard.json", "2.310cấu hình"),
        ("controls.json", "168đối chứng"),
        ("eligible_stability.json", "Ổn định mọi passer"),
        ("shortlist.json", "20đường shortlisted"),
        ("shortlist_trades.json", "8.154lệnh"),
        ("entry_comparison.json", "Entry thêm/bỏ"),
        ("goal_review.json", "Cổng3R/tháng"),
        ("validation_space.json", "Stress khóa trước run"),
        ("robustness.json", "30kịch bản"),
        ("robustness_trades.json", "5.350lệnhstress"),
        ("bootstrap_results.json", "DD/provenance"),
    ]:
        body += f'<a href="{filename}">{description}</a> · '
    body += '</p><p><a href="../regime-management/report.html">Đợt quản lý theo biến động</a> · <a href="../daytrade-frequency/summary.json">Kiểm tra1–2lệnh/ngày</a></p>'
    render(
        folder,
        "Lọc sweep/MSS: cải thiện R, chưa đạt3–5R/tháng",
        body,
        space["start"],
        space["end"],
        len(trades),
    )
    manifest_path = ROOT / folder / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["candidate_id"] = ids[0]
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    summary_path = ROOT / "adaptive-summary/report.html"
    summary = summary_path.read_text(encoding="utf-8")
    if 'id="component-research"' not in summary:
        summary = summary.replace(
            "<h2>Phạm vi đã kiểm tra",
            '<p id="component-research"><a href="../component-selection/report.html">Lọc sweep/MSS:0,80R/tháng, chưa đạt3–5R</a></p><h2>Phạm vi đã kiểm tra',
        )
        summary_path.write_text(summary, encoding="utf-8")
    print("COMPONENT_REPORT_READY", len(shortlist), len(trades), len(comparison["added_ids"]))


if __name__ == "__main__":
    main()
