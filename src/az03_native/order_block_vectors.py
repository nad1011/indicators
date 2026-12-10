"""Read-only, hash-bound frozen OB/S04 exports. No expected strategy algorithms."""

import hashlib
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path


def input_cases():
    start = int(datetime(2026, 1, 6, tzinfo=UTC).timestamp())
    neutral = (100.0, 101.0, 99.0, 100.0)
    base = [neutral] * 17 + [
        (100.0, 101.0, 98.5, 99.0),
        (99.0, 104.0, 97.5, 103.0),
        (101.3, 102.0, 100.0, 101.6),
    ]
    base[14] = (100.0, 101.0, 98.0, 100.0)
    cases = {
        "ob_union": base,
        "ob_short": [tuple(200 - v for v in (o, low, h, c)) for o, h, low, c in base],
        "ob_no_opposing": [neutral] * 18 + base[18:],
        "ob_cancelled": base[:19] + [(98.0, 99.0, 97.0, 97.9)],
        "ob_used": base[:19] + [(96.5, 99.0, 96.0, 97.9), (97.9, 108.0, 97.7, 107.0)],
        "ob_no_external_sweep": base[:18] + [(99.0, 104.0, 98.2, 103.0), base[19]],
        "ob_ambiguous_raw": base[:18] + [(99.0, 104.0, 98.2, 103.0), (101.3, 104.1, 97.4, 101.6)],
        "ob_reclaim_equal_displacement": base[:19] + [(101.0, 104.0, 100.0, 103.0)],
        "ob_reclaim_wrong_body": base[:19] + [(101.7, 102.0, 100.0, 101.6)],
        "ob_break_exact_tick": base[:18] + [(99.0, 104.0, 97.5, 101.1)],
        "ob_break_below_tick": base[:18] + [(99.0, 104.0, 97.5, 101.099999)],
        "ob_large_atr": [(100.0, 102.0, 99.0, 100.0)] * 14
        + [base[14]]
        + [(100.0, 102.0, 99.0, 100.0)] * 2
        + base[17:],
        "ob_no_context": base,
        "ob_stale_hour": base,
        "ob_structure_age_24": base,
        "ob_structure_age_over24": base,
    }
    for delay in (12, 13):
        cases[f"ob_retest_{delay}"] = (
            base[:19] + [(102.0, 102.5, 101.2, 102.0)] * (delay - 1) + [base[19]]
        )
    cases["ob_multiple_confirmations"] = base[:19] + [
        (102.0, 102.5, 101.2, 101.8),
        (101.8, 107.0, 101.2, 106.0),
        (101.3, 103.0, 100.0, 102.7),
    ]
    precision = [neutral] * 17 + [(100.0, 101.0, 99.0, 99.0), *base[18:]]
    precision[10] = (100.0, 101.0, 99.0, 100.00001)
    cases["ob_atr_selected_exponent"] = precision
    cases["ob_decimal_tail"] = [tuple(v + 0.123 for v in row) for row in base]
    for name, opening in (("ob_body_exact", 100.1), ("ob_body_below", 100.10000000000001)):
        cases[name] = [neutral] * 17 + [(100.0, 101.0, 99.0, 99.0), (opening, 104.0, 97.5, 101.1)]
    rows = {
        name: [[start + i * 300, *v] for i, v in enumerate(values)]
        for name, values in cases.items()
    }
    rows["ob_gap"] = rows["ob_union"][:19] + [[start + 20 * 300, *base[19]]]
    # Gaps reset raw source state, but retain observed H1 timeline context.
    rows["ob_gap_context_retained"] = [[start, *neutral]] + [
        [r[0] + 600, *r[1:]] for r in rows["ob_union"]
    ]
    rows["ifvg_regions"] = [
        [start + i * 300, *v]
        for i, v in enumerate(
            [neutral] * 15
            + [
                (100.0, 100.0, 97.0, 98.0),
                (98.0, 98.5, 97.5, 98.0),
                (98.0, 98.0, 97.6, 97.8),
                (98.0, 102.0, 96.5, 101.0),
            ]
        )
    ]
    return rows


