"""P-060b 交易进程装配测试（T-B10..B12，5 例）。

对应 [IMPL_p060b §4.3](../../docs/IMPL_p060b_implementation.md)：`--with-market`
只测分支接线，重依赖全部测试侧替身；订单流转用 InMemoryBus，不触网。
"""

from __future__ import annotations

import sqlite3
import threading
from types import SimpleNamespace

import pytest

import services.trading_worker as tw
from live.events import OutboxEventType, order_event
from live.ledger_store import SqliteLedgerStore
from live.orders import OrderRequest, from_request
from services.bus import InMemoryBus, InMemoryBusAdapter
from services.outbox_relay import RelayLoop


class _FakeThread:
    def __init__(self, target=None, args=(), name=None, daemon=None, kwargs=None) -> None:
        self.target = target
        self.args = args
        self.kwargs = kwargs or {}
        self.name = name
        self.daemon = daemon
        self.started = 0
        _FakeThread.created.append(self)

    created: list["_FakeThread"] = []

    def start(self) -> None:
        self.started += 1
        if callable(self.target):
            self.target(*self.args, **self.kwargs)


class _Heartbeat:
    def __init__(self, *args, **kwargs) -> None:
        del args, kwargs

    def stop(self) -> None:
        return None


class _Gateway:
    def __init__(self, *args, **kwargs) -> None:
        del args, kwargs

    def start(self) -> None:
        return None

    def poll(self) -> None:
        return None

    def shutdown(self) -> None:
        return None


class _Plain:
    def __init__(self, *args, **kwargs) -> None:
        del args, kwargs


class _EventLog(_Plain):
    def append(self, *args, **kwargs) -> None:
        del args, kwargs


def _request() -> OrderRequest:
    return OrderRequest(
        asset="AAA",
        side="BUY",
        quantity=100.0,
        price=10.0,
        client_order_id="co1",
        account_id="ACC",
        strategy_id="S1",
        signal_ts=1.0,
    )


def test_p060b_b10a_with_market_thread_wiring(monkeypatch):
    """T-B10a | oracle=state：--with-market 起线程 target=run_embedded 且仅一次"""
    _FakeThread.created = []
    embedded_calls: list[object] = []

    def _embedded(stop_event, **kwargs):
        del kwargs
        embedded_calls.append(stop_event)

    monkeypatch.setattr(tw, "install_stop_handlers", lambda event: None)
    monkeypatch.setattr(tw, "_build_gate", lambda event_log, **kwargs: object())
    monkeypatch.setattr(
        tw,
        "assemble",
        lambda *args, **kwargs: SimpleNamespace(
            relay=SimpleNamespace(last_unsent=0), consumer=object(), bus=object()
        ),
    )
    monkeypatch.setattr(tw, "Heartbeat", _Heartbeat)
    monkeypatch.setattr(tw, "start_threads", lambda *args, **kwargs: [])
    monkeypatch.setattr(tw, "run_main_loop", lambda *args, **kwargs: None)
    monkeypatch.setattr(tw, "shutdown", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        tw,
        "_parse_args",
        lambda argv=None: SimpleNamespace(bus="fake", with_market=True, once=True),
    )
    monkeypatch.setattr(tw, "threading", SimpleNamespace(Event=threading.Event, Thread=_FakeThread))
    monkeypatch.setattr("live.ledger_store.SqliteLedgerStore", _Plain)
    monkeypatch.setattr("core.event_log.EventLog", _EventLog)
    monkeypatch.setattr("live.adapters.terminal.TerminalChannelAdapter", _Plain)
    monkeypatch.setattr("live.gateway.TradingGateway", _Gateway)
    monkeypatch.setattr("live.ledger.Ledger", _Plain)
    monkeypatch.setattr("live.query_scheduler.QueryScheduler", _Plain)
    monkeypatch.setattr("services.market_gateway.run_embedded", _embedded)

    tw.main([])

    assert len(embedded_calls) == 1
    market_threads = [thread for thread in _FakeThread.created if thread.target is _embedded]
    assert len(market_threads) == 1
    assert market_threads[0].started == 1


def test_p060b_b11a_invalid_bus_choice():
    """T-B11a | oracle=boundary：非法 --bus 由 argparse 拒绝（exit 2）"""
    with pytest.raises(SystemExit) as exc:
        tw.main(["--bus", "bogus"])
    assert exc.value.code == 2


def test_p060b_b11b_unusable_sqlite_path(monkeypatch, tmp_path):
    """T-B11b | oracle=contract：不可用 sqlite 路径 → OperationalError 透传"""
    monkeypatch.setenv("P054_SQLITE_PATH", str(tmp_path))
    monkeypatch.setattr(tw, "install_stop_handlers", lambda event: None)
    with pytest.raises(sqlite3.OperationalError):
        tw.main(["--once"])


def test_p060b_b12a_heartbeat_key_value_ttl():
    """T-B12a | oracle=contract：beat_once 写 key/value/ttl，支持显式覆盖"""

    class _Bus:
        def __init__(self) -> None:
            self.keys: list[tuple[str, str, int]] = []

        def set_key(self, key: str, value: str, ttl: int) -> None:
            self.keys.append((key, value, ttl))

    bus = _Bus()
    heartbeat = tw.Heartbeat(bus, interval=1.0, ttl=5, value_provider=lambda: "1700000000:3")
    heartbeat.beat_once()
    assert bus.keys[-1] == ("p054:trading:heartbeat", "1700000000:3", 5)

    heartbeat.beat_once(key="k", value="v")
    assert bus.keys[-1] == ("k", "v", 5)


def test_p060b_b12b_order_relay_to_stream(tmp_path):
    """T-B12b | oracle=state：outbox 订单经 relay 进入 bus stream"""
    store = SqliteLedgerStore(tmp_path / "ledger.db")
    store.set_meta("recovery_state", "complete")
    record = from_request(_request(), ts=1.0)
    store.upsert_order_with_events(
        record, [order_event(record, OutboxEventType.ORDER_ACCEPTED, version=1, ts=1.0)]
    )

    bus = InMemoryBusAdapter(InMemoryBus())
    relay = RelayLoop(store, bus, sleep=lambda _seconds: None)
    assert relay.run_once() == 1

    messages = bus.read(consumer="c", count=10)
    assert len(messages) == 1
    assert messages[0].seq == 1
    assert "co1" in messages[0].payload
    assert bus.read(consumer="c", count=10) == []
