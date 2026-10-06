"""Research entry cooldowns from completed account outcomes; no broker actions."""

from dataclasses import dataclass
from datetime import timedelta
from math import isfinite
from zoneinfo import ZoneInfo

from indicators.domain import utc


@dataclass(frozen=True)
class GuardRule:
    daily_loss_pct: float | None = None
    weekly_loss_pct: float | None = None
    monthly_loss_pct: float | None = None
    losing_streak: int | None = None
    cooldown_hours: float = 24

    def __post_init__(self):
        for value in (self.daily_loss_pct, self.weekly_loss_pct, self.monthly_loss_pct):
            if value is not None and (not isfinite(value) or not 0 < value < 100):
                raise ValueError("period loss threshold must be finite and between zero and100")
        if self.losing_streak is not None and (
            not isinstance(self.losing_streak, int) or self.losing_streak < 1
        ):
            raise ValueError("positive integer streak required")
        if not isfinite(self.cooldown_hours) or self.cooldown_hours <= 0:
            raise ValueError("positive elapsed cooldown hours required")


class AccountGuard:
    def __init__(self, rule):
        self.rule = rule
        self.periods = {}
        self.streak = 0
        self.cooldown_until = None

    def _periods(self, time, balance):
        ny = utc(time).astimezone(ZoneInfo("America/New_York"))
        keys = dict(
            daily=ny.date(),
            weekly=ny.date() - timedelta(days=ny.weekday()),
            monthly=(ny.year, ny.month),
        )
        for name, key in keys.items():
            if name not in self.periods or self.periods[name]["key"] != key:
                self.periods[name] = dict(key=key, anchor=balance)

    def allow(self, entry_time, balance):
        self._periods(entry_time, balance)
        reasons = []
        if self.cooldown_until is not None:
            if utc(entry_time) < self.cooldown_until:
                reasons.append("losing_streak_cooldown")
            else:
                self.cooldown_until = None
                self.streak = 0
        for period in ["daily", "weekly", "monthly"]:
            cap = getattr(self.rule, period + "_loss_pct")
            anchor = self.periods[period]["anchor"]
            if cap is not None and balance <= anchor * (1 - cap / 100) + 1e-9:
                reasons.append(period + "_loss")
        return dict(allowed=not reasons, reasons=reasons, cooldown_until=self.cooldown_until)

    def record(self, exit_time, pnl_money, balance_after):
        self._periods(exit_time, balance_after - pnl_money)
        self.streak = self.streak + 1 if pnl_money < 0 else 0
        if self.rule.losing_streak is not None and self.streak >= self.rule.losing_streak:
            self.cooldown_until = utc(exit_time) + timedelta(hours=self.rule.cooldown_hours)
