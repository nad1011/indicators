"""Paired retrospective guard stress, preserving within-block signal day gaps."""

import hashlib
import json
import pickle
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

from indicators.account_guard import AccountGuard, GuardRule
from indicators.domain import SymbolSpec, json_safe
from indicators.research import Costs
from indicators.research_search import (
    Candidate,
    CandleSeries,
    ExitRule,
    acceptance,
    build_episode,
    matches,
    retarget,
    simulate_episodes,
)
from indicators.storage import Store


def main():
    cache = Path("data/processed/nas100-five-year.sqlite")
    out = Path("reports/nas100/account-guards")
    start = datetime(2021, 10, 6, 17, 20, tzinfo=UTC)
    end = datetime(2026, 10, 6, 17, 20, tzinfo=UTC)
    source_hash = hashlib.sha256(cache.read_bytes()).hexdigest()
    signal_hash = hashlib.sha256(
        b"".join(
            Path("src/indicators", f).read_bytes()
            for f in [
                "strategy_core.py",
                "scoring.py",
                "sessions.py",
                "calendar.py",
                "research.py",
                "domain.py",
            ]
        )
    ).hexdigest()
    cached = pickle.loads(cache.with_suffix(".search-setups.pkl").read_bytes())
    assert cached["key"] == source_hash + signal_hash
    signals = [s for s in cached["families"]["sweep_mss_ifvg"] if start <= s.inversion_time < end]
    with Store(cache) as store:
        series = CandleSeries(store.load_candles("NAS100", "M5"))
        spec = SymbolSpec(**store.metadata("NAS100"))
    cost = Costs("stress", 2, 1, use_historical_spread=True)
    rule = ExitRule(
        hours=24,
        flat_hour=16,
        breakeven_r=0.5,
        trail_mode="bars",
        trail_activation_r=1,
        trail_lookback=7,
        trail_distance=0.05,
    )
    # Fixed comparisons declared before path simulation. They include methods that
    # may lose historical sample/return acceptance; none is silently promoted.
    designs = [
        ("baseline65", 65, GuardRule()),
        ("streak2_72h65", 65, GuardRule(losing_streak=2, cooldown_hours=72)),
        ("streak2_336h65", 65, GuardRule(losing_streak=2, cooldown_hours=336)),
        ("period_caps65", 65, GuardRule(daily_loss_pct=1, weekly_loss_pct=2, monthly_loss_pct=3)),
        ("streak2_72h63", 63, GuardRule(losing_streak=2, cooldown_hours=72)),
    ]
    trials = 2000
    block = 10
    seed = 71026
    declaration = dict(
        trials=trials,
        block_length=block,
        seed=seed,
        source_hash=source_hash,
        implementation_hash=hashlib.sha256(
            b"".join(p.read_bytes() for p in sorted(Path("src/indicators").glob("*.py")))
            + Path(__file__).read_bytes()
        ).hexdigest(),
        designs=[dict(name=n, threshold=t, guard=asdict(g)) for n, t, g in designs],
        target_r=5,
        exit_rule=asdict(rule),
        risk_fraction=0.01,
        retrospective=True,
        independently_validated=False,
        limitation=(
            "Resampled candidate opportunity blocks preserve each source adjacent NY day gap "
            "and each entry clock time. Block boundaries can add a day to keep ordering; "
            "weekdays/calendar phase, opportunity arrivals and historical prices/costs "
            "are hypothetical. Not forecast probabilities or independent validation."
        ),
    )

    def write(name, value):
        (out / name).write_text(
            json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
            encoding="utf-8",
        )

    write("bootstrap_space.json", declaration)
    metrics = {n: dict(returns=[], dd=[], trades=[], blocked=[]) for n, _, _ in designs}
    observed = {}
    ny = ZoneInfo("America/New_York")
    for threshold in [65, 63]:
        candidate = Candidate(threshold=threshold, session="NY_cash", h1="aligned", smt="no_bonus")
        eps = [
            ep
            for s in signals
            if matches(s, candidate)
            and (ep := build_episode(retarget(s, 5, spec), series, spec, cost, rule))
            and ep["deadline"] < end
        ]
        chosen = [(name, guard) for name, t, guard in designs if t == threshold]
        for name, guard in chosen:
            result = simulate_episodes(
                eps,
                spec,
                start=start,
                end=end,
                margin_rate=0.04,
                account_guard=AccountGuard(guard),
                keep_trades=False,
            )
            result.pop("guard_rejections")
            observed[name] = result | dict(
                acceptance=acceptance(result, 160, require_positive_r=True)
            )
        n = len(eps)
        rng = np.random.default_rng(seed)
        begins = rng.integers(0, n, size=(trials, (n + block - 1) // block))
        indices = ((begins[..., None] + np.arange(block)) % n).reshape(trials, -1)[:, :n]
        source_times = [ep["entry_time"].astimezone(ny) for ep in eps]
        gaps = [(source_times[k].date() - source_times[k - 1].date()).days for k in range(1, n)]
        first_gap = int(np.median([g for g in gaps if g > 0]))
        gaps = [first_gap, *gaps]
        for trial, sample in enumerate(indices, 1):
            path = []
            previous = None
            for k in sample:
                index = int(k)
                ep = eps[index]
                clock = source_times[index]
                day = (
                    source_times[0].date()
                    if previous is None
                    else previous.date() + timedelta(days=gaps[index])
                )
                entry = datetime.combine(day, clock.time().replace(tzinfo=None), ny)
                if previous is not None and entry < previous:
                    entry += timedelta(days=1)
                previous = entry
                entry = entry.astimezone(UTC)
                path.append(
                    ep
                    | dict(
                        entry_time=entry,
                        exit_time=entry + (ep["exit_time"] - ep["entry_time"]),
                        deadline=entry + (ep["deadline"] - ep["entry_time"]),
                    )
                )
            for name, guard in chosen:
                result = simulate_episodes(
                    path,
                    spec,
                    margin_rate=0.04,
                    keep_trades=False,
                    account_guard=AccountGuard(guard),
                )
                stats = metrics[name]
                stats["returns"].append(result["return_pct"])
                stats["dd"].append(result["max_equity_drawdown_pct_upper"])
                stats["trades"].append(result["trade_count"])
                stats["blocked"].append(result["skipped_guard"])
            if trial % 400 == 0:
                print("GUARD_BOOT", threshold, trial, trials, flush=True)
    summary = {}
    for name, threshold, guard in designs:
        values = metrics[name]
        summary[name] = dict(
            threshold=threshold,
            guard=asdict(guard),
            observed=observed[name],
            drawdown_quantiles_pct={
                str(q): float(np.quantile(values["dd"], q)) for q in [0.5, 0.9, 0.95, 0.99]
            },
            return_quantiles_pct={
                str(q): float(np.quantile(values["returns"], q)) for q in [0.05, 0.5, 0.95]
            },
            fraction_paths_above10pct=float(np.mean(np.asarray(values["dd"]) > 10)),
            median_trades=float(np.median(values["trades"])),
            median_blocked=float(np.median(values["blocked"])),
        )
    write("bootstrap_results.json", declaration | dict(results=summary))
    print(
        "GUARD_BOOT_COMPLETE",
        json.dumps(
            {
                n: dict(
                    dd95=r["drawdown_quantiles_pct"]["0.95"],
                    exceed10=r["fraction_paths_above10pct"],
                    median_trades=r["median_trades"],
                )
                for n, r in summary.items()
            }
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
