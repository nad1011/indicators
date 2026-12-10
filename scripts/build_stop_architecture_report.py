"""Readable Vietnamese stop-geometry falsification report from reviewed artifacts."""

# ruff: noqa: E501

import json

import plotly.graph_objects as go
from build_followup_reports import HEADERS, ROOT, metric_row, read, render, table
from plotly.subplots import make_subplots


def label(config):
    stop = config["stop_rule"]
    names = dict(
        structural="Stop cấu trúc",
        atr="Stop ATR",
        zone="Mép IFVG",
        sweep="Cực trị cây sweep",
        bars="Cực trị nến gần",
    )
    result = names[stop["mode"]]
    if stop["mode"] in ("structural", "atr"):
        result += f" ×{stop['multiple']}"
    if stop["mode"] == "bars":
        result += f" {stop['lookback']} nến"
    if stop["mode"] in ("zone", "sweep", "bars"):
        result += f" +buffer {stop['buffer_atr']}ATR"
    return result


def main():
    folder = "stop-architecture"
    space = read(folder, "search_space.json")
    board = read(folder, "scoreboard.json")
    eligible = read(folder, "eligible_stability.json")
    shortlist = read(folder, "shortlist.json")
    trades = read(folder, "shortlist_trades.json")
    validation = read(folder, "robustness.json")
    boot = read(folder, "bootstrap_results.json")
    neighbors = read(folder, "sweep_neighbors.json")
    followup = read(folder, "neighbor_followup.json")
    by_id = {r["candidate_id"]: r for r in shortlist}
    ids = [r["candidate_id"] for r in validation["cases"]]
    followup_id = followup["candidate_id"]
    by_id[followup_id] = dict(
        config=followup["config"], stress=followup["results"]["stress_delay0"]
    )
    ids.append(followup_id)
    validation["results"][followup_id] = followup["results"]
    boot["results"][followup_id] = followup["bootstrap"]
    trades_for_chart = trades + [
        t for t in read(folder, "neighbor_followup_trades.json") if t["scenario"] == "stress_delay0"
    ]
    stable = sum(r["provisional_stability_passed"] for r in eligible)
    count_table = table(
        [[space["count"], len(eligible), stable, len(shortlist), len(trades)]],
        ["Tổ hợp", "Qua lịch sử", "Qua ổn định tạm", "Thiết kế shortlist", "Lệnh theo từng cost"],
    )
    comparison = table(
        [metric_row(label(by_id[i]["config"]), by_id[i]["stress"]) for i in ids], HEADERS
    )
    families = []
    for mode, name in [
        ("structural", "Khoảng stop cấu trúc"),
        ("atr", "Khoảng ATR"),
        ("zone", "Mép IFVG"),
        ("sweep", "Cực trị cây sweep"),
        ("bars", "Cực trị 3/6/12 nến"),
    ]:
        population = [r for r in board if r["config"]["stop_rule"]["mode"] == mode]
        accepted = [r for r in eligible if r["config"]["stop_rule"]["mode"] == mode]
        families.append(
            [
                name,
                len(population),
                len(accepted),
                sum(r["provisional_stability_passed"] for r in accepted),
            ]
        )
    family_table = table(families, ["Nhóm stop", "Tổ hợp", "Qua lịch sử", "Qua ổn định tạm"])
    scenario_names = dict(
        historical_spread="Spread lịch sử",
        stress="Stress",
        double_stress="Stress tăng thêm gấp đôi",
    )
    stress_table = table(
        [
            metric_row(
                label(by_id[i]["config"])
                + "; "
                + scenario_names[key.rsplit("_delay", 1)[0]]
                + ("; trễ 5 phút" if key.endswith("1") else ""),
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
                r["buffer_atr"],
                r["stress"]["trade_count"],
                f"{r['stress']['total_r']:+.2f}R",
                f"{r['stress']['max_equity_drawdown_pct_upper']:.2f}%",
            ]
            for r in neighbors["results"]
        ],
        ["Buffer stop sweep (ATR)", "Lệnh", "R stress", "Floating DD"],
    )
    boot_table = table(
        [
            [
                label(by_id[i]["config"]),
                r["opportunities"],
                f"{r['drawdown_quantiles_pct']['0.95']:.2f}%",
                f"{100 * r['fraction_paths_above10pct']:.2f}%",
            ]
            for i, r in boot["results"].items()
        ],
        ["Stop", "Cơ hội nguồn", "DD phân vị95", "Đường vượt10%"],
    )
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.15,
        subplot_titles=["Số dư sau đóng lệnh; chưa gồm lỗ đang mở", "R ròng cộng dồn"],
    )
    for identity in ids:
        ts = [
            t
            for t in trades_for_chart
            if t["candidate_id"] == identity and t["cost_scenario"] == "stress"
        ]
        assert len(ts) == by_id[identity]["stress"]["trade_count"]
        total, cumulative = 0, []
        for t in ts:
            total += t["net_r"]
            cumulative.append(total)
        xs = [t["exit_time"] for t in ts]
        name = label(by_id[identity]["config"])
        fig.add_trace(go.Scatter(x=xs, y=[t["equity_after"] for t in ts], name=name), row=1, col=1)
        fig.add_trace(go.Scatter(x=xs, y=cumulative, name=name, showlegend=False), row=2, col=1)
    fig.update_layout(
        height=760,
        autosize=True,
        margin=dict(l=45, r=15, t=45, b=160),
        legend=dict(orientation="h", y=-0.16),
    )
    chart = fig.to_html(
        full_html=False, include_plotlyjs=True, config=dict(responsive=True, displaylogo=False)
    )
    body = f"""<p class="notice"><b>Kết luận: stop sweep +0,20ATR tăng R, vẫn chưa giải quyết DD10%.</b>
Trong 672 cấu hình ban đầu, stop gốc dẫn đầu nhóm qua cổng lịch sử: +33,35R, floating DD 6,28%.
Kiểm tra ngưỡng lân cận tìm thấy sweep +0,20ATR đạt+35,85R, DD7,69%; chi phí tăng thêm gấp đôi và trễ entry còn+15,09R/DD8,14%.
Nhưng DD phân vị95 vẫn12,04%, 15,40% đường đảo chuỗi vượt10%. Chưa thay cấu hình demo đã khóa.</p>
<p><a href="../entry-economics/report.html">Đợt trước: bộ lọc biến động cải thiện nhẹ</a></p>
<h2>Đã kiểm tra gì?</h2>{count_table}
<p>28 cách stop ×4 mức điểm ×2 khung giờ ×3 cách quản lý =672 tổ hợp tham số.
5 cấu hình ổn định tạm gồm 2 cách quản lý với stop gốc và 3 cách stop sweep; đây không phải 5 phương pháp mới đã được chứng minh.</p>
{family_table}
<p>Dữ liệu MT5 NAS100 06/10/2021–06/10/2026; risk1% số dư trước mỗi lệnh, có tính chi phí và làm tròn lot xuống;
tối đa một vị thế. Stop rộng hơn dùng lot nhỏ hơn. DD đo cả lỗ đang mở và mức đỉnh tài khoản đang có lời,
không chỉ số dư sau đóng lệnh.</p>
<h2>So sánh bốn thiết kế gốc và một chẩn đoán bổ sung</h2>{comparison}<div class="chart">{chart}</div>
<p>Buffer0,20ATR được chọn sau khi thấy kết quả bảng ngưỡng lân cận; kiểm tra6kịch bản và2.000đường riêng,
có thiên lệch lựa chọn trên cùng lịch sử. Không coi nó là kiểm chứng mới hoặc tự động thay ứng viên.</p>
<p>Cùng điểm≥65 không thưởng SMT, H1 đồng thuận, 09:30–16:00 New York; TP5R, BE khi nến đóng vượt+0,5R;
trailing cực trị7nến sau mức đóng tốt nhất+1R, buffer0,05R; đóng hết lúc16:00NY.
Các bảng so sánh là những tài khoản thay thế nhau, không cộng lợi nhuận của chúng.</p>
<h2>Cách đặt stop mới</h2><p>Stop cấu trúc ×0,75/1/1,25/1,5/2; khoảng ATR ×0,5/0,75/1/1,5/2/3;
mép xa IFVG hoặc cực trị cây sweep +buffer0/0,1/0,25/0,5ATR;
cực trị3/6/12nến đã đóng +buffer0/0,1/0,25ATR. Stop/TP quyết định ở giá đóng tín hiệu;
không đọc nến tương lai. Stop làm tròn ra ngoài theo tick. Thiếu dữ liệu, stop sai hướng hoặc khoảng gap chưa xác minh đều lưu lý do từ chối.</p>
<p>Tập tín hiệu đã qua điều kiện RR/geometry của core gốc, nên đợt này chưa đánh giá các tín hiệu core từng loại.
Actual fill vẫn phải có RR≥1,2. Entry trễ không dùng nến mới để chọn lại stop hoặc TP.</p>
<h2>Chi phí và độ trễ</h2>{stress_table}
<p>Spread lịch sử là spread ghi trên nến, chưa phải giá ask theo tick. Stress cộng2điểm spread và1điểm slippage mỗi fill;
tăng thêm gấp đôi là cộng4và2, không nhân đôi toàn spread. CommissionNAS100=0; economics/margin4%/swap hiện tại là proxy quá khứ.
Thiết kế đã khóa, không chọn lại sau mỗi kịch bản.</p>
<h2>Buffer stop sweep có vùng tốt hơn không?</h2>{neighbor_table}
<p>Giữ cùng entry/quản lý và thay buffer theo dải đã khai báo trước replay. Đây là độ nhạy hồi cứu trên dữ liệu đã xem,
không phải kiểm chứng độc lập hoặc lý do chọn một ngưỡng thắng tình cờ.</p>
<h2>Drawdown khi chuỗi cơ hội thay đổi</h2>{boot_table}
<p>Mỗi thiết kế 2.000 đường, block10cơ hội; giữ khoảng ngày và giờNY bên trong block,
giá/chi phí/thoát lệnh cố định. Biên block có thể thêm ngày giữ thứ tự; lịch tín hiệu giả lập.
Account engine vẫn tính lot1%, margin và lệnh chồng nhau. Mỗi tập nguồn166cơ hội, không có uncertain hoặc financing trong episode nguồn.
Tỷ lệ vượt10% là kết quả stress lịch sử, không phải xác suất dự báo vi phạm trong tương lai.</p>
<h2>Nên chọn cái nào?</h2><p>Giữ cấu hình gốc đã khóa làm mốc demo. Sweep0,20ATR là ứng viên nghiên cứu thêm:
R cao hơn nhưng floatingDD lịch sử cũng cao hơn, và chưa qua stressDD10%. Bộ lọc biến động đợt trước đạt+34,77R/DD6,03% nhưng cải thiện chỉ nhờ4lệnh bị bỏ.
Hai hướng mới đều chưa có bằng chứng độc lập đủ để thay cấu hình đã khóa; chưa có phương pháp được xác nhận đáp ứng đầy đủ yêu cầu1%risk/DD≤10%.</p>
<p>Toàn bộ lịch sử đã được xem; số mẫu và cổng ổn định là tiêu chí nghiên cứu tạm, không bảo đảm DD tương lai.
Không sửa tier Pine hay bật đặt lệnh MT5.</p>
<p>"""
    for filename, description in [
        ("search_space.json", "Khai báo"),
        ("signal_decisions.json", "Giờ/điểm/H1"),
        ("stop_decisions.json", "Mọi stop permission"),
        ("execution_decisions.json", "Khả năng khớp/deadline"),
        ("scoreboard.json", "672 cấu hình và lý do loại"),
        ("eligible_stability.json", "Ổn định của17passer"),
        ("shortlist_trades.json", "Mọi lệnh shortlist"),
        ("control.json", "Đối chứng gốc"),
        ("validation_space.json", "Stress đã khóa"),
        ("robustness.json", "24 kịch bản"),
        ("robustness_trades.json", "Mọi lệnh stress"),
        ("sweep_neighbors.json", "Buffer lân cận"),
        ("bootstrap_results.json", "Stress chuỗi"),
        ("neighbor_followup.json", "Sweep0,20 chọn sau neighborhood"),
        ("neighbor_followup_trades.json", "Lệnh chẩn đoán bổ sung"),
    ]:
        body += f'<a href="{filename}">{description}</a> · '
    body += "</p>"
    render(
        folder,
        "Thử 28 cách đặt stop: sweep0,20 tăng R, DD10% chưa đạt",
        body,
        space["start"],
        space["end"],
        len(trades),
    )
    summary = ROOT / "adaptive-summary/report.html"
    text = summary.read_text(encoding="utf-8")
    if 'id="stop-research"' not in text:
        text = text.replace(
            "<h2>Phạm vi đã kiểm tra",
            '<p id="stop-research"><a href="../stop-architecture/report.html">672 tổ hợp stop: sweep0,20 tăng R, DD10% chưa đạt</a></p><h2>Phạm vi đã kiểm tra',
        )
        summary.write_text(text, encoding="utf-8")
    manifest_path = ROOT / folder / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["candidate_id"] = ids[0]
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("STOP_REPORT_READY", len(shortlist), len(trades))


if __name__ == "__main__":
    main()
