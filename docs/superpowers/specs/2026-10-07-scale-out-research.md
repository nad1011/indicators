# Causal scale-out research

Authorized continuation: evaluate additional management methods at cost-reserved
1% risk per account trade and historical floating drawdown <=10%. Existing base,
entries and stop update logic remain the basis of each experiment.

One partial exit triggers only after a completed M5 close exceeds a declared
multiple of initial entry-to-stop price risk. Fill at the following open with
adverse exit slippage, proportional commission and financing for closed volume.
Existing gap/stop/target or whole-position open exits take priority. Partial lot
volume rounds down to broker steps; both legs must meet minimum volume or the
partial is skipped. Never arm or execute the partial on an earlier intrabar high.

Calculate floating equity as realized partial proceeds plus liquidation value
of remaining lots, with conservative OHLC peak/trough bounds. Keep original
initial cost-reserved risk as the R denominator and retain one position until
its final exit. Export partial fill time, price, lots and proceeds. A planned
1% stop budget is not a guarantee against adverse gaps.

Evaluate both cost scenarios and disclose sample, selection and historical cost
proxies. All five years have already been inspected: no independent validation
claims, no terminal orders. Review exact lot rounding, adverse next-open gaps,
commission/swap allocation, stop-first ambiguity and full equity conservation.
