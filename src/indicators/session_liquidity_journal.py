"""Session entry explanations over the unchanged monetary liquidity journal."""

from indicators.liquidity_trade_journal import cycle_journal as original_cycle_journal
from indicators.session_liquidity import entry_reason


def cycle_journal(result, config, window):
    # The archived liquidity journal reads the same sweep/confirmation shape.
    # Keep every financial field and replace only the source-specific entry text.
    month, public = original_cycle_journal(result, config, window)
    for raw, trade in zip(result["trades"], public, strict=True):
        trade["entry_reason"] = entry_reason(raw["setup"], raw["entry_price"])
    return month, public
