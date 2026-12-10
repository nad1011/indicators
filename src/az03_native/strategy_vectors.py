"""Synthetic inputs and isolated untouched frozen AZ03 oracle exports."""

import hashlib
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path


def input_cases():
    neutral = (100.0, 101.0, 99.0, 100.0)
    start = int(datetime(2026, 1, 6, 8, tzinfo=UTC).timestamp())

    def rows(values, first, seconds=300):
        return [[first + i * seconds, *v] for i, v in enumerate(values)]

    result = {}
    for name, anchor in (
        ("opening_0300", start),
        ("opening_0930", start + 23400),
        ("opening_1400", start + 39600),
    ):
        values = [neutral] * 17 + [(100.0, 104.0, 99.0, 103.0)]
        result[name] = dict(m5=rows(values, anchor - 4200), h1_mode="long", h1_count=106)
    result["opening_short"] = dict(
        result["opening_0300"],
        m5=[
            [r[0], 200 - r[1], 200 - r[3], 200 - r[2], 200 - r[4]]
            for r in result["opening_0300"]["m5"]
        ],
    )
    result["opening_short"]["h1_mode"] = "short"
    base = result["opening_0300"]["m5"]
    result["opening_rejected_first_break"] = dict(
        m5=base + rows([(103.0, 108.0, 102.0, 107.0)], base[-1][0] + 300),
        h1_mode="short",
        h1_count=106,
    )
    result["opening_99_h1"] = dict(m5=base, h1_mode="long", h1_count=97)
    result["opening_dual_rejected"] = dict(m5=base, h1_mode="slope_only", h1_count=106)
    for name, values in (
        ("opening_optional_without_pivot", [neutral] * 17 + [(100.0, 104.0, 99.0, 103.0)]),
        (
            "opening_whole_pivot_leg",
            [neutral] * 14
            + [
                (100.0, 101.0, 96.0, 100.0),
                (100.0, 101.0, 97.0, 100.0),
                (100.0, 101.0, 98.0, 100.0),
                (100.0, 104.0, 98.0, 103.0),
            ],
        ),
        ("opening_below_tick", [neutral] * 17 + [(99.9, 101.1, 99.0, 101.099999)]),
        ("opening_exact_tick", [neutral] * 17 + [(99.9, 101.1, 99.0, 101.1)]),
        ("opening_tied_range_extrema", [neutral] * 17 + [(100.0, 104.0, 99.0, 103.0)]),
    ):
        result[name] = dict(m5=rows(values, start - 4200), h1_mode="long", h1_count=106)
    result["opening_gap"] = dict(result["opening_0300"], m5=base[:15] + base[16:])
    result["opening_missing_windows"] = dict(
        m5=rows([neutral] * 2, start + 7200) + rows([neutral], start + 12 * 3600),
        h1_mode="long",
        h1_count=106,
    )
    result["opening_window_expired"] = dict(
        m5=rows([neutral] * 32, start - 4200), h1_mode="long", h1_count=106
    )
    result["opening_weekend_atr"] = dict(
        m5=rows([neutral] * 20, int(datetime(2026, 1, 10, 8, tzinfo=UTC).timestamp())),
        h1_mode="long",
        h1_count=106,
    )
    pivots = [(100.0, 105.0, low, 100.0) for low in (96.0, 95.0, 90.0, 94.0, 95.0)]
    for name, values in (
        ("protection_age", pivots + [(100.0, 105.0, 95.0, 100.0)] * 11),
        ("protection_strict_tie", [pivots[0], (100.0, 105.0, 90.0, 100.0), *pivots[2:]]),
        ("protection_close_broken", pivots + [(100.0, 105.0, 89.0, 89.9)]),
        ("protection_wick_only", pivots + [(100.0, 105.0, 89.0, 90.0)]),
    ):
        result[name] = dict(m5=rows(values, start - 7200), h1_mode="none", h1_count=0)
    result["protection_gap"] = dict(
        m5=rows(pivots, start - 7200) + rows([neutral], start - 7200 + 1800),
        h1_mode="none",
        h1_count=0,
    )
    ob = [neutral] * 17 + [
        (100.0, 101.0, 98.5, 99.0),
        (99.0, 104.0, 97.5, 103.0),
        (101.3, 102.0, 100.0, 101.6),
    ]
    ob[14] = (100.0, 101.0, 98.0, 100.0)
    no_pivot = ob[:]
    no_pivot[14] = neutral
    no_pivot[2] = (100.0, 101.0, 98.0, 100.0)
    result["s04_required_without_pivot"] = dict(
        m5=rows(no_pivot, start - 7200), h1_mode="fvg", h1_count=20
    )
    protected = ob[:]
    result["s04_protected"] = dict(m5=rows(protected, start - 7200), h1_mode="fvg", h1_count=20)
    result["s04_short_protected"] = dict(
        m5=[
            [r[0], 200 - r[1], 200 - r[3], 200 - r[2], 200 - r[4]]
            for r in result["s04_protected"]["m5"]
        ],
        h1_mode="fvg_short",
        h1_count=20,
    )
    iv = [neutral] * 15 + [
        (100.0, 100.0, 97.0, 98.0),
        (98.0, 98.5, 97.5, 98.0),
        (98.0, 98.0, 97.6, 97.8),
        (98.0, 102.0, 96.5, 101.0),
    ]
    result["s04_before_100_h1"] = dict(m5=rows(iv, start - 7200), h1_mode="fvg", h1_count=20)
    result["collision"] = dict(m5=rows(iv, start - 4500), h1_mode="fvg", h1_count=106)
    no_pivot = iv[:]
    no_pivot[2] = (100.0, 101.0, 97.0, 100.0)
    no_pivot[13] = (100.0, 101.0, 97.0, 100.0)
    result["collision_required_s04_rejected"] = dict(
        m5=rows(no_pivot, start - 4500), h1_mode="fvg", h1_count=106
    )
    result["collision_required_s04_rejected_0930"] = dict(
        m5=rows(no_pivot, start + 23400 - 4500), h1_mode="fvg", h1_count=106
    )
    result["long_retained_history"] = dict(
        m5=rows([neutral] * 230, start - 6 * 3600), h1_mode="none", h1_count=0
    )
    for case in result.values():
        cutoff = case["m5"][0][0] // 3600 * 3600
        count = case["h1_count"]
        values = [(90.0, 91.0, 89.0, 90.0)] * count
        mode = case["h1_mode"]
        if mode in ("fvg", "fvg_short"):
            values = [neutral] * count
            values[-4:] = [
                (100.0, 101.0, 99.0, 100.0),
                (100.0, 106.0, 99.5, 105.0),
                (105.0, 108.0, 104.0, 107.0),
                (103.5, 108.0, 103.0, 106.0),
            ]
        elif mode == "slope_only":
            values = (
                [(110.0, 111.0, 109.0, 110.0)] * (count - 10)
                + [(90.0, 91.0, 89.0, 90.0)] * 9
                + [(95.0, 101.0, 94.0, 100.0)]
            )
        elif count:
            values[-1] = (90.0, 101.0, 89.0, 100.0)
        if mode in ("short", "fvg_short"):
            values = [(200 - o, 200 - low, 200 - h, 200 - c) for o, h, low, c in values]
        case["h1"] = rows(values, cutoff - count * 3600, 3600)
        # Fresh H1 observations during the M5 stream, without changing trend.
        if count:
            finish = (case["m5"][-1][0] + 300) // 3600 * 3600
            for stamp in range(cutoff, finish, 3600):
                v = (
                    (103.5, 108.0, 103.0, 106.0)
                    if mode == "fvg"
                    else (94.0, 97.0, 92.0, 96.5)
                    if mode == "fvg_short"
                    else (99.0, 102.0, 98.0, 101.0)
                    if mode != "short"
                    else (101.0, 102.0, 98.0, 99.0)
                )
                case["h1"].append([stamp, *v])
    return result


