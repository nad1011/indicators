"""Read-only frozen liquidity/IFVG oracle export. Inputs contain no expected logic."""

import hashlib
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path


def input_cases():
    start = int(datetime(2026, 1, 6, tzinfo=UTC).timestamp())
    neutral = (100.0, 101.0, 99.0, 100.0)
    long = [neutral] * 15 + [
        (100.0, 100.0, 97.0, 98.0),
        (98.0, 98.5, 97.5, 98.0),
        (98.0, 98.0, 97.6, 97.8),
        (98.0, 102.0, 96.5, 101.0),
    ]

    def rows(values, epoch=start):
        return [[epoch + i * 300, *v] for i, v in enumerate(values)]

    cases = {
        "ifvg_long": rows(long),
        "ifvg_short": rows([tuple(200 - v for v in (o, lo, h, c)) for o, h, lo, c in long]),
        "ifvg_without_sweep": rows(long[:18] + [(98.0, 102.0, 97.1, 101.0)]),
        "no_valid_h1": rows(long),
        "simultaneous_opposite_sweeps": rows(long[:18] + [(98.0, 102.0, 96.5, 100.0)]),
        "strict_pivot_equal_wing": rows(
            [neutral] * 15 + [(100.0, 100.0, 97.0, 98.0), (98.0, 98.5, 97.0, 98.0), *long[17:]]
        ),
        "expired_zone": rows(long[:18] + [(98.0, 98.5, 97.6, 98.0)] * 31 + [long[-1]]),
        "sweep_age_12": rows(
            long[:18]
            + [(98.0, 98.9, 96.5, 98.7)]
            + [(98.7, 98.9, 97.6, 98.7)] * 11
            + [(98.7, 102.0, 97.6, 101.0)]
        ),
        "sweep_age_13": rows(
            long[:18]
            + [(98.0, 98.9, 96.5, 98.7)]
            + [(98.7, 98.9, 97.6, 98.7)] * 12
            + [(98.7, 102.0, 97.6, 101.0)]
        ),
        "multiple_pivots": rows(
            [neutral] * 15
            + [
                (100.0, 100.0, 97.0, 98.0),
                (98.0, 99.0, 98.0, 98.5),
                (99.0, 100.0, 98.5, 99.0),
                (99.0, 100.0, 97.5, 98.0),
                (98.0, 99.0, 98.0, 98.5),
                (99.0, 100.0, 98.5, 99.0),
                (99.0, 102.0, 96.5, 100.0),
            ]
        ),
    }
    gap = rows(long[:18]) + rows([long[-1]], start + 19 * 300)
    cases["gap_reset"] = gap
    cases["simultaneous_opposite_sweeps"] = rows(
        long[:10] + [(100.0, 103.0, 99.0, 100.0)] + long[11:18] + [(98.0, 103.5, 96.5, 101.0)]
    )
    for name in ("gap_repeated_old_context", "gap_context_at_reopen", "gap_context_inside_missing"):
        cases[name] = rows([neutral] * 3) + rows(long, start + 7200)
    cases["origin_absent_small_body"] = rows(long[:18] + [(100.9, 102.0, 96.5, 101.0)])
    cases["atr_buffer_above_tick"] = rows([(100.0, 120.0, 99.0, 100.0)] * 15 + long[15:])
    for age in (30, 31):
        cases[f"zone_age_{age}"] = rows(
            long[:18] + [(98.0, 98.5, 97.6, 98.0)] * (age - 2) + [long[-1]]
        )
    for age in (72, 73):
        cases[f"pivot_age_{age}"] = rows(
            long[:16] + [(98.0, 100.0, 98.0, 99.0)] * (age - 1) + [(99.0, 100.5, 96.5, 100.0)]
        )
    end = int(datetime(2026, 1, 6, 22, tzinfo=UTC).timestamp())
    cases["ny17_daily_extrema"] = rows([neutral] * 288, end - 86400)
    cases["first_partial_ny_day"] = rows([neutral] * 16, end - 16 * 300)
    cases["daily_internal_observed_gap"] = (
        cases["ny17_daily_extrema"][:100] + cases["ny17_daily_extrema"][101:]
    )
    cases["daily_pivot_precedence"] = rows([(100.0, 105.0, 95.0, 100.0)] * 288, end - 86400) + rows(
        [neutral] * 15 + [*long[15:18], (98.0, 102.0, 94.5, 101.0)], end
    )
    cases["daily_expiry_gap"] = cases["ny17_daily_extrema"] + rows(
        [(100.0, 102.0, 98.0, 100.0)], end + 96 * 3600
    )
    # Explicit observed spring/fall NY intervals, never a broker clock inference.
    for name, finish in (
        ("ny17_spring_dst", datetime(2026, 3, 9, 21, tzinfo=UTC)),
        ("ny17_fall_dst", datetime(2026, 11, 2, 22, tzinfo=UTC)),
    ):
        stamp = int(finish.timestamp())
        cases[name] = rows([neutral] * 288, stamp - 86400)
    return cases


