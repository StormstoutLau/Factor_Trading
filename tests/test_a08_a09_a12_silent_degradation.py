"""A-08 + A-09 + A-12：服务层静默降级（gap 帧 / pause 生效语义 / 心跳 fail-closed，14 例）。

对应 [IMPL §3.4](../docs/IMPL_a_08_a_09_a_12_silent_degradation.md)：T-A08-01..06、
T-A09-01..03、T-A12-01..05；T-A08-04 与 T-A12-02 为防回归锁（基线即绿）。
"""

from __future__ import annotations

import time
from types import SimpleNamespace

from fastapi.testclient import TestClient

import services.bus as bus_mod
from services.api import create_app, evaluate_readiness
from services.api_worker import build_heartbeat_reader
from services.ws_hub import ConnectionHub

ADMIN = "admin-key-0000000"


class _SnapshotStore:
    """snapshot_and_stream 用极简替身（无订单数据，seq 可控）。"""

    def __init__(self, seq: int) -> None:
        self._seq = seq

    def snapshot(self):
        return SimpleNamespace(seq=self._seq, orders=(), entries=())

    def get_meta(self, key: str):
        return None


class _ReadyStore:
    """evaluate_readiness 用极简替身：recovery complete + 可读。"""

    def get_meta(self, key: str):
        return "complete" if key == "recovery_state" else None

    def max_outbox_seq(self) -> int:
        return 0


class _RecordingBus:
    def __init__(self) -> None:
        self.data: dict[str, str] = {}
        self.fail = False

    def set_key(self, key: str, value: str, ttl: int) -> None:
        self.data[key] = value

    def get_key(self, key: str) -> str | None:
        if self.fail:
            raise RuntimeError("redis down")
        return self.data.get(key)


class _RecordingPublisher:
    def __init__(self) -> None:
        self.published: list[tuple[str, dict]] = []

    def publish(self, channel: str, message: dict) -> None:
        self.published.append((channel, message))


def _reader(monkeypatch, bus: _RecordingBus):
    settings = SimpleNamespace(
        redis_url="redis://unused:6379/0",
        ready_staleness_seconds=3.0,
        threads_snapshot_required=False,
        threads_snapshot_key="p054:threads:trading",
    )
    monkeypatch.setattr(bus_mod, "SyncRedisBus", lambda _url: bus, raising=True)
    return build_heartbeat_reader(settings)


def _pause(client: TestClient) -> dict:
    response = client.post(
        "/api/admin/broadcast-pause", json={"paused": True}, headers={"X-API-Key": ADMIN}
    )
    assert response.status_code == 200
    return response.json()


# ---------- A-08：订单广播 gap 可见性 ----------


def test_a08_01_drop_records_gap_and_count():
    hub = ConnectionHub(orders_max=2, slow_seconds=5.0, clock=lambda: 0.0)
    conn = hub.register()
    hub.broadcast_orders(1, {"event_id": "e1"}, now=0.0)
    hub.broadcast_orders(2, {"event_id": "e2"}, now=0.0)
    delivered = hub.broadcast_orders(3, {"event_id": "e3"}, now=1.0)
    assert delivered == 0
    assert [f["seq"] for f in conn.orders_q] == [1, 2]
    assert conn.last_seq == 2
    assert hub.dropped_orders == 1
    assert (conn.gap_from, conn.gap_to) == (3, 3)


def test_a08_02_gap_frame_before_next_delta():
    hub = ConnectionHub(orders_max=2, slow_seconds=5.0, clock=lambda: 0.0)
    conn = hub.register()
    hub.broadcast_orders(1, {"event_id": "e1"}, now=0.0)
    hub.broadcast_orders(2, {"event_id": "e2"}, now=0.0)
    hub.broadcast_orders(3, {"event_id": "e3"}, now=1.0)
    assert conn.next_frame() is not None and conn.next_frame() is not None
    delivered = hub.broadcast_orders(4, {"event_id": "e4"}, now=2.0)
    assert delivered == 1
    frames = list(conn.orders_q)
    assert frames[0] == {"type": "gap", "from_seq": 3, "to_seq": 3}
    assert frames[1] == {"type": "delta", "seq": 4, "events": [{"event_id": "e4"}]}
    assert conn.last_seq == 4
    assert conn.gap_from is None and conn.gap_to is None


