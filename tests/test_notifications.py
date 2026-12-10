from datetime import UTC, datetime, timedelta

from indicators import notifications as n


def setup(now, **kwargs):
    return dict(
        setup_id="abc",
        symbol="NAS100",
        direction="long",
        tier="A",
        total=75,
        eligible=True,
        quality="valid",
        inversion_time=now.isoformat(),
        entry=100,
        stop_loss=98,
        take_profit=104,
        actual_rr=2,
        score={"smt": 0},
        **kwargs,
    )


def test_durable_notifications_are_deduplicated_and_never_include_secrets(tmp_path):
    now = datetime(2024, 1, 1, tzinfo=UTC)
    with n.Outbox(tmp_path / "outbox.db") as box:
        assert box.enqueue(setup(now), now)
        assert not box.enqueue(setup(now), now)
    with n.Outbox(tmp_path / "outbox.db") as box:
        messages = []
        result = box.deliver(lambda text: messages.append(text), now)
        assert result["sent"] == 1
        assert "abc" in messages[0]
        assert "reference" in messages[0].lower()
        assert box.deliver(lambda text: messages.append(text), now)["sent"] == 0


def test_stale_and_ineligible_signals_never_send(tmp_path):
    now = datetime(2024, 1, 1, tzinfo=UTC)
    with n.Outbox(tmp_path / "outbox.db") as box:
        assert not box.enqueue(dict(setup(now), eligible=False, tier="B", total=55), now)
        assert not box.enqueue(setup(now - timedelta(hours=1)), now)
        box.enqueue(setup(now), now)
        result = box.deliver(
            lambda text: (_ for _ in ()).throw(AssertionError("send")), now + timedelta(hours=1)
        )
        assert result["stale"] == 1


def test_retry_is_bounded_and_persisted(tmp_path):
    now = datetime(2024, 1, 1, tzinfo=UTC)
    with n.Outbox(tmp_path / "outbox.db", max_attempts=2) as box:
        box.enqueue(setup(now), now)

        def fail(text):
            raise RuntimeError("transport unavailable")

        assert box.deliver(fail, now)["retry"] == 1
        assert box.deliver(fail, now)["retry"] == 0
        assert box.deliver(fail, now + timedelta(seconds=10))["failed"] == 1
        assert box.deliver(fail, now + timedelta(seconds=20))["failed"] == 0
