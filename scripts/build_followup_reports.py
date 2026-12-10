"""Vietnamese results for temporal tiers, account pauses, and unused history."""

# ruff: noqa: E501

import html
import json
from datetime import UTC, datetime
from pathlib import Path

import plotly.graph_objects as go

ROOT = Path("reports/nas100")


def read(folder, name):
    return json.loads((ROOT / folder / name).read_text(encoding="utf-8"))


def table(rows, headers):
    return (
        '<div class="table"><table><thead><tr>'
        + "".join(f"<th>{html.escape(str(x))}</th>" for x in headers)
        + "</tr></thead><tbody>"
        + "".join(
            "<tr>" + "".join(f"<td>{html.escape(str(x))}</td>" for x in row) + "</tr>"
            for row in rows
        )
        + "</tbody></table></div>"
    )


def metric_row(label, r):
    return [
        label,
        r["trade_count"],
        f"{r['total_r']:+.2f}R",
        f"{r['return_pct']:+.2f}%",
        f"{r['max_equity_drawdown_pct_upper']:.2f}%",
        f"{100 * r['win_rate']:.1f}%",
    ]


HEADERS = ["Phương pháp", "Lệnh", "R ròng", "Lãi tài khoản", "Floating DD", "Thắng"]


def render(folder, title, body, start, end, trades):
    page = f"""<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<style>body{{margin:0;background:#f2f5f9;color:#182637;font:17px/1.6 system-ui}}
main{{max-width:1120px;margin:auto;padding:24px;overflow:hidden}}h1{{font-size:30px;line-height:1.25}}
.notice{{background:#fff1d7;border-left:5px solid #c48110;padding:16px}}
.table{{overflow:auto;background:white;margin:20px 0}}table{{border-collapse:collapse;width:100%;font-size:15px}}
td,th{{text-align:left;padding:12px;border-bottom:1px solid #dde3eb;white-space:nowrap}}
th{{background:#e1e9f3}}a{{color:#075db0;overflow-wrap:anywhere}}.small{{font-size:14px;color:#546274}}
.chart{{width:100%;overflow:hidden}}@media(max-width:600px){{main{{padding:14px}}h1{{font-size:25px}}}}
</style><main><h1>{title}</h1>
<p><a href="../adaptive-summary/report.html">Đối chứng đã khóa</a> ·
<a href="../temporal-tiers/report.html">Hiệu chỉnh tier</a> ·
<a href="../account-guards/report.html">Nghỉ sau thua</a> ·
<a href="../unused-history-check/report.html">Dữ liệu chưa dùng</a></p>
{body}<p class="small">Tạo từ các artifact kết quả, {datetime.now(UTC).isoformat()}.
Các dòng là những tài khoản thay thế nhau; không cộng kết quả giữa phương pháp.
Nghiên cứu chưa hoàn tất mục tiêu R đều, cao và bảo vệ drawdown 10%.</p></main></html>"""
    out = ROOT / folder
    (out / "report.html").write_text(page, encoding="utf-8")
    manifest = dict(
        run_id=f"nas100-{folder}-2026-10-07",
        created_at=datetime.now(UTC).isoformat(),
        start=start,
        end=end,
        source="mt5_cache",
        strategy_version=f"{folder}-v1",
        performance_status="research_incomplete_drawdown_ceiling_unproven",
        analysis_coverage=dict(trades=trades, analyses=0),
        assumptions=dict(risk_fraction=0.01),
        warnings=["retrospective", "live drawdown ceiling unproven"],
    )
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def guard_label(config):
    guard = config["guard"]
    pieces = [f"Điểm ≥{config['filter']['threshold']}"]
    if guard["losing_streak"] is not None:
        pieces.append(f"thua {guard['losing_streak']} → nghỉ {guard['cooldown_hours']}h")
    for key, name in [
        ("daily_loss_pct", "ngày"),
        ("weekly_loss_pct", "tuần"),
        ("monthly_loss_pct", "tháng"),
    ]:
        if guard[key] is not None:
            pieces.append(f"{name} {guard[key]}%")
    return "; ".join(pieces) if len(pieces) > 1 else pieces[0] + "; không nghỉ"


