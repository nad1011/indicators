"""Architecture and daytrade frequency results without extending failing grids."""

# ruff: noqa: E501

import json
from collections import Counter

from build_component_selection_report import label
from build_followup_reports import HEADERS, ROOT, metric_row, read, render, table


def main():
    folder = "signal-architecture"
    space = read(folder, "search_space.json")
    audits = read(folder, "causality_audit.json")
    board = read(folder, "scoreboard.json")
    shortlist = read(folder, "shortlist.json")
    review = read(folder, "goal_review.json")
    frequencies = read("daytrade-frequency", "scoreboard_overlay.json")
    frequency = {r["candidate_id"]: r for r in frequencies if r["study"] == folder}
    daily = {
        r["candidate_id"]: r
        for r in read("daytrade-frequency", "shortlist_daily_counts.json")
        if r["study"] == folder
    }
    count_rows, candidate_rows = [], []
    for a in audits:
        name = a["definition"]
        signals = read(folder, f"setups_{name}.json")
        memberships = read(folder, f"membership_{name}.json")
        cash = next(
            r for r in memberships if not r["atoms"] and r["universe"] == "cash_not_opposed"
        )
        extended = next(
            r for r in memberships if not r["atoms"] and r["universe"] == "extended_not_opposed"
        )
        configs = [r for r in board if r["config"]["definition"] == name]
        count_rows.append(
            [
                name,
                len(signals),
                a["prefix_setups"],
                len(cash["setup_ids"]),
                len(extended["setup_ids"]),
                sum(r["historical_passed"] for r in configs),
                f"{max(frequency[r['candidate_id']]['average_trades_per_market_day'] for r in configs):.3f}",
            ]
        )
    counts = table(
        count_rows,
        [
            "Nguồn tín hiệu",
            "Setup5năm",
            "Prefix1năm khớp",
            "Cash H1không ngược",
            "NY06–16 H1không ngược",
            "Qua cổng cũ",
            "Lệnh/ngày cao nhất",
        ],
    )
    for r in shortlist:
        f = daily[r["candidate_id"]]
        candidate_rows.append(
            metric_row(r["config"]["definition"] + "; " + label(r["config"]), r["stress"])
            + [
                f"{r['stress']['monthly_goal']['average_r_per_month']:.3f}",
                f"{f['average_trades_per_market_day']:.3f}",
                f"{100 * f['zero_trade_day_fraction']:.1f}%",
            ]
        )
    comparison = table(candidate_rows, HEADERS + ["R/tháng", "Lệnh/ngày", "Ngày không giao dịch"])
    failures = Counter(reason for r in board for reason in r["stress"]["acceptance"]["reasons"])
    reasons = table(
        [[reason, n] for reason, n in failures.items()],
        ["Lý do loại stress (có thể trùng)", "Cấu hình"],
    )
    freq_table = table(
        [
            [
                name,
                r["trades"],
                r["observed_market_days"],
                f"{r['average_trades_per_market_day']:.6f}",
                r["zero_trade_days"],
                f"{100 * r['zero_trade_day_fraction']:.2f}%",
            ]
            for name, r in [(k, daily[k]) for k in [x["candidate_id"] for x in shortlist[:3]]]
        ],
        ["ID ứng viên", "Lệnh", "Phiên gồm ngày0lệnh", "Lệnh/ngày", "Ngày0lệnh", "Tỷ lệ0lệnh"],
    )
    top = shortlist[0]
    d = daily[top["candidate_id"]]
    body = f"""<p class="notice"><b>Kết luận: không đạt tần suất daytrade hoặc3–5R/tháng.</b>
Yêu cầu: trung bình1–2lệnh/ngày thị trường mở (chấp nhận ngày không có setup tốt),
ít nhất3R ròng/tháng,mong muốn5R;risk1%/lệnh,floatingDD≤10%.
560cấu hình đều không đạt1lệnh/ngày. Ứng viên qua cổng lịch sử tốt nhất có190lệnh,
+50,12R/5năm=0,84R/tháng,{d["average_trades_per_market_day"]:.3f}lệnh/ngày;DD6,82%.
Đây không phải phương pháp phù hợp mục tiêu daytrade của bạn.</p>
<h2>Thay cấu trúc tín hiệu có tăng số cơ hội không?</h2>{counts}
<p>Bảy cấu hình cùngSweep→MSS→IFVG: pivot1/2/3 với thời hạn tiêu chuẩn hoặc ngắn;
thêm pivot2với lookback144/MSS24/sequence60/zone60. Pivot được xác nhận bằngnến bên phải;
không dùng pivot chưa xác nhận. Nguồn gốc làpivot2default/lookback72/MSS12/sequence30/zone30.
Rút ngắn vòng đời thường làm ít cơ hội hơn; mở rộng tăng setup3228→3808 nhưng chưa đủ lệnh tốt.
Mỗi nguồn×5bộ lọc thành phần×4nhóm giờ/H1×2stop×2exit=80cấu hình; tổng560.</p>
<h2>Các ứng viên qua cổng lịch sử</h2>{comparison}
<p>17cấu hình qua cổng cũ,9ổn định tạm,11đườngshortlistkhác nhau với4.427lệnh theo từngcost.
Không cộng các tài khoản thay thế nhau. Cổng cũ không gồm yêu cầu mới1–2lệnh/ngày/3Rtháng.
R/tháng=TotalR/60;TotalRkhác%lãi tài khoản do lot vàsố dư thay đổi.</p>
<h2>Tính tần suất đúng cho daytrade</h2>{freq_table}
<p>Mẫu số là1.293ngày có nếnNAS100 trong phiên09:30–16NY,bao gồm ngày0lệnh;
hai ngày đầu/cuối giai đoạn chỉ là một phần phiên được giữ vàcó chẩn đoán bỏriêng.
Đây là ngày mởquan sát,không là lịchholiday đãxác minh. ĐếmentrytheongàyNY,không đếm ngàyexit.
Ngày không có setup tốt được chấp nhận,nhưng mục tiêu vẫn cần trung bình1–2lệnh/ngày.
Trong5năm cần1.293–2.586lệnh;190lệnh của ứng viên đứng đầu còn rất xa mức này.</p>
<h2>Lý do loại khác</h2>{reasons}
<p>MứcR báo cáo cao nhất84,46R/1,41Rtháng thuộc đường có dữ liệu chưa chắc chắn vàbreach dự phòngfinancing;
không đủ điều kiệnkhuyến nghị. Không thiết kế nào đạt tối thiểu180R trong60tháng.</p>
<h2>Kiểm tra tín hiệu và giới hạn bằng chứng</h2>
<p>Cả7nguồn khớp toàn bộsnapshots giữa replayprefix1năm vàreplay5năm.
3.228snapshotnguồn gốc khớp đầy đủ với cache đãtin cậy;80tài khoản nguồn gốc khớp fingerprints
củađợt lọcthành phần ởcảhaichi phí. Bốnstream được tải;corehiệntại dùngNAS100M5/H1vàSP500M5,
SP500H1khôngtrựctiếpquyếtđịnhtínhiệu. Khôngnhậpallowlistlịch từtươnglai.
Cùngnextopen/SLfirst/oneposition/risk1%cost-budgeted/margin4%proxy/flat16NY.
Spreadlịch sử vàstress+2spread/+1slippage/fill,commission0;economics/swap hiện tại làproxy.</p>
<p>Đợt này không tăng thêmbootstrap cho các ứng viên ít lệnh: chúng đã thất bại hai yêu cầu
tần suất/lợi nhuận. Toàn bộ lịch sử đã xem; không phải kiểm chứng độc lập, không bảo đảm drawdown tương lai.
Tiếp theo cần kiểm tra khung giờ rộng hơn và cách tạo/khớp cơ hội cho daytrade;
không chọn phương pháp ít lệnh chỉ vìdrawdownthấp.</p><p>"""
    for filename in [
        "search_space.json",
        "causality_audit.json",
        "scoreboard.json",
        "eligible_stability.json",
        "shortlist.json",
        "shortlist_trades.json",
        "goal_review.json",
    ]:
        body += f'<a href="{filename}">{filename}</a> · '
    body += '</p><p><a href="../component-selection/report.html">Lọc thành phần</a> · <a href="../daytrade-frequency/summary.json">Cổng1–2lệnh/ngày</a> · <a href="../daytrade-frequency/shortlist_daily_counts.json">Mọi ngày0lệnh</a></p>'
    render(
        folder,
        "Cấu trúc tín hiệu: chưa đủ tần suất daytrade",
        body,
        space["start"],
        space["end"],
        review["shortlist_trades"],
    )
    manifest_path = ROOT / folder / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["candidate_id"] = top["candidate_id"]
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("ARCHITECTURE_REPORT_READY", len(board), len(shortlist))


if __name__ == "__main__":
    main()
