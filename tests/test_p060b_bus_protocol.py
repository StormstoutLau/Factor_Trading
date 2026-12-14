"""P-060b 总线路由协议测试（T-B06..B09，7 例）。

对应 [IMPL_p060b §4.2](../../docs/IMPL_p060b_implementation.md)：Redis 客户端全部
用协议级 fake 注入，不触网；AsyncRedisBus 用 ``asyncio.run``，不引入 pytest-asyncio。
"""

from __future__ import annotations

import asyncio
import json

import pytest
import redis
import redis.asyncio as aioredis

from services.bus import AsyncRedisBus, InMemoryBus, InMemoryBusAdapter, SyncRedisBus
from services.contracts import StreamMessage


class _FakeRedis:
    def __init__(self) -> None:
        self.published: list[tuple[str, str]] = []
        self.added: list[tuple[str, dict, int | None, bool | None]] = []
        self.acked: list[tuple[str, str, str]] = []
        self.keys: dict[str, str] = {}
        self.deleted: list[str] = []
        self.close_count = 0
        self.read_rows: list[tuple[str, dict]] = []
        self.autoclaim_rows: list[tuple[str, dict]] = []
        self.pending_rows: list[dict] = []
        self.consumers: list[dict] = []
        self.read_args = None
        self.autoclaim_args = None
        self.fail_publish: Exception | None = None

    def publish(self, channel: str, payload: str) -> None:
        if self.fail_publish is not None:
            raise self.fail_publish
        self.published.append((channel, payload))

    def xgroup_create(self, *args, **kwargs) -> bool:
        del args, kwargs
        return True

    def xadd(self, stream: str, fields: dict, maxlen=None, approximate=None) -> str:
        self.added.append((stream, dict(fields), maxlen, approximate))
        return "1-0"

    def xreadgroup(self, group, consumer, streams, count=None, block=None):
        self.read_args = (group, consumer, streams, count, block)
        return [("p054:orders", [(mid, dict(fields)) for mid, fields in self.read_rows])]

    def xack(self, stream: str, group: str, message_id: str) -> None:
        self.acked.append((stream, group, message_id))

    def xautoclaim(self, stream, group, consumer, min_idle_time=None, count=None):
        self.autoclaim_args = (stream, group, consumer, min_idle_time, count)
        return ("0-0", [(mid, dict(fields)) for mid, fields in self.autoclaim_rows], [])

    def xpending_range(self, stream, group, min, max, count, consumername=None):
        del stream, group, min, max, count, consumername
        return self.pending_rows

    def xinfo_consumers(self, stream: str, group: str) -> list[dict]:
        del stream, group
        return self.consumers

    def set(self, key: str, value: str, ex=None) -> None:
        del ex
        self.keys[key] = value

    def get(self, key: str) -> str | None:
        return self.keys.get(key)

    def delete(self, key: str) -> None:
        self.deleted.append(key)
        self.keys.pop(key, None)

    def close(self) -> None:
        self.close_count += 1


def _install_redis(monkeypatch, fake: _FakeRedis) -> None:
    class _Factory:
        @classmethod
        def from_url(cls, url: str, decode_responses: bool = True):
            del url, decode_responses
            return fake

    monkeypatch.setattr(redis, "Redis", _Factory)


def _fields(message: StreamMessage) -> tuple:
    return (
        message.seq,
        message.event_id,
        message.event_type,
        message.payload,
        message.message_id,
    )


def test_p060b_b06a_publish_json_and_stream_fields(monkeypatch):
    """T-B06a | oracle=contract：publish JSON 不转义中文；xadd 字段/maxlen 固定"""
    fake = _FakeRedis()
    _install_redis(monkeypatch, fake)
    bus = SyncRedisBus("redis://unused")

    bus.publish("ch", {"msg": "中文"})
    channel, raw = fake.published[0]
    assert channel == "ch"
    assert "中文" in raw
    assert json.loads(raw) == {"msg": "中文"}

    message_id = bus.stream_add("s", {"seq": 1})
    assert message_id == "1-0"
    stream, fields, maxlen, approximate = fake.added[0]
    assert (stream, maxlen, approximate) == ("s", 200_000, True)
    assert fields == {"seq": 1}


