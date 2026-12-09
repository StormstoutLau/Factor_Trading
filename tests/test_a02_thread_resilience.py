"""A-02 TDD：守护循环容错 / 线程存活快照 / readiness（T-A02-01..14）。"""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from types import SimpleNamespace

import pytest

import services.trading_worker as tw
from services.bus import InMemoryBus, InMemoryBusAdapter
from services.market_gateway import serve as market_serve
from services.outbox_relay import ConsumerLoop, RelayLoop


def _wait_until(predicate, timeout: float = 2.0, interval: float = 0.005) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return False


def _start(target, *args, **kwargs) -> threading.Thread:
    thread = threading.Thread(target=target, args=args, kwargs=kwargs, daemon=True)
    thread.start()
    return thread


def _stop(thread: threading.Thread, event: threading.Event | None = None) -> None:
    if event is not None:
        event.set()
    thread.join(timeout=2.0)
    assert not thread.is_alive()


class _Publisher:
    def __init__(self, failures: int = 0) -> None:
        self.failures = failures
        self.calls = 0

    def add(self, message) -> str:
        self.calls += 1
        if self.calls <= self.failures:
            raise RuntimeError("publish failed")
        return "1-0"


class _RelayStorePendingFail:
    def __init__(self, failures: int = 1) -> None:
        self.failures = failures
        self.calls = 0

    def pending_outbox(self, batch):
        self.calls += 1
        if self.calls <= self.failures:
            raise sqlite3.OperationalError("database is locked")
        return []

    def mark_sent(self, seq, ts) -> None:
        return None

    def purge_outbox(self, cutoff) -> int:
        return 0


class _RelayStoreMarkFail:
    def __init__(self) -> None:
        self.calls = 0

    def pending_outbox(self, batch):
        return [SimpleNamespace(seq=1, event_id="e1", event_type="order", payload="{}")]

    def mark_sent(self, seq, ts) -> None:
        self.calls += 1
        if self.calls == 1:
            raise sqlite3.OperationalError("disk I/O error")

    def purge_outbox(self, cutoff) -> int:
        return 0


class _RelayStoreOneRow:
    def pending_outbox(self, batch):
        return [SimpleNamespace(seq=1, event_id="e1", event_type="order", payload="{}")]

    def mark_sent(self, seq, ts) -> None:
        return None

    def purge_outbox(self, cutoff) -> int:
        return 0


class _ConsumerStore:
    def inbox_has(self, event_id) -> bool:
        return False

    def mark_inbox(self, event_id, ts) -> None:
        return None


class _ConsumerBus:
    def __init__(self) -> None:
        self.keys: dict[str, str] = {}
        self.fail_pending = 0
        self.fail_set_key = 0

    def read(self, *, consumer, count=10):
        return []

    def autoclaim(self, *, consumer, idle_ms, count):
        return []

    def stream_pending(self, consumer) -> int:
        if self.fail_pending:
            self.fail_pending -= 1
            raise ConnectionError("xpending failed")
        return 0

    def set_key(self, key, value, ttl) -> None:
        if self.fail_set_key:
            self.fail_set_key -= 1
            raise ConnectionError("set_key failed")
        self.keys[key] = value

    def publish(self, channel, message) -> None:
        return None

    def ack(self, message_id) -> None:
        return None


class _Gateway:
    def __init__(self, failures: int = 0) -> None:
        self.failures = failures
        self.calls = 0

    def run_once(self) -> int:
        self.calls += 1
        if self.calls <= self.failures:
            raise RuntimeError("source poll failed")
        return 0


class _HeartbeatBus:
    def __init__(self) -> None:
        self.keys: dict[str, str] = {}
        self.fail_snapshot = 0

    def set_key(self, key, value, ttl) -> None:
        if key == "p054:threads:trading" and self.fail_snapshot:
            self.fail_snapshot -= 1
            raise ConnectionError("snapshot write failed")
        self.keys[key] = value

    def get_key(self, key):
        return self.keys.get(key)


class _MarketBus(_HeartbeatBus):
    def __init__(self) -> None:
        super().__init__()
        self.fail_market = 1

    def set_key(self, key, value, ttl) -> None:
        if key == "p054:market:heartbeat" and self.fail_market:
            self.fail_market -= 1
            raise ConnectionError("market heartbeat failed")
        super().set_key(key, value, ttl)


class _ReadyStore:
    def __init__(self, state: str = "complete") -> None:
        self.state = state

    def get_meta(self, key):
        return self.state

    def max_outbox_seq(self) -> int:
        return 0


