# Direct IFVG stop and exit architecture

User goal: average 1–2 accepted trades/observed market day, zero days allowed;
minimum 3R net/month, desired 5R; 1% cost-budgeted risk; floating DD ≤10%.
Research remains autonomous. No GPT-6 Astra reviews, orders or production Pine edits.

The direct IFVG study restored sufficient opportunities. Its best stress-R
account yields 3.096R/month and 1.1075 trades/day but DD 24.446%, with thin recent
years and strong cost sensitivity. Repeatedly widening sessions alone failed.

Hypothesis: stop distances tied to closed volatility, with shorter profit targets
or later breakeven, reduce cost per R and repeated stop-outs while retaining
enough direct IFVG opportunities for daytrade. Wider stops use smaller lots;
account risk remains 1%, rather than reducing risk to meet drawdown.

Alternatives: account cooldowns can lower drawdown but often lose frequency;
temporal quality models add prediction/selection complexity. Test stop/exit
architecture first on the now-audited direct IFVG branch. This adaptation still
does not establish exact Pine/feed/position-lifecycle parity.

Use unchanged audited annotations and closed-body filters none/body≥0.5/body≥1
ATR. Two windows NYcash09:30–16 and06–16, H1any. Seven stops: structural×1/1.5/2,
closed ATR×0.75/1/1.5/2. Ten exit policies:

- TP2/TP3 without BE.
- TP2/TP3 with cost-covered BE after closed +0.5R or +1R.
- TP5 with BE0.5 and bar trailing after +1R, lookback3 or7.
- TP3 with BE0.5, maximum1h or2h.

3×2×7×10=420 configurations, plus two original-stop/body≥1/TP5bar7/H1any
cash/extended fingerprint controls reproduced from the prior study.
Both costs historical spread and stress +2spread/+1slippage per fill; commission0.
One position, next-open entry, 1% cost budget, lot rounded down, margin4% proxy,
flat16NY, full 60-month source and 1,293 observed market days including zeros.

Declare hashes/configs before outcomes. Check prior metadata hashes and every
source annotation/feature. Export every membership/execution reason and all
accounts. Full combined frequency/monthly/account gates at both costs;
stability on all old account passers. Freeze combined promising paths before
extra-cost/delay/opportunity-block stress. No extra bootstrap for failed goals.
All history reused, not fresh validation. Do not erase uncertain trades or change
calendar retrospectively. No promotion until full evidence meets all constraints.
