"""P-060b WS/REST 集成测试（T-B13..B16，6 例）。

对应 [IMPL_p060b §4.4](../../docs/IMPL_p060b_implementation.md)：WS 用 TestClient，
异步 bus 用 fake；慢消费者用注入 clock 的 Hub 单元断言，避免真实等待。
"""

from __future__ import annotations

import asyncio

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from live.ledger_store import SqliteLedgerStore
from services.api import create_app
from services.auth import InMemoryTicketStore
from services.ws_hub import ConnectionHub

READER = "reader-key-000000"


class _FakePubSub:
    async def listen(self):
        while True:
            await asyncio.sleep(0.05)
            if False:  # pragma: no cover - 保持 async generator 语义
                yield {}

    async def aclose(self) -> None:
        return None


class _FakeAsyncBus:
    def __init__(self) -> None:
        self.published: list[tuple[str, dict]] = []
        self.closed = False

    async def subscribe(self, channel: str):
        del channel
        return _FakePubSub()

    async def publish(self, channel: str, message: dict) -> None:
        self.published.append((channel, message))

    async def close(self) -> None:
        self.closed = True


def _store(tmp_path) -> SqliteLedgerStore:
    store = SqliteLedgerStore(tmp_path / "ledger.db")
    store.set_meta("recovery_state", "complete")
    return store


def _app(tmp_path, *, bus=None, orders_hub=None, market_hub=None):
    store = _store(tmp_path)
    return create_app(
        settings=None,
        allow_insecure_defaults=True,
        store=store,
        ticket_store=InMemoryTicketStore(),
        orders_hub=orders_hub,
        market_hub=market_hub,
        bus=bus,
    )


def test_p060b_b13a_mount_ws_routes(tmp_path):
    """T-B13a | oracle=contract：双 hub + bus 注入时挂载两条 WS 路由"""
    app = _app(
        tmp_path,
        bus=_FakeAsyncBus(),
        orders_hub=ConnectionHub(),
        market_hub=ConnectionHub(),
    )
    paths = {route.path for route in app.routes if hasattr(route, "path")}
    assert "/ws/orders" in paths
    assert "/ws/market" in paths


def test_p060b_b14a_market_auth_failed_4401(tmp_path):
    """T-B14a | oracle=contract：/ws/market 无 ticket → auth_failed + 4401"""
    app = _app(
        tmp_path,
        bus=_FakeAsyncBus(),
        orders_hub=ConnectionHub(),
        market_hub=ConnectionHub(),
    )
    with TestClient(app) as client:
        with client.websocket_connect("/ws/market") as ws:
            error = ws.receive_json()
            assert error["type"] == "error"
            assert error["code"] == "auth_failed"
            with pytest.raises(WebSocketDisconnect) as exc:
                ws.receive_json()
            assert exc.value.code == 4401


def test_p060b_b14b_slow_consumer_1013():
    """T-B14b | oracle=state：队满且超时 → closed/1013 + slow_consumer 帧"""
    now = [0.0]
    hub = ConnectionHub(orders_max=1, slow_seconds=5.0, clock=lambda: now[0])
    conn = hub.register()
    assert hub.broadcast_orders(1, {"event_id": "e1"}, now=0.0) == 1
    assert hub.broadcast_orders(2, {"event_id": "e2"}, now=0.0) == 0
    assert hub.broadcast_orders(3, {"event_id": "e3"}, now=6.0) == 0
    assert conn.closed is True
    assert conn.close_code == 1013
    assert any(frame.get("code") == "slow_consumer" for frame in conn.orders_q)


def test_p060b_b15a_missing_hub_no_mount(tmp_path):
    """T-B15a | oracle=boundary：hub 缺失 → 不挂载 WS 且不抛错"""
    no_hubs = _app(tmp_path, bus=None, orders_hub=None, market_hub=None)
    paths = {route.path for route in no_hubs.routes if hasattr(route, "path")}
    assert "/ws/orders" not in paths
    assert "/ws/market" not in paths

    second = tmp_path / "second"
    second.mkdir()
    only_orders = _app(second, bus=None, orders_hub=ConnectionHub(), market_hub=None)
    paths = {route.path for route in only_orders.routes if hasattr(route, "path")}
    assert "/ws/orders" not in paths
    assert "/ws/market" not in paths


def test_p060b_b16a_status_codes(tmp_path):
    """T-B16a | oracle=contract：401/404/405/422 状态码"""
    app = _app(tmp_path, bus=None)
    with TestClient(app) as client:
        assert client.get("/api/orders").status_code == 401
        headers = {"X-API-Key": READER}
        assert client.get("/api/orders/missing", headers=headers).status_code == 404
        assert client.post("/api/snapshot", headers=headers).status_code == 405
        assert client.get("/api/orders", params={"limit": 999}, headers=headers).status_code == 422


def test_p060b_b16b_uncaught_exception_500(tmp_path):
    """T-B16b | oracle=boundary：未捕获异常 → 500（event_log 见 D-B1）"""
    app = _app(tmp_path, bus=None)

    def boom() -> None:
        raise RuntimeError("boom")

    app.add_api_route("/boom", boom, methods=["GET"])
    with TestClient(app, raise_server_exceptions=False) as client:
        assert client.get("/boom").status_code == 500