ORACLE = r"""
import json,sys
from pathlib import Path
from datetime import datetime,UTC
sys.path.insert(0,sys.argv[1])
from indicators.domain import Candle,SymbolSpec,json_safe
from indicators.opening_range import scan as opening_scan,RangeRule
from indicators.s04 import sources
from indicators.shared_source_book import prepare_source,BookRule
from indicators.shared_source_trend import filter_sources,TrendGateRule
from indicators.shared_source_m5_protection import timeline,protect_sources,M5ProtectionRule
from indicators.trend_structure import trend_timeline
from az03_mt5.strategy import scan as strategy_scan
spec=SymbolSpec()
def project(s):
 d=s.details
 return dict(id=s.setup_id,source=d.get("source_kind","ifvg"),version=s.version,
  direction=s.direction,
  inversion_time=s.inversion_time,fvg_time=s.fvg_time,mss_time=s.mss_time,sweep_time=s.sweep_time,
  entry=s.entry,stop=s.stop_loss,target=s.take_profit,atr=d["atr_inversion"],priority=d.get("execution_priority"),
  shared_parent=d.get("shared_parent_setup_id"),source_family=d.get("source_family"),
  parent=d.get("parent_setup_id"),structure=d.get("m5_structure"),campaign_region=d.get("campaign_region"),
  campaign_evidence=d.get("campaign_evidence"),campaign_policy=d.get("campaign_policy"),
  regions=d.get("stop_regions"),regional=d.get("regional_evidence"),h1=d.get("h1_structure"),
  opening=d.get("opening_range"),protection=d.get("m5_protection"),sweep=d.get("sweep"),ob=d.get("order_block"))
result={}
for name,case in json.load(sys.stdin).items():
 bars=[Candle("NAS100","M5",datetime.fromtimestamp(r[0],UTC),*r[1:]) for r in case["m5"]]
 h1=[Candle("NAS100","H1",datetime.fromtimestamp(r[0],UTC),*r[1:]) for r in case["h1"]]
 contexts=trend_timeline(h1,spec)
 original=sources(bars,h1,spec)
 opening=opening_scan(bars,contexts,spec,RangeRule(trend_filter=True))
 parents=[prepare_source(s,bars,spec,BookRule(),family)
  for family,values in (("s04",original),("opening",opening)) for s in values["setups"]]
 trend=filter_sources(parents,contexts,"NAS100",TrendGateRule(opening=True))
 allowed={d["setup_id"] for d in trend["trend_decisions"] if d["allowed"]}
 selected=[s for s in parents if s.setup_id in allowed]
 protection=timeline(bars,spec)
 required=protect_sources(selected,bars,spec,M5ProtectionRule("s04_required"),protection["context_events"])
 allowed={d["parent_setup_id"] for d in required["protection_decisions"] if d["allowed"]}
 final=protect_sources([s for s in selected if s.setup_id in allowed],bars,spec,
  M5ProtectionRule("both_optional"),protection["context_events"])
 assert json_safe(final["setups"])==json_safe(strategy_scan(bars,h1,spec))
 result[name]=json_safe(dict(inputs=case,
  s04=[project(s) for s in original["setups"]],opening=[project(s) for s in opening["setups"]],
  prepared=[project(s) for s in parents],trend=[project(s) for s in trend["setups"]],
  required=[project(s) for s in required["setups"]],setups=[project(s) for s in final["setups"]],
  opening_decisions=opening["decisions"],protection_timeline=protection["decisions"],
  trend_decisions=trend["trend_decisions"],trend_merge=trend["merge_decisions"],
  required_protection=required["protection_decisions"],required_merge=required["merge_decisions"],
  optional_protection=final["protection_decisions"],optional_merge=final["merge_decisions"]))
root=Path(sys.argv[1]).resolve()
loaded=[]
for name,module in list(sys.modules.items()):
 if name in ("indicators","az03_mt5") or name.startswith(("indicators.","az03_mt5.")):
  path=Path(module.__file__).resolve()
  if not path.is_relative_to(root): raise ValueError("oracle import outside frozen source")
  loaded.append(path.relative_to(root.parent).as_posix())
print(json.dumps(dict(cases=result,loaded=sorted(loaded))))
"""

