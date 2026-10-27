"""Native pure BE vectors evaluated by the unchanged frozen Python reference."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

from az03_mt5.management import be_stop


def management_vectors():
    base = datetime(2026, 1, 6, 3, 25, tzinfo=UTC)
    bars = [
        SimpleNamespace(
            open_time=base + timedelta(minutes=5 * i),
            close_time=base + timedelta(minutes=5 * (i + 1)),
            open=1016.0,
            high=1020.0,
            low=1012.0,
            close=1017.0,
        )
        for i in range(7)
    ]
    bars[-1].open, bars[-1].high, bars[-1].low, bars[-1].close = 1021.0, 1022.0, 1015.0, 1018.0
    variants = []

    def add(
        name,
        side="long",
        earned=True,
        fee=0.013,
        spread=1.0,
        atr=4.0,
        entry=1000.0,
        stop=990.0,
        active=990.0,
        tick=0.01,
        changes=None,
        gap=False,
    ):
        sample = [SimpleNamespace(**vars(b)) for b in bars]
        if side == "short":
            for b in sample:
                b.open, b.high, b.low, b.close = (
                    2000 - b.open,
                    2000 - b.low,
                    2000 - b.high,
                    2000 - b.close,
                )
        if changes:
            for key, value in changes.items():
                setattr(sample[-1], key, value)
        if gap:
            sample[2].open_time += timedelta(seconds=1)
        want, updated = be_stop(
            sample, entry, stop, active, atr, earned, side, tick, fee, closing_spread=spread
        )
        variants.append(
            (name, sample, entry, stop, active, atr, earned, side, tick, fee, spread, want, updated)
        )

    add("long_cost_rounding")
    add("same_bar_earned", earned=False)
    add("one_r_equality", earned=False, changes={"close": 1010.0})
    add("one_r_next_tick", earned=False, changes={"close": 1010.01})
    add("no_sweep", changes={"high": 1020.0})
    add("less_than_tick_sweep", changes={"high": 1020.009})
    add("exact_tick_sweep", changes={"high": 1020.01})
    add("body_equal_quarter_atr", atr=12.0)
    add("body_below_quarter_atr", atr=12.001)
    add("gap", gap=True)
    add("no_improvement", active=1000.02)
    add("short_cost_rounding", side="short", stop=1010.0, active=1010.0)
    add(
        "short_ask_equality",
        side="short",
        earned=False,
        stop=1010.0,
        active=1010.0,
        changes={"close": 989.0},
        spread=1.0,
    )
    add(
        "short_ask_next_tick",
        side="short",
        earned=False,
        stop=1010.0,
        active=1010.0,
        changes={"close": 988.99},
        spread=1.0,
    )
    add("short_bid_distance_kept", side="short", stop=1010.0, active=1010.0, spread=25.0)
    add("long_nondecimal_tick", tick=0.25, fee=0.26)
    add("short_nondecimal_tick", side="short", stop=1010.0, active=1010.0, tick=0.25, fee=0.26)
    lines = [
        "// Frozen be_stop reference outputs; fixture only.",
        "#ifndef AZ03_MANAGEMENT_EXPECTED_VECTORS_MQH",
        "#define AZ03_MANAGEMENT_EXPECTED_VECTORS_MQH",
        "void AZManagementPureVectors()",
        "{",
    ]
    for (
        name,
        sample,
        entry,
        stop,
        active,
        atr,
        earned,
        side,
        tick,
        fee,
        spread,
        want,
        updated,
    ) in variants:
        lines += [
            "   {",
            "      AZBar bars[]; ArrayResize(bars,7); AZPositionState p; "
            "double sl=0; bool earned=false;",
        ]
        for i, b in enumerate(sample):
            lines += [
                f"      bars[{i}].server_open={(int(b.open_time.timestamp()))}; "
                f"bars[{i}].server_close={int(b.close_time.timestamp())};",
                f"      bars[{i}].open={b.open}; bars[{i}].high={b.high}; "
                f"bars[{i}].low={b.low}; bars[{i}].close={b.close};",
            ]
        lines += [
            f'      p.direction="{side}"; p.entry={entry}; p.initial_stop={stop}; '
            f"p.current_stop={active}; p.original_atr={atr};",
            f"      p.original_tick_size={tick}; p.prior_above_one={str(earned).lower()};",
            f"      bool proposed=AZBEProposal(bars,p,{fee},{spread},sl,earned);",
            f"      AZAssert(proposed=={str(want is not None).lower()} "
            f"&& earned=={str(updated).lower()}"
            + (f" && MathAbs(sl-{want})<1e-8" if want is not None else "")
            + f',"reference_{name}");',
            "   }",
        ]
    return "\n".join(lines + ["}", "#endif", ""])
