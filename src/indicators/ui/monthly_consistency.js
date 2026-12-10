// Actual closed-trade win rates and complete-month dispersion.
function showMonthlyConsistency() {
  if (!active || active.summary.monthly_r_iqr == null || $('cards').querySelector('.consistency')) return;
  const q = active.summary;
  const rate = v => v == null ? 'Chưa có lệnh đóng' : fmt(v * 100) + '%';
  const cards = [
    ['Tỷ lệ thắng sau phí', rate(q.full_month_net_win_rate)],
    ['Tỷ lệ chạm TP toàn bộ', rate(q.full_month_tp_rate)],
    ['R tháng: 25%–75%', signed(q.monthly_r_q25) + ' đến ' + signed(q.monthly_r_q75)],
    ['Chênh lệch 50% tháng giữa', fmt(q.monthly_r_iqr) + 'R'],
    ['Độ lệch chuẩn R/tháng', fmt(q.monthly_r_std) + 'R'],
  ];
  for (const [label, value] of cards) {
    const card = document.createElement('div');
    card.className = 'card consistency';
    card.append(document.createTextNode(label));
    const figure = document.createElement('b');
    figure.textContent = value;
    card.append(figure);
    $('cards').append(card);
  }
}
new MutationObserver(showMonthlyConsistency).observe($('status'), {childList: true});
showMonthlyConsistency();
