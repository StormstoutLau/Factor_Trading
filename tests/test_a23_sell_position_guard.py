"""A-23 卖出持仓校验：gateway 预检 + ledger 硬不变量（10 例）。"""

from __future__ import annotations

import pytest

from core.circuit_breaker import CircuitConfig
from core.compliance import RateLimitConfig
from core.event_log import EventLog, EventType
from core.execution_policy import OrderIntent
from core.guard_pipeline import GuardContext, GuardPipeline
from core.safety import default_fault_policy
from live.adapters.mock import FakeTransport, Frame, MockChannelAdapter
from live.channel import FillReport
from live.gateway import TradingGateway
from live.ledger import Ledger, LedgerError
from live.ledger_store import SqliteLedgerStore
from live.orders import FillRecord, OrderRequest, OrderState
from live.safety_gate import SafetyGate
from live.safety_store import SafetyStateStore

DAY = 1_700_000_000.0


def _build(tmp_path):
    log = EventLog(log_path=tmp_path / "events.jsonl")
    gate = SafetyGate(
        event_log=log,
        store=SafetyStateStore(tmp_path / "state.json"),
        rate_config=RateLimitConfig(max_per_second=0, max_per_day=0),
        circuit_config=CircuitConfig(),
        fault_policy=default_fault_policy(),
        pipeline=GuardPipeline([]),
    )
    store = SqliteLedgerStore(tmp_path / "ledger.db")
    ledger = Ledger(initial_cash=100_000.0)
    ledger.attach_store(store)
    transport = FakeTransport()
    adapter = MockChannelAdapter(transport)
    gateway = TradingGateway(
        adapter=adapter,
        gate=gate,
        ledger=ledger,
        store=store,
        event_log=log,
        clock=lambda: DAY,
        rate_config=RateLimitConfig(max_per_second=0, max_per_day=0),
    )
    return gateway, ledger, store, transport, adapter, log


def _fill(key, side, quantity, price, *, fee=0.0, asset="AAA", coid="co1", ts=DAY):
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


def _seed_buy(ledger, qty=100.0, price=10.0):
    ledger.apply_fill(_fill("b1", "BUY", qty, price), ts=DAY)


def _sell_intent(qty):
    return OrderIntent(asset="AAA", asset_type="stock", target_quantity=0.0, current_quantity=qty)


def _sell_request(qty, price=11.0):
    return OrderRequest(
        asset="AAA",
        side="SELL",
        quantity=qty,
        asset_type="stock",
        price=price,
        order_type="limit",
        account_id="ACC",
        strategy_id="S1",
        signal_ts=DAY,
    )


def _sell_ctx(qty, price=11.0):
    return GuardContext(
        action="SELL",
        symbol="AAA",
        quantity=qty,
        price=price,
        order_value=qty * price,
        current_positions={"AAA": qty},
        current_weights={"AAA": 0.0},
        portfolio_value=100_000.0,
        cash=99_000.0,
    )


def _lot(ledger, asset="AAA"):
    return {p.asset: p for p in ledger.snapshot().positions}[asset]


def test_a23_ledger_rejects_oversell(tmp_path):
    _gateway, ledger, store, _transport, _adapter, _log = _build(tmp_path)
    _seed_buy(ledger)
    with pytest.raises(LedgerError, match="sell exceeds position"):
        ledger.apply_fill(_fill("s1", "SELL", 150.0, 11.0), ts=DAY + 1.0)
    assert _lot(ledger).quantity == 100.0
    assert ledger.cash == pytest.approx(99_000.0)
    assert len(ledger.entries()) == 1
    assert len(store.entries()) == 1
    # 同 key 重试为合法数量 → 成功，证明失败未写入 _seen/持仓/现金
    ledger.apply_fill(_fill("s1", "SELL", 100.0, 11.0), ts=DAY + 2.0)
    assert _lot(ledger).quantity == 0.0
    store.close()


def test_a23_ledger_exact_and_zero_position(tmp_path):
    _gateway, ledger, store, _transport, _adapter, _log = _build(tmp_path)
    _seed_buy(ledger)
    ledger.apply_fill(_fill("s1", "SELL", 100.0, 11.0), ts=DAY + 1.0)
    lot = _lot(ledger)
    assert lot.quantity == 0.0
    assert lot.avg_cost == 0.0
    assert lot.realized_pnl == pytest.approx(100.0)
    with pytest.raises(LedgerError, match="sell exceeds position"):
        ledger.apply_fill(_fill("s2", "SELL", 1.0, 11.0), ts=DAY + 2.0)
    store.close()


def test_a23_ledger_duplicate_fill_idempotent(tmp_path):
    _gateway, ledger, store, _transport, _adapter, _log = _build(tmp_path)
    _seed_buy(ledger)
    assert ledger.apply_fill(_fill("s1", "SELL", 100.0, 11.0), ts=DAY + 1.0) is True
    assert ledger.apply_fill(_fill("s1", "SELL", 100.0, 11.0), ts=DAY + 1.0) is False
    assert len(ledger.entries()) == 2
    store.close()


