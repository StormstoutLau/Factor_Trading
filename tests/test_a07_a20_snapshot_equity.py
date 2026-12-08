"""A-07 + A-20 只读快照权益估值与公司行为（10 例）。"""

from __future__ import annotations

import asyncio

from fastapi.testclient import TestClient
from pydantic import SecretStr

from live.corporate_actions import ActionType, CorporateAction
from live.ledger import Ledger
from live.ledger_store import SqliteLedgerStore
from live.orders import FillRecord
from services.api import create_app
from services.auth import InMemoryTicketStore
from services.config import ServiceSettings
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
    async def subscribe(self, channel):
        del channel
        return _FakePubSub()

    async def publish(self, channel, message) -> None:
        del channel, message

    async def close(self) -> None:
        return None


def _store(tmp_path) -> SqliteLedgerStore:
    store = SqliteLedgerStore(tmp_path / "ledger.db")
    store.set_meta("recovery_state", "complete")
    store.set_meta("initial_cash", "100000")
    return store


def _ledger(store) -> Ledger:
    return Ledger(store, initial_cash=100000.0)


def _fill(key, side, quantity, price, *, fee=0.0, asset="AAA", coid="co1", ts=1.0):
    return FillRecord(
        fill_key=key,
        client_order_id=coid,
        asset=asset,
        side=side,
        quantity=quantity,
        price=price,
        fee=fee,
        ts=ts,
    )


def _buy(ledger, *, quantity=100.0, price=10.0, fee=0.0):
    ledger.apply_fill(_fill("b1", "BUY", quantity, price, fee=fee), ts=1.0)


def _corporate(
    ledger,
    action_type,
    *,
    action_id="ca1",
    asset="AAA",
    ex_date="2026-01-05",
    **kwargs,
):
    return ledger.apply_corporate_action(
        CorporateAction(
            action_id=action_id,
            asset=asset,
            action_type=action_type,
            ex_date=ex_date,
            **kwargs,
        ),
        ts=2.0,
    )


def _latest(symbol="AAA", last=12.0, ts=2.5):
    return {symbol: {"last": last, "ts": ts}}


def _rest_app(store, market_hub):
    return create_app(
        settings=None, allow_insecure_defaults=True, store=store, market_hub=market_hub
    )


def _ws_app(tmp_path, store, market_hub):
    settings = ServiceSettings(sqlite_path=tmp_path / "ledger.db", api_key=SecretStr(READER))
    tickets = InMemoryTicketStore()
    app = create_app(
        settings=settings,
        store=store,
        ticket_store=tickets,
        orders_hub=ConnectionHub(),
        market_hub=market_hub,
        bus=_FakeAsyncBus(),
    )
    return app, tickets


def test_a07_01_ws_snapshot_market_value(tmp_path):
    store = _store(tmp_path)
    _buy(_ledger(store))
    frame = ConnectionHub().snapshot(store, latest_ticks=_latest())
    assert frame["positions"] == [{"asset": "AAA", "quantity": 100.0}]
    account = frame["account"]
    assert account["market_value"] == 1200.0
    assert account["equity"] == 100200.0
    assert account["equity_estimate"] == account["equity"]
    assert account["pricing_degraded"] is False
    assert account["missing_prices"] == []
    assert frame["market"] == {"AAA": {"last": 12.0, "ts": 2.5}}
    store.close()


def test_a07_02_missing_price_degrades(tmp_path):
    store = _store(tmp_path)
    _buy(_ledger(store))
    hub = ConnectionHub()
    frame = hub.snapshot(store)
    account = frame["account"]
    assert account["market_value"] == 0.0
    assert account["equity"] == account["cash"] == 99000.0
    assert account["pricing_degraded"] is True
    assert account["missing_prices"] == ["AAA"]
    assert frame["market"] == {}
    assert frame["degraded"] is False
    hub.broadcast_market({"symbol": "AAA", "last": 0.0, "ts": 9.0})
    assert hub.latest_ticks() == {}
    store.close()


def test_a07_03_rest_endpoints_consistent(tmp_path):
    store = _store(tmp_path)
    ledger = _ledger(store)
    _buy(ledger)
    _corporate(ledger, ActionType.SPLIT, share_ratio=1.0)
    market_hub = ConnectionHub()
    market_hub.broadcast_market({"symbol": "AAA", "last": 12.0, "ts": 2.5})
    client = TestClient(_rest_app(store, market_hub))
    headers = {"X-API-Key": READER}
    snap = client.get("/api/snapshot", headers=headers).json()
    acct = client.get("/api/account", headers=headers).json()
    pos = client.get("/api/positions", headers=headers).json()
    assert snap["positions"] == [{"asset": "AAA", "quantity": 200.0}]
    assert snap["market"] == {"AAA": {"last": 12.0, "ts": 2.5}}
    assert snap["account"] == acct
    assert pos["positions"] == snap["positions"]
    assert acct["market_value"] == 2400.0
    assert acct["equity"] == 101400.0
    assert acct["equity_estimate"] == acct["equity"]
    store.close()


