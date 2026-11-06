"""ROUND18 Item 4: P4 diagnostic fixture is diagnostic-only and wired.

These checks do not run native MQL5. They ground the selector contract
that Windows will execute: the standalone run executes exactly the
existing local-input case (13 literal asserts + 1 harness assert = 14),
the helpers print but never assert, the real entry points are wrapped
(not stubbed), the production Load implementation is untouched, and
suites.json is unchanged because no native assert was added.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).parents[1]
CASES = ROOT / "mt5/Tests/AZ03/ControllerCases.mqh"
HELPER = ROOT / "mt5/Tests/AZ03/ControllerP4Diagnostics.mqh"
RUNNER = ROOT / "scripts/test_az03_mql5.ps1"
VALIDATOR = ROOT / "src/az03_native/fixtures.py"
SUITES = ROOT / "mt5/Tests/AZ03/suites.json"


def _local_input_body():
    body = CASES.read_text(encoding="utf-8")
    start = body.index("void AZControllerLocalInputCases()")
    end = body.index("void AZControllerClockProof(")
    return body[start:end]


def test_p4_standalone_count_is_local_input_literals_plus_harness():
    assert _local_input_body().count("AZAssert(") == 13
    assert HELPER.read_text(encoding="utf-8").count("AZAssert(") == 0


def test_p4_helpers_wrap_real_entry_points_without_stubbing():
    cases = CASES.read_text(encoding="utf-8")
    for entry in ("service.Configure(", "service.Load(", "controller.Init(",
                  "controller.Timer(", "controller.Tick(", "controller.Health(",
                  "controller.State("):
        assert entry in cases
    assert "CAZServiceInputs service;" in _local_input_body()
    helper = HELPER.read_text(encoding="utf-8")
    # The helper receives monotonic values as parameters; the call sites
    # in ControllerCases supply them from GetTickCount64 (never Sleep,
    # never simulated Tester time).
    assert "mono0" in helper and "micro0" in helper
    assert "GetTickCount64()" in cases
    assert "Sleep(" not in helper
    assert "OrderSend" not in helper
    assert "FileWrite" not in helper


def test_p4_production_load_implementation_untouched():
    load = (ROOT / "mt5/Include/AZ03/ServiceInputs.mqh").read_text(encoding="utf-8")
    assert "P4" not in load
    assert "AZ03_P4_DIAG" not in load


def test_p4_selector_wiring_runner_and_validator():
    runner = RUNNER.read_text(encoding="utf-8")
    assert "[switch]$P4Standalone" in runner
    assert "P4Standalone requires -Suite controller" in runner
    assert "#define AZ03_P4_DIAG_STANDALONE" in runner
    assert "$evidence['p4_standalone']=$P4Standalone.IsPresent" in runner
    validator = VALIDATOR.read_text(encoding="utf-8")
    assert 'evidence.get("p4_standalone") and suite != "controller"' in validator
    assert "#define AZ03_P4_DIAG_STANDALONE" in validator
    assert 'expected_cases = 14 if evidence.get("p4_standalone")' in validator
    assert "#ifdef AZ03_P4_DIAG_STANDALONE" in CASES.read_text(encoding="utf-8")


def test_p4_diagnostic_only_leaves_suites_json_unchanged():
    # ROUND29 Item 2: the P4 diagnostic itself still adds no assert;
    # the registry moved only because AZProductionActivationCases
    # added 57 straight-line asserts. ROUND31 adds four telemetry
    # assertions and one empty-checkpoint assertion (406 controller).
    # ROUND32 adds 23 operator assertions, 13 migration assertions and
    # 14 service usability assertions (429 controller, 3838 total).
    # This pin tracks that derivation, not
    # the old ROUND28 totals.
    suites = json.loads(SUITES.read_text(encoding="utf-8"))
    assert suites["controller"]["case_count"] == 429
    assert not any("p4" in name for name in suites)
    # ROUND33: +8 producer handoff assertions, independently observed natively.
    assert suites["clock_producer"]["case_count"] == 108
    assert suites["clock_integration"]["case_count"] == 112
    assert sum(spec["case_count"] for name, spec in suites.items() if name != "simple") == 3910


def test_p4_printed_fields_carry_no_secret_or_path():
    helper = HELPER.read_text(encoding="utf-8")
    # Only the printed lines are fields: the header comment describes the
    # hygiene rule in words, but no Print in the helper emits those values.
    helper_prints = [line for line in helper.splitlines() if "Print(" in line]
    assert helper_prints
    for line in helper_prints:
        lowered = line.lower()
        for banned in ("accountinfo", "password", "secret", "credential",
                       "token", "terminal_data_path", "login"):
            assert banned not in lowered
    assert "dir_len=" in helper
    p4_lines = [line for line in CASES.read_text(encoding="utf-8").splitlines()
                if 'Print("p4 ' in line]
    assert len(p4_lines) >= 15
    for line in p4_lines:
        lowered = line.lower()
        for banned in ("accountinfo", "password", "secret", "credential",
                       "terminal_data_path"):
            assert banned not in lowered
    assert any(re.search(r"dir_len=", line) for line in p4_lines)
