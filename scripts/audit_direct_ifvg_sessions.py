"""Preserve cross-stream closure evidence without retroactive trade exclusions."""

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from run_stop_architecture_search import load_context

from indicators.domain import json_safe
from indicators.research_search import financing_points
from indicators.storage import Store

OUT = Path("reports/nas100/direct-ifvg-economics")


def main():
    source, _, _, _, series, _ = load_context()
    prior = Path("reports/nas100/direct-ifvg-risk-architecture")
    trades = json.loads((prior / "shortlist_trades.json").read_text(encoding="utf-8"))
    identity = "6f06cc15ee1fab5df9bd82e9"
    chosen = [
        t
        for t in trades
        if t["candidate_id"] == identity
        and t["cost_scenario"] == "stress"
        and t["outcome_uncertain"]
    ]
    ny = ZoneInfo("America/New_York")
    with Store("data/processed/nas100-five-year.sqlite") as store:
        streams = {
            (s, tf): store.load_candles(s, tf) for s in ["NAS100", "SP500"] for tf in ["M5", "H1"]
        }
    cases = []
    for trade in chosen:
        entry, exit_time = map(datetime.fromisoformat, [trade["entry_time"], trade["exit_time"]])
        deadline = entry.astimezone(ny).replace(hour=16, minute=0).astimezone(UTC)
        gaps = []
        for (symbol, timeframe), bars in streams.items():
            for left, right in zip(bars, bars[1:], strict=False):
                if left.close_time < right.open_time and entry <= right.open_time <= exit_time:
                    gaps.append(
                        dict(
                            symbol=symbol,
                            timeframe=timeframe,
                            left_close=left.close_time,
                            next_open=right.open_time,
                            left_close_ny=left.close_time.astimezone(ny),
                            next_open_ny=right.open_time.astimezone(ny),
                        )
                    )
        i = series.by_close[entry]
        cases.append(
            dict(
                setup_id=trade["setup_id"],
                entry_time=entry,
                exit_time=exit_time,
                net_r=trade["net_r"],
                financing_money=trade["financing_money"],
                declared_flat16_deadline=deadline,
                expected_same_day_financing_reserve_points=financing_points(
                    entry, deadline, trade["direction"], source["swap"]
                ),
                prior72_unresolved_count=int(series.unresolved[i - 71 : i + 1].sum()),
                observed_stream_gaps=gaps,
                broker_historical_schedule_verified=False,
            )
        )
    doc = dict(
        source_hash=source["source_hash"],
        candidate_id=identity,
        cost_scenario="stress",
        implementation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        uncertain_trades=len(cases),
        observed_cases=cases,
        usage="Diagnostic only; no retrospective date exclusion or calendar changes",
        limitation="Synchronized source closures are not proof of exact historical CFD hours",
    )
    OUT.mkdir(exist_ok=True)
    (OUT / "source_session_review.json").write_text(
        json.dumps(json_safe(doc), indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8"
    )
    print("DIRECT_SESSION_REVIEW", len(cases), sum(len(c["observed_stream_gaps"]) for c in cases))


if __name__ == "__main__":
    main()