def test_ta02_01_loop_guard_backoff_and_reset():
    from services.runtime import LoopGuard

    delays: list[float] = []
    guard = LoopGuard("relay", logger=lambda event, **fields: delays.append(fields["delay"]))
    for _ in range(7):
        guard.record_error(RuntimeError("boom"))
    assert delays == [1.0, 2.0, 4.0, 8.0, 16.0, 30.0, 30.0]
    assert guard.failures == 7
    guard.record_ok()
    assert guard.failures == 0
    assert guard.record_error(RuntimeError("x"), delay=0.0, log=False) == 0.0


def test_ta02_02_relay_survives_store_errors():
    from services.runtime import ThreadHealth

    health = ThreadHealth()
    store = _RelayStorePendingFail(failures=2)
    relay = RelayLoop(
        store, _Publisher(), sleep=lambda _s: None, backoff=(0.01, 0.02), health=health
    )
    stop = threading.Event()
    thread = _start(relay.run, stop)
    health.register("relay", thread)
    try:
        assert _wait_until(lambda: store.calls >= 3)
        assert thread.is_alive()
        assert health.snapshot()["relay"]["failures"] == 0
    finally:
        _stop(thread, stop)

    store2 = _RelayStoreMarkFail()
    health2 = ThreadHealth()
    relay2 = RelayLoop(store2, _Publisher(), sleep=lambda _s: None, backoff=(0.01,), health=health2)
    stop2 = threading.Event()
    thread2 = _start(relay2.run, stop2)
    health2.register("relay", thread2)
    try:
        assert _wait_until(lambda: store2.calls >= 2)
        assert thread2.is_alive()
    finally:
        _stop(thread2, stop2)


def test_ta02_03_relay_publisher_failure_no_double_wait():
    from services.runtime import ThreadHealth

    sleeps: list[float] = []
    publisher = _Publisher(failures=10**9)
    health = ThreadHealth()
    relay = RelayLoop(
        _RelayStoreOneRow(),
        publisher,
        sleep=lambda s: sleeps.append(s),
        backoff=(0.05,),
        health=health,
    )
    stop = threading.Event()
    thread = _start(relay.run, stop)
    health.register("relay", thread)
    try:
        assert _wait_until(lambda: publisher.calls >= 2 and len(sleeps) >= 2)
        assert thread.is_alive()
        assert health.snapshot()["relay"]["failures"] >= 1
        assert len(sleeps) == publisher.calls
    finally:
        _stop(thread, stop)


def test_ta02_04_consumer_survives_heartbeat_errors():
    from services.runtime import ThreadHealth

    bus = _ConsumerBus()
    bus.fail_pending = 1
    bus.fail_set_key = 1
    loop = ConsumerLoop(_ConsumerStore(), bus, health=ThreadHealth(), backoff=(0.01,))
    stop = threading.Event()
    thread = _start(loop.run, stop)
    try:
        assert _wait_until(lambda: "p054:consumer:heartbeat" in bus.keys)
        assert thread.is_alive()
    finally:
        _stop(thread, stop)


def test_ta02_05_market_survives_run_and_heartbeat_errors():
    from services.runtime import ThreadHealth

    bus = _MarketBus()
    gateway = _Gateway(failures=1)
    stop = threading.Event()
    thread = _start(
        market_serve,
        stop,
        gateway=gateway,
        hz=100.0,
        bus=bus,
        backoff=(0.01,),
        health=ThreadHealth(),
    )
    try:
        assert _wait_until(lambda: "p054:market:heartbeat" in bus.keys)
        assert thread.is_alive()
    finally:
        _stop(thread, stop)


def test_ta02_06_heartbeat_survives_and_fails_closed():
    from services.runtime import ThreadHealth

    bus = _HeartbeatBus()
    bus.fail_snapshot = 10**9
    heartbeat = tw.Heartbeat(bus, interval=0.01, ttl=10, health=ThreadHealth())
    thread = _start(heartbeat.run)
    time.sleep(0.05)
    heartbeat.stop()
    thread.join(timeout=2.0)
    assert not thread.is_alive()
    assert "p054:threads:trading" not in bus.keys
    assert "p054:trading:heartbeat" not in bus.keys

    bus2 = _HeartbeatBus()
    heartbeat2 = tw.Heartbeat(bus2, ttl=10, health=ThreadHealth())
    heartbeat2.beat_once()
    assert "p054:threads:trading" in bus2.keys
    assert "p054:trading:heartbeat" in bus2.keys
    payload = json.loads(bus2.keys["p054:threads:trading"])
    assert set(payload) == {"ts", "threads"}