def test_a08_03_merged_gap_range():
    hub = ConnectionHub(orders_max=2, slow_seconds=60.0, clock=lambda: 0.0)
    conn = hub.register()
    hub.broadcast_orders(1, {"event_id": "e1"}, now=0.0)
    hub.broadcast_orders(2, {"event_id": "e2"}, now=0.0)
    hub.broadcast_orders(3, {"event_id": "e3"}, now=1.0)
    hub.broadcast_orders(4, {"event_id": "e4"}, now=2.0)
    assert (conn.gap_from, conn.gap_to) == (3, 4)
    assert hub.dropped_orders == 2
    assert conn.next_frame() is not None and conn.next_frame() is not None
    hub.broadcast_orders(5, {"event_id": "e5"}, now=3.0)
    frames = list(conn.orders_q)
    assert frames[0] == {"type": "gap", "from_seq": 3, "to_seq": 4}
    assert frames[1]["seq"] == 5


def test_a08_04_slow_consumer_timeout_1013():
    hub = ConnectionHub(orders_max=1, slow_seconds=5.0, clock=lambda: 0.0)
    conn = hub.register()
    hub.broadcast_orders(1, {"event_id": "e1"}, now=0.0)
    assert hub.broadcast_orders(2, {"event_id": "e2"}, now=0.0) == 0
    delivered = hub.broadcast_orders(3, {"event_id": "e3"}, now=6.0)
    assert delivered == 0
    assert conn.closed is True
    assert conn.close_code == 1013
    assert conn.orders_q[-1]["code"] == "slow_consumer"


def test_a08_05_snapshot_pending_excludes_gap():
    hub = ConnectionHub(orders_max=2, slow_seconds=5.0, clock=lambda: 0.0)
    conn = hub.register()
    hub.broadcast_orders(1, {"event_id": "e1"}, now=0.0)
    hub.broadcast_orders(2, {"event_id": "e2"}, now=0.0)
    hub.broadcast_orders(3, {"event_id": "e3"}, now=1.0)
    conn.next_frame()
    conn.next_frame()
    hub.broadcast_orders(4, {"event_id": "e4"}, now=2.0)
    snapshot, pending = hub.snapshot_and_stream(_SnapshotStore(seq=4), conn, resume_last_seq=0)
    assert pending == []
    assert [f["type"] for f in conn.orders_q] == ["gap", "delta"]
    fresh = hub.register()
    assert fresh.gap_from is None and list(fresh.orders_q) == []


def test_a08_06_multi_conn_isolation():
    hub = ConnectionHub(orders_max=1, slow_seconds=5.0, clock=lambda: 0.0)
    conn_a = hub.register()
    conn_b = hub.register()
    conn_a.orders_q.append({"type": "delta", "seq": 0, "events": [{"event_id": "stale"}]})
    delivered = hub.broadcast_orders(1, {"event_id": "e1"}, now=0.0)
    assert delivered == 1
    assert [f["seq"] for f in conn_b.orders_q] == [1]
    assert conn_b.last_seq == 1
    assert conn_a.last_seq == 0
    assert (conn_a.gap_from, conn_a.gap_to) == (1, 1)
    assert hub.dropped_orders == 1


# ---------- A-09：broadcast-pause 生效语义 ----------


