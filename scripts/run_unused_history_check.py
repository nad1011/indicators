"""Evaluate the frozen candidate on previously unused, resolution-audited MT5 bars."""

import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np

from indicators.domain import StrategyConfig, SymbolSpec, json_safe
from indicators.market_data import MT5Reader
from indicators.research import Costs
from indicators.research_search import (
    Candidate,
    CandleSeries,
    ExitRule,
    acceptance,
    build_episode,
    coverage_gate,
    matches,
    retarget,
    simulate_episodes,
)
from indicators.storage import Store
from indicators.strategy_core import replay


def main():
    out = Path("reports/nas100/unused-history-check")
    out.mkdir(exist_ok=True)
    frozen_bytes = Path("config/nas100-adaptive-forward-candidate.json").read_bytes()
    frozen = json.loads(frozen_bytes)
    start = datetime(2021, 7, 8, tzinfo=UTC)
    end = datetime(2021, 9, 6, tzinfo=UTC)
    warmup = datetime(2021, 6, 8, tzinfo=UTC)
    cache = Path("data/processed/nas100-unused-2021.sqlite")

    def write(name, value):
        (out / name).write_text(
            json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
            encoding="utf-8",
        )

    declaration = dict(
        declared_at=datetime.now(UTC),
        candidate_id=frozen["candidate_id"],
        frozen_config=frozen,
        frozen_config_sha256=hashlib.sha256(frozen_bytes).hexdigest(),
        start=start,
        requested_end=end,
        end=end,
        warmup=warmup,
        risk_fraction=0.01,
        maximum_drawdown_pct=10,
        minimum_trades=30,
        no_parameter_search=True,
        implementation_hash=hashlib.sha256(
            b"".join(p.read_bytes() for p in sorted(Path("src/indicators").glob("*.py")))
            + Path(__file__).read_bytes()
        ).hexdigest(),
        limitation=(
            "Previously unused earlier-period retrospective falsification check, not "
            "future validation or historically causal deployment. Current symbol economics "
            "are a proxy. M5 bar cadence is checked weekly; gaps remain disclosed."
        ),
    )
    write("declaration.json", declaration)
    required = [("NAS100", "M5"), ("NAS100", "H1"), ("SP500", "M5"), ("SP500", "H1")]
    if not cache.exists():
        with (
            MT5Reader(
                path=r"C:\Program Files\Five Percent Online MetaTrader 5\terminal64.exe"
            ) as reader,
            Store(cache) as store,
        ):
            for symbol in ["NAS100", "SP500"]:
                store.save_metadata(reader.metadata(symbol))
            for symbol, timeframe in required:
                bars = reader.history(symbol, timeframe, warmup, end)
                store.upsert_candles(bars)
                print("ACQUIRED", symbol, timeframe, len(bars), flush=True)
    with Store(cache) as store:
        streams = [store.load_candles(s, tf) for s, tf in required]
        spec = SymbolSpec(**store.metadata("NAS100"))
    # Align a weekend cutoff to the common final closed bar before any replay.
    # This is a coverage-only adjustment and does not inspect signal outcomes.
    end = min(end, *(bars[-1].close_time for bars in streams))
    declaration["end"] = end
    declaration["boundary_rule"] = "Common final closed bar, chosen before signal replay"
    declaration["source_hash"] = hashlib.sha256(cache.read_bytes()).hexdigest()
    write("declaration.json", declaration)
    quality = coverage_gate(
        {f"{s}_{tf}": bars for (s, tf), bars in zip(required, streams, strict=True)}, start, end
    )
    resolution = []
    for (symbol, timeframe), bars in zip(required, streams, strict=True):
        if timeframe != "M5":
            continue
        cursor = warmup
        while cursor < end:
            sample = [b for b in bars if cursor <= b.open_time < cursor + timedelta(days=7)]
            deltas = np.array(
                [
                    (b.open_time - a.open_time).total_seconds()
                    for a, b in zip(sample, sample[1:], strict=False)
                ]
            )
            within_hour = deltas[deltas <= 3600]
            good = len(sample) >= 200 and len(within_hour) > 0
            fraction = float(np.mean(within_hour == 300)) if len(within_hour) else None
            passed = good and fraction >= 0.98
            resolution.append(
                dict(
                    symbol=symbol,
                    week_start=cursor,
                    count=len(sample),
                    within_hour_five_minute_fraction=fraction,
                    passed=passed,
                )
            )
            if not passed:
                quality["reasons"].append(f"{symbol}_coarse_or_sparse_M5_{cursor.date()}")
            cursor += timedelta(days=7)
    quality["resolution_audit"] = resolution
    quality["passed"] = not quality["reasons"]
    write("data_quality.json", quality)
    if not quality["passed"]:
        raise ValueError(quality["reasons"])
    signals = replay(*streams, StrategyConfig(threshold=0), spec)
    config = frozen["config"]
    candidate = Candidate(**config["filter"])
    exit_rule = ExitRule(**config["exit_rule"])
    members = [s for s in signals if start <= s.inversion_time < end and matches(s, candidate)]
    write("setups.json", members)
    series = CandleSeries(streams[0])
    results = {}
    trades = []
    for cost in [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
    ]:
        episodes = [
            ep
            for s in members
            if (
                ep := build_episode(
                    retarget(s, config["target_r"], spec), series, spec, cost, exit_rule
                )
            )
        ]
        assert all(ep["financing_points"] == 0 for ep in episodes)
        result = simulate_episodes(episodes, spec, start=start, end=end, margin_rate=0.04)
        trades.extend(result.pop("trades"))
        result["acceptance"] = acceptance(result, 30, require_positive_r=True)
        results[cost.name] = result
    write("trades.json", trades)
    write("results.json", dict(candidate_id=frozen["candidate_id"], results=results))
    print("UNUSED_CHECK_COMPLETE", json.dumps(results), flush=True)


if __name__ == "__main__":
    main()
