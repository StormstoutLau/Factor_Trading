"""P-060b live 适配器帧映射测试（T-B17..B19，7 例）。

对应 [IMPL_p060b §4.5](../../docs/IMPL_p060b_implementation.md)：不触网、不 import
CTP SDK；帧行为用 mock 适配器，broker_api 只验证占位降级。
"""

from __future__ import annotations

import pytest

from live.adapters.broker_api import BrokerApiChannelAdapter
from live.adapters.ctp import CtpChannelAdapter
from live.adapters.mock import FakeTransport, Frame, MockChannelAdapter
from live.adapters.terminal import TerminalChannelAdapter
from live.channel import (
    CapabilityError,
    ChannelRejected,
    ChannelUnavailable,
    ChannelState,
)
from live.orders import OrderRequest, OrderState

_CTP_EXPECTED = {
    "48": OrderState.PENDING_NEW,
    "49": OrderState.PENDING_NEW,
    "50": OrderState.NEW,
    "51": OrderState.PENDING_CANCEL,
    "52": OrderState.PENDING_CANCEL,
    "53": OrderState.CANCELED,
    "54": OrderState.CANCELED,
    "55": OrderState.PARTIALLY_FILLED,
}


class _CtpTransport:
    def __init__(self, *, orders=None, trades=None, positions=None) -> None:
        self.orders = list(orders or [])
        self.trades = list(trades or [])
        self.positions = list(positions or [])
        self.subscribed = False

    def send_order(self, request: OrderRequest) -> dict:
        del request
        return {
            "error_id": "0",
            "order_ref": "R1",
            "front_id": "1",
            "session_id": "2",
        }

    def cancel_order(self, client_order_id: str) -> dict:
        del client_order_id
        return {"error_id": "0"}

    def req_qry_orders(self, day: str) -> list[dict]:
        del day
        return list(self.orders)

    def req_qry_trades(self, day: str) -> list[dict]:
        del day
        return list(self.trades)

    def req_qry_positions(self) -> list[dict]:
        return list(self.positions)

    def subscribe(self) -> None:
        self.subscribed = True


class _ReplyTransport(_CtpTransport):
    def __init__(self, replies: list[dict]) -> None:
        super().__init__()
        self.replies = list(replies)

    def send_order(self, request: OrderRequest) -> dict:
        del request
        return self.replies.pop(0)


class _Audit:
    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def append(self, event_type, payload, source=None) -> None:
        self.calls.append((event_type, payload, source))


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


def test_p060b_b17a_ctp_status_mapping():
    """T-B17a | oracle=cross-check：48-55 状态映射 + 未知态 + coid 反查"""
    rows = [
        {
            "order_ref": f"R{status}",
            "client_order_id": "fallback",
            "order_status": status,
            "ts": 1.0,
            "volume_traded": 0.0,
            "price_traded": 0.0,
        }
        for status in _CTP_EXPECTED
    ]
    rows[0]["order_ref"] = "R1"
    rows.append(
        {
            "order_ref": "RX",
            "client_order_id": "fallback",
            "order_status": "99",
            "ts": 1.0,
        }
    )
    transport = _CtpTransport(orders=rows)
    adapter = CtpChannelAdapter(transport)
    adapter.connect()
    assert transport.subscribed is True
    adapter.submit(_request())

    reports = adapter.query_orders(day="2026-01-01")
    assert [report.state for report in reports[:-1]] == list(_CTP_EXPECTED.values())
    assert reports[0].client_order_id == "co1"
    assert reports[-1].state is OrderState.UNKNOWN


def test_p060b_b17b_ctp_submit_paths():
    """T-B17b | oracle=contract：成功 ack / 流控 / 柜台拒单三分支"""
    adapter = CtpChannelAdapter(
        _ReplyTransport(
            [
                {
                    "error_id": "0",
                    "order_ref": "R1",
                    "front_id": "1",
                    "session_id": "2",
                },
                {"error_id": "-2", "error_msg": "flow"},
                {"error_id": "5", "error_msg": "rejected"},
            ]
        )
    )
    ack = adapter.submit(_request())
    assert ack.broker_order_id == "R1"
    assert ack.state is OrderState.PENDING_NEW

    with pytest.raises(ChannelUnavailable, match="flow control"):
        adapter.submit(_request())
    with pytest.raises(ChannelRejected) as exc:
        adapter.submit(_request())
    assert exc.value.code == "5"
    assert exc.value.reason == "rejected"


