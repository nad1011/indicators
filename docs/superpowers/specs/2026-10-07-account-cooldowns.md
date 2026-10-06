# Full-risk account cooldown research

Hypothesis: pausing new entries after clustered realized losses may reduce risk
from persistent adverse conditions without lowering the1% risk on accepted trades.

Optional account guard receives only entryTime and current closed balance.
On record it receives only just-completed exitTime, realized
P/L and resulting balance. Never supply an episode's future outcome to entry gate.
Keep existing open-position management and one-position account sequencing.

Daily, ISO-week and calendar-month periods use America/New_York. Period loss is
realized balance change from the first observed closed balance of that period.
All trade P/L belongs to its exit period. Releasing a halt on a new period resets
that period's realized-loss anchor, never the global equity peak/drawdown.

Loss streak counts consecutive strictly negative money outcomes; nonnegative
results reset it. A configured loss streak arms cooldown from exitTime for the
configured elapsed hours. When a cooldown expires, reset the streak so another
full streak is required before the next pause. Missing guard configuration
preserves existing account behavior. Export every blocked entry with reason/time.

Search grid:streakNone/2/3, cooldown24/72/168/336hours when enabled; monthly
lossNone/2/3/4/5/6%;weeklyNone/2/3/4%;dailyNone/1/2%:648guards ×5score
filters60/62/63/64/65=3,240configs. Same TP5R/BE0.5/bar7/buffer0.05 base.
Both historical and stress costs; initial lot budget remains1% account balance.

>=160trades and positiveR/cash, DD<=10%, no unresolved exposure/reserve breach.
This gate is research, not broker enforcement; a loss already incurred can exceed
period cap and no live ceiling is guaranteed. Full history already seen.
