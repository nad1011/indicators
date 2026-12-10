"""Vietnamese causal entry-confirmation comparison, including failed gates."""

# ruff: noqa: E501

import json
from collections import Counter

import plotly.graph_objects as go
from build_followup_reports import HEADERS, ROOT, metric_row, read, render, table
from plotly.subplots import make_subplots


def label(config):
    entry = config["entry_rule"]
    stop = "stop gốc" if config["stop_rule"]["mode"] == "structural" else "stop sweep+0,20ATR"
    if entry["mode"] == "immediate":
        return "Vào ngay; " + stop
    mode = dict(
        progress="Đóng vượt giá tín hiệu",
        breakout="Đóng phá cực trị",
        pullback="Hồi rồi lấy lại giá",
        zone="Hồi rồi lấy lại mép IFVG",
    )[entry["mode"]]
    return f"{mode}; {entry['threshold_atr']}ATR; chờ≤{entry['maximum_bars']}nến; {stop}"


def main():
    folder = "entry-confirmation"
    space = read(folder, "search_space.json")
    board = read(folder, "scoreboard.json")
    eligible = read(folder, "eligible_stability.json")
    shortlist = read(folder, "shortlist.json")
    trades = read(folder, "shortlist_trades.json")
    decisions = read(folder, "confirmation_decisions.json")
    validation = read(folder, "robustness.json")
    bootstrap = read(folder, "bootstrap_results.json")
    ids = [r["candidate_id"] for r in validation["cases"]]
    by_id = {r["candidate_id"]: r for r in shortlist}
    stable = sum(r["provisional_stability_passed"] for r in eligible)
    delayed = sum(r["config"]["entry_rule"]["mode"] != "immediate" for r in eligible)
    counts = table(
        [[space["count"], len(eligible), stable, delayed, len(shortlist), len(trades)]],
        [
            "Tổ hợp",
            "Qua lịch sử",
            "Qua ổn định tạm",
            "Entry chờ qua lịch sử",
            "Shortlist",
            "Lệnh từng cost",
        ],
    )
    families = []
    for mode, name in [
        ("immediate", "Vào ngay"),
        ("progress", "Chờ lực giá"),
        ("breakout", "Chờ phá cực trị"),
        ("pullback", "Hồi rồi lấy lại giá"),
        ("zone", "Hồi rồi lấy lại IFVG"),
    ]:
        rs = [r for r in board if r["config"]["entry_rule"]["mode"] == mode]
        families.append(
            [
                name,
                len(rs),
                sum(r["historical_passed"] for r in rs),
                sum(r["stress"]["trade_count"] >= 160 for r in rs),
                f"{max(r['stress']['total_r'] for r in rs):+.2f}R",
            ]
        )
    family_table = table(
        families,
        [
            "Nhóm entry",
            "Tổ hợp",
            "Qua lịch sử",
            "Có≥160lệnh stress",
            "R cao nhất; có thể không đạt",
        ],
    )
    comparisons = table(
        [metric_row(label(by_id[i]["config"]), by_id[i]["stress"]) for i in ids], HEADERS
    )
    reasons = Counter(r["reason"] for r in decisions)
    reason_names = dict(
        immediate="Vào ngay theo tín hiệu",
        closed_confirmation="Có nến xác nhận",
        confirmation_expired="Hết hạn chờ",
        stop_invalidated_while_waiting="Chạm stop trước entry",
        waiting_market_gap="Có khoảng nghỉ/gap khi chờ",
    )
    reason_table = table(
        [[reason_names.get(k, k), v] for k, v in reasons.items()],
        ["Quyết định trước khi cấp vốn", "Lượt signal×stop×entry"],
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
    boot_table = table(
        [
            [
                label(by_id[i]["config"]),
                r["opportunities"],
                f"{r['drawdown_quantiles_pct']['0.95']:.2f}%",
                f"{100 * r['fraction_paths_above10pct']:.2f}%",
                "Dùng lại đối chứng đã kiểm tra" if r["reused"] else "2.000đường mới",
            ]
            for i, r in bootstrap["results"].items()
        ],
        ["Phương pháp", "Cơ hội nguồn", "DD phân vị95", "Đường vượt10%", "Nguồn kiểm tra"],
    )
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.15,
        subplot_titles=["Số dư sau đóng lệnh; chưa gồm lỗ đang mở", "R ròng cộng dồn"],
    )
    for identity in ids:
        ts = [t for t in trades if t["candidate_id"] == identity and t["cost_scenario"] == "stress"]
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
        height=840,
        autosize=True,
        margin=dict(l=45, r=15, t=45, b=230),
        legend=dict(orientation="h", y=-0.15),
    )
    chart = fig.to_html(
        full_html=False, include_plotlyjs=True, config=dict(responsive=True, displaylogo=False)
    )
    body = f"""<p class="notice"><b>Kết luận: chờ xác nhận chưa cải thiện phương pháp base.</b>
1.920 tổ hợp chỉ có5cấu hình qua cổng lịch sử; cả5đều vào ngay như cũ.
Ba biến thể chờ tốt nhất có lời nhưng chỉ103–124lệnh trong5năm, chưa đủ cổng mẫu160;
hai biến thể còn thiếu ổn định theo quý. DD phân vị95 vẫn11,16–13,34%, cao hơn giới hạn10%.</p>
<p><a href="../stop-architecture/report.html">Đợt trước: stop sweep0,20ATR</a> · <a href="../entry-economics/report.html">Bộ lọc biến động</a></p>
<h2>Đã thử bao nhiêu và nhóm nào tốt hơn?</h2>{counts}{family_table}
<p>40quy tắc entry ×2stop ×4mức điểm ×2khung giờ ×3cách thoát lệnh.
Cột≥160chỉ đếm số mẫu, không chứng minh có lời hoặc DD đạt. Có nhiều cấu hình chờ đủ mẫu nhưng không qua cổng lợi nhuận/DD.
4cấu hình ổn định tạm đều dùng entry ngay; đây là kiểm tra lại đối chứng cũ, không phải4phương pháp mới.</p>
<h2>So sánh công bằng trên5năm</h2>{comparisons}<div class="chart">{chart}</div>
<p>06/10/2021–06/10/2026, dữ liệu MT5NAS100 đã xem trước; risk1% số dư trước mỗi entry, tính chi phí, lot làm tròn xuống;
tối đa một vị thế, floatingDD bao gồm cả lỗ đang mở và mức đỉnh đang có lời.
Các đường là tài khoản thay thế nhau, không cộng lợi nhuận giữa chúng.1R là ngân sách rủi ro của một lệnh;
TotalR khác %lãi tài khoản vì quy mô lot thay đổi theo số dư.</p>
<p>Năm thiết kế trong bảng cùng điểm≥65 không thưởng SMT, H1 đồng thuận, NY09:30–16:00,
TP5R; BE khi nến đóng vượt+0,5R, trailing7nến sau mức đóng tốt nhất+1R, buffer0,05R; đóng hết16:00NY.
Tỷ lệ thắng của ba entry chờ khoảng43,7–45,5%, thấp hơn đối chứng vào ngay47,9–48,5%.
Nhãn A/S và điểm gốc được giữ nguyên; đợt này chưa chứng minh tierA đã được hiệu chỉnh tốt hơn.</p>
<h2>Xác nhận xảy ra như thế nào?</h2><p>Chờ lực giá: nến đóng vượt giá tín hiệu theo ngưỡngATR.
Chờ breakout: đóng vượt high/low của nến inversion. Pullback: chạm giá thấp hơn giá tín hiệu cho lệnh mua
(cao hơn cho lệnh bán), rồi một nến đúng hướng đóng vượt lại giá tín hiệu gốc. IFVG: tương tự nhưng dùng mép gần của zone.
Ngưỡng chạm tính bằngATR tại tín hiệu; cả bốn nhóm chỉ vào ở mở nến sau xác nhận, không giả định được khớp limit trong nến.</p>
<p>Cửa sổ chờ2/3/6/12nến đã đóng. Chạm stop trong lúc chờ sẽ hủy, kể cả khi cùng nến cũng xác nhận;
bất kỳ nến thiếu/khoảng nghỉ nào cũng hủy, gồm nghỉ thị trường đã biết. Đây là điều kiện trước cấp vốn,
không xóa một lệnh thua đã mở. Sau entry mọi lệnh đều qua cùng account engine.</p>
{reason_table}<p>Các lượt quyết định lặp cùng tín hiệu theo80cặp stop/entry, không phải258.240giao dịch.
Điểm/H1/ATR/stop giữ ở tín hiệu gốc;TP tính từ giá đóng xác nhận. Cả giờ tín hiệu và giờ xác nhận phải nằm trong khung NY.
Nhiều tín hiệu được theo dõi độc lập khi chưa mở lệnh; chỉ có một vị thế có vốn tại một thời điểm.
Tập tín hiệu vẫn chịu bộ lọcgeometry/RR gốc của core, nên chưa kiểm tra các tín hiệu core từng loại.</p>
<h2>Chi phí và entry trễ thêm</h2>{stress_table}
<p>Spread lịch sử là proxy từ nến. Stress cộng2điểm spread+1điểm slippage mỗi fill;
tăng thêm gấp đôi là cộng4+2, không nhân đôi toàn spread. NAS100commission0; economics/margin4%/swap hiện tại là proxy quá khứ.
Khi trễ thêm5phút, xác nhận/stop/TP/score/window đã khóa, không chọn lại theo nến mới.
Một số kịch bản trễ hoặc nhiều phí có R/DD tốt hơn vì giá entry, mứcBE/trailing và lệnh được khớp thay đổi;
điều đó không có nghĩa phí cao hay entry chậm luôn có lợi.</p>
<h2>Drawdown khi chuỗi giao dịch thay đổi</h2>{boot_table}
<p>Ba entry mới:6.000đường mới, mỗi thiết kế2.000, block10cơ hội giữ khoảng ngày/giờNY trong block.
Hai đối chứng dùng lại4.000đường đã kiểm tra từ đợt stop sau khi toàn bộ episode nguồn khớp SHA256,
có hash đường nguồn trong artifact; không tính chúng thành đường kiểm tra mới.
Giá/thoát lệnh nguồn cố định, biên block có thể thêm ngày, lịch tín hiệu giả lập.
Tỷ lệ vượt10% là chẩn đoán stress hồi cứu, không phải xác suất tài khoản tương lai vi phạm.</p>
<h2>Nên chọn gì sau đợt này?</h2><p>Không thay entry ngay bằng các cách chờ đã thử.
Giữ cấu hình gốc đã khóa làm đối chứng demo; stop sweep0,20ATR và lọc biến động0,75 vẫn là ứng viên nghiên cứu,
chưa được xác nhận độc lập đáp ứng DD≤10% ở risk1%. Việc thêm tín hiệu xác nhận không tự làm tierA tốt hơn.</p>
<p>Quy tắc/gate nghiên cứu là tạm; toàn bộ lịch sử đã được xem. Chưa sửa Pine hay bật đặt lệnh MT5.
Mục tiêu R đều, cao và DD10% vẫn chưa hoàn tất.</p><p>"""
    for filename, description in [
        ("search_space.json", "Khai báo1.920tổ hợp"),
        ("signal_decisions.json", "Điểm/H1/giờ gốc"),
        ("confirmation_decisions.json", "Mọi xác nhận/hủy"),
        ("execution_decisions.json", "Khả năng khớp/deadline"),
        ("scoreboard.json", "Mọi cấu hình và lý do loại"),
        ("eligible_stability.json", "Ổn định toàn bộ passer"),
        ("controls.json", "Hai đối chứng"),
        ("shortlist_trades.json", "Lệnh shortlist"),
        ("validation_space.json", "Stress đã khóa"),
        ("robustness.json", "30kịch bản"),
        ("robustness_trades.json", "Mọi lệnh stress"),
        ("bootstrap_results.json", "Chuỗi mới và provenance dùng lại"),
    ]:
        body += f'<a href="{filename}">{description}</a> · '
    body += "</p>"
    render(
        folder,
        "Chờ entry: chưa vượt đối chứng vào ngay",
        body,
        space["start"],
        space["end"],
        len(trades),
    )
    summary = ROOT / "adaptive-summary/report.html"
    text = summary.read_text(encoding="utf-8")
    if 'id="confirmation-research"' not in text:
        text = text.replace(
            "<h2>Phạm vi đã kiểm tra",
            '<p id="confirmation-research"><a href="../entry-confirmation/report.html">1.920 tổ hợp chờ entry: chưa cải thiện đối chứng</a></p><h2>Phạm vi đã kiểm tra',
        )
        summary.write_text(text, encoding="utf-8")
    manifest_path = ROOT / folder / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["candidate_id"] = ids[0]
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("CONFIRM_REPORT_READY", len(shortlist), len(trades))


if __name__ == "__main__":
    main()
