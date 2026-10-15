"""Base-cost-only publication without changing frozen shared templates."""

from pathlib import Path


def report_html():
    template = Path("src/indicators/ui/trade_journal.html").read_text(encoding="utf-8")
    start = template.index("function overview(){")
    end = template.index("async function load(){", start)
    overview = """function overview(){
    $('overview').querySelector('tbody').innerHTML=index.strategies.map(s=>{
      const h=s.accounts.the5ers_historical_spread.summary;
      return `<tr><td>${esc(s.code)}</td><td class="wrap">${esc(s.name)}</td>
      <td>${fmt(h.average_monthly_trades)}</td><td>${moneyCell(h.average_monthly_profit)}</td>
      <td>${fmt(h.average_ending_equity)}</td>
      <td><button data-strategy="${esc(s.id)}">Xem</button></td></tr>`;
    }).join('');
    $('overview').querySelectorAll('button').forEach(b=>b.onclick=()=>{
      $('strategy').value=b.dataset.strategy;load();window.scrollTo({top:0,behavior:'smooth'});
    });
}
"""
    template = template[:start] + overview + template[end:]
    template = template.replace(
        '<option value="the5ers_stress">Stress: spread +2 điểm, trượt 1 điểm/lần</option>', ""
    ).replace("Spread lịch sử</option>", "Cơ sở: spread có sàn 1,52 điểm + swap</option>")
    template = template.replace("lịch sử / stress", "cơ sở")
    notice = (
        '<p class="panel">12 cấu hình, chỉ chi phí cơ sở. Mục tiêu: trung bình &gt;4R/tháng, '
        "trung vị không âm, khoảng 50 lệnh/tháng, cải thiện win rate và độ đều. "
        "40–60 lệnh chỉ là khoảng tham khảo. Dữ liệu 2025–2026 đối chiếu M1 cùng nhà cung cấp; "
        "giữ 40 cờ M5 và 958 cờ H1 thiếu phút. "
        "Lịch sử đã dùng để nghiên cứu, chưa có holdout mới.</p>"
    )
    template = template.replace("<main>", "<main>" + notice)
    supplement = Path("src/indicators/ui/monthly_consistency.js").read_text(encoding="utf-8")
    distribution = Path("src/indicators/ui/monthly_distribution.js").read_text(encoding="utf-8")
    distribution = distribution.replace(
        "['Tháng trên 6R', `${q.full_months_above_six_r}/${q.full_months}`]",
        "['Tháng trên 4R', `${active.months.filter(m=>!m.partial_month "
        "&& m.equity_profit_r>4).length}/${q.full_months}`]",
    )
    return template.replace(
        "</body>", f"<script>{distribution}</script><script>{supplement}</script></body>"
    )
