"""Read-only publication of completed books, pending coverage and profit/consistency tradeoffs."""

import csv
import json
import statistics
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from itertools import islice
from pathlib import Path

from cross_asset_strategy_catalog import ROOT, digest, historical_origins, modern_runners

from indicators.domain import canonical_json

CASES = [("xauusd", "NY7"), ("xauusd", "EET"), ("btcusd", "FIXED2"), ("btcusd", "FIXED3")]


def read_months(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        return [dict(row, partial_month=row["partial_month"] == "True",
                     net_account_r=float(row["net_account_r"])) for row in csv.DictReader(stream)]


def full_month_metrics(months):
    values = [m["net_account_r"] for m in months if not m["partial_month"]]
    return dict(
        mean_monthly_r=statistics.mean(values) if values else None,
        positive_months=sum(v > 0 for v in values),
        full_months=len(values),
    )


def audit_binding_errors(audit, registry_hash, input_hash, account_hashes):
    errors = []
    if audit.get("status") != "PASS":
        errors.append("audit not passed")
    if audit.get("registry_sha256") != registry_hash:
        errors.append("registry mismatch")
    if audit.get("input_binding_sha256") != input_hash:
        errors.append("input binding mismatch")
    books = {b["book"]: b for b in audit.get("books", [])}
    if len(books) != len(audit.get("books", [])) or set(books) != set(account_hashes):
        errors.append("audit book inventory mismatch")
    for book in books.keys() & account_hashes.keys():
        if any(books[book].get(k) != h for k, h in account_hashes[book].items()):
            errors.append("account hashes mismatch " + book)
    return errors


def audited_file_hashes_match(hashes):
    def matches(item):
        path, expected = item
        return Path(path).exists() and digest(path) == expected

    # Bounded read-only batches avoid hundreds of thousands of pending futures.
    items = iter(hashes.items())
    with ThreadPoolExecutor(max_workers=8) as pool:
        while batch := list(islice(items, 256)):
            if not all(pool.map(matches, batch)):
                return False
    return True


def final_publication_bindings(rows, origin_coverage):
    evidence, errors = [], []
    auditor = Path("reports/cross-asset/all-strategies-20261013-review/"
                   "audit-all-completed-saved-accounts.py")
    coverage_cases = {(c["asset"], c["mode"]): c for c in origin_coverage["cases"]}
    for asset, mode in CASES:
        case = ROOT / asset / mode
        registry_hash = digest(case / "book-registry.json")
        marker_path = case / "preparation-complete.json"
        audit_path = auditor.parent / f"saved-account-audit-{asset}-{mode}-all.json"
        source_audit_path = auditor.parent / f"all-source-profile-count-audit-{asset}-{mode}.json"
        if not marker_path.exists() or not audit_path.exists() or not source_audit_path.exists():
            errors.append(asset + "/" + mode + " missing marker or exhaustive audit")
            continue
        marker, audit = json.loads(marker_path.read_text()), json.loads(audit_path.read_text())
        assert marker["registry_sha256"] == registry_hash
        assert all(digest(p) == h for p, h in marker["source_inventory"].items())
        assert audited_file_hashes_match(marker["adaptation_ledger_files"])
        source_audit = json.loads(source_audit_path.read_text())
        assert source_audit["status"] == "PASS" and source_audit["families"] == 120
        assert len(source_audit["rows"]) == 120
        assert source_audit["auditor_sha256"] == digest(auditor.parent / "audit-all-source-profile-counts.py")
        assert {r["binding_file"] for r in source_audit["rows"]} == {
            p for p in marker["source_inventory"] if Path(p).name == "adapter-binding.json"
        }
        for source_row in source_audit["rows"]:
            assert source_row["status"] == "PASS"
            assert marker["source_inventory"][source_row["binding_file"]] == source_row["binding_sha256"]
            assert marker["source_inventory"][source_row["source_file"]] == source_row["source_sha256"]
        assert audit["auditor_sha256"] == digest(auditor)
        assert audit["scope"] == "EXHAUSTIVE_ACTIVE_BOOKS"
        if "partition_artifacts" in audit:
            assert audited_file_hashes_match(audit["partition_artifacts"])
            assert audit["merge_sha256"] == digest(auditor.parent / "merge-saved-account-audit-partitions.py")
        assert audit["preparation_marker_sha256"] == digest(marker_path)
        inputs = json.loads((case / "input-binding.json").read_text())
        assert audit["input_database_sha256"] == inputs["database_sha256"]
        assert digest(inputs["database"]) == inputs["database_sha256"]
        assert coverage_cases[asset, mode]["registry_sha256"] == registry_hash
        hashes = {
            r["book"]: dict(
                summary_sha256=r["summary_sha256"],
                declaration_sha256=digest(ROOT / r["url"] / "declaration.json"),
                monthly_csv_sha256=digest(ROOT / r["url"] / "monthly.csv"),
            ) for r in rows if r["asset"] == asset and r["mode"] == mode
        }
        case_errors = audit_binding_errors(audit, registry_hash, digest(case / "input-binding.json"), hashes)
        files = {}
        for book in audit["books"]:
            assert book["cycles"] == 22
            files[book["prepared_source_file"]] = book["prepared_source_sha256"]
            for path, checkpoint in book["checkpoint_hashes"].items():
                files[path] = checkpoint["file_sha256"]
                files[checkpoint["sidecar_file"]] = checkpoint["sidecar_sha256"]
            for origin in book["origin_inventory"].values():
                files[origin["binding_file"]] = origin["binding_sha256"]
                files[origin["source_file"]] = origin["source_sha256"]
        assert audited_file_hashes_match(files), "audited file changed after independent audit"
        errors.extend(asset + "/" + mode + " " + e for e in case_errors)
        evidence.append(dict(asset=asset, mode=mode, registry_sha256=registry_hash,
                             marker_sha256=digest(marker_path), audit_sha256=digest(audit_path),
                             source_count_audit_sha256=digest(source_audit_path)))
    return dict(status="PASS" if not errors else "PENDING", cases=evidence, errors=errors)


def learned_period_metrics(origin, months):
    starts = {
        "direct-ifvg-temporal-quality": ("2026-01", 12),
        "context-tiers": ("2026-07", 18),
        "intraday-context": ("2026-07", 18),
        "temporal-tiers": ("2026-07", 18),
    }
    if origin not in starts:
        return None
    start, warmup = starts[origin]
    full = [m for m in months if not m["partial_month"]]
    eligible = [m["net_account_r"] for m in full if m["month"] >= start]
    return dict(
        original_warmup_months=warmup, eligible_from_month=start,
        warmup_months_in_report=sum(m["month"] < start for m in full),
        eligible_full_months=len(eligible),
        eligible_mean_monthly_r=statistics.mean(eligible) if eligible else None,
        eligible_median_monthly_r=statistics.median(eligible) if eligible else None,
        eligible_positive_months=sum(v > 0 for v in eligible),
        scope="calendar eligibility after original warmup; model fit/label availability can reduce participation further",
    )


def nondominated(rows):
    return [
        r
        for r in rows
        if not any(
            other["mean_monthly_r"] >= r["mean_monthly_r"]
            and other["positive_months"] >= r["positive_months"]
            and (
                other["mean_monthly_r"] > r["mean_monthly_r"]
                or other["positive_months"] > r["positive_months"]
            )
            for other in rows
        )
    ]


def paired_clock_rows(rows):
    pairs = {}
    for asset, modes in (("xauusd", ("NY7", "EET")), ("btcusd", ("FIXED2", "FIXED3"))):
        books = {
            mode: {
                origin: row
                for row in rows
                if row["asset"] == asset and row["mode"] == mode
                for origin in row["origins"]
            }
            for mode in modes
        }
        for origin in books[modes[0]].keys() & books[modes[1]].keys():
            left, right = books[modes[0]][origin], books[modes[1]][origin]
            key = asset, left["book"], right["book"]
            summaries = [left["summary"], right["summary"]]
            if key not in pairs:
                pairs[key] = dict(
                    asset=asset,
                    origins=[],
                    modes=list(modes),
                    books=[left["book"], right["book"]],
                    lower_mean_monthly_r=min(s["mean_monthly_r"] for s in summaries),
                    lower_positive_months=min(s["positive_months"] for s in summaries),
                    lower_median_monthly_r=min(s["median_monthly_r"] for s in summaries),
                    no_observed_breaches=all(
                        not s[field]
                        for s in summaries
                        for field in (
                            "observed_floor_months",
                            "actual_close_margin_bars",
                            "risk_violations",
                            "region_violations",
                            "actual_entry_margin_failures",
                        )
                    ),
                    metrics_by_mode={
                        mode: row["summary"] for mode, row in zip(modes, (left, right), strict=True)
                    },
                )
            pairs[key]["origins"].append(origin)
    for pair in pairs.values():
        pair["origins"].sort()
    return sorted(pairs.values(), key=lambda row: row["lower_mean_monthly_r"], reverse=True)


def paired_shortlist(rows):
    """Show profit leaders and both descriptive profit/consistency frontiers."""
    selected = {}
    for asset in ("xauusd", "btcusd"):
        candidates = sorted(
            (r for r in rows if r["asset"] == asset),
            key=lambda r: r["lower_mean_monthly_r"], reverse=True,
        )
        clean = [r for r in candidates if r["no_observed_breaches"]]
        for pool in (candidates, clean):
            frontier = [
                r for r in pool if not any(
                    o["lower_mean_monthly_r"] >= r["lower_mean_monthly_r"]
                    and o["lower_positive_months"] >= r["lower_positive_months"]
                    and (o["lower_mean_monthly_r"] > r["lower_mean_monthly_r"]
                         or o["lower_positive_months"] > r["lower_positive_months"])
                    for o in pool
                )
            ]
            for r in frontier:
                selected[(asset, *r["books"])] = r
        for r in candidates[:8]:
            selected[(asset, *r["books"])] = r
    return sorted(selected.values(), key=lambda r: (r["asset"], -r["lower_mean_monthly_r"]))


def collect():
    rows, coverage = [], []
    searches = json.loads(
        Path(
            "reports/cross-asset/all-strategies-20261013-review/executed-search-entry-identity-map.json"
        ).read_text()
    )
    for asset, mode in CASES:
        case = ROOT / asset / mode
        registry_path = case / "book-registry.json"
        registry = json.loads(registry_path.read_text()) if registry_path.exists() else {}
        counts, statuses = {}, {}
        for category in ("sources", "old-sources", "early-sources", "search-sources"):
            manifests = list((case / category).glob("*/adapter-binding.json"))
            counts[category] = len(manifests)
            for manifest in manifests:
                binding = json.loads(manifest.read_text())
                if category == "search-sources":
                    for profile, detail in binding["profiles"].items():
                        statuses[manifest.parent.name + ":" + profile] = detail["status"]
        live = {k: v for k, v in registry.items() if v["origins"]}
        done = 0
        for book, record in live.items():
            folder = case / "books" / book / "account"
            path = folder / "summary.json"
            if not path.exists():
                continue
            summary = json.loads(path.read_text())
            months = read_months(folder / "monthly.csv")
            assert full_month_metrics(months)["full_months"] == summary["full_months"] == 21
            assert (
                abs(full_month_metrics(months)["mean_monthly_r"] - summary["mean_monthly_r"]) < 1e-9
            )
            done += 1
            provenance = {
                k: v for k, v in record["primary_provenance"].items() if k != "adaptations"
            }
            provenance["setup_adaptation_count"] = len(
                record["primary_provenance"].get("adaptations", [])
            )
            if "adaptations_ref" in provenance:
                provenance["setup_adaptation_count"] = provenance["adaptations_ref"]["count"]
            provenance["full_setup_adaptation_ledger"] = (
                (case / "book-registry.json").relative_to(ROOT).as_posix()
            )
            rows.append(
                dict(
                    asset=asset,
                    mode=mode,
                    book=book,
                    origins=record["origins"],
                    summary=summary,
                    months=months,
                    config=record["config"],
                    url=folder.relative_to(ROOT).as_posix(),
                    summary_sha256=digest(path),
                    provenance=provenance,
                    source_count=summary["source_count"],
                    learned_periods={
                        origin: metrics
                        for origin in record["origins"]
                        if (metrics := learned_period_metrics(origin.split(":")[0], months)) is not None
                    },
                )
            )
        coverage.append(
            dict(
                asset=asset,
                mode=mode,
                source_families=counts,
                registered_books=len(live),
                completed_books=done,
                pending_accounts=len(live) - done,
                search_statuses=statuses,
                source_inventory_complete=counts
                == dict(
                    sources=49, **{"old-sources": 38, "early-sources": 7, "search-sources": 26}
                ),
            )
        )
    return rows, coverage, searches


def main():
    rows, coverage, searches = collect()
    origin_path = ROOT / "origin-coverage.json"
    origin_coverage = json.loads(origin_path.read_text()) if origin_path.exists() else None
    complete = bool(
        origin_coverage
        and origin_coverage["status"] == "TRANSFERABLE_COMPLETE_WITH_EXCLUSIONS"
        and all(c["source_inventory_complete"] and c["pending_accounts"] == 0 for c in coverage)
    )
    audit_evidence = final_publication_bindings(rows, origin_coverage) if complete else None
    audited = bool(audit_evidence and audit_evidence["status"] == "PASS")
    data = dict(
        generated_utc=datetime.now(UTC).isoformat(),
        status="TRANSFERABLE_COMPLETE_INDEPENDENTLY_AUDITED" if audited else
        "TRANSFERABLE_COMPLETE_PENDING_INDEPENDENT_AUDIT" if complete else "IN_PROGRESS",
        independent_audit=audit_evidence,
        fixed_tp=2.25,
        ranking="profit and positive months; no invented weighted score",
        coverage=coverage,
        origin_coverage_sha256=digest(origin_path) if origin_coverage else None,
        origin_coverage_status=origin_coverage["status"] if origin_coverage else "NOT_RECONCILED",
        unavailable_origins=sum(c["unavailable_origins"] for c in origin_coverage["cases"])
        if origin_coverage
        else None,
        rows=rows,
        paired_clocks=paired_clock_rows(rows),
        paired_shortlist=paired_shortlist(paired_clock_rows(rows)),
        search_origins=searches,
        historical_declaration_origins=historical_origins(),
        modern_runners=modern_runners(),
    )
    ROOT.mkdir(parents=True, exist_ok=True)
    (ROOT / "comparison.json").write_text(canonical_json(data), encoding="utf-8")
    payload = canonical_json(data).replace("</", "<\\/")
    page = r"""<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>XAUUSD / BTCUSD · Toàn bộ chiến lược</title><style>
:root{color-scheme:dark}body{background:#10151b;color:#e0e7ef;font:15px/1.5 system-ui;margin:0;padding:24px;max-width:1700px;margin:auto}h1{font-size:27px}h2{font-size:21px}p{max-width:1100px;color:#b5c1ce}button,select,input{background:#202c39;color:#e0e7ef;border:1px solid #42566c;border-radius:6px;padding:9px}button{cursor:pointer}a{color:#7cc7ff}.cards{display:flex;gap:12px;flex-wrap:wrap}.card{padding:16px;background:#19232e;border-radius:9px;flex:1;min-width:230px}.pending{color:#edc373}.good{color:#70d1ac}.bad{color:#ed909c}.scroll{overflow:auto;max-height:700px}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}td,th{padding:9px;border-bottom:1px solid #2b3948;text-align:right;white-space:nowrap}td:first-child,th:first-child{text-align:left}th{position:sticky;top:0;background:#202c39}tr:hover{background:#202c39}tr{cursor:pointer}#monthly{max-height:470px}pre{white-space:pre-wrap;word-break:break-word;font-size:12px}#detail{background:#19232e;padding:16px;border-radius:9px;margin-top:20px}.filters{display:flex;gap:10px;flex-wrap:wrap;margin:20px 0}small{color:#b5c1ce}@media(max-width:600px){body{padding:12px}h1{font-size:22px}}
</style><h1>XAUUSD và BTCUSD: so sánh các chiến lược đã nghiên cứu trên NAS100</h1>
<p id="state"></p><div class="cards" id="coverage"></div>
<h2>Đối chiếu hai giả định giờ</h2>
<p id="paired-note">Danh sách tạm thời cho các bộ đã xong ở cả hai giả định. R và số tháng lãi dưới đây lấy giá trị thấp hơn giữa hai lần chạy. Đây chưa phải lựa chọn cuối.</p>
<p>Bảng gồm các bộ dẫn đầu lợi nhuận và các bộ không bị bộ khác vượt cả lợi nhuận lẫn số tháng lãi, xét cả toàn bộ và nhóm không ghi nhận vi phạm. Vi phạm vẫn là thông tin để đánh giá; không tự loại bộ lợi nhuận cao. Cột không ghi nhận vi phạm xét floor, margin, risk dự kiến và vùng; lỗ thực tế vượt budget do gap/chi phí được công bố riêng.</p>
<div class="scroll"><table><thead><tr><th>Tài sản / bộ</th><th>R/tháng thấp hơn</th><th>Tháng lãi thấp hơn</th><th>Median thấp hơn</th><th>Không ghi nhận breach</th></tr></thead><tbody id="paired"></tbody></table></div>
<p>TP cố định <b>2,25R</b>; SL ngoài cấu trúc quan sát kèm buffer; BE sau sweep/rejection thanh khoản. Risk 1%, vốn reset 10.000 USD/tháng, admission 9.000 USD. Spread lịch sử riêng từng tài sản; margin XAU 4%, BTC 50%. 1 account R = 100 USD. Các bộ cũ có manager khác được chuyển rõ ràng sang các quy tắc này.</p>
<p>So sánh 21 tháng đầy đủ từ 01/2025 đến 09/2026. Tháng 10/2026 là phần riêng. NY7/EET và FIXED2/FIXED3 là giả định múi giờ chưa được xác nhận; không chọn múi giờ bằng lợi nhuận. Swap dùng snapshot/proxy đã ghi trong declaration. Tất cả cờ dữ liệu thiếu vẫn giữ nguyên. Đây là chọn lọc trên nhiều bộ và lịch sử đã xem, chưa có holdout độc lập.</p>
<div class="filters"><label>Tài sản <select id="asset"><option>xauusd</option><option>btcusd</option></select></label><label>Múi giờ <select id="mode"></select></label><label>Xếp theo <select id="sort"><option value="mean_monthly_r">R ròng/tháng</option><option value="positive_months">Số tháng lãi</option><option value="median_monthly_r">Median R/tháng</option><option value="monthly_std_r">Độ lệch tháng thấp</option><option value="net_win_rate">Winrate ròng</option></select></label><input id="search" placeholder="Tìm tên bộ / mã" aria-label="Tìm chiến lược"><label><input type="checkbox" id="pareto"> Chỉ Pareto lợi nhuận / tháng lãi</label><label><input type="checkbox" id="risk"> Không có breach floor / margin / risk / vùng quan sát</label></div>
<p id="count"></p><div class="scroll"><table><thead><tr><th>Bộ / aliases</th><th>R/tháng</th><th>USD/tháng</th><th>Tháng lãi</th><th>Median R</th><th>Std R</th><th>Tháng tệ R</th><th>Winrate</th><th>Entry/tháng</th><th>2025 R/tháng</th><th>2026 R/tháng</th><th>Floor / margin</th><th>Lỗ vượt budget</th><th>Cờ setup / giữ</th></tr></thead><tbody id="body"></tbody></table></div>
<section id="detail"><h2>Chi tiết từng tháng</h2><p>Chọn một bộ trong bảng để xem kết quả tháng, cấu hình gốc và file bằng chứng.</p></section>
<h2>Phạm vi và giới hạn</h2><p>Aliases chỉ dùng chung tài khoản khi toàn bộ nguồn đã chuẩn bị, manager và cách khớp entry giống nhau. Các bộ cần SMT peer chưa có sẽ được ghi unavailable; không tạo giá giả. Cửa sổ học 24 tháng thiếu dữ liệu giữ trạng thái thiếu. Bộ học khả dụng giữ warmup gốc 12/18 tháng, tối thiểu 100 nhãn và embargo 24h; nhãn chuyển sang chi phí nền, TP cố định và liquidity BE. Tháng warmup không có lệnh phải được phân biệt khi đọc độ đều.</p>
<p>Gate kinh tế của một số bộ cũ còn giữ giả định 4 điểm giá tuyệt đối của NAS, chưa hiệu chuẩn cho vàng/BTC; chỉ là điều kiện entry được chuyển thử. Chi phí tài khoản dùng spread native. Sàn vốn/margin được kiểm toán từ giá quan sát; không phải bảo đảm chống gap hoặc xác nhận dữ liệu thị trường.</p>
<details><summary>Trạng thái nguồn chưa thể chuyển / nguồn đang chờ</summary><pre id="statuses"></pre></details>
<p><a href="recommendations.md">Đánh giá và lựa chọn</a> · <a href="comparison.json">Dữ liệu so sánh và provenance</a> · <a href="historical-origin-catalog.json">Catalog gốc</a></p>
<script id="data" type="application/json">PAYLOAD</script><script>
const D=JSON.parse(document.getElementById('data').textContent),$=id=>document.getElementById(id),fmt=(v,n=2)=>v==null?'—':Number(v).toFixed(n),safe=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
$('state').textContent=(D.status==='TRANSFERABLE_COMPLETE_INDEPENDENTLY_AUDITED'?'ĐÃ KIỂM TOÁN · Các bộ khả dụng hoàn tất; exclusions vẫn được công bố. ':D.status==='IN_PROGRESS'?'ĐANG CHẠY · Chưa chốt bộ tốt nhất. ':'Tài khoản đã hoàn thành · Chờ kiểm toán độc lập. ')+D.generated_utc;
if(D.status==='TRANSFERABLE_COMPLETE_INDEPENDENTLY_AUDITED')$('paired-note').textContent='Các bộ khả dụng đã hoàn tất và được kiểm toán. R và số tháng lãi dưới đây lấy giá trị thấp hơn giữa hai giả định giờ; không chọn múi giờ theo lợi nhuận. Xem recommendations.md để đọc lựa chọn và các tradeoff.';
$('coverage').innerHTML=D.coverage.map(c=>`<div class="card"><b>${safe(c.asset.toUpperCase())} / ${safe(c.mode)}</b><p>${c.completed_books} / ${c.registered_books} tài khoản đã xong<br>${Object.values(c.source_families).reduce((a,b)=>a+b,0)} / 120 họ nguồn đã tạo</p></div>`).join('');
$('paired').innerHTML=D.paired_shortlist.map(r=>`<tr><td>${safe(r.asset.toUpperCase()+' / '+r.origins[0])}</td><td>${fmt(r.lower_mean_monthly_r)}</td><td>${r.lower_positive_months}/21</td><td>${fmt(r.lower_median_monthly_r)}</td><td>${r.no_observed_breaches?'Có':'Không'}</td></tr>`).join('');
$('statuses').textContent=D.coverage.map(c=>c.asset+'/'+c.mode+'\n'+Object.entries(c.search_statuses).filter(([k,v])=>v!=='REGENERATED_ENTRY_STRUCTURAL_MANAGER_ADAPTED').map(([k,v])=>k+': '+v).join('\n')).join('\n\n');
function modes(){const a=$('asset').value;$('mode').innerHTML=D.coverage.filter(c=>c.asset===a).map(c=>`<option>${c.mode}</option>`).join('');render()}
function render(){let rows=D.rows.filter(r=>r.asset===$('asset').value&&r.mode===$('mode').value),q=$('search').value.toLowerCase();rows=rows.filter(r=>r.origins.join(' ').toLowerCase().includes(q));if($('risk').checked)rows=rows.filter(r=>!['observed_floor_months','actual_close_margin_bars','actual_entry_margin_failures','risk_violations','region_violations'].some(k=>r.summary[k]));if($('pareto').checked)rows=rows.filter(r=>!rows.some(o=>o.summary.mean_monthly_r>=r.summary.mean_monthly_r&&o.summary.positive_months>=r.summary.positive_months&&(o.summary.mean_monthly_r>r.summary.mean_monthly_r||o.summary.positive_months>r.summary.positive_months)));const k=$('sort').value;rows.sort((a,b)=>k==='monthly_std_r'?a.summary[k]-b.summary[k]:(b.summary[k]??-Infinity)-(a.summary[k]??-Infinity));$('count').textContent=rows.length+' tài khoản hoàn tất trong bộ lọc; aliases hiển thị cùng một dòng.';$('body').innerHTML=rows.map(r=>{let s=r.summary;return `<tr data-book="${r.book}"><td>${safe(r.origins[0])}${r.origins.length>1?' (+'+(r.origins.length-1)+')':''}</td><td class="${s.mean_monthly_r>0?'good':'bad'}">${fmt(s.mean_monthly_r)}</td><td>${fmt(s.mean_monthly_r*100)}</td><td>${s.positive_months}/${s.full_months}</td><td>${fmt(s.median_monthly_r)}</td><td>${fmt(s.monthly_std_r)}</td><td>${fmt(s.worst_month_r)}</td><td>${fmt(s.net_win_rate==null?null:s.net_win_rate*100)}%</td><td>${fmt(s.mean_monthly_entries)}</td><td>${fmt(s.yearly['2025']?.mean_monthly_r)}</td><td>${fmt(s.yearly['2026']?.mean_monthly_r)}</td><td>${s.observed_floor_months} / ${s.actual_close_margin_bars}</td><td>${s.losses_exceeding_budget}</td><td>${s.quality_setup_exposed_trades} / ${s.quality_holding_exposed_trades}</td></tr>`}).join('');$('body').querySelectorAll('tr').forEach(tr=>tr.onclick=()=>detail(rows.find(r=>r.book===tr.dataset.book)))}
function learned(r){return Object.entries(r.learned_periods??{}).map(([origin,m])=>`<p>${safe(origin)} · Warmup ${m.original_warmup_months} tháng; từ ${m.eligible_from_month}: ${m.eligible_full_months} tháng đầy đủ, ${fmt(m.eligible_mean_monthly_r)}R/tháng, ${m.eligible_positive_months} tháng lãi. ${m.warmup_months_in_report} tháng warmup được tách khỏi độ đều sau warmup; khả năng fit model còn giới hạn số entry.</p>`).join('')}
function detail(r){$('detail').innerHTML=`<h2>${safe(r.origins[0])}</h2><p>Aliases: ${safe(r.origins.join(', '))}</p>${learned(r)}<p><a href="${r.url}/monthly.csv">Tháng CSV</a> · <a href="${r.url}/trades.csv">Lệnh CSV</a> · <a href="${r.url}/decisions.csv">Admission CSV</a> · <a href="${r.url}/declaration.json">Declaration và hashes</a> · <a href="${r.url}/summary.json">Summary</a></p><div class="scroll" id="monthly"><table><thead><tr><th>Tháng</th><th>R ròng</th><th>USD ròng / equity</th><th>Entry</th><th>Floor / margin</th><th>Lệnh mở cuối kỳ</th></tr></thead><tbody>${r.months.map(m=>`<tr><td>${safe(m.month)}${m.partial_month?' · một phần':''}</td><td class="${m.net_account_r>0?'good':'bad'}">${fmt(m.net_account_r)}</td><td>${fmt(m.net_account_r*100)} / ${fmt(m.ending_equity)}</td><td>${m.entries}</td><td>${m.observed_floor_breach} / ${m.actual_close_margin_bars}</td><td>${m.unresolved_positions}</td></tr>`).join('')}</tbody></table></div><details><summary>Cấu hình gốc / adaptations / provenance</summary><pre>${safe(JSON.stringify(r.provenance,null,2))}</pre></details>`}
$('asset').onchange=modes;['mode','sort','search','pareto','risk'].forEach(id=>$(id).addEventListener(id==='search'?'input':'change',render));modes();
</script></html>""".replace("PAYLOAD", payload)
    (ROOT / "report.html").write_text(page, encoding="utf-8")
    print(f"{data['status']}: {len(rows)} completed books; report {ROOT / 'report.html'}")


if __name__ == "__main__":
    main()
