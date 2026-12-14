"""A-06：stream_pending 精确计数 + 积压阈值告警（T-A06-01..10）。"""

from __future__ import annotations

import re

from services.bus import InMemoryBus, SyncRedisBus
from services.outbox_relay import ConsumerLoop


class _FakeRedis:
    """只提供 XINFO CONSUMERS：consumers 为服务端应答形状。"""

    def __init__(self, consumers: list[dict] | None = None) -> None:
        self.consumers = consumers if consumers is not None else []
        self.xinfo_calls = 0
        self.xpending_calls = 0

    def xinfo_consumers(self, stream: str, group: str) -> list[dict]:
        del stream, group
        self.xinfo_calls += 1
        return self.consumers

    def xpending_range(self, *args, **kwargs) -> list[dict]:
        del args, kwargs
        self.xpending_calls += 1
        return []


def _install_redis(monkeypatch, fake: _FakeRedis) -> None:
    import redis

    class _Factory:
        @classmethod
        def from_url(cls, url: str, decode_responses: bool = True):
            del url, decode_responses
            return fake

    monkeypatch.setattr(redis, "Redis", _Factory)


def _build(monkeypatch, consumers: list[dict]) -> tuple[SyncRedisBus, _FakeRedis]:
    fake = _FakeRedis(consumers)
    _install_redis(monkeypatch, fake)
    return SyncRedisBus("redis://unused"), fake


def test_t_a06_01_pending_beyond_ten_thousand(monkeypatch):
    """T-A06-01 | 封顶消除：12_000 条 PEL → 读数 12_000。"""
    bus, _ = _build(monkeypatch, [{"name": "c1", "pending": 12_000}])
    assert bus.stream_pending("c1") == 12_000


def test_t_a06_02_unknown_consumer_returns_zero(monkeypatch):
    """T-A06-02 | 未知/未创建消费者 → 0。"""
    bus, _ = _build(monkeypatch, [{"name": "other", "pending": 5}])
    assert bus.stream_pending("c1") == 0


def test_t_a06_03_multi_consumer_isolation(monkeypatch):
    """T-A06-03 | 多消费者各取各值，不串味。"""
    bus, _ = _build(monkeypatch, [{"name": "c1", "pending": 5_000}, {"name": "c2", "pending": 3}])
    assert bus.stream_pending("c1") == 5_000
    assert bus.stream_pending("c2") == 3


def test_t_a06_04_empty_pel_returns_zero(monkeypatch):
    """T-A06-04 | 消费者在列但 PEL 空 → 0。"""
    bus, _ = _build(monkeypatch, [{"name": "c1", "pending": 0}])
    assert bus.stream_pending("c1") == 0


def test_t_a06_05_memory_vs_redis_parity(monkeypatch):
    """T-A06-05 | 同状态两实现读数一致（INV-A06-3）。"""
    memory = InMemoryBus()
    memory.stream_add(
        "p054:orders", {"seq": 1, "event_id": "e1", "event_type": "t", "payload": "{}"}
    )
    memory.stream_add(
        "p054:orders", {"seq": 2, "event_id": "e2", "event_type": "t", "payload": "{}"}
    )
    memory.stream_read("p054:orders", consumer="c1", count=10, block_ms=0)
    bus, _ = _build(monkeypatch, [{"name": "c1", "pending": 2}])
    assert bus.stream_pending("c1") == memory.stream_pending("c1") == 2


def test_t_a06_06_single_roundtrip_per_call(monkeypatch):
    """T-A06-06 | 单次调用 = 1 次 XINFO CONSUMERS，不走明细接口（INV-A06-4）。"""
    bus, fake = _build(monkeypatch, [{"name": "c1", "pending": 1}])
    for _ in range(3):
        bus.stream_pending("c1")
    assert fake.xinfo_calls == 3
    assert fake.xpending_calls == 0


# ---------- 告警状态机 ----------


class _Store:
    def inbox_has(self, event_id: str) -> bool:
        return False

    def mark_inbox(self, event_id: str, ts: float) -> None:
        return None


class _PendingBus:
    """read 恒空（published=0 → 每轮进 sleep）；pending 按序列给出。"""

    def __init__(self, pending_seq: list[int]) -> None:
        self._seq = list(pending_seq)
        self.heartbeats: list[str] = []

    def read(self, *, consumer: str, count: int = 10, block_ms: int = 1000) -> list:
        del consumer, count, block_ms
        return []

    def autoclaim(self, *, consumer: str, idle_ms: int, count: int) -> list:
        del consumer, idle_ms, count
        return []

    def publish(self, channel: str, message: dict) -> None:
        return None

    def ack(self, message_id: str) -> None:
        return None

    def stream_pending(self, consumer: str) -> int:
        del consumer
        if len(self._seq) > 1:
            return self._seq.pop(0)
        return self._seq[0]

    def set_key(self, key: str, value: str, ttl: int) -> None:
        del key, ttl
        self.heartbeats.append(value)


def _drive(rounds: int, seq: list[int], threshold: int = 10_000) -> _PendingBus:
    bus = _PendingBus(seq)
    loop = ConsumerLoop(_Store(), bus, pending_warn_threshold=threshold)
    state = {"n": 0}

    def _sleep(_delay: float) -> None:
        state["n"] += 1
        if state["n"] >= rounds:
            loop.stop = True

    loop.run(poll_interval=0.0, sleep=_sleep)
    return bus


def test_t_a06_07_below_threshold_no_log(capsys):
    """T-A06-07 | 9_999 < 10_000 → 零告警日志（INV-A06-5）。"""
    _drive(3, [9_999])
    assert "consumer_pending_high" not in capsys.readouterr().err


def test_t_a06_08_alert_once_per_episode(capsys):
    """T-A06-08 | 连续 3 轮 10_000 → 仅 1 条 high；心跳 ts:10000（INV-A06-6/8）。"""
    bus = _drive(3, [10_000])
    err = capsys.readouterr().err
    assert err.count("consumer_pending_high") == 1
    head, pending = bus.heartbeats[-1].split(":", 1)
    assert head.isdigit() and pending == "10000"


def test_t_a06_09_recovered_log(capsys):
    """T-A06-09 | 超阈后回落 → 1 条 recovered（INV-A06-8）。"""
    _drive(3, [10_000, 10_000, 9_000])
    err = capsys.readouterr().err
    assert err.count("consumer_pending_high") == 1
    assert err.count("consumer_pending_recovered") == 1


def test_t_a06_10_threshold_disabled(capsys):
    """T-A06-10 | 阈值 <=0 → 零日志，读数仍精确（INV-A06-7）。"""
    bus = _drive(2, [12_000], threshold=0)
    assert re.search(r":12000$", bus.heartbeats[-1]) is not None
    assert "consumer_pending" not in capsys.readouterr().err