def test_ta02_07_thread_health_snapshot_and_envelope():
    from services.runtime import ThreadHealth

    clock = [100.0]
    health = ThreadHealth(clock=lambda: clock[0])
    stop = threading.Event()
    thread = threading.Thread(target=stop.wait, daemon=True)
    health.register("relay", thread)
    assert health.snapshot()["relay"]["alive"] is False
    thread.start()
    clock[0] = 101.0
    snap = health.snapshot()
    assert snap["relay"]["alive"] is True
    assert snap["relay"]["uptime_s"] == pytest.approx(1.0)
    assert set(snap["relay"]) == {
        "alive",
        "uptime_s",
        "last_ok_ts",
        "last_ok_age_s",
        "failures",
        "last_error",
    }
    health.record_ok("relay")
    clock[0] = 102.0
    snap = health.snapshot()
    assert snap["relay"]["last_ok_age_s"] == pytest.approx(1.0)
    health.record_error("relay", ValueError("boom"))
    snap = health.snapshot()
    assert snap["relay"]["failures"] == 1
    assert snap["relay"]["last_error"] == "ValueError('boom')"
    stop.set()
    thread.join(timeout=1.0)

    bus = _HeartbeatBus()
    tw.Heartbeat(bus, ttl=10, health=health).beat_once()
    payload = json.loads(bus.keys["p054:threads:trading"])
    assert set(payload) == {"ts", "threads"}


def test_ta02_08_relay_death_turns_readiness_red():
    from services.api import evaluate_readiness
    from services.runtime import ThreadHealth

    health = ThreadHealth()
    dead = threading.Thread(target=lambda: None)
    dead.start()
    dead.join()
    health.register("relay", dead)
    bus = InMemoryBusAdapter(InMemoryBus())
    heartbeat = tw.Heartbeat(
        bus,
        interval=0.01,
        ttl=10,
        value_provider=lambda: "1700000000:0",
        health=health,
    )
    hb_thread = _start(heartbeat.run)
    assert _wait_until(lambda: bus.get_key("p054:threads:trading") is not None)
    heartbeat.stop()
    hb_thread.join(timeout=1.0)
    payload = json.loads(bus.get_key("p054:threads:trading"))
    threads = payload["threads"]
    assert threads["relay"]["alive"] is False
    status, body = evaluate_readiness(
        _ReadyStore(),
        heartbeats={"trading": True, "consumer": True},
        threads=threads,
        relay_last_unsent=0,
    )
    assert status == 503
    assert "thread_dead:relay" in body["reasons"]
    assert body["relay_last_unsent"] == 0


def test_ta02_09_market_readiness_only_when_started():
    from services.api import evaluate_readiness
    from services.runtime import ThreadHealth

    health = ThreadHealth()
    dead = threading.Thread(target=lambda: None)
    dead.start()
    dead.join()
    health.register("market", dead)
    status, body = evaluate_readiness(
        _ReadyStore(),
        heartbeats={"trading": True, "consumer": True},
        threads=health.snapshot(),
    )
    assert status == 503
    assert any(reason.startswith("thread_dead:market") for reason in body["reasons"])

    status2, body2 = evaluate_readiness(
        _ReadyStore(),
        heartbeats={"trading": True, "consumer": True},
        threads=ThreadHealth().snapshot(),
    )
    assert status2 == 200
    assert not any("market" in reason for reason in body2.get("reasons", []))


def test_ta02_10_missing_snapshot_only_required():
    from services.api import evaluate_readiness

    status, _ = evaluate_readiness(
        _ReadyStore(), heartbeats={"trading": True, "consumer": True}, threads=None
    )
    assert status == 200
    status2, body2 = evaluate_readiness(
        _ReadyStore(),
        heartbeats={"trading": True, "consumer": True},
        threads=None,
        threads_required=True,
    )
    assert status2 == 503
    assert "threads_unavailable" in body2["reasons"]