def test_p060b_b17c_ctp_queries():
    """T-B17c | oracle=contract：trades/positions 映射；无 transport 明确异常"""
    transport = _CtpTransport(
        trades=[
            {
                "fill_key": "f1",
                "client_order_id": "co1",
                "asset": "AAA",
                "side": "BUY",
                "quantity": 100.0,
                "price": 10.0,
                "fee": 1.0,
                "ts": 1.0,
            }
        ],
        positions=[{"instrument_id": "AAA", "volume": 5}],
    )
    adapter = CtpChannelAdapter(transport)
    fills = adapter.query_trades(day="2026-01-01")
    assert fills[0].fill_key == "f1"
    assert fills[0].quantity == pytest.approx(100.0)
    positions = adapter.query_positions()
    assert positions[0].asset == "AAA"
    assert positions[0].quantity == pytest.approx(5.0)

    with pytest.raises(ChannelUnavailable, match="transport"):
        CtpChannelAdapter().query_trades(day="2026-01-01")


def test_p060b_b18a_mock_frames():
    """T-B18a | oracle=contract：未知帧忽略；reject 帧 → ChannelRejected"""
    transport = FakeTransport(
        [Frame("reject", {"code": "E1", "reason": "risk"}), Frame("unknown", {})]
    )
    adapter = MockChannelAdapter(transport)
    with pytest.raises(ChannelRejected) as exc:
        adapter.submit(_request())
    assert exc.value.code == "E1"
    assert exc.value.reason == "risk"
    assert transport.next_frame("ack") is None
    assert transport.next_frame("unknown") is not None


def test_p060b_b18b_broker_api_placeholder():
    """T-B18b | oracle=state：有 transport 仅 connect 成功，交易方法明确不可用"""
    adapter = BrokerApiChannelAdapter(transport=object())
    adapter.connect()
    assert adapter.state is ChannelState.CONNECTED

    calls = [
        lambda: adapter.submit(_request()),
        lambda: adapter.cancel("co1"),
        lambda: adapter.query_orders(day="2026-01-01"),
        lambda: adapter.query_trades(day="2026-01-01"),
        lambda: adapter.query_positions(),
    ]
    for call in calls:
        with pytest.raises(ChannelUnavailable, match="not configured"):
            call()


def test_p060b_b19a_no_transport_degradation():
    """T-B19a | oracle=contract：ctp/broker_api 无 transport 均明确降级"""
    ctp = CtpChannelAdapter()
    with pytest.raises(ChannelUnavailable, match="transport"):
        ctp.connect()
    with pytest.raises(ChannelUnavailable, match="transport"):
        ctp.submit(_request())

    broker = BrokerApiChannelAdapter()
    with pytest.raises(ChannelUnavailable, match="not configured"):
        broker.connect()


def test_p060b_b19b_terminal_capability(tmp_path):
    """T-B19b | oracle=contract：terminal 能力位、CSV 提交、缺列校验"""
    audit = _Audit()
    path = tmp_path / "orders.csv"
    adapter = TerminalChannelAdapter(path, event_log=audit, ts_provider=lambda: 1.0)
    assert adapter.capability.supports_cancel is False

    with pytest.raises(CapabilityError, match="cancel"):
        adapter.cancel("co1")
    with pytest.raises(CapabilityError, match="query_orders"):
        adapter.query_orders(day="2026-01-01")

    ack = adapter.submit(_request())
    assert ack.state is OrderState.PENDING_NEW
    text = path.read_text(encoding="utf-8-sig")
    assert "client_order_id" in text
    assert "co1" in text
    assert len(audit.calls) == 1

    fills = tmp_path / "fills.csv"
    fills.write_text("fill_key\nf1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="missing columns"):
        adapter.import_fills(fills)