def export_ifvg_vectors(frozen: Path, output: Path):
    frozen, output = Path(frozen).resolve(), Path(output).resolve()
    if output.is_relative_to(frozen):
        raise ValueError("vector output must be outside frozen reference")
    manifest = json.loads((frozen / "manifest.json").read_text())
    hashes = {}
    for name, info in manifest["files"].items():
        source = (frozen / "bytes" / name).resolve()
        if not source.is_relative_to(frozen / "bytes"):
            raise ValueError("frozen reference path escapes snapshot")
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        if digest != info["sha256"]:
            raise ValueError("frozen reference hash mismatch: " + name)
        hashes[name] = digest
    required = {
        "src/indicators/domain.py",
        "src/indicators/ob_pdh_ifvg.py",
        "src/indicators/ob_pdh_ifvg_scan.py",
        "src/indicators/h1_fvg_continuity.py",
    }
    if not required <= hashes.keys():
        raise ValueError("complete frozen IFVG source required")
    code = """
import json, sys, inspect, copy
from pathlib import Path
from datetime import datetime, UTC, timedelta
sys.path.insert(0, sys.argv[1])
from indicators.domain import Candle, SymbolSpec, json_safe
from indicators.h1_fvg_continuity import timeline
from indicators.h1_session_continuity import SignalRule
from indicators.ob_pdh_ifvg import previous_day_levels, sweep_events
from indicators.ob_pdh_ifvg_scan import scan
spec = SymbolSpec()
rule = SignalRule(h1_hours=24,zone_bars=30,sweep_required=True,entry_mode="inversion")
result = {}
for name, rows in json.load(sys.stdin).items():
    bars = [Candle("NAS100","M5",datetime.fromtimestamp(r[0],UTC),*r[1:]) for r in rows]
    base = [(100.,101.,99.,100.)]*15 + [
        (100.,106.,99.5,105.),(105.,108.,104.,107.),(103.5,108.,103.,106.)]
    short = name == "ifvg_short"
    if short: base = [tuple(200-v for v in (o,lo,h,c)) for o,h,lo,c in base]
    observed = bars[0].open_time
    if name in ("gap_context_at_reopen", "gap_context_inside_missing"):
        observed = bars[3].open_time - timedelta(seconds=300 if name.endswith("missing") else 0)
    h1start = observed - timedelta(hours=18)
    h1 = [Candle("NAS100","H1",h1start+timedelta(hours=i),*v) for i,v in enumerate(base)]
    context = timeline(h1,spec)["context_events"][-1:]
    if name == "no_valid_h1": context = []
    daily = previous_day_levels(bars)
    # Observe the real scanner's sweep state after consumption, without a second
    # implementation of its source-specific precedence.
    source, first = inspect.getsourcelines(scan)
    sample_line = first + next(i for i,line in enumerate(source) if "levels.extend(_pivots" in line)
    ifvg_sweeps = []
    def observe(frame, event, arg):
        if frame.f_code is scan.__code__ and event == "line" and frame.f_lineno == sample_line:
            local = frame.f_locals
            ifvg_sweeps.append(copy.deepcopy(dict(known_at=local["bar"].close_time,
                sweeps=local["sweeps"], ambiguous=local["ambiguous"])))
        return observe
    sys.settrace(observe)
    try:
        actual = scan(bars,context,spec,rule,daily["levels"])
    finally:
        sys.settrace(None)
    # Prefix calls observe exact frozen IFVG sweep precedence, via decisions/setups;
    # OB shared view is independently produced by its actual frozen sweep_events.
    result[name] = json_safe(dict(inputs=rows,contexts=context,daily=daily,
        ob_sweeps=sweep_events(bars,daily["levels"],spec),ifvg_sweeps=ifvg_sweeps,**actual))
root = Path(sys.argv[1]).resolve()
loaded=[]
for name,module in list(sys.modules.items()):
    if name == "indicators" or name.startswith("indicators."):
        path=Path(module.__file__).resolve()
        if not path.is_relative_to(root): raise ValueError("oracle import outside frozen source")
        loaded.append(path.relative_to(root.parent).as_posix())
print(json.dumps(dict(cases=result,loaded=sorted(loaded))))
"""
    process = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code, str(frozen / "bytes/src")],
        input=json.dumps(input_cases()),
        text=True,
        capture_output=True,
        check=True,
    )
    payload = json.loads(process.stdout)
    if not set(payload["loaded"]) <= hashes.keys():
        raise ValueError("oracle import absent from frozen manifest")
    result = {
        "reference_manifest_sha256": hashlib.sha256(
            (frozen / "manifest.json").read_bytes()
        ).hexdigest(),
        "reference_files": hashes,
        "loaded_reference_files": payload["loaded"],
        "cases": payload["cases"],
    }
    output.mkdir(parents=True, exist_ok=False)
    (output / "ifvg-vectors.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    def q(value):
        return json.dumps(value, ensure_ascii=True)

    def serialized(value):
        return q(json.dumps(value, sort_keys=True, separators=(",", ":")))

    def epoch(value):
        return int(datetime.fromisoformat(value).timestamp())
    lines = [
        "// Generated only by exact frozen previous_day_levels/scan/sweep_events.",
        "#ifndef AZ03_IFVG_EXPECTED_VECTORS_MQH",
        "#define AZ03_IFVG_EXPECTED_VECTORS_MQH",
        f"const int AZ_IFVG_FIXTURE_COUNT={len(result['cases'])};",
        "bool AZIfvgVector(const int fixture,string &name,AZBar &bars[],AZH1Context &context,",
        "                  string &setups,string &decisions,string &levels,"
        "string &daily,string &ob[],string &ifvg[])",
        "{",
    ]
    for f, (name, case) in enumerate(result["cases"].items()):
        lines += [
            f"   if(fixture=={f})",
            "   {",
            f"      name={q(name)};",
            f"      ArrayResize(bars,{len(case['inputs'])}); "
            f"ArrayResize(ob,{len(case['inputs'])}); ArrayResize(ifvg,{len(case['inputs'])});",
        ]
        for i, row in enumerate(case["inputs"]):
            lines += [
                f"      AZIfvgInput(bars[{i}],{row[0]},{','.join(repr(v) for v in row[1:])});",
                f"      ob[{i}]={serialized(case['ob_sweeps'][i])};",
                f"      ifvg[{i}]={serialized(case['ifvg_sweeps'][i])};",
            ]
        if case["contexts"]:
            c = case["contexts"][0]
            z = c["h1_fvg"]
            lines += [
                f"      context.direction={q(c['direction'])}; "
                f"context.observed_at={epoch(c['observed_at'])};",
                "      context.active.present=true; context.active.respected=true;",
                f"      context.active.id={q(z['id'])}; "
                f"context.active.direction={q(z['direction'])};",
                f"      context.active.low={z['low']}; context.active.high={z['high']}; "
                f"context.active.far_edge={z['far_edge']}; "
                f"context.active.near_edge={z['near_edge']};",
                f"      context.active.formation_known_at={epoch(z['formation_known_at'])}; "
                f"context.active.respect_known_at={epoch(z['respect_known_at'])};",
                "      context.active.middle_prior_atr_exact="
                f"{q(str(z['middle_prior_atr_exact']))};",
            ]
            for i, b in enumerate(z["formation_bars"]):
                stamp = int(datetime.fromisoformat(b["open_time"]).timestamp())
                lines += [
                    f"      AZH1Input(context.active.formation_bars[{i}],{stamp},"
                    f"{b['open']},{b['high']},{b['low']},{b['close']});"
                ]
            b = z["respect_bar"]
            lines += [
                f"      AZH1Input(context.active.respect_bar,{epoch(b['open_time'])},"
                f"{b['open']},{b['high']},{b['low']},{b['close']});"
            ]
        lines += [
            f"      setups={serialized(case['setups'])};",
            f"      decisions={serialized(case['decisions'])};",
            f"      levels={serialized(case['daily']['levels'])};",
            f"      daily={serialized(case['daily']['decisions'])};",
            "      return true;",
            "   }",
        ]
    lines += ["   return false;", "}", "#endif", ""]
    (output / "IfvgExpectedVectors.mqh").write_text(
        "\n".join(lines), encoding="utf-8", newline="\n"
    )
    return result