def test_ta02_11_shutdown_returns_stuck_and_main_exits_nonzero(monkeypatch):
    calls: list[tuple] = []

    class _Stuck:
        name = "p054-relay"

        def join(self, timeout=None) -> None:
            calls.append(("join", timeout))

        def is_alive(self) -> bool:
            return True

    class _HB:
        def stop(self) -> None:
            calls.append(("hb",))

    class _GW:
        def start(self) -> None:
            return None

        def poll(self) -> None:
            return None

        def shutdown(self) -> None:
            calls.append(("gw",))

    stop = threading.Event()
    stuck = tw.shutdown(
        SimpleNamespace(store=None, gateway=None, relay=None, consumer=None, bus=None),
        stop_event=stop,
        heartbeat=_HB(),
        threads=[_Stuck()],
        gateway=_GW(),
    )
    assert stuck == ["p054-relay"]
    assert stop.is_set()

    class _NoAlive:
        def join(self, timeout=None) -> None:
            return None

    assert (
        tw.shutdown(
            SimpleNamespace(store=None, gateway=None, relay=None, consumer=None, bus=None),
            stop_event=threading.Event(),
            heartbeat=_HB(),
            threads=[_NoAlive()],
            gateway=_GW(),
        )
        == []
    )

    monkeypatch.setattr(
        tw,
        "_parse_args",
        lambda argv=None: SimpleNamespace(bus="fake", with_market=False, once=True),
    )
    monkeypatch.setattr(tw, "install_stop_handlers", lambda event: None)
    monkeypatch.setattr(tw, "_build_gate", lambda event_log, **kwargs: object())
    monkeypatch.setattr(
        tw,
        "assemble",
        lambda **kwargs: SimpleNamespace(
            relay=SimpleNamespace(last_unsent=0), consumer=object(), bus=object(), health=None
        ),
    )
    monkeypatch.setattr(tw, "Heartbeat", lambda *args, **kwargs: _HB())
    monkeypatch.setattr(tw, "start_threads", lambda *args, **kwargs: [])
    monkeypatch.setattr(tw, "run_main_loop", lambda *args, **kwargs: None)
    monkeypatch.setattr(tw, "shutdown", lambda *args, **kwargs: ["p054-relay"])
    monkeypatch.setattr("live.ledger_store.SqliteLedgerStore", lambda *args, **kwargs: object())
    monkeypatch.setattr("core.event_log.EventLog", lambda *args, **kwargs: object())
    monkeypatch.setattr(
        "live.adapters.terminal.TerminalChannelAdapter", lambda *args, **kwargs: object()
    )
    monkeypatch.setattr("live.gateway.TradingGateway", lambda *args, **kwargs: _GW())
    monkeypatch.setattr("live.ledger.Ledger", lambda *args, **kwargs: object())
    monkeypatch.setattr("live.query_scheduler.QueryScheduler", lambda *args, **kwargs: object())

    with pytest.raises(SystemExit) as exc:
        tw.main([])
    assert exc.value.code == 1

    def _raise_runtime(*args, **kwargs):
        raise RuntimeError("daemon threads dead: ['p054-relay']")

    monkeypatch.setattr(tw, "run_main_loop", _raise_runtime)
    monkeypatch.setattr(tw, "shutdown", lambda *args, **kwargs: [])
    with pytest.raises(RuntimeError):
        tw.main([])


def test_ta02_12_run_main_loop_detects_dead_thread():
    class _Dead:
        name = "p054-relay"

        def is_alive(self) -> bool:
            return False

    class _Alive:
        name = "p054-consumer"

        def is_alive(self) -> bool:
            return True

    class _GatewayPoll:
        def poll(self) -> None:
            return None

    stop = threading.Event()
    with pytest.raises(RuntimeError):
        tw.run_main_loop(_GatewayPoll(), stop_event=stop, once=True, threads=[_Dead(), _Alive()])
    assert stop.is_set()
    tw.run_main_loop(_GatewayPoll(), stop_event=threading.Event(), once=True)


def test_ta02_13_stall_turns_readiness_red():
    from services.api import evaluate_readiness

    threads = {"relay": {"alive": True, "last_ok_age_s": 31.0, "uptime_s": 100.0}}
    status, body = evaluate_readiness(
        _ReadyStore(), heartbeats={"trading": True, "consumer": True}, threads=threads
    )
    assert status == 503
    assert "thread_stalled:relay" in body["reasons"]

    only_heartbeat = {"heartbeat": {"alive": True, "last_ok_age_s": 31.0, "uptime_s": 100.0}}
    status2, body2 = evaluate_readiness(
        _ReadyStore(),
        heartbeats={"trading": True, "consumer": True},
        threads=only_heartbeat,
    )
    assert status2 == 200
    assert "thread_stalled:heartbeat" not in body2.get("reasons", [])

    never_ok = {"consumer": {"alive": True, "last_ok_age_s": None, "uptime_s": 31.0}}
    status3, body3 = evaluate_readiness(
        _ReadyStore(), heartbeats={"trading": True, "consumer": True}, threads=never_ok
    )
    assert status3 == 503
    assert "thread_stalled:consumer" in body3["reasons"]


def test_ta02_14_snapshot_aging_and_heartbeat_death():
    from services.api import evaluate_readiness
    from services.api_worker import _parse_snapshot

    raw = json.dumps({"ts": 100.0, "threads": {"relay": {"alive": True}}})
    assert _parse_snapshot(raw, staleness=3.0, now=102.0) == {"relay": {"alive": True}}
    assert _parse_snapshot(raw, staleness=3.0, now=104.0) is None
    assert _parse_snapshot("not-json", staleness=3.0) is None
    assert _parse_snapshot('{"ts": 1, "threads": []}', staleness=3.0) is None

    status, body = evaluate_readiness(
        _ReadyStore(),
        heartbeats={"trading": False, "consumer": False},
        threads=None,
        threads_required=True,
    )
    assert status == 503
    assert "stale_trading" in body["reasons"]
    assert "threads_unavailable" in body["reasons"]