FIELDS = (
    "s04",
    "opening",
    "prepared",
    "trend",
    "required",
    "setups",
    "opening_decisions",
    "protection_timeline",
    "trend_decisions",
    "trend_merge",
    "required_protection",
    "required_merge",
    "optional_protection",
    "optional_merge",
)


def export_strategy_vectors(frozen: Path, output: Path):
    frozen, output = Path(frozen).resolve(), Path(output).resolve()
    if output.is_relative_to(frozen):
        raise ValueError("vector output must be outside frozen reference")
    manifest = json.loads((frozen / "manifest.json").read_text())
    hashes = {}
    for name, info in manifest["files"].items():
        source = (frozen / "bytes" / name).resolve()
        if not source.is_relative_to(frozen / "bytes"):
            raise ValueError("frozen reference path escapes snapshot")
        hashes[name] = hashlib.sha256(source.read_bytes()).hexdigest()
        if hashes[name] != info["sha256"]:
            raise ValueError("frozen reference hash mismatch: " + name)
    process = subprocess.run(
        [sys.executable, "-I", "-B", "-c", ORACLE, str(frozen / "bytes/src")],
        input=json.dumps(input_cases()),
        text=True,
        capture_output=True,
    )
    if process.returncode:
        raise ValueError(process.stderr)
    payload = json.loads(process.stdout)
    if not set(payload["loaded"]) <= hashes.keys():
        raise ValueError("oracle import absent from frozen manifest")
    result = dict(
        reference_manifest_sha256=hashlib.sha256(
            (frozen / "manifest.json").read_bytes()
        ).hexdigest(),
        reference_files=hashes,
        loaded_reference_files=payload["loaded"],
        cases=payload["cases"],
    )
    output.mkdir(parents=True, exist_ok=False)
    (output / "strategy-vectors.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    q = json.dumps
    lines = [
        "// Generated from untouched hash-bound frozen AZ03 functions.",
        "#ifndef AZ03_STRATEGY_EXPECTED_MQH",
        "#define AZ03_STRATEGY_EXPECTED_MQH",
        f"const int AZ_STRATEGY_FIXTURE_COUNT={len(result['cases'])};",
        "bool AZStrategyVector(int fixture,string &name,AZBar &bars[],"
        "AZBar &h1[],string &expected[])",
        "{",
    ]
    for f, (name, case) in enumerate(result["cases"].items()):
        lines += [
            f"   if(fixture=={f}) {{",
            f"      name={q(name)}; ArrayResize(expected,{len(FIELDS)});",
        ]
        for key, var, func in (("m5", "bars", "AZIfvgInput"), ("h1", "h1", "AZH1Input")):
            lines += [f"      ArrayResize({var},{len(case['inputs'][key])});"]
            for i, r in enumerate(case["inputs"][key]):
                lines += [f"      {func}({var}[{i}],{r[0]},{','.join(repr(v) for v in r[1:])});"]
        for i, field in enumerate(FIELDS):
            literal = q(json.dumps(case[field], sort_keys=True, separators=(",", ":")))
            lines += [f"      expected[{i}]={literal};"]
        lines += ["      return true;", "   }"]
    lines += ["   return false;", "}", "#endif", ""]
    (output / "StrategyExpectedVectors.mqh").write_text(
        "\n".join(lines), encoding="utf-8", newline="\n"
    )
    return result
