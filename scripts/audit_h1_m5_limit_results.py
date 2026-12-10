"""Author arithmetic/causality audit independent of episode selection helpers."""

import gzip
import hashlib
import json
import math
from bisect import bisect_right
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path

from run_h1_m5_capacity import load, write
from run_h1_m5_daily_three_search import restore

from indicators.h1_m5_capacity import NY

OUT = Path("reports/nas100/h1-m5-pullback-entry")


def main():
    declaration = restore(json.loads((OUT / "declaration.json").read_text(encoding="utf-8")))
    board = json.loads((OUT / "scoreboard.json").read_text(encoding="utf-8"))
    with gzip.open(declaration["annotation_source"], "rt", encoding="utf-8") as stream:
        source = restore(json.load(stream))
    contexts = source["context_events"]
    times = [e["observed_at"] for e in contexts]
    m5, _, spec = load(Path("data/processed/nas100-five-year.sqlite"))
    bars = {b.open_time: b for b in m5}
    checks, filled_total, updates_total = [], 0, 0
    artifact_hashes = {}
    for row in board["rows"]:
        path = OUT / f"{row['id']}.json.gz"
        artifact_hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            artifact = restore(json.load(stream))
        eps = artifact["episodes"]
        assert Counter(e["status"] for e in eps) == row["status_counts"]
        filled = [
            e
            for e in eps
            if e["status"] == "filled"
            and declaration["start"] <= e["entry_time"] < declaration["end"]
            and e["entry_time"].astimezone(NY).date().isoformat() in declaration["observed_dates"]
        ]
        selected, seen = [], set()
        for ep in sorted(
            filled,
            key=lambda e: (e["entry_time"], not e["entry_at_open"], e["placed_at"], e["setup_id"]),
        ):
            if ep["entry_time"] not in seen:
                selected.append(ep)
                seen.add(ep["entry_time"])
        assert artifact["selected_ids"] == [e["setup_id"] for e in selected]
        assert set(artifact["suppressed_fill_ids"]) == (
            {e["setup_id"] for e in filled} - set(artifact["selected_ids"])
        )
        daily = dict.fromkeys(declaration["observed_dates"], 0)
        closed = [e for e in selected if e["exit_time"] is not None]
        rs = [e["pnl_points"] / e["budget_points"] for e in closed]
        for ep in selected:
            daily[ep["entry_time"].astimezone(NY).date().isoformat()] += 1
        assert daily == row["daily_opportunity_counts"]
        assert len(selected) == row["shadow_entries"]
        assert len(closed) == row["closed_episodes"]
        assert len(selected) - len(closed) == row["unresolved_open_episodes"]
        assert math.isclose(sum(rs), row["total_shadow_r"], abs_tol=1e-9)
        assert math.isclose(sum(rs) / len(rs), row["mean_net_r"], abs_tol=1e-12)
        assert row["deficient_days"] == {d: n for d, n in daily.items() if n < 3}
        assert row["fraction_days_at_least_three"] == sum(n >= 3 for n in daily.values()) / len(
            daily
        )
        assert row["entry_target_ambiguous_episodes"] == sum(
            e["entry_target_order_ambiguous"] for e in selected
        )
        for ep in filled:
            filled_total += 1
            bar, sign, costs = bars[ep["entry_time"]], ep["sign"], ep["costs"]
            assert sign == (1 if ep["setup"]["direction"] == "long" else -1)
            assert ep["placed_at"] == ep["setup"]["inversion_time"] <= ep["entry_time"]
            assert ep["stop_region"]["known_at"] <= ep["placed_at"]
            context = contexts[bisect_right(times, bar.open_time) - 1]
            assert context["observed_at"] <= bar.open_time
            assert context["direction"] == ep["setup"]["direction"]
            assert (
                timedelta(0) <= bar.open_time - context["structure_known_at"] <= timedelta(hours=24)
            )
            assert ep["entry_order_type"] == "market_on_touch"
            spread = costs["spread_points"] + bar.spread * spec.point
            opening_quote = bar.open + (spread if sign == 1 else 0)
            quote = opening_quote if ep["entry_at_open"] else ep["limit_price"]
            assert math.isclose(quote + sign * costs["slippage_points"], ep["entry_price"])
            assert ep["entry_at_open"] == (sign * (opening_quote - ep["limit_price"]) <= 0)
            assert ep["entry_interval_end"] == (
                bar.open_time if ep["entry_at_open"] else bar.close_time
            )
            assert ep["initial_gross_rr"] > 2 and not ep["partial_fills"]
            assert math.isclose(
                ep["budget_points"],
                ep["gross_risk_points"]
                + costs["slippage_points"]
                + ep["commission_points"]
                + ep["financing_reserve_points"],
            )
            if ep["exit_time"]:
                raw = ep["exit_price"] + sign * costs["slippage_points"]
                pnl = (
                    sign * (raw - ep["entry_price"])
                    - costs["slippage_points"]
                    - ep["commission_points"]
                    - ep["financing_points"]
                )
                assert math.isclose(pnl, ep["pnl_points"], abs_tol=1e-9)
                assert ep["exit_reason"] in (
                    "stop_loss",
                    "gap_stop_loss",
                    "take_profit",
                    "breakeven_stop",
                    "gap_breakeven_stop",
                )
            if ep["entry_target_order_ambiguous"]:
                assert ep["uncertain"] and not ep["path"][0]["exit"]
            for update in ep["management_updates"]:
                updates_total += 1
                assert update["armed_at"] >= bar.close_time
                assert update["kind"] == "breakeven_stop"
                assert update["evidence"]["be_allowed"]
                assert (
                    update["evidence"]["liquidity_rejection"] or update["evidence"]["fvg_pullback"]
                )
        assert not row["funded_result_claim"]
        checks.append(dict(id=row["id"], selected=len(selected), closed=len(closed)))
    hashes = declaration["implementation_sha256"]
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items())
    assert (
        hashlib.sha256(Path(declaration["annotation_source"]).read_bytes()).hexdigest()
        == declaration["annotation_sha256"]
    )
    write(
        OUT / "arithmetic_audit.json",
        dict(
            status="PASS",
            completed_at=datetime.now(UTC),
            paths=len(checks),
            checks=checks,
            filled_episodes_checked=filled_total,
            be_updates_checked=updates_total,
            source_unchanged=True,
            implementation_unchanged=True,
            artifact_sha256=artifact_hashes,
            audit_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            limitation="Author arithmetic and causal checks; not independent or holdout validation",
        ),
    )
    print(
        f"PULLBACK_AUDIT_PASS {len(checks)} paths, {filled_total} fills, {updates_total} BE updates"
    )


if __name__ == "__main__":
    main()
