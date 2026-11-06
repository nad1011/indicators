"""S2 source-consistency checks for the two independent-review findings.

These Python checks read the committed MQL bytes and assert exact
Vietnamese code points / UTF-8 hex, producer timestamp wiring and
outbox fail-closed behaviour. They are NOT native proof: the real
evidence is the Windows MetaEditor services suite (420 assertions:
145 base, 209 runtime, 52 optional-delivery and 14 candidate usability; see
mt5/Tests/AZ03/suites.json). These checks do not run native MQL5.
"""

import json
from pathlib import Path

ROOT = Path(__file__).parents[1]


def read_mqh(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8-sig")


# Label -> independently computed UTF-8 hex (verified from the code
# points, not by copying a rendered string that "looks" Vietnamese).
LABELS = {
    "Đã xác nhận mở vị thế": ("C490C3A32078C3A163206E68E1BAAD6E206DE1BB9F2076E1BB8B207468E1BABF"),
    "Đã xác nhận đóng vị thế": (
        "C490C3A32078C3A163206E68E1BAAD6E20C491C3B36E672076E1BB8B207468E1BABF"
    ),
    "Đã xác nhận thay đổi khối lượng": (
        "C490C3A32078C3A163206E68E1BAAD6E207468617920C491E1BB9569206B68E1BB9169206CC6B0E1BBA36E67"
    ),
    "BE đã được xác nhận": "424520C491C3A320C491C6B0E1BBA3632078C3A163206E68E1BAAD6E",
    "SL/TP đã được xác nhận": ("534C2F545020C491C3A320C491C6B0E1BBA3632078C3A163206E68E1BAAD6E"),
    "Trạng thái AZ03": "5472E1BAA16E67207468C3A16920415A3033",
    "Yêu cầu chưa xác nhận khớp lệnh": (
        "59C3AA752063E1BAA775206368C6B0612078C3A163206E68E1BAAD6E206B68E1BB9B70206CE1BB876E68"
    ),
    "Sự kiện: ": "53E1BBB1206B69E1BB876E3A20",
    "Thiết lập: ": "546869E1BABF74206CE1BAAD703A20",
    "Vị thế: ": "56E1BB8B207468E1BABF3A20",
}


def test_vietnamese_labels_are_real_utf8_codepoints_not_ascii_question_marks():
    telegram = read_mqh("mt5/Include/AZ03/Services/Telegram.mqh")
    # The review's corrupted form: literal question marks in place of
    # Vietnamese letters. None of those patterns may survive.
    for corrupted in ('"??', "Tr?ng", "S? ki?n", "x?c nh?n"):
        assert corrupted not in telegram, corrupted
    for label, expected_hex in LABELS.items():
        assert "?" not in label
        assert any(ord(ch) > 127 for ch in label), label
        assert label.encode("utf-8").hex().upper() == expected_hex, label
        assert label in telegram, label


def test_vietnamese_fixture_and_native_hex_expectations_match():
    cases = read_mqh("mt5/Tests/AZ03/ServiceDeliveryCases.mqh")
    assert "thiết lập" in cases
    assert "Việt Nam" in cases and "ghi_chú" in cases
    fixture_setup = 'thiết lập "A"'
    assert fixture_setup.encode("utf-8").hex().upper() == "746869E1BABF74206CE1BAAD7020224122"
    # The native suite itself asserts these exact bytes; the Python
    # check must agree with the native expectation, not just with itself.
    assert "C490C3A32078C3A163206E68E1BAAD6E206DE1BB9F2076E1BB8B207468E1BABF" in cases
    assert "746869E1BABF74206CE1BAAD7020224122" in cases
    assert "7B226768695F6368C3BA223A225669E1BB8774204E616D5C6E4245227D" in cases
    assert "delivery_independent_vietnamese_label_bytes" in cases
    assert "delivery_independent_vietnamese_fixture_bytes" in cases
    assert "service_executor_request_unicode_without_confirmed_fill" in cases


def test_execution_requests_carry_observed_broker_time_and_guard_undated():
    execution = read_mqh("mt5/Include/AZ03/Execution.mqh")
    assert "event.server_msc=intent.created_server*1000" in execution
    assert "event.server_msc=next.manual[i].amendment_close*1000" in execution
    # Producer fail-closed guard, one per request path (protection
    # conflict, entry request, manual amendment). A zero broker time
    # must fail at Commit, never queue an undeliverable event.
    assert execution.count("execution_request_time") >= 3
    # Clock mapping is unchanged: the producer still maps the observed
    # broker epoch through the explicit clock map, never inventing one.
    assert "AZMapTime(intent.created_server" in execution
    assert "AZMapTime(next.manual[i].amendment_close" in execution


def test_undated_outbox_events_are_rejected_audited_and_retained_not_silent():
    outbox = read_mqh("mt5/Include/AZ03/Services/Outbox.mqh")
    assert 'if(r.created<=0) r.status="rejected"' in outbox
    assert "rejected.audit" in outbox
    assert 'Count("rejected")' in outbox
    assert '"failed="' in outbox
    # The outbox never invents a clock from the consumer's `now`.
    assert "candidate.server_msc/1000" in outbox
    cases = read_mqh("mt5/Tests/AZ03/ServiceDeliveryCases.mqh")
    assert "delivery_no_invented_request_clock" in cases
    assert "delivery_undated_rejection_audited_retained_not_sent" in cases
    assert "delivery_undated_rejection_survives_restart" in cases
    assert "delivery_undated_never_returned_after_expiry_window" in cases


def test_no_false_fill_or_be_confirmation_and_15_minute_expiry_unchanged():
    telegram = read_mqh("mt5/Include/AZ03/Services/Telegram.mqh")
    request_label = "Yêu cầu chưa xác nhận khớp lệnh"
    assert request_label in telegram
    assert request_label not in (
        "Đã xác nhận mở vị thế",
        "BE đã được xác nhận",
    )
    # BE_confirmed still requires native SLTP observation proof.
    assert 'event.name=="BE_confirmed" && protection' in telegram
    outbox = read_mqh("mt5/Include/AZ03/Services/Outbox.mqh")
    assert "now-r.created>900" in outbox
    assert "r.created>now+30" in outbox
    cases = read_mqh("mt5/Tests/AZ03/ServiceDeliveryCases.mqh")
    assert "service_executor_pending_and_uncertain_expire15minutes" in cases
    assert "delivery_recovered_uncertain_expiry15minutes" in cases
    assert "service_manual_request_never_claims_protection_or_fill" in cases
    assert "rejected_order_no_entry_notifications" in cases


def test_outbox_retry_retention_and_mock_telegram_delivery_cases_present():
    cases = read_mqh("mt5/Tests/AZ03/ServiceDeliveryCases.mqh")
    for name in (
        "delivery_retry_exponential_disk_attempts",
        "telegram_known_failure_retry_after",
        "telegram_500_backoff",
        "delivery_uncertain_restart_no_automatic_resend",
        "delivery_crash_after_acceptance_persisted_uncertain",
        "delivery_timeout_after_acceptance_uncertain",
        "delivery_rotation_preserves_cursor",
        "delivery_commit_after_partial_not_permanently_discarded",
        "service_executor_uncertain_restart_never_resends",
        "service_manual_pending_notification_delivered",
    ):
        assert name in cases, name
    # Mock transport only: the delivery cases use the fake transport
    # class, never the production network service.
    assert "CAZAttemptTransport" in cases
    assert "CAZFakeTransport" in cases


def test_services_suite_count_reflects_new_native_assertions():
    suites = json.loads((ROOT / "mt5/Tests/AZ03/suites.json").read_text())
    cases = read_mqh("mt5/Tests/AZ03/ServiceCases.mqh")
    delivery = read_mqh("mt5/Tests/AZ03/ServiceDeliveryCases.mqh")
    runtime = read_mqh("mt5/Tests/AZ03/ServiceRuntimeCases.mqh")
    optional = read_mqh("mt5/Tests/AZ03/ServiceOptionalDeliveryCases.mqh")
    usability = read_mqh("mt5/Tests/AZ03/CandidateUsabilityCases.mqh")
    # Harness assertion + source sites + extra loop executions: malformed
    # credentials (4-1), hosts (8-1), matrix 3*(10-1), confirmations (5-1),
    # strict JSON (6-1). Branch-only matrix assertions execute once each.
    base_count = 1 + cases.count("AZAssert(") + delivery.count("AZAssert(")
    base_count += 3 + 7 + 27 + 4 + 5
    assert base_count == 145
    assert base_count + runtime.count("AZAssert(") == 354
    assert optional.count("AZAssert(") == 52
    assert usability.count("AZAssert(") == 14
    assert "AZCandidateUsabilityCases();" in runtime
    assert suites["services"]["case_count"] == (
        354 + optional.count("AZAssert(") + usability.count("AZAssert(")
    )
    assert suites["services"]["expected_failures"] == 0
    # Execution counts belong to its own regression tests; O1 later added 17
    # assertions there without changing the S2 service contract.
