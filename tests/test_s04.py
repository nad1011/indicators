from dataclasses import replace

import pytest
from test_h1_m5_account import SPEC
from test_h1_m5_structure import candles, higher, lower


def test_s04_profile_and_geometry_keep_identity_without_double_transform():
    from indicators.h1_fvg_ifvg import scan
    from indicators.h1_session_continuity import SignalRule, structure_timeline
    from indicators.ob_pdh_ifvg import regionalize
    from indicators.s04 import configuration, widen

    cfg = configuration()
    assert (cfg["target_r"], cfg["buffer_atr"], cfg["maximum_positions"]) == (2.25, 0.25, 6)
    assert cfg["be_mode"] == "liquidity" and cfg["support_mode"] == "none"
    bars = lower() + candles([(100.1, 100.3, 99.9, 100.2)], "M5", lower()[-1].close_time)
    setup = scan(bars, structure_timeline(higher(), SPEC, 1), SPEC, SignalRule(h1_hours=24))[
        "setups"
    ][0]
    original = regionalize(setup, bars, SPEC)
    child = widen(original)
    assert child.details["region_buffer_atr"] == 0.25
    assert child.details["atr_inversion"] == original.details["atr_inversion"]
    assert child.details["execution_priority"] == original.details["execution_priority"]
    assert original.details["region_buffer_atr"] == 0.05
    with pytest.raises(ValueError, match="original"):
        widen(child)
    with pytest.raises(ValueError, match="future"):
        widen(
            replace(
                original,
                details=original.details
                | {
                    "stop_regions": original.details["stop_regions"]
                    | {
                        "regional": original.details["stop_regions"]["regional"]
                        | {"known_at": bars[-1].close_time}
                    }
                },
            )
        )


def test_s04_sources_prefix_is_causal_with_empty_setups_and_exact_h1_events():
    from indicators.domain import canonical_json
    from indicators.s04 import sources

    bars = lower()
    h1 = higher()
    result = sources(bars, h1, SPEC)
    cutoff = bars[-2].close_time
    prefix = sources(
        [b for b in bars if b.close_time <= cutoff], [b for b in h1 if b.close_time <= cutoff], SPEC
    )
    assert canonical_json(prefix["setups"]) == canonical_json(
        [s for s in result["setups"] if s.inversion_time <= cutoff]
    )
