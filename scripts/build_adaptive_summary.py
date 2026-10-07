"""Build a plain Vietnamese research comparison, with offline interactive charts."""

# ruff: noqa: E501

import html
import json
from datetime import UTC, datetime
from pathlib import Path

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from indicators.research_search import acceptance


def main():
    root = Path("reports/nas100")
    out = root / "adaptive-summary"
    out.mkdir(exist_ok=True)

    def read(folder, name):
        return json.loads((root / folder / name).read_text(encoding="utf-8"))

    full = read("adaptive-exits-reviewed", "recommended_method.json")["selected"]
    selected = read("adaptive-extended", "selected_method.json")
    winner = selected["selected"]
    r = winner["stress"]
    d = r["stability"]
    partial = read("scale-out", "selected_method.json")["selected"]
    main_space = read("adaptive-exits-reviewed", "search_space.json")
    main_eligible = read("adaptive-exits-reviewed", "eligible_stability.json")
    extended_space = read("adaptive-extended", "search_space.json")
    extended_eligible = read("adaptive-extended", "eligible.json")
    partial_space = read("scale-out", "search_space.json")
    partial_eligible = read("scale-out", "eligible.json")
    tier_board = read("tier-calibration-reviewed", "development_scoreboard.json")
    cfg = winner["config"]
    management = cfg["exit_rule"]
    assert cfg["filter"]["session"] == "NY_cash" and cfg["filter"]["h1"] == "aligned"
    assert cfg["filter"]["smt"] == "no_bonus" and management["trail_mode"] == "bars"
    assert management["flat_hour"] == 16 and cfg["filter"]["direction"] == "both"
    target = cfg["target_r"]
    lookback = management["trail_lookback"]
    be = str(management["breakeven_r"]).replace(".", ",")
    activation = management["trail_activation_r"]
    buffer = str(management["trail_distance"]).replace(".", ",")
    threshold = cfg["filter"]["threshold"]
    partial_pct = 100 * partial["config"]["partial"]["fraction"]
    partial_trigger = partial["config"]["partial"]["trigger_r"]
    boot = read("adaptive-extended", "bootstrap_drawdown.json")
    robustness = read("adaptive-extended", "robustness.json")["scenarios"]
    ts = read("adaptive-extended", "selected_trades.json")
    audits = read("adaptive-exits-reviewed", "tier_audit.json")
    oldrows = read("constrained-exploratory-five-year", "shortlist_validation.json")
    old = next(x for x in oldrows if x["candidate_id"] == "e9ba7f0b4bc28d8f4b9d583a")
    comparisons = [
        ("Cũ: TP 3R, hòa vốn +0,5R", old["full_stress"]),
        (
            f"TP {full['config']['target_r']}R, trailing {full['config']['exit_rule']['trail_lookback']} nến",
            full["stress"],
        ),
        (f"Ưu tiên demo: TP {target}R, trailing {lookback} nến", r),
        (
            f"Chốt {partial_pct:g}% ở +{partial_trigger:g}R, còn lại TP {partial['config']['target_r']}R",
            partial["stress"],
        ),
    ]
    rows = "".join(
        f"<tr><td>{html.escape(label)}</td><td>{x['trade_count']}</td>"
        f"<td>{x['total_r']:+.2f}R</td><td>{x['return_pct']:+.2f}%</td>"
        f"<td>{x['max_equity_drawdown_pct_upper']:.2f}%</td>"
        f"<td>{100 * x['win_rate']:.1f}%</td><td>{x['profit_factor']:.2f}</td></tr>"
        for label, x in comparisons
    )
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.15,
        subplot_titles=(
            "Số dư sau đóng lệnh; biểu đồ này chưa gồm lỗ đang mở",
            "Total R cộng dồn sau đóng lệnh",
        ),
    )
    for cost, label in [("historical_spread", "Spread lịch sử"), ("stress", "Stress")]:
        cohort = [t for t in ts if t["cost_scenario"] == cost]
        total = 0
        cum = []
        for t in cohort:
            total += t["net_r"]
            cum.append(total)
        xs = [t["exit_time"] for t in cohort]
        fig.add_trace(
            go.Scatter(x=xs, y=[t["equity_after"] for t in cohort], name=label), row=1, col=1
        )
        fig.add_trace(go.Scatter(x=xs, y=cum, name=label + " R", showlegend=False), row=2, col=1)
    fig.update_layout(template="plotly_dark", height=650, margin=dict(l=50, r=15, t=60, b=40))
    chart = fig.to_html(full_html=False, include_plotlyjs=True, config={"responsive": True})
    years = "".join(f"<tr><td>{y}</td><td>{v:+.2f}R</td></tr>" for y, v in d["yearly_r"].items())
    stressrows = "".join(
        f"<tr><td>{label}</td><td>{robustness[key]['trade_count']}</td>"
        f"<td>{robustness[key]['total_r']:+.2f}R</td>"
        f"<td>{robustness[key]['max_equity_drawdown_pct_upper']:.2f}%</td></tr>"
        for key, label in [
            ("stress_delay0", "Stress thông thường"),
            ("stress_delay1", "Stress, vào chậm 1 nến M5"),
            ("double_stress_delay0", "Gấp đôi phần spread thêm và slippage"),
            ("double_stress_delay1", "Gấp đôi stress, vào chậm 1 nến"),
        ]
    )
    tierrows = "".join(
        f"<tr><td>{a['original_tier']}</td><td>{a['stats']['trades']}</td>"
        f"<td>{100 * a['stats']['win_rate']:.1f}%</td><td>{a['stats']['mean_r']:+.3f}R</td></tr>"
        for a in audits
        if a["cost"] == "stress" and a["stats"]["trades"]
    )
    page = f"""<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>NAS100: chưa có phương pháp đạt mục tiêu daytrade</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#101725;color:#e3edf7;font:16px/1.65 system-ui}}
main{{max-width:1120px;margin:auto;padding:24px}}h1{{font-size:clamp(24px,4vw,36px)}}
h2{{font-size:22px;margin-top:32px}}a{{color:#87d7fa}}.notice{{padding:18px;background:#263149;
border-left:4px solid #f6bf66;border-radius:8px}}.cards{{display:grid;grid-template-columns:repeat(4,1fr);
gap:12px}}.card{{background:#1b273a;padding:16px;border-radius:8px}}.card strong{{display:block;
font-size:25px;color:#9ce9ca}}.table{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;
min-width:600px}}td,th{{padding:11px;border-bottom:1px solid #314258;text-align:right}}
td:first-child,th:first-child{{text-align:left}}.chart{{width:100%;min-width:0}}
.compact table{{min-width:0}}
code{{overflow-wrap:anywhere}}.small{{color:#b1c0d3;font-size:14px}}
@media(max-width:650px){{main{{padding:16px}}.cards{{grid-template-columns:repeat(2,1fr)}}}}
</style></head><body><main><h1>NAS100: chưa có phương pháp đạt mục tiêu daytrade</h1>
<div class="notice" id="current-requirements"><b>Chưa đạt yêu cầu hiện tại của bạn.</b>
Mục tiêu: trung bình 1–2 lệnh/ngày thị trường mở, tối thiểu 3R ròng/tháng, mong muốn 5R/tháng,
risk 1% mỗi lệnh và drawdown gồm lỗ đang mở ≤10%. Chấp nhận ngày không có setup tốt nhưng vẫn tính ngày đó.
Bản đã khóa bên dưới chỉ {r['trade_count'] / 1293:.2f} lệnh/ngày và {r['total_r'] / 60:.2f}R/tháng
trên lịch sử 5 năm. Nó không đáp ứng mục tiêu daytrade; giữ làm đối chứng nghiên cứu, chưa chọn để triển khai.
<a href="../daytrade-sessions/report.html">Kết quả thử các phương pháp đủ tần suất</a>.</div>
<p>Đối chứng đã khóa: TP {target}R, hòa vốn ở +{be}R, trailing {lookback} nến từ +{activation}R.
Các kết quả và quy tắc dưới đây giúp so sánh thử nghiệm, không xác nhận giới hạn drawdown tương lai.</p>
<div class="notice"><b>Giới hạn 10% đã đạt trên lịch sử, chưa đạt mức bảo đảm tương lai.</b>
Trong 2.000 chuỗi lệnh stress lấy mẫu lại, {100 * boot["fraction_paths_above10pct"]:.1f}% chuỗi vượt 10%;
drawdown ở phân vị 95% là {boot["drawdown_quantiles_pct"]["0.95"]:.2f}%.
Đây là phép thử độ nhạy hồi cứu, không phải xác suất thua lỗ tương lai.
Nếu yêu cầu là tuyệt đối không bao giờ vượt 10%, kết quả hiện tại chưa đủ để chấp nhận.</div>
<h2>Kết quả stress trong cả 5 năm</h2><div class="cards">
<div class="card">Total R<strong>{r["total_r"]:+.2f}R</strong></div>
<div class="card">Lãi tài khoản<strong>{r["return_pct"]:+.2f}%</strong></div>
<div class="card">Drawdown gồm lỗ mở<strong>{r["max_equity_drawdown_pct_upper"]:.2f}%</strong></div>
<div class="card">Số lệnh<strong>{r["trade_count"]}</strong></div></div>
<p>Các số trên là <b>tổng 5 năm</b>, tương đương khoảng {r["total_r"] / 5:.1f}R/năm theo trung bình đơn giản.
Chỉ khoảng {r["trade_count"] / 60:.1f} lệnh/tháng. Không phải +33R mỗi tháng và chưa phải lợi nhuận cao đều đặn.</p>
<h2>Quy tắc của đối chứng nghiên cứu</h2><ol>
<li>Base Sweep → MSS → IFVG trên NAS100 M5; H1 phải cùng chiều, cho phép mua và bán.</li>
<li>Chỉ nhận tín hiệu 09:30–16:00 giờ New York, tự đổi giờ mùa hè.</li>
<li>Điểm tối thiểu {threshold} sau khi bỏ điểm thưởng SMT; không bắt buộc có phân kỳ SMT.</li>
<li>Vào ở mở nến M5 kế tiếp. Stop ban đầu theo cấu trúc base. TP {target}R theo khoảng entry tín hiệu–stop;
R thực nhận thấp hơn vì giá khớp và chi phí.</li>
<li>Sau nến đóng đạt +{be}R tính từ entry khớp và stop ban đầu, dời stop đủ bù chi phí dự kiến.</li>
<li>Khi lợi nhuận tại giá đóng tốt nhất đạt +{activation}R, trailing theo đáy {lookback} nến đã đóng với lệnh mua,
đỉnh {lookback} nến với lệnh bán, thêm khoảng đệm {buffer}R. Stop chỉ siết lại và có hiệu lực từ nến sau.</li>
<li>Đóng lệnh lúc 16:00 New York cùng ngày; tối đa một vị thế. Bản ưu tiên không chốt từng phần.</li>
<li>Ngân sách stop ban đầu gồm chi phí bằng 1% số dư trước lệnh; lot làm tròn xuống theo broker,
nên risk thực tế có thể nhỏ hơn chút. Gap vẫn có thể gây lỗ vượt ngân sách.</li></ol>
<h2>So sánh quản lý lệnh</h2><p>Cùng tài khoản giả lập 10.000 USD và kịch bản stress.
Các dòng là lựa chọn thay thế nhau; không cộng số lệnh, R hoặc lợi nhuận giữa chúng.</p>
<p class="small">Trên điện thoại, vuốt ngang bảng để xem các cột còn lại.</p>
<div class="table"><table><thead><tr><th>Phương pháp</th><th>Lệnh</th><th>Total R</th>
<th>Lãi 5 năm</th><th>Max DD</th><th>Win rate</th><th>PF</th></tr></thead><tbody>{rows}</tbody></table></div>
<p>Chốt một phần giảm R mà chưa cải thiện rõ drawdown của nhóm đứng đầu.
Tỷ lệ thắng không phải tiêu chí chọn duy nhất: cần cả mức lãi/lỗ và chi phí.</p>
<div class="chart">{chart}</div>
<h2>R có đều không?</h2><p>R trung bình {d["mean_r"]:.3f}R/lệnh; PF {r["profit_factor"]:.2f};
{100 * d["positive_rolling_fraction"]:.1f}% cửa sổ 20 lệnh có R dương.
Chuỗi 20 lệnh xấu nhất vẫn mất {abs(d["worst_rolling_r"]):.2f}R;
{100 * (1 - d["positive_quarter_fraction_active"]):.0f}% quý có giao dịch bị âm. Chuỗi thua dài nhất {d["max_losing_streak"]} lệnh.</p>
<div class="table compact"><table><thead><tr><th>Năm lịch</th><th>R stress</th></tr></thead><tbody>{years}</tbody></table></div>
<p class="small">2021 và 2026 là năm không đủ 12 tháng. Khoảng block-bootstrap cho R trung bình là
[{d["bootstrap_mean_r_95"][0]:.3f}, {d["bootstrap_mean_r_95"][1]:.3f}]R;
chưa điều chỉnh việc lựa chọn sau hàng chục nghìn cấu hình, nên chưa chứng minh edge.</p>
<h2>Thêm chi phí và vào trễ</h2><div class="table"><table><thead><tr><th>Kịch bản</th>
<th>Lệnh</th><th>Total R</th><th>Max DD</th></tr></thead><tbody>{stressrows}</tbody></table></div>
<p>Stress: spread lịch sử +2 điểm giá, slippage bất lợi 1 điểm mỗi lần khớp; commission NAS100 0.
Gấp đôi phần stress: +4 điểm spread và 2 điểm slippage mỗi lần khớp. Không nhân đôi toàn bộ spread lịch sử.
Margin 4% và swap dùng snapshot hiện tại làm proxy cho quá khứ; spread OHLC không phải tick bid/ask.</p>
<h2>Tier A/S của base</h2><p>Tier gốc là điểm quy tắc, chưa phải xác suất thắng.
Với cùng mục tiêu 3R và stop gốc, mỗi cơ hội dùng tài khoản chẩn đoán riêng để không bị lệnh khác che mẫu:</p>
<div class="table"><table><thead><tr><th>Tier</th><th>Mẫu chắc chắn</th><th>Win rate</th>
<th>R trung bình</th></tr></thead><tbody>{tierrows}</tbody></table></div>
<p>Thử {len(tier_board)} cấu hình dự báo R để hiệu chỉnh tier: {sum(x["development_passed"] for x in tier_board)} cấu hình vượt đủ cổng phát triển.
Chưa thay tier trong Pine hoặc bộ chấm điểm sản phẩm bằng mô hình này.</p>
<p id="followup-research"><b>Kết quả mới:</b>
<a href="../temporal-tiers/report.html">Tier theo thời gian</a> ·
<a href="../account-guards/report.html">3.240 quy tắc nghỉ sau thua</a> ·
<a href="../unused-history-check/report.html">Dữ liệu chưa dùng</a></p>
<p id="context-research"><a href="../context-tiers/report.html">Kết quả mới:864tổ hợp tier có bối cảnh +stress chi phí/drawdown</a></p>
<p id="intraday-research"><a href="../intraday-context/report.html">Kết quả mới:2.800tổ hợp giờ vào/thời hạn giữ +kiểm tra đủ5năm</a></p>
<p id="economics-research"><a href="../entry-economics/report.html">Kết quả mới:2.592 bộ lọc chi phí/stop/biến động; cải thiện nhỏ, DD10% chưa được giải quyết</a></p>
<p id="stop-research"><a href="../stop-architecture/report.html">672 tổ hợp stop: sweep0,20 tăng R, DD10% chưa đạt</a></p>
<p id="confirmation-research"><a href="../entry-confirmation/report.html">1.920 tổ hợp chờ entry: chưa cải thiện đối chứng</a></p>
<p id="regime-research"><a href="../regime-management/report.html">1.800quy tắc thoát theo bối cảnh: tăngR nhẹ,DD10% chưa đạt</a></p>
<p id="component-research"><a href="../component-selection/report.html">Lọc sweep/MSS:0,80R/tháng, chưa đạt3–5R</a></p>
<p id="daytrade-research"><a href="../daytrade-sessions/report.html">Daytrade1–2lệnh/ngày: chưa qua lợi nhuận/DD</a></p>
<p id="direct-ifvg-research"><a href="../direct-ifvg-daytrade/report.html">IFVG trực tiếp: 1,11 lệnh/ngày và 3,10R/tháng, drawdown 24,45% nên bị loại</a></p>
<p id="direct-ifvg-risk"><a href="../direct-ifvg-risk-architecture/report.html">Stop IFVG rộng hơn: 2,86R/tháng, drawdown13,79%, chưa đạt</a></p>
<p id="direct-ifvg-economics"><a href="../direct-ifvg-economics/report.html">Lọc phí IFVG: 864 cấu hình, chưa đạt đầy đủ daytrade/R/DD</a></p>
<h2>Phạm vi đã kiểm tra và bước tiếp theo</h2><p>Lượt quản lý lệnh: {main_space["count"]:,} cấu hình;
{len(main_eligible)} đạt giới hạn lịch sử, {sum(x["provisional_stability_passed"] for x in main_eligible)} đạt thêm mốc ổn định tạm đặt.
Mở rộng vùng trailing: {extended_space["count"]:,} cấu hình,
{len(extended_eligible):,} đạt giới hạn lịch sử. Chốt từng phần: {partial_space["count"]:,} cấu hình, {len(partial_eligible)} đạt giới hạn lịch sử.
Đây là tổ hợp tham số có nhiều điểm trùng, không phải từng ấy phương pháp độc lập.</p>
<p>Toàn bộ dữ liệu MT5 The5ers từ 06/10/2021 đến 06/10/2026 đã được xem trước.
Các lát thời gian sau không còn là kiểm chứng độc lập. Đã khóa ứng viên cho quan sát demo sau cutoff;
cần ghi cả các tín hiệu thua và bị bỏ qua, chi phí khớp thực tế, R và floating DD.
Nghiên cứu vẫn đang mở; chưa có lệnh demo hoặc lệnh thật được gửi tới MT5.</p>
<p><a href="../adaptive-extended/selected_trades.json">Mọi lệnh của ứng viên</a> ·
<a href="../adaptive-extended/robustness.json">Chi phí và độ trễ</a> ·
<a href="../adaptive-extended/robustness_trades.json">Mọi lệnh của 6 kịch bản</a> ·
<a href="../adaptive-extended/bootstrap_drawdown.json">Stress chuỗi lệnh</a> ·
<a href="../adaptive-exits-reviewed/scoreboard.csv">{main_space["count"]:,} cấu hình</a> ·
<a href="../scale-out/selected_trades.json">Chi tiết chốt từng phần</a> ·
<a href="../tier-calibration-reviewed/report.html">Hiệu chỉnh tier</a></p>
<p class="small">Ứng viên {winner["candidate_id"]}. Updated {datetime.now(UTC).isoformat()}.</p>
</main></body></html>"""
    (out / "report.html").write_text(page, encoding="utf-8")
    manifest = dict(
        run_id="nas100-adaptive-summary-2026-10-07",
        created_at=datetime.now(UTC).isoformat(),
        start="2021-10-06T17:20:00+00:00",
        end="2026-10-06T17:20:00+00:00",
        source="mt5_cache",
        strategy_version="adaptive-summary-v1",
        performance_status="retrospective_candidate_live_drawdown_unproven",
        analysis_coverage=dict(trades=len(ts), analyses=len(ts)),
        assumptions=dict(risk_fraction=0.01),
        candidate_id=winner["candidate_id"],
        warnings=["retrospective", "no independent validation"],
    )
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    frozen = dict(
        candidate_id=winner["candidate_id"],
        config=winner["config"],
        risk_fraction=0.01,
        initial_equity_usd=10000,
        historical_equity_drawdown_limit_pct=10,
        historical_cap_passed=all(
            acceptance(winner[c], 160, require_positive_r=True)["passed"]
            for c in ["historical_spread", "stress"]
        ),
        retrospective=True,
        independently_validated=False,
        data_cutoff="2026-10-06T17:20:00+00:00",
        order_execution_enabled=False,
        simulator_implementation_hash=selected["implementation_hash"],
        bootstrap_fraction_drawdown_above10=boot["fraction_paths_above10pct"],
        purpose="Frozen candidate for future paper observation; not verified live account protection",
    )
    Path("config/nas100-adaptive-forward-candidate.json").write_text(
        json.dumps(frozen, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print("SUMMARY_READY", winner["candidate_id"], len(ts), "scenario trade rows")


if __name__ == "__main__":
    main()
