"""Export expected bytes from the immutable Python snapshot; no strategy runs."""

import dataclasses
import hashlib
import importlib
import json
import subprocess
import sys
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path


def _snapshot_vectors(root):
    snapshot = root / ".tmp/az03-native-reference-final"
    manifest = json.loads((snapshot / "manifest.json").read_text())
    for name, spec in manifest["files"].items():
        assert hashlib.sha256((snapshot / "bytes" / name).read_bytes()).hexdigest() == spec[
            "sha256"]
    sys.path.insert(0, str(snapshot / "bytes/src"))
    from indicators.domain import stable_id

    rules = [
        ("h1_fvg_delivery", "DeliveryRule", {"activation": "respected"}),
        ("h1_session_continuity", "SignalRule", {"h1_hours": 24, "sweep_required": True}),
        ("order_block", "BlockRule", {"entry": "near"}),
        ("regional_stop", "RegionalRule", {"mode": "union", "lookback": 6,
                                              "buffer_atr": 0.05}),
        ("opening_range", "RangeRule", {"trend_filter": True}),
        ("shared_source_book", "BookRule", {}),
        ("shared_source_m5_protection", "M5ProtectionRule", {"mode": "s04_required"}),
        ("shared_source_m5_protection", "M5ProtectionRule", {"mode": "both_optional"}),
        ("shared_source_trend", "TrendGateRule", {"opening": True}),
    ]
    values = [None, False, True, 0, -17, 9007199254740993, 0.0, -0.0, 2.25,
              1e-5, 1e-4, 1e15, 1e16, 1e23, 5e-324, 2.2250738585072014e-308,
              1.2345678901234567, 1.0000000000000002, 0.8455124082255701,
              -1e-5, -1e-4, 1e-6, 999999999999999.9, 1000000000000000.1,
              1.0000000000000002e16, 1.7976931348623157e308,
              "plain|part", "quotes'\"\\\n\t", "Việt Nam", "\x7f",
              datetime(2026, 1, 2, 3, 4, 5, 123456, UTC),
              datetime(2026, 1, 2, tzinfo=timezone(timedelta(hours=7))),
              (), ("only",), ("a", True, None, (1, 2)),
              {"z": 1, "a": False}, {"a": False, "z": 1},
              {"clock": datetime(2026, 1, 2, tzinfo=UTC)},
              (datetime(2026, 1, 2, tzinfo=timezone(timedelta(hours=-5))),),
              (datetime(2026, 1, 2, 3, 4, 5, 1, UTC),)]
    rule_values = [getattr(importlib.import_module("indicators." + module), name)(**kw)
                   for module, name, kw in rules]
    values.extend(rule_values)
    def tokens(value):
        if value is None:
            return [("null", "")]
        if type(value) is bool:
            return [("bool", str(value))]
        if type(value) in (str, int, float):
            return [(type(value).__name__, str(value))]
        if isinstance(value, datetime):
            # Preserve tzinfo spelling; only fixed-offset/UTC forms are declared here.
            return [("datetime", value.isoformat())]
        if isinstance(value, tuple):
            return [("tuple", "")] + sum((tokens(x) for x in value), []) + [("end", "")]
        if isinstance(value, dict):
            return [("dict", "")] + sum((tokens(k) + tokens(v) for k, v in value.items()),
                                          []) + [("end", "")]
        if dataclasses.is_dataclass(value):
            return [("rule", type(value).__name__)] + sum((
                [("field", f.name)] + tokens(getattr(value, f.name))
                for f in dataclasses.fields(value)), []) + [("end", "")]
        raise ValueError(type(value))
    return {"texts": [str(x) for x in values], "ids": [stable_id(x) for x in values],
            "combined_id": stable_id(*values), "empty_id": stable_id(),
            "tokens": [tokens(x) for x in values],
            "rules": {type(x).__name__: [(f.name, type(getattr(x, f.name)).__name__)
                      for f in dataclasses.fields(x)] for x in rule_values}}


def expected_vectors(root):
    result = subprocess.run([sys.executable, "-B", str(Path(__file__)), "vectors", str(root)],
                            check=True, capture_output=True, text=True, encoding="utf-8")
    return json.loads(result.stdout)


def generate(root):
    vectors = expected_vectors(root)
    def quote(value):
        return json.dumps(value, ensure_ascii=False).replace("\\u007f", "\\x007f")
    lines = ["// Generated from .tmp/az03-native-reference-final. Do not edit expectations.",
             "#ifndef AZ03_CONTRACT_VECTORS_MQH", "#define AZ03_CONTRACT_VECTORS_MQH",
             f"#define AZ_IDENTITY_VECTOR_COUNT {len(vectors['ids'])}",
             f"#define AZ_COMBINED_ID {quote(vectors['combined_id'])}",
             f"#define AZ_EMPTY_ID {quote(vectors['empty_id'])}",
             "void AZLoadVector(int index,AZIdentityPart &part,string &expected,string &id)",
             "{", "   ArrayResize(part.tokens,0);", "   switch(index)", "   {"]
    for i, (tokens, text, identity) in enumerate(zip(vectors["tokens"], vectors["texts"],
                                                   vectors["ids"], strict=True)):
        lines.extend([f"      case {i}:", f"         expected={quote(text)}; id={quote(identity)};",
                      f"         ArrayResize(part.tokens,{len(tokens)});"])
        for j, (kind, value) in enumerate(tokens):
            # MQL has no \u escape; actual UTF-8 sources, control escapes supported.
            literal = quote(value).replace("\\u0000", "\\x0000").replace("\\u007f", "\\x007f")
            lines.append(f"         part.tokens[{j}].kind={quote(kind)}; "
                         f"part.tokens[{j}].value={literal};")
        lines.append("         break;")
    lines.extend(["   }", "}", "#endif", ""])
    return "\n".join(lines)


if __name__ == "__main__":
    if sys.argv[1] == "vectors":
        print(json.dumps(_snapshot_vectors(Path(sys.argv[2])), ensure_ascii=True))
    else:
        root = Path(sys.argv[2])
        (root / "mt5/Tests/AZ03/ContractVectors.mqh").write_text(generate(root), encoding="utf-8")