def test_a09_01_local_pause_effective():
    market_hub = ConnectionHub()
    market_hub.register()  # 复审 P2-5：先注册连接，避免 delivered 恒 0 的空断言
    app = create_app(
        settings=None,
        allow_insecure_defaults=True,
        store=None,
        publisher=None,
        orders_hub=ConnectionHub(),
        market_hub=market_hub,
    )
    with TestClient(app) as client:
        assert market_hub.broadcast_market({"symbol": "X", "last": 1.0}) == 1  # 暂停前对照
        body = _pause(client)
        assert body == {"paused": True, "effective": "local"}
        assert market_hub.paused is True
        assert market_hub.broadcast_market({"symbol": "X", "last": 2.0}) == 0  # 暂停后生效


def test_a09_02_no_hub_effective_none():
    app = create_app(settings=None, allow_insecure_defaults=True, store=None, publisher=None)
    with TestClient(app) as client:
        assert _pause(client) == {"paused": True, "effective": "none"}


def test_a09_03_published_pause_with_local_sync():
    publisher = _RecordingPublisher()
    market_hub = ConnectionHub()
    app = create_app(
        settings=None,
        allow_insecure_defaults=True,
        store=None,
        publisher=publisher,
        orders_hub=ConnectionHub(),
        market_hub=market_hub,
    )
    with TestClient(app) as client:
        body = _pause(client)
        assert body == {"paused": True, "effective": "published"}
        assert publisher.published == [("p054:admin", {"paused": True})]
        assert market_hub.paused is True  # D5：本地同步


# ---------- A-12：心跳解析 fail-closed + 计数 ----------


def test_a12_01_non_timestamp_heartbeat_stale(monkeypatch):
    bus = _RecordingBus()
    bus.set_key("p054:trading:heartbeat", "ok", 10)
    bus.set_key("p054:consumer:heartbeat", "not-a-timestamp", 10)
    reader = _reader(monkeypatch, bus)
    result = reader()
    assert result["trading"] is False
    assert result["consumer"] is False
    assert result["heartbeat_parse_errors"] == 2


def test_a12_02_numeric_heartbeat_semantics(monkeypatch):
    bus = _RecordingBus()
    reader = _reader(monkeypatch, bus)
    bus.set_key("p054:trading:heartbeat", f"{int(time.time())}:3", 10)
    assert reader()["trading"] is True
    bus.set_key("p054:trading:heartbeat", "1700000000:3", 10)
    assert reader()["trading"] is False


def test_a12_03_readiness_parse_errors_body():
    status_with, body_with = evaluate_readiness(_ReadyStore(), parse_errors=3)
    assert status_with == 200
    assert body_with["heartbeat_parse_errors"] == 3
    _status_without, body_without = evaluate_readiness(_ReadyStore())
    assert "heartbeat_parse_errors" not in body_without


def test_a12_04_ready_endpoint_503_with_errors():
    payload = {
        "trading": False,
        "consumer": False,
        "threads": None,
        "relay_last_unsent": None,
        "threads_required": False,
        "heartbeat_parse_errors": 2,
    }
    app = create_app(
        settings=None,
        allow_insecure_defaults=True,
        store=_ReadyStore(),
        heartbeat_reader=lambda: payload,
    )
    with TestClient(app) as client:
        response = client.get("/health/ready")
    assert response.status_code == 503
    body = response.json()
    assert "stale_trading" in body["reasons"]
    assert "stale_consumer" in body["reasons"]
    assert body["heartbeat_parse_errors"] == 2


def test_a12_05_redis_error_keeps_counter(monkeypatch):
    bus = _RecordingBus()
    bus.set_key("p054:trading:heartbeat", "ok", 10)  # 首轮解析失败计 1
    reader = _reader(monkeypatch, bus)
    first = reader()
    assert first["heartbeat_parse_errors"] == 1
    bus.fail = True
    second = reader()
    assert second["trading"] is False and second["consumer"] is False
    assert second["threads"] is None
    assert second["heartbeat_parse_errors"] == 1  # 不清零（P2-3）
