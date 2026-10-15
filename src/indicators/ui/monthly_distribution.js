// Supplement the existing journal with complete-month distribution metrics.
function showMonthlyDistribution() {
  if (!active || active.summary.median_monthly_r == null || $('cards').querySelector('.distribution')) return;
  const q = active.summary;
  const cards = [
    ['R trung vị/tháng', signed(q.median_monthly_r)],
    ['Tháng có lãi', `${q.positive_full_months}/${q.full_months}`],
    ['Tháng trên 6R', `${q.full_months_above_six_r}/${q.full_months}`],
  ];
  for (const [label, value] of cards) {
    const card = document.createElement('div');
    card.className = 'card distribution';
    card.append(document.createTextNode(label));
    const figure = document.createElement('b');
    figure.textContent = value;
    card.append(figure);
    $('cards').append(card);
  }
}
new MutationObserver(showMonthlyDistribution).observe($('status'), {childList: true});
showMonthlyDistribution();
