"""Account entry frequency on observed NAS100 cash sessions, including zero days."""

import hashlib
import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from indicators.domain import json_safe
from indicators.storage import Store

NY = ZoneInfo("America/New_York")


def frequency(trades, days):
    if not days or len(days) != len(set(days)):
        raise ValueError("unique nonempty observed market days required")
    counts = dict.fromkeys(days, 0)
    for trade in trades:
        stamp = trade["entry_time"]
        stamp = datetime.fromisoformat(stamp) if isinstance(stamp, str) else stamp
        if stamp.tzinfo is None:
            raise ValueError("timezone-aware entry required")
        day = stamp.astimezone(NY).date().isoformat()
        if day not in counts:
            raise ValueError("trade entry outside observed market sessions")
        counts[day] += 1
    average = len(trades) / len(days)
    zeros = sum(v == 0 for v in counts.values())
    return dict(
        trades=len(trades),
        observed_market_days=len(days),
        average_trades_per_market_day=average,
        within_target_1_to2_per_day=1 <= average <= 2,
        zero_trade_days=zeros,
        zero_trade_day_fraction=zeros / len(days),
        fraction_days_1_to2_trades=sum(1 <= v <= 2 for v in counts.values()) / len(days),
        daily_count_histogram=dict(sorted(Counter(counts.values()).items())),
        daily_counts=counts,
    )


def market_days(bars, start, end):
    return sorted(
        {
            b.open_time.astimezone(NY).date().isoformat()
            for b in bars
            if start <= b.open_time < end
            and b.open_time.astimezone(NY).weekday() < 5
            and (9, 30)
            <= (b.open_time.astimezone(NY).hour, b.open_time.astimezone(NY).minute)
            < (16, 0)
        }
    )


def main():
    start = datetime(2021, 10, 6, 17, 20, tzinfo=UTC)
    end = datetime(2026, 10, 6, 17, 20, tzinfo=UTC)
    cache = Path("data/processed/nas100-five-year.sqlite")
    with Store(cache) as store:
        bars = store.load_candles("NAS100", "M5")
    days = market_days(bars, start, end)
    out = Path("reports/nas100/daytrade-frequency")
    out.mkdir(exist_ok=True)

    def write(name, value):
        (out / name).write_text(
            json.dumps(json_safe(value), indent=2, ensure_ascii=False), encoding="utf-8"
        )

    folders = [
        Path("reports/nas100", name)
        for name in ["component-selection", "signal-architecture"]
        if Path("reports/nas100", name, "shortlist_trades.json").exists()
    ]
    declaration = dict(
        declared_at=datetime.now(UTC),
        start=start,
        end=end,
        market_days=days,
        source_hash=hashlib.sha256(cache.read_bytes()).hexdigest(),
        implementation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        minimum_average_trades_per_market_day=1,
        maximum_average_trades_per_market_day=2,
        zero_trade_days_allowed=True,
        average_target=True,
        folders=[p.as_posix() for p in folders],
        limitations=[
            "Observed cash-session dates, not verified holiday calendar",
            "Any cash-session bar marks a date open; incomplete dates not dropped",
            "NY entry date counts trades; zero-trade dates included",
            "Research start/end NYdates are partial; shown separately; target applies full period",
            "Skipped overlaps/margin/execution are not accepted trades",
            "Uncertain account paths remain diagnostic and ineligible",
        ],
    )
    write("declaration.json", declaration)
    boards, detailed = [], []
    for folder in folders:
        board = json.loads((folder / "scoreboard.json").read_text())
        if (folder / "controls.json").exists():
            board += json.loads((folder / "controls.json").read_text())
        for row in board:
            account = row["stress"]
            average = account["trade_count"] / len(days)
            boards.append(
                dict(
                    study=folder.name,
                    candidate_id=row["candidate_id"],
                    config=row["config"],
                    stress_trade_count=account["trade_count"],
                    average_trades_per_market_day=average,
                    within_target_1_to2_per_day=1 <= average <= 2,
                    monthly_goal=account["monthly_goal"],
                    old_account_gate=account["acceptance"],
                    complete_historical_requirements=(
                        1 <= average <= 2
                        and account["monthly_goal"]["passed"]
                        and account["acceptance"]["passed"]
                    ),
                )
            )
        ts = json.loads((folder / "shortlist_trades.json").read_text())
        for identity in dict.fromkeys(t["candidate_id"] for t in ts):
            account = [
                t for t in ts if t["candidate_id"] == identity and t["cost_scenario"] == "stress"
            ]
            detail = frequency(account, days)
            full_days = [
                d
                for d in days
                if d
                not in [
                    start.astimezone(NY).date().isoformat(),
                    end.astimezone(NY).date().isoformat(),
                ]
            ]
            full_ts = [
                t
                for t in account
                if datetime.fromisoformat(t["entry_time"]).astimezone(NY).date().isoformat()
                in full_days
            ]
            detail["excluding_two_boundary_dates_average"] = len(full_ts) / len(full_days)
            detailed.append(dict(study=folder.name, candidate_id=identity) | detail)
    write("scoreboard_overlay.json", boards)
    write("shortlist_daily_counts.json", detailed)
    write(
        "summary.json",
        dict(
            observed_market_days=len(days),
            min_required_trades=len(days),
            upper_target_trades=2 * len(days),
            evaluated_configs=len(boards),
            frequency_passers=sum(r["within_target_1_to2_per_day"] for r in boards),
            full_historical_requirement_passers=sum(
                r["complete_historical_requirements"] for r in boards
            ),
        ),
    )
    print(
        "DAYTRADE_FREQUENCY",
        len(days),
        len(boards),
        sum(r["within_target_1_to2_per_day"] for r in boards),
        json.dumps([{k: v for k, v in r.items() if k != "daily_counts"} for r in detailed[:2]]),
        flush=True,
    )


if __name__ == "__main__":
    main()
