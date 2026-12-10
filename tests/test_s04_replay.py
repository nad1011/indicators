import json
from datetime import UTC, datetime, timedelta

import pytest


def sample(tmp_path):
    t = datetime(2025, 1, 2, 12, tzinfo=UTC)

    def stamp(n):
        return (t + timedelta(minutes=n)).isoformat()

    setup = dict(
        setup_id="s1",
        inversion_time=stamp(5),
        direction="long",
        zone_low=98,
        zone_high=99,
        details={"h1_structure": {}},
        fvg_time=stamp(0),
    )
    trade = dict(
        setup=setup,
        entry_time=stamp(5),
        entry_price=100,
        initial_stop=98,
        initial_target=104.5,
        lots=1,
        sign=1,
        costs=dict(slippage_points=0),
        swap={},
        commission_points=0,
        entry_risk_budget_money=100,
        management_updates=[dict(armed_at=stamp(10), kind="breakeven_stop", stop=100)],
        exit_time=stamp(20),
        exit_price=104.5,
        exit_reason="take_profit",
        pnl_money=225,
        minute_quality={"setup_flag_ids": [], "holding_flag_ids": ["M5:1735819800"]},
    )
    bars = [
        dict(open_time=stamp(n), open=100 + n, high=102 + n, low=99 + n, close=101 + n)
        for n in (0, 5, 10, 15)
    ]
    payload = dict(
        window=dict(month="2025-01", start=stamp(0), end=stamp(25)),
        bars={"M5": bars, "H1": []},
        setups=[setup],
        contexts=[],
        review=[],
        result=dict(
            trades=[trade],
            entry_decisions=[dict(setup_id="s1", decision_time=stamp(5), allowed=True)],
            equity_book=[dict(time=stamp(10), balance=10000, equity=10050)],
        ),
    )
    (tmp_path / "2025-01.json").write_text(json.dumps(payload))
    (tmp_path / "index.json").write_text(json.dumps({"months": [{"month": "2025-01"}]}))
    return stamp


def test_open_exit_is_not_visible_at_prior_close_and_open_equity_is_marked(tmp_path):
    from indicators.s04_replay import ReplayStore

    stamp = sample(tmp_path)
    path = tmp_path / "2025-01.json"
    data = json.loads(path.read_text())
    trade = data["result"]["trades"][0]
    trade.update(exit_time=stamp(15), exit_reason="gap_stop_loss", pnl_money=-120)
    trade["path"] = [
        dict(mark_time=stamp(10), exit=False, mark_points=1),
        dict(mark_time=stamp(15), exit=False, mark_points=2),
        dict(mark_time=stamp(15), exit=True, mark_points=-120),
    ]
    path.write_text(json.dumps(data))
    store = ReplayStore(tmp_path)
    before = store.snapshot("2025-01", stamp(15), phase="close")
    assert len(before["positions"]) == 1
    assert not before["closed_trades"]
    after = store.snapshot("2025-01", stamp(15), phase="open")
    assert not after["positions"]
    assert after["account"]["balance"] == 9880
    assert after["account"]["equity"] == 9880
    entry = store.snapshot("2025-01", stamp(5), phase="open")
    assert entry["account"]["equity"] == 10005
    assert entry["positions"][0]["quality"]["holding_flag_ids"] == []


def test_replay_open_close_and_be_do_not_reveal_future_ohlc_or_profit(tmp_path):
    from indicators.s04_replay import ReplayStore

    stamp = sample(tmp_path)
    store = ReplayStore(tmp_path)
    close = store.snapshot("2025-01", stamp(5), phase="close")
    assert len(close["bars"]["M5"]) == 1 and len(close["setups"]) == 1
    assert not close["positions"]
    opened = store.snapshot("2025-01", stamp(5), phase="open")
    assert opened["forming"]["M5"]["high"] == opened["forming"]["M5"]["open"] == 105
    assert opened["positions"][0]["active_stop"] == 98
    assert "pnl_money" not in opened["positions"][0]
    armed = store.snapshot("2025-01", stamp(10), phase="close")
    assert armed["positions"][0]["active_stop"] == 98
    assert armed["positions"][0]["pending_stop"] == 100
    active = store.snapshot("2025-01", stamp(10), phase="open")
    assert active["positions"][0]["active_stop"] == 100
    assert active["account"]["balance"] == 10000
    assert not store.snapshot("2025-01", stamp(0), phase="open")["setups"]
    assert len(store.snapshot("2025-01", stamp(20))["closed_trades"]) == 1
    with pytest.raises(ValueError):
        store.snapshot("../secret", stamp(5))
    with pytest.raises(ValueError):
        store.snapshot("2025-01", stamp(5), phase="future")


def test_server_is_offline_read_only_and_rejects_traversal_and_remote_host(tmp_path):
    from threading import Thread
    from urllib.error import HTTPError
    from urllib.request import Request, urlopen

    from indicators.s04_server import make_server

    sample(tmp_path)
    server = make_server(tmp_path, port=0)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_port}"
    try:
        assert json.load(urlopen(url + "/api/index"))["months"][0]["month"] == "2025-01"
        for path, method, headers, code in [
            ("/api/account", "GET", {}, 404),
            ("/../2025-01.json", "GET", {}, 404),
            ("/", "POST", {}, 405),
            ("/", "GET", {"Host": "evil.test"}, 403),
        ]:
            with pytest.raises(HTTPError) as exc:
                urlopen(Request(url + path, method=method, headers=headers))
            assert exc.value.code == code
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
