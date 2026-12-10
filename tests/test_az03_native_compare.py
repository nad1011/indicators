"""The replay comparator must reject decision changes, including empty closes."""

import copy
import hashlib
import json

import pytest


def write_trace(path, rows):
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


@pytest.fixture
def journals(tmp_path):
    binding = {"source": "original", "clock": "declared-test-assumption"}
    rows = [
        {"kind": "header", "version": "az03-replay-v1", "binding": binding},
        {
            "kind": "close",
            "sequence": 0,
            "id": "9007199254740993",
            "open": 1000,
            "close": 1300,
            "h1_cursor": 1,
            "quality": [],
            "stages": {
                "setups": [
                    {
                        "id": "parent",
                        "priority": "0:s04",
                        "stop": 99.9,
                        "atr": 1.234,
                        "source_null": None,
                    }
                ]
            },
        },
        {
            "kind": "close",
            "sequence": 1,
            "id": "9007199254740994",
            "open": 1300,
            "close": 1600,
            "h1_cursor": 1,
            "quality": [],
            "stages": {"setups": []},
        },
        {"kind": "footer", "complete": True, "closes": 2, "h1_consumed": 1},
    ]
    manifest = {
        "version": "az03-replay-v1",
        "binding": binding,
        "closes": 2,
        "h1_consumed": 1,
        "stage_fields": ["setups"],
        "raw_float_tolerances": {"stages.setups.*.atr": "0.00000001"},
    }
    return tmp_path, rows, manifest


def compare(journals, mutate=None, *, corrupt_hash=False):
    from az03_native.compare import compare_journals

    root, rows, manifest = journals
    native = copy.deepcopy(rows)
    if mutate:
        mutate(native)
    reference, actual = root / "reference.jsonl", root / "native.jsonl"
    write_trace(reference, rows)
    write_trace(actual, native)
    manifest["files"] = {
        p.name: {"sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "size": p.stat().st_size}
        for p in (reference, actual)
    }
    if corrupt_hash:
        manifest["files"][actual.name]["sha256"] = "0" * 64
    target = root / "manifest.json"
    target.write_text(json.dumps(manifest), encoding="utf-8")
    return compare_journals(reference, actual, target)


def test_exact_ids_above_float_precision_and_source_null_pass(journals):
    assert compare(journals)["passed"] is True


@pytest.mark.parametrize(
    "field,value",
    [("stop", 99.8), ("priority", "1:opening"), ("id", "changed"), ("source_null", "")],
)
def test_discrete_and_quantized_changes_fail(journals, field, value):
    assert (
        compare(journals, lambda r: r[1]["stages"]["setups"][0].__setitem__(field, value))["passed"]
        is False
    )


@pytest.mark.parametrize(
    "mutate",
    [
        lambda r: r.pop(2),
        lambda r: r.pop(),
        lambda r: r[2].__setitem__("id", "9007199254740992"),
        lambda r: r[2].__setitem__("sequence", 0),
        lambda r: r[3].__setitem__("complete", False),
        lambda r: r[1]["stages"]["setups"][0].pop("source_null"),
        lambda r: r[1]["stages"]["setups"][0].__setitem__("atr", float("nan")),
    ],
)
def test_missing_no_trade_close_incomplete_order_null_and_nonfinite_fail(journals, mutate):
    assert compare(journals, mutate)["passed"] is False


def test_hash_failure_fails(journals):
    assert compare(journals, corrupt_hash=True)["passed"] is False


def test_only_declared_diagnostic_float_tolerance_passes(journals):
    assert (
        compare(journals, lambda r: r[1]["stages"]["setups"][0].__setitem__("atr", 1.2340000001))[
            "passed"
        ]
        is True
    )
    journals[2]["raw_float_tolerances"]["stages.setups.*.stop"] = "1"
    assert compare(journals)["passed"] is False


def test_restart_must_match_entire_suffix(journals):
    root, rows, manifest = journals
    write_trace(root / "restart.jsonl", [rows[0], *rows[2:]])
    manifest["restarts"] = [{"path": "restart.jsonl", "next_sequence": 1}]
    # An unbound restart artifact is never trusted even if its contents look right.
    assert compare(journals)["passed"] is False


def test_cli_failure_exit_is_nonzero(journals):
    import os
    import subprocess
    import sys

    compare(journals, corrupt_hash=True)
    root = journals[0]
    result = subprocess.run(
        [
            sys.executable,
            "scripts/compare_az03_native.py",
            "--pack",
            str(root),
            "--native",
            str(root / "native.jsonl"),
            "--report",
            str(root / "report.json"),
        ],
        capture_output=True,
        env={key: value for key, value in os.environ.items() if key != "PYTHONPATH"},
    )
    assert result.returncode == 1
    assert json.loads((root / "report.json").read_text())["passed"] is False


def test_empty_hash_bound_journal_fails_closed(journals):
    from az03_native.compare import compare_journals

    compare(journals)
    root, _, manifest = journals
    native = root / "native.jsonl"
    native.write_bytes(b"")
    manifest["files"][native.name] = {"sha256": hashlib.sha256(b"").hexdigest(), "size": 0}
    (root / "manifest.json").write_text(json.dumps(manifest))
    assert (
        compare_journals(root / "reference.jsonl", native, root / "manifest.json")["passed"]
        is False
    )


def test_malformed_json_array_row_returns_failed_not_attribute_error(journals):
    # Task 8 M1 (deferred minor, fixed in Task 15 triage): a valid
    # header followed by a JSON array row must yield passed:false
    # with a descriptive error, not an escaping AttributeError.
    result = compare(journals, mutate=lambda rows: rows.insert(1, []))
    assert result["passed"] is False
    assert "malformed trace row" in result["error"]