def test_p060b_b06b_stream_roundtrip(monkeypatch):
    """T-B06b | oracle=contract：read/ack/autoclaim/pending 参数与字段"""
    fake = _FakeRedis()
    fake.read_rows = [("1-0", {"seq": "3", "event_id": "e", "event_type": "t", "payload": "{}"})]
    _install_redis(monkeypatch, fake)
    bus = SyncRedisBus("redis://unused")

    messages = bus.stream_read("p054:orders", consumer="c", count=2, block_ms=5)
    assert [_fields(m) for m in messages] == [(3, "e", "t", "{}", "1-0")]
    assert fake.read_args == ("p054-relay", "c", {"p054:orders": ">"}, 2, 5)

    bus.stream_ack("c", "1-0")
    assert fake.acked == [("p054:orders", "p054-relay", "1-0")]

    fake.autoclaim_rows = [
        ("2-0", {"seq": "4", "event_id": "f", "event_type": "u", "payload": "[]"})
    ]
    claimed = bus.stream_autoclaim("c", idle_ms=10, count=2)
    assert [_fields(m) for m in claimed] == [(4, "f", "u", "[]", "2-0")]
    assert fake.autoclaim_args == ("p054:orders", "p054-relay", "c", 10, 2)

    fake.pending_rows = [{"id": "1-0"}, {"id": "2-0"}]
    fake.consumers = [{"name": "c", "pending": 2}]
    assert bus.stream_pending("c") == 2


def test_p060b_b07a_memory_vs_redis_parity(monkeypatch):
    """T-B07a | oracle=cross-check：同消息经 InMemory 与 SyncRedis 读回一致"""
    fake = _FakeRedis()
    _install_redis(monkeypatch, fake)
    memory = InMemoryBusAdapter(InMemoryBus())
    sync = SyncRedisBus("redis://unused")
    message = StreamMessage(seq=1, event_id="e", event_type="t", payload='{"a":1}')

    memory.add(message)
    sync.add(message)
    _, added_fields, _, _ = fake.added[-1]
    fake.read_rows = [("1-0", added_fields)]
    memory_read = memory.read(consumer="c", count=10)[0]
    sync_read = sync.read(consumer="c", count=10)[0]
    assert _fields(memory_read) == _fields(sync_read)


def test_p060b_b08a_memory_adapter_delegation():
    """T-B08a | oracle=contract：InMemoryBusAdapter 四原语委托一致"""
    bus = InMemoryBus()
    adapter = InMemoryBusAdapter(bus)
    adapter.add(StreamMessage(seq=1, event_id="e", event_type="t", payload="{}"))
    assert adapter.stream_pending("c") == 0

    messages = adapter.read(consumer="c", count=10)
    assert len(messages) == 1
    assert adapter.stream_pending("c") == 1

    adapter.ack(messages[0].message_id)
    assert adapter.stream_pending("c") == 0
    adapter.set_key("k", "v", 5)
    assert adapter.get_key("k") == "v"


def test_p060b_b08b_async_bus_delegation(monkeypatch):
    """T-B08b | oracle=contract：AsyncRedisBus publish/subscribe/close 委托"""

    class _PubSub:
        def __init__(self) -> None:
            self.channel: str | None = None

        async def subscribe(self, channel: str) -> None:
            self.channel = channel

    class _AsyncClient:
        def __init__(self) -> None:
            self.published: list[tuple[str, str]] = []
            self.closed = False
            self.pubsub_obj = _PubSub()

        async def publish(self, channel: str, message: str) -> None:
            self.published.append((channel, message))

        def pubsub(self) -> _PubSub:
            return self.pubsub_obj

        async def aclose(self) -> None:
            self.closed = True

    fake = _AsyncClient()
    monkeypatch.setattr(aioredis, "from_url", lambda url, decode_responses=True: fake)

    async def scenario():
        bus = AsyncRedisBus("redis://unused")
        await bus.publish("ch", {"m": 1})
        pubsub = await bus.subscribe("ch")
        await bus.close()
        return pubsub

    pubsub = asyncio.run(scenario())
    assert fake.published[0][0] == "ch"
    assert json.loads(fake.published[0][1]) == {"m": 1}
    assert pubsub.channel == "ch"
    assert fake.closed is True


def test_p060b_b09a_get_missing_and_idempotent(monkeypatch):
    """T-B09a | oracle=boundary：缺 key → None；delete/close 幂等"""
    fake = _FakeRedis()
    _install_redis(monkeypatch, fake)
    bus = SyncRedisBus("redis://unused")

    assert bus.get_key("missing") is None
    bus.delete_key("missing")
    assert fake.deleted == ["missing"]
    bus.close()
    bus.close()
    assert fake.close_count == 2


def test_p060b_b09b_connection_error_not_swallowed(monkeypatch):
    """T-B09b | oracle=contract：连接失败原类型抛出，不静默"""
    fake = _FakeRedis()
    fake.fail_publish = redis.exceptions.ConnectionError("connection refused")
    _install_redis(monkeypatch, fake)
    bus = SyncRedisBus("redis://unused")

    with pytest.raises(redis.exceptions.ConnectionError, match="refused"):
        bus.publish("ch", {"m": 1})