def export_order_block_vectors(frozen: Path, output: Path):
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
        f"src/indicators/{name}.py"
        for name in ("order_block", "ob_pdh_ifvg", "s04", "new_zone_structure")
    }
    if not required <= hashes.keys():
        raise ValueError("complete frozen OB/S04 source required")
    code = """
import json, sys
from pathlib import Path
from datetime import datetime, UTC, timedelta

sys.path.insert(0, sys.argv[1])
from indicators.domain import Candle, SymbolSpec, json_safe
from indicators.order_block import scan, BlockRule
from indicators.ob_pdh_ifvg import (
    order_block_source,
    previous_day_levels,
    regionalize,
    merge_sources,
)
from indicators.ob_pdh_ifvg_scan import scan as ifvg_scan
from indicators.h1_session_continuity import SignalRule
from indicators.s04 import widen
from indicators.shared_source_book import prepare_source, BookRule
from dataclasses import replace
from indicators.new_zone_structure import annotate

spec = SymbolSpec()


def project(s):
    d = s.details
    return dict(
        id=s.setup_id,
        direction=s.direction,
        inversion_time=s.inversion_time,
        entry=s.entry,
        stop=s.stop_loss,
        target=s.take_profit,
        atr=d["atr_inversion"],
        zone_low=s.zone_low,
        zone_high=s.zone_high,
        fvg_time=s.fvg_time,
        mss_time=s.mss_time,
        sweep=d.get("sweep"),
        regions=d["stop_regions"],
        ob=d.get("order_block"),
        source=d.get("source_kind", "order_block_raw" if "order_block" in d else "ifvg"),
        parent=d.get("parent_setup_id"),
        priority=d.get("execution_priority"),
        regional=d.get("regional_evidence"),
        buffer=d.get("region_buffer_atr"),
        structure=d.get("m5_structure"),
        campaign_region=d.get("campaign_region"),
        campaign_evidence=d.get("campaign_evidence"),
        campaign_policy=d.get("campaign_policy"),
        h1=d["h1_structure"],
    )


result = {}
for name, rows in json.load(sys.stdin).items():
    bars = [Candle("NAS100", "M5", datetime.fromtimestamp(r[0], UTC), *r[1:]) for r in rows]
    start = datetime(2026, 1, 6, tzinfo=UTC)
    contexts = [
        dict(
            observed_at=start + timedelta(hours=i),
            direction="short" if name == "ob_short" else "long",
            structure_known_at=start - timedelta(hours=1),
            protected_level=110.0 if name == "ob_short" else 90.0,
        )
        for i in range(4)
    ]
    if name == "ob_no_context":
        contexts = []
    if name == "ob_stale_hour":
        contexts = contexts[:1]
    if name.startswith("ob_structure_age_"):
        contexts = [
            c
            | dict(
                structure_known_at=bars[-1].close_time
                - timedelta(hours=24, seconds=1 if name.endswith("over24") else 0)
            )
            for c in contexts
        ]
    daily = previous_day_levels(bars)
    raw = scan(bars, contexts, spec, BlockRule())
    wrapped = order_block_source(bars, contexts, spec, daily["levels"])
    iv = ifvg_scan(
        bars,
        contexts,
        spec,
        SignalRule(h1_hours=24, zone_bars=30, sweep_required=True, entry_mode="inversion"),
        daily["levels"],
    )
    merged = merge_sources(iv["setups"], wrapped["setups"])
    parents = iv["setups"] if name == "ifvg_regions" else wrapped["setups"]
    regional = [regionalize(s, bars, spec) for s in parents]
    widened = [widen(s) for s in regional]
    annotated = [annotate(s, bars, spec) for s in widened]
    diagnostic = [prepare_source(s, bars, spec, BookRule(), "s04").stop_loss for s in widened]
    collision = []
    if parents:
        a, b, c, d = [replace(parents[0], setup_id=i) for i in ("a", "b", "c", "d")]
        collision = [
            [s.setup_id for s in merge_sources(iv, ob)]
            for iv, ob in (([], [b, a]), ([d, c], [b, a]), ([c, d], [a, b]))
        ]
    result[name] = json_safe(
        dict(
            diagnostic_stops=diagnostic,
            collision_ids=collision,
            inputs=rows,
            contexts=contexts,
            raw=[project(s) for s in raw["setups"]],
            block_decisions=raw["decisions"],
            decisions=wrapped["decisions"],
            setups=[project(s) for s in parents],
            regional=[project(s) for s in regional],
            widened=[project(s) for s in widened],
            annotated=[project(s) for s in annotated],
            merged_ids=[s.setup_id for s in merged],
            ifvg=[project(s) for s in iv["setups"]],
        )
    )
root = Path(sys.argv[1]).resolve()
loaded = []
for name, module in list(sys.modules.items()):
    if name == "indicators" or name.startswith("indicators."):
        path = Path(module.__file__).resolve()
        if not path.is_relative_to(root):
            raise ValueError("oracle import outside frozen source")
        loaded.append(path.relative_to(root.parent).as_posix())
print(json.dumps(dict(cases=result, loaded=sorted(loaded))))
"""
    process = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code, str(frozen / "bytes/src")],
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
    (output / "order-block-vectors.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    q = json.dumps

    def literal(v):
        return q(json.dumps(v, sort_keys=True, separators=(",", ":")))

    def epoch(v):
        return int(datetime.fromisoformat(v).timestamp())

    lines = [
        "// Generated from untouched hash-bound frozen OB/S04 functions.",
        "#ifndef AZ03_OB_EXPECTED_VECTORS_MQH",
        "#define AZ03_OB_EXPECTED_VECTORS_MQH",
        f"const int AZ_OB_FIXTURE_COUNT={len(result['cases'])};",
        "bool AZOBVector(int fixture,string &name,AZBar &bars[],"
        "AZH1Context &contexts[],string &expected[])",
        "{",
    ]
    for f, (name, case) in enumerate(result["cases"].items()):
        lines += [
            f"   if(fixture=={f}) {{",
            f"      name={q(name)}; ArrayResize(bars,{len(case['inputs'])});",
            f"      ArrayResize(contexts,{len(case['contexts'])}); ArrayResize(expected,11);",
        ]
        for i, r in enumerate(case["inputs"]):
            lines += [f"      AZIfvgInput(bars[{i}],{r[0]},{','.join(repr(v) for v in r[1:])});"]
        for i, c in enumerate(case["contexts"]):
            known = epoch(c["structure_known_at"])
            lines += [
                f"      contexts[{i}].observed_at={epoch(c['observed_at'])}; "
                f"contexts[{i}].direction={q(c['direction'])};",
                f"      contexts[{i}].active.present=true; "
                f"contexts[{i}].active.respected=true; "
                f"contexts[{i}].active.direction={q(c['direction'])};",
                f"      contexts[{i}].active.formation_known_at={known}; "
                f"contexts[{i}].active.respect_known_at={known}; "
                f"contexts[{i}].active.far_edge={c['protected_level']};",
            ]
        for i, field in enumerate(
            (
                "raw",
                "block_decisions",
                "decisions",
                "setups",
                "regional",
                "widened",
                "annotated",
                "merged_ids",
                "ifvg",
                "diagnostic_stops",
                "collision_ids",
            )
        ):
            lines += [f"      expected[{i}]={literal(case[field])};"]
        lines += ["      return true;", "   }"]
    lines += ["   return false;", "}", "#endif", ""]
    (output / "OrderBlockExpectedVectors.mqh").write_text(
        "\n".join(lines), encoding="utf-8", newline="\n"
    )
    return result
