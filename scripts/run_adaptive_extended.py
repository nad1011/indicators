import hashlib
import itertools
import json
import pickle
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from indicators.domain import SymbolSpec, canonical_json, json_safe, stable_id
from indicators.r_stability import measure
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

start = datetime(2021, 10, 6, 17, 20, tzinfo=UTC)
end = datetime(2026, 10, 6, 17, 20, tzinfo=UTC)
out = Path("reports/nas100/adaptive-extended")
out.mkdir(exist_ok=True)


def write(name, value):
    (out / name).write_text(
        json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )


with Store(Path("data/processed/nas100-five-year.sqlite")) as store:
    data = store.load_candles("NAS100", "M5")
    spec = SymbolSpec(**store.metadata("NAS100"))
series = CandleSeries(data)
cache = Path("data/processed/nas100-five-year.sqlite")
source_hash = hashlib.sha256(cache.read_bytes()).hexdigest()
cached = pickle.loads(cache.with_suffix(".search-setups.pkl").read_bytes())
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
assert cached["key"] == source_hash + signal_hash
assert json.loads(Path("reports/nas100/adaptive-exits-reviewed/data_quality.json").read_text())[
    "passed"
]
assert (
    json.loads(Path("reports/nas100/adaptive-exits-reviewed/search_space.json").read_text())[
        "source_hash"
    ]
    == source_hash
)
signals = cached["families"]["sweep_mss_ifvg"]
signals = [s for s in signals if start <= s.inversion_time < end]
snapshot = json.loads(Path("data/processed/nas100-five-year.acquisition.json").read_text())[
    "swap_snapshot"
]
swap = dict(
    long=max(0, -snapshot["swap_long"] * spec.point),
    short=max(0, -snapshot["swap_short"] * spec.point),
    triple_weekday=(snapshot["swap_rollover3days"] + 6) % 7,
)
costs = [
    Costs("historical_spread", use_historical_spread=True),
    Costs("stress", 2, 1, use_historical_spread=True),
]
filters = [
    Candidate(threshold=t, session="NY_cash", h1="aligned", smt="no_bonus")
    for t in [62, 63, 64, 65]
]
members = [{s.setup_id for s in signals if matches(s, c)} for c in filters]
selected = [s for s in signals if s.setup_id in set.union(*members)]
grid = list(
    itertools.product([4, 5, 6], [4, 5, 6, 7], [0.5, 0.75, 1], [0.05, 0.1, 0.2], [1, 1.5, 2])
)
write(
    "search_space.json",
    dict(
        retrospective=True,
        source_hash=source_hash,
        implementation_hash=hashlib.sha256(
            b"".join(p.read_bytes() for p in sorted(Path("src/indicators").glob("*.py")))
            + Path(__file__).read_bytes()
        ).hexdigest(),
        count=len(grid) * len(filters),
        targets=[4, 5, 6],
        lookbacks=[4, 5, 6, 7],
        breakeven=[0.5, 0.75, 1],
        buffer=[0.05, 0.1, 0.2],
        activation=[1, 1.5, 2],
        thresholds=[62, 63, 64, 65],
        risk_fraction=0.01,
        max_drawdown_pct=10,
        start=start,
        end=end,
        limitation=(
            "Adaptive neighborhood designed after seeing five-year results; "
            "no untouched validation."
        ),
    ),
)
board = []
for n, (target, lookback, be, buffer, activation) in enumerate(grid, 1):
    rule = ExitRule(
        hours=24,
        flat_hour=16,
        breakeven_r=be,
        trail_mode="bars",
        trail_activation_r=activation,
        trail_lookback=lookback,
        trail_distance=buffer,
    )
    episodes = {
        cost.name: [
            ep
            for s in selected
            if (ep := build_episode(retarget(s, target, spec), series, spec, cost, rule, swap))
        ]
        for cost in costs
    }
    for c, ids in zip(filters, members, strict=True):
        conf = dict(
            filter=asdict(c), target_r=target, exit_rule=asdict(rule), profile="extended_bar_trail"
        )
        r = dict(candidate_id=stable_id("adaptive-extended-v1", canonical_json(conf)), config=conf)
        for cost in costs:
            r[cost.name] = simulate_episodes(
                [ep for ep in episodes[cost.name] if ep["setup"].setup_id in ids],
                spec,
                start=start,
                end=end,
                margin_rate=0.04,
                keep_trades=False,
            )
        r["historical_passed"] = all(
            acceptance(r[c.name], 160, require_positive_r=True)["passed"] for c in costs
        )
        board.append(r)
    if n % 20 == 0:
        print("EXTENDED", n, len(grid), len(board), flush=True)
write("scoreboard.json", board)
eligible = sorted(
    [r for r in board if r["historical_passed"]], key=lambda r: r["stress"]["total_r"], reverse=True
)
write("eligible.json", eligible)
# Calculate stability only on the top100 distinct observed execution paths.
seen = set()
audited = []
for r in eligible:
    sig = r["stress"]["execution_signature"]
    if sig in seen:
        continue
    seen.add(sig)
    conf = r["config"]
    candidate = Candidate(**conf["filter"])
    rule = ExitRule(**conf["exit_rule"])
    for cost in costs:
        eps = [
            ep
            for s in selected
            if matches(s, candidate)
            and (
                ep := build_episode(
                    retarget(s, conf["target_r"], spec), series, spec, cost, rule, swap
                )
            )
        ]
        result = simulate_episodes(eps, spec, start=start, end=end, margin_rate=0.04)
        assert result["execution_signature"] == r[cost.name]["execution_signature"]
        r[cost.name]["stability"] = measure(result["trades"], start, end)
    audited.append(r)
    if len(audited) >= 100:
        break
write("top100_stability.json", audited)
print(
    "EXTENDED_COMPLETE", len(board), "eligible", len(eligible), "audited", len(audited), flush=True
)