def main():
    space = read("temporal-tiers", "search_space.json")
    shortlist = read("temporal-tiers", "shortlist.json")
    eligible = read("temporal-tiers", "eligible.json")
    rows = []
    for item in shortlist:
        cfg = item["config"]
        if "training_months" in cfg:
            window = f"{cfg['training_months']} tháng" if cfg["training_months"] else "tích lũy"
            label = f"{cfg['policy']}; {window}; dự báo R ≥0"
            rows.append(metric_row(label, item["stress"]))
    controls = read("temporal-tiers", "controls.json")
    for item in controls:
        if item["config"]["filter"]["threshold"] == 65:
            rows.append(metric_row(f"Điểm gốc ≥65; {item['config']['policy']}", item["stress"]))
    audit = read("temporal-tiers", "tp5_bar7_tier_audit.json")
    tier_rows = [
        [
            "Gốc" if r["label_type"] == "original_tier" else "Hiệu chỉnh",
            r["tier"],
            r["forecast_count"],
            r["count"],
            f"{100 * r['win_rate']:.1f}%",
            f"{r['mean_r']:+.3f}R",
        ]
        for r in audit
        if r["training_months"] == 24 and r["penalty"] == 100 and r["tier"] in ["A", "S"]
    ]
    stability = "".join(
        f"<p>{x['config']['policy']}: {100 * x['stress']['stability']['positive_rolling_fraction']:.1f}% "
        f"cửa sổ 20 lệnh có lời; khoảng bootstrap R trung bình "
        f"[{x['stress']['stability']['bootstrap_mean_r_95'][0]:+.3f}, "
        f"{x['stress']['stability']['bootstrap_mean_r_95'][1]:+.3f}]R chứa 0.</p>"
        for x in shortlist
        if "training_months" in x["config"]
    )
    body = f"""<p class="notice"><b>Kết luận: chưa chọn mô hình tier mới.</b> {len(eligible)} / {space["count"]}
cấu hình đạt bộ cổng lịch sử, nhưng chưa chứng minh R đều và cao. Bộ lọc điểm gốc ≥65 có kết quả tốt hơn
các mô hình lọt cổng trong cùng giai đoạn.</p>
<h2>So sánh công bằng trong cùng giai đoạn</h2><p>06/04/2023–06/10/2026, chi phí stress, risk 1% số dư
trước mỗi lệnh, tối đa một vị thế. Chưa đủ 160 lệnh thì chưa qua cổng mẫu nghiên cứu,
kể cả khi dòng đối chứng có lời tốt hơn. TP3BE = TP3R + hòa vốn; TP4bar5 = TP4R + trailing 5 nến;
TP5bar7 = TP5R + trailing 7 nến.</p>{table(rows, HEADERS)}{stability}
<h2>Tier A/S có khá hơn không?</h2><p>Ví dụ chẩn đoán TP5R/trailing7, huấn luyện 24 tháng,
penalty 100. Cùng cơ hội độc lập, chưa phải tài khoản giao dịch:</p>
{table(tier_rows, ["Chấm điểm", "Tier", "Dự báo", "Kết quả chắc chắn", "Thắng", "R trung bình"])}
<p>Tier A hiệu chỉnh có R trung bình khá hơn, nhưng tier S chưa tốt hơn A. Những kết quả thiếu nhãn
hoặc không chắc chắn không được đưa vào tỷ lệ thắng; dự báo vẫn được lưu. Bảng này không đủ để đổi tier sản phẩm.</p>
<h2>Cách kiểm tra</h2><p>Khớp lại mô hình mỗi quý; chỉ học nhãn đã đóng và hết hạn tối đa
trước thời điểm dự báo ít nhất 24h. {space["count"]} cấu hình + {space["control_count"]} đối chứng;
378 lần fit, 68.634 dự báo. Dữ liệu 2021–2026 đã được xem trong nghiên cứu trước nên replay theo thời gian
vẫn chưa phải kiểm chứng độc lập. Dự báo là R kỳ vọng, không phải xác suất thắng.</p>
<p><a href="search_space.json">Khai báo</a> · <a href="scoreboard.json">Mọi cấu hình</a> ·
<a href="controls.json">Đối chứng</a> · <a href="models.json">Mô hình và thời điểm fit</a> ·
<a href="forecasts.json">Mọi dự báo</a> · <a href="rejected.json">Mẫu không dự báo được</a> ·
<a href="shortlist_trades.json">Mọi lệnh của shortlist</a> · <a href="tp5_bar7_tier_audit.json">Tier audit</a></p>"""
    render(
        "temporal-tiers",
        "Hiệu chỉnh tier: chưa vượt bộ lọc gốc",
        body,
        space["evaluation_start"],
        space["end"],
        len(read("temporal-tiers", "shortlist_trades.json")),
    )

    space = read("account-guards", "search_space.json")
    shortlist = read("account-guards", "shortlist.json")
    eligible = read("account-guards", "eligible.json")
    boot = read("account-guards", "bootstrap_results.json")
    rows = [metric_row(guard_label(x["config"]), x["stress"]) for x in shortlist]
    names = dict(
        baseline65="Không nghỉ; điểm65",
        streak2_72h65="Thua2 → nghỉ72h; điểm65",
        streak2_336h65="Thua2 → nghỉ336h; điểm65",
        period_caps65="Ngày1/tuần2/tháng3%; điểm65",
        streak2_72h63="Thua2 → nghỉ72h; điểm63",
    )
    boot_rows = [
        [
            names[name],
            f"{r['drawdown_quantiles_pct']['0.95']:.2f}%",
            f"{100 * r['fraction_paths_above10pct']:.2f}%",
            f"{r['median_trades']:g}",
        ]
        for name, r in boot["results"].items()
    ]
    trades = read("account-guards", "shortlist_trades.json")
    fig = go.Figure()
    for item in shortlist[:4]:
        cohort = [
            t
            for t in trades
            if t["candidate_id"] == item["candidate_id"] and t["cost_scenario"] == "stress"
        ]
        fig.add_trace(
            go.Scatter(
                x=[t["exit_time"] for t in cohort],
                y=[t["equity_after"] for t in cohort],
                name=guard_label(item["config"]),
            )
        )
    fig.update_layout(
        title="Số dư sau đóng lệnh; chưa biểu diễn lỗ đang mở",
        autosize=True,
        height=480,
        margin=dict(l=45, r=15, t=70, b=120),
        legend=dict(orientation="h", y=-0.2),
    )
    chart = fig.to_html(
        full_html=False, include_plotlyjs=True, config=dict(responsive=True, displaylogo=False)
    )
    body = f"""<p class="notice"><b>Kết luận: các quy tắc nghỉ vừa thử chưa cải thiện ứng viên đứng đầu.</b>
{space["count"]:,} tổ hợp; {len(eligible):,} vượt bộ cổng lịch sử, nhưng còn nhiều đường đảo chuỗi
vượt drawdown 10%. Đây chưa phải cơ chế bảo vệ tài khoản đủ tin cậy.</p>
<h2>Kết quả lịch sử 5 năm</h2><p>Cùng base, TP5R, BE +0,5R, trailing7 sau +1R, flat16 New York;
giữ risk 1% khi nhận lệnh. Các tổ hợp giới hạn ngày/tuần/tháng và nghỉ sau chuỗi thua có nhiều kết quả trùng;
shortlist dưới đây gồm {len(shortlist)} đường khác nhau xét cả hai kịch bản chi phí.</p>{table(rows, HEADERS)}
<p>Điểm64 đạt R nhỉnh hơn điểm65 khoảng 0,0004R — không đủ ý nghĩa để đổi ứng viên đã khóa.
Một số quy tắc bỏ đúng một lệnh gần hòa vốn nên R/DD gần như giống nhau.</p>
<div class="chart">{chart}</div>
<h2>Drawdown có giữ dưới 10% khi chuỗi giao dịch đổi không?</h2>
{table(boot_rows, ["Thiết kế", "DD ở phân vị95", "Đường vượt10%", "Lệnh trung vị"])}
<p>Mỗi dòng dùng {boot["trials"]:,} đường, lấy lại khối {boot["block_length"]} cơ hội và chạy lại
tài khoản với risk 1%. So sánh cùng điểm dùng cùng đường lấy mẫu. Giữ khoảng cách ngày trong khối
và giờ vào lệnh; các ranh giới khối có thể thêm ngày để giữ thứ tự. Ngày trong tuần và lịch tín hiệu
là giả lập, giá/chi phí lấy từ lịch sử. Tỷ lệ vượt ngưỡng ở đây là chẩn đoán stress,
không phải xác suất tài khoản tương lai vi phạm.</p>
<p>Nghỉ dài có thể bỏ lỡ lệnh phục hồi nên drawdown tăng. Giới hạn kỳ tính lỗ đã chốt so với
số dư đầu kỳ, không phải trailing drawdown trong kỳ. Chúng chỉ chặn lệnh sau khi đã mất tiền;
lệnh đang mở có thể vượt giới hạn. Floating peak/DD toàn tài khoản không reset.</p>
<h2>Đọc chỉ số</h2><p>1R là ngân sách rủi ro ban đầu của một lệnh. Total R cộng kết quả ròng từng lệnh;
lãi tài khoản còn chịu lãi kép và làm tròn lot. Floating DD đo sụt giảm từ đỉnh equity gồm lỗ đang mở,
dùng cận bảo thủ từ OHLC. Risk 1% không bảo đảm khớp stop đúng giá khi gap.</p>
<p><a href="search_space.json">Khai báo</a> · <a href="scoreboard.json">Mọi cấu hình</a> ·
<a href="all_blocked_entries.json">Mọi lượt chặn trong toàn bộ grid</a> ·
<a href="shortlist_trades.json">Lệnh shortlist</a> · <a href="blocked_entries.json">Lượt chặn shortlist</a> ·
<a href="bootstrap_space.json">Thiết kế đảo chuỗi</a> · <a href="bootstrap_results.json">Kết quả đảo chuỗi</a></p>"""
    render(
        "account-guards",
        "Nghỉ sau thua: chưa giữ chắc drawdown 10%",
        body,
        space["start"],
        space["end"],
        len(trades),
    )

    declaration = read("unused-history-check", "declaration.json")
    results = read("unused-history-check", "results.json")["results"]
    rows = [
        metric_row("Spread lịch sử" if cost == "historical_spread" else "Stress", r)
        for cost, r in results.items()
    ]
    body = f"""<p class="notice"><b>Kết luận: chưa đủ mẫu xác nhận.</b> Ứng viên đã khóa có
{results["stress"]["trade_count"]} lệnh, {results["stress"]["total_r"]:+.2f}R stress;
floating DD {results["stress"]["max_equity_drawdown_pct_upper"]:.2f}%.
Cổng tối thiểu 30 lệnh chưa đạt.</p>
<p>Kiểm tra từ {declaration["start"][:10]} đến {declaration["end"][:10]}; warmup từ
{declaration["warmup"][:10]}. Chỉ chạy ứng viên {declaration["candidate_id"]}, không tìm tham số trên đoạn này.
Cutoff yêu cầu 06/09 được lùi về nến đóng chung cuối cùng 04/09 vì cuối tuần, trước khi replay tín hiệu.</p>
{table(rows, HEADERS)}
<p>Tháng5 NAS100 mang nhãn M5 nhưng có nhịp15 phút nên bị loại. NAS100/SP500 tháng6–9 được
kiểm tra cadence mỗi tuần: ≥98% khoảng cách trong giờ là 5 phút; các khoảng thiếu vẫn được công bố.
Metadata broker hiện tại dùng làm proxy, chưa phải tick bid/ask lịch sử.</p>
<p>Đây là kiểm tra hồi cứu ngoài giai đoạn trước, dùng dữ liệu trước đây chưa xem;
ứng viên được chọn bằng dữ liệu tương lai 2021–2026 so với đoạn kiểm tra này.
Do đó không gọi đây là triển khai nhân quả trong năm2021 hay kiểm chứng tương lai.</p>
<p><a href="declaration.json">Ứng viên, hash và giới hạn đã khóa</a> ·
<a href="data_quality.json">Chất lượng và cadence</a> · <a href="setups.json">Tín hiệu</a> ·
<a href="trades.json">Mọi lệnh</a> · <a href="results.json">Kết quả</a></p>"""
    render(
        "unused-history-check",
        "Dữ liệu MT5 chưa dùng: chỉ có 4 lệnh",
        body,
        declaration["start"],
        declaration["end"],
        len(read("unused-history-check", "trades.json")),
    )
    # Add discoverable links to the existing summary without regenerating its frozen candidate.
    old = ROOT / "adaptive-summary/report.html"
    text = old.read_text(encoding="utf-8")
    if 'id="followup-research"' not in text:
        text = text.replace(
            "<h2>Phạm vi đã kiểm tra",
            '<p id="followup-research"><b>Kết quả mới:</b> <a href="../temporal-tiers/report.html">Tier theo thời gian</a> · <a href="../account-guards/report.html">3.240 quy tắc nghỉ sau thua</a> · <a href="../unused-history-check/report.html">Dữ liệu chưa dùng</a></p><h2>Phạm vi đã kiểm tra',
        )
        old.write_text(text, encoding="utf-8")
    print("FOLLOWUP_REPORTS_READY temporal-tiers account-guards unused-history-check")


if __name__ == "__main__":
    main()