def test_a23_gateway_rejects_oversell(tmp_path):
    gateway, ledger, store, transport, _adapter, log = _build(tmp_path)
    _seed_buy(ledger)
    result = gateway.submit(
        _sell_intent(150.0),
        _sell_request(150.0),
        _sell_ctx(150.0),
        account_id="ACC",
        strategy_id="S1",
        ts=DAY + 1.0,
    )
    assert result.accepted is False
    assert result.state is OrderState.REJECTED
    assert result.reasons == ("position_insufficient",)
    assert transport.sent == []
    assert result.client_order_id not in gateway._orders
    assert store.load_orders() == []
    assert store.pending_outbox() == []
    assert len(store.entries()) == 1
    audits = [
        entry
        for entry in log.read(event_type=EventType.AUDIT_ORDER)
        if entry.payload.get("action") == "rejected"
    ]
    assert len(audits) == 1
    payload = audits[0].payload
    assert payload["reason"] == "position_insufficient"
    assert payload["available"] == pytest.approx(100.0)
    assert payload["requested"] == pytest.approx(150.0)
    assert _lot(ledger).quantity == 100.0
    store.close()


def test_a23_gateway_allows_exact_position(tmp_path):
    gateway, ledger, store, transport, _adapter, _log = _build(tmp_path)
    _seed_buy(ledger)
    result = gateway.submit(
        _sell_intent(100.0),
        _sell_request(100.0),
        _sell_ctx(100.0),
        account_id="ACC",
        strategy_id="S1",
        ts=DAY + 1.0,
    )
    assert result.accepted is True
    transport.frames.append(
        Frame(
            "fill",
            {
                "fill_key": "s1",
                "client_order_id": result.client_order_id,
                "asset": "AAA",
                "side": "SELL",
                "quantity": 100.0,
                "price": 11.0,
                "fee": 0.0,
                "ts": DAY + 2.0,
            },
        )
    )
    assert len(gateway.poll(ts=DAY + 2.0)) == 1
    assert _lot(ledger).quantity == 0.0
    assert ledger.cash == pytest.approx(100_100.0)
    store.close()


def test_a23_poll_oversell_fill_raises(tmp_path):
    gateway, ledger, store, transport, _adapter, _log = _build(tmp_path)
    _seed_buy(ledger)
    transport.frames.append(
        Frame(
            "fill",
            {
                "fill_key": "s1",
                "client_order_id": "co-broker",
                "asset": "AAA",
                "side": "SELL",
                "quantity": 150.0,
                "price": 11.0,
                "fee": 0.0,
                "ts": DAY + 1.0,
            },
        )
    )
    with pytest.raises(LedgerError, match="sell exceeds position"):
        gateway.poll(ts=DAY + 1.0)
    assert _lot(ledger).quantity == 100.0
    assert ledger.cash == pytest.approx(99_000.0)
    assert len(store.entries()) == 1
    store.close()


def test_a23_ingest_fills_oversell_raises(tmp_path):
    gateway, ledger, store, _transport, _adapter, _log = _build(tmp_path)
    _seed_buy(ledger)
    with pytest.raises(LedgerError, match="sell exceeds position"):
        gateway.ingest_fills(
            [
                FillReport(
                    fill_key="s1",
                    client_order_id="co-broker",
                    asset="AAA",
                    side="SELL",
                    quantity=150.0,
                    price=11.0,
                    fee=0.0,
                    ts=DAY + 1.0,
                )
            ]
        )
    assert _lot(ledger).quantity == 100.0
    assert len(store.entries()) == 1
    store.close()


def test_a23_ledger_partial_fills_accumulate(tmp_path):
    _gateway, ledger, store, _transport, _adapter, _log = _build(tmp_path)
    _seed_buy(ledger)
    ledger.apply_fill(_fill("s1", "SELL", 60.0, 11.0), ts=DAY + 1.0)
    assert _lot(ledger).quantity == 40.0
    with pytest.raises(LedgerError, match="sell exceeds position"):
        ledger.apply_fill(_fill("s2", "SELL", 50.0, 11.0), ts=DAY + 2.0)
    assert _lot(ledger).quantity == 40.0
    ledger.apply_fill(_fill("s3", "SELL", 40.0, 11.0), ts=DAY + 3.0)
    assert _lot(ledger).quantity == 0.0
    store.close()


def test_a23_gateway_zero_position_and_epsilon(tmp_path):
    gateway, ledger, store, transport, _adapter, _log = _build(tmp_path)
    result = gateway.submit(
        _sell_intent(1.0),
        _sell_request(1.0),
        _sell_ctx(1.0),
        account_id="ACC",
        strategy_id="S1",
        ts=DAY + 1.0,
    )
    assert result.accepted is False
    assert result.reasons == ("position_insufficient",)
    assert transport.sent == []
    _seed_buy(ledger)
    ledger.apply_fill(_fill("s1", "SELL", 100.0 + 1e-10, 11.0), ts=DAY + 2.0)
    lot = _lot(ledger)
    assert lot.quantity == 0.0
    assert lot.avg_cost == 0.0
    store.close()


def test_a23_start_replay_oversell_fails_closed(tmp_path):
    gateway, _ledger, store, _transport, adapter, _log = _build(tmp_path)
    adapter.query_trades = lambda *, day: [
        FillReport(
            fill_key="s1",
            client_order_id="co-broker",
            asset="AAA",
            side="SELL",
            quantity=150.0,
            price=11.0,
            fee=0.0,
            ts=DAY,
        )
    ]
    with pytest.raises(LedgerError, match="sell exceeds position"):
        gateway.start()
    assert store.entries() == []
    store.close()