def test_a07_04_ws_route_uses_market_hub(tmp_path):
    store = _store(tmp_path)
    ledger = _ledger(store)
    _buy(ledger)
    _corporate(ledger, ActionType.SPLIT, share_ratio=1.0)
    market_hub = ConnectionHub()
    market_hub.broadcast_market({"symbol": "AAA", "last": 12.0, "ts": 2.5})
    app, tickets = _ws_app(tmp_path, store, market_hub)
    tickets.issue("t1", 60)
    with TestClient(app) as client:
        with client.websocket_connect("/ws/orders?ticket=t1&resume_last_seq=0") as ws:
            frame = ws.receive_json()
    assert frame["type"] == "snapshot"
    assert frame["positions"] == [{"asset": "AAA", "quantity": 200.0}]
    assert frame["account"]["market_value"] == 2400.0
    assert frame["account"]["equity"] == 101400.0
    assert frame["market"]["AAA"]["last"] == 12.0
    store.close()


def test_a07_05_pause_updates_cache_without_push(tmp_path):
    store = _store(tmp_path)
    _buy(_ledger(store))
    hub = ConnectionHub()
    conn = hub.register()
    hub.broadcast_market({"symbol": "AAA", "last": 10.0, "ts": 1.0})
    assert len(conn.market_q) == 1
    hub.set_paused(True)
    assert hub.broadcast_market({"symbol": "AAA", "last": 11.0, "ts": 2.0}) == 0
    assert len(conn.market_q) == 1
    assert hub.latest_ticks()["AAA"]["last"] == 11.0
    frame = hub.snapshot(store)
    assert frame["account"]["market_value"] == 1100.0
    assert frame["account"]["equity"] == 100100.0
    store.close()


def test_a20_01_split_matches_ledger(tmp_path):
    store = _store(tmp_path)
    ledger = _ledger(store)
    _buy(ledger)
    _corporate(ledger, ActionType.SPLIT, share_ratio=1.0)
    frame = ConnectionHub().snapshot(store)
    ledger_lot = {p.asset: p.quantity for p in ledger.snapshot().positions}
    assert frame["positions"] == [{"asset": "AAA", "quantity": 200.0}]
    assert frame["positions"][0]["quantity"] == ledger_lot["AAA"]
    assert frame["account"]["cash"] == 99000.0
    store.close()


def test_a20_02_stock_dividend_matches_ledger(tmp_path):
    store = _store(tmp_path)
    ledger = _ledger(store)
    _buy(ledger)
    _corporate(ledger, ActionType.STOCK_DIVIDEND, share_ratio=0.5)
    frame = ConnectionHub().snapshot(store)
    ledger_lot = {p.asset: p.quantity for p in ledger.snapshot().positions}
    assert frame["positions"] == [{"asset": "AAA", "quantity": 150.0}]
    assert frame["positions"][0]["quantity"] == ledger_lot["AAA"]
    store.close()


def test_a20_03_cash_dividend_regression(tmp_path):
    store = _store(tmp_path)
    ledger = _ledger(store)
    _buy(ledger)
    _corporate(ledger, ActionType.CASH_DIVIDEND, cash_per_share=0.5)
    frame = ConnectionHub().snapshot(store)
    assert frame["account"]["cash"] == 99050.0
    assert frame["positions"] == [{"asset": "AAA", "quantity": 100.0}]
    store.close()


def test_a20_04_cash_adjust_and_fee_no_position(tmp_path):
    store = _store(tmp_path)
    ledger = _ledger(store)
    _buy(ledger, fee=5.0)
    ledger.cash_adjust(asset="AAA", delta=-100.0, ref="adj1", ts=3.0)
    frame = ConnectionHub().snapshot(store)
    assert frame["account"]["cash"] == 98895.0
    assert frame["positions"] == [{"asset": "AAA", "quantity": 100.0}]
    store.close()


def test_a20_05_projection_matches_ledger_replay(tmp_path):
    store = _store(tmp_path)
    ledger = _ledger(store)
    _buy(ledger, fee=5.0)
    _corporate(ledger, ActionType.SPLIT, share_ratio=1.0)
    ledger.cash_adjust(asset="AAA", delta=-100.0, ref="adj1", ts=3.0)
    from services.account_snapshot import build_account_view

    entries = store.snapshot().entries
    view = build_account_view(entries, initial_cash=100000.0)
    replay = Ledger.replay(entries, initial_cash=100000.0)
    assert view.cash == replay.cash == 98895.0
    assert (
        {p["asset"]: p["quantity"] for p in view.positions}
        == {p.asset: p.quantity for p in replay.positions}
        == {"AAA": 200.0}
    )
    store.close()
