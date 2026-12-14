"""A-05 服务配置贯通测试（T-A05-01..08）。

对应 [DESIGN_a_05 §8](../../docs/DESIGN_a_05_service_config_wiring.md#8-测试设计t-a05-0108)
与 [IMPL_a_05 §2.6](../../docs/IMPL_a_05_service_config_wiring.md)：bus/loop/settings
参数化后配置必须真正生效；Redis 全部用协议级 fake，不触网。
"""

from __future__ import annotations

import pytest
import redis
from pydantic import ValidationError

from services.bus import InMemoryBus, InMemoryBusAdapter, SyncRedisBus
from services.config import LoopSettings, ServiceSettings
from services.contracts import StreamMessage
from services.market_gateway import _build_from_env
from services.outbox_relay import ConsumerLoop
from services.trading_worker import assemble


class _FakeRedis:
    """记录命令参数的最小 Redis 协议替身（扩展 groups/read_calls/ack_calls）。"""

    def __init__(self) -> None:
        self.published: list[tuple[str, str]] = []
        self.added: list[tuple[str, dict, int | None, bool | None]] = []
        self.acked: list[tuple[str, str, str]] = []
        self.groups: list[tuple[str, str]] = []
        self.read_calls: list[tuple] = []
        self.autoclaim_calls: list[tuple] = []
        self.pending_rows: list[dict] = []
        self.consumers: list[dict] = []
        self.read_rows: list[tuple[str, dict]] = []
        self.autoclaim_rows: list[tuple[str, dict]] = []
        self.keys: dict[str, str] = {}
        self.deleted: list[str] = []
        self.close_count = 0

    def publish(self, channel: str, payload: str) -> None:
        self.published.append((channel, payload))

    def xgroup_create(self, stream: str, group: str, id="0", mkstream=True) -> bool:
        del id, mkstream
        self.groups.append((stream, group))
        return True

    def xadd(self, stream: str, fields: dict, maxlen=None, approximate=None) -> str:
        self.added.append((stream, dict(fields), maxlen, approximate))
        return "1-0"

    def xreadgroup(self, group, consumer, streams, count=None, block=None):
        target = next(iter(streams))
        self.read_calls.append((group, consumer, dict(streams), count, block))
        return [(target, [(mid, dict(fields)) for mid, fields in self.read_rows])]

    def xack(self, stream: str, group: str, message_id: str) -> None:
        self.acked.append((stream, group, message_id))

    def xautoclaim(self, stream, group, consumer, min_idle_time=None, count=None):
        self.autoclaim_calls.append((stream, group, consumer, min_idle_time, count))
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


class _Store:
    """ConsumerLoop 最小 store 替身：无重复、记录写入。"""

    def __init__(self) -> None:
        self.seen: list[str] = []

    def inbox_has(self, event_id: str) -> bool:
        return event_id in self.seen

    def mark_inbox(self, event_id: str, ts: float) -> None:
        self.seen.append(event_id)


class _RecordingBus:
    """记录 autoclaim/publish/ack 调用的 consumer 总线替身。"""

    def __init__(self) -> None:
        self.autoclaim_calls: list[tuple[str, int]] = []
        self.published: list[tuple[str, dict]] = []
        self.acked: list[str] = []
        self.messages: list[StreamMessage] = []

    def autoclaim(self, *, consumer: str, idle_ms: int, count: int) -> list[StreamMessage]:
        self.autoclaim_calls.append((consumer, idle_ms))
        del count
        return list(self.messages)

    def read(self, *, consumer: str, count: int = 10, block_ms: int = 1000):
        del consumer, count, block_ms
        return list(self.messages)

    def publish(self, channel: str, message: dict) -> None:
        self.published.append((channel, message))

    def ack(self, message_id: str) -> None:
        self.acked.append(message_id)


def test_a05_01_bus_stream_and_group_parameterized(monkeypatch):
    """T-A05-01 | oracle=contract：默认流用实例 stream/group；显式流各自建组"""
    fake = _FakeRedis()
    fake.read_rows = [("1-0", {"seq": "3", "event_id": "e", "event_type": "t", "payload": "{}"})]
    _install_redis(monkeypatch, fake)
    bus = SyncRedisBus("redis://unused", stream_key="s2", group="g2")

    messages = bus.read(consumer="c")
    assert [message.seq for message in messages] == [3]
    assert ("s2", "g2") in fake.groups
    assert fake.read_calls[-1] == ("g2", "c", {"s2": ">"}, 10, 1000)

    bus.stream_add("s", {"k": "v"})
    assert ("s", "g2") in fake.groups
    assert fake.added[-1][0] == "s"

    bus.stream_read("s3", consumer="c")
    assert ("s3", "g2") in fake.groups
    assert fake.read_calls[-1] == ("g2", "c", {"s3": ">"}, 10, 1000)

    bus.stream_ack("c", "1-0")
    assert fake.acked[-1] == ("s2", "g2", "1-0")

    fake.autoclaim_rows = [
        ("2-0", {"seq": "4", "event_id": "f", "event_type": "u", "payload": "[]"})
    ]
    claimed = bus.autoclaim(consumer="c", idle_ms=10, count=2)
    assert [message.seq for message in claimed] == [4]
    assert fake.autoclaim_calls[-1] == ("s2", "g2", "c", 10, 2)

    fake.pending_rows = [{"id": "1-0"}]
    fake.consumers = [{"name": "c", "pending": 1}]
    assert bus.stream_pending("c") == 1


def test_a05_02_consumer_autoclaim_idle_and_channel():
    """T-A05-02 | oracle=state：autoclaim 用实例 idle_ms；publish 到实例 channel"""
    bus = _RecordingBus()
    bus.messages = [
        StreamMessage(seq=1, event_id="e", event_type="t", payload="{}", message_id="1-0")
    ]
    loop = ConsumerLoop(
        _Store(), bus, stream="s2", consumer="c2", channel="ch2", autoclaim_idle_ms=1234
    )

    assert loop.run_once(autoclaim=True) == 1
    assert bus.autoclaim_calls[-1] == ("c2", 1234)
    assert bus.published[-1][0] == "ch2"
    assert bus.acked[-1] == "1-0"
    assert (loop._stream, loop._consumer) == ("s2", "c2")


def test_a05_03_assemble_injects_settings(monkeypatch):
    """T-A05-03 | oracle=contract：relay/consumer 参数来自 settings，bus 同源"""
    fake = _FakeRedis()
    _install_redis(monkeypatch, fake)
    settings = LoopSettings(
        orders_stream_key="s2",
        consumer_group="g2",
        consumer_name="c2",
        orders_channel="ch2",
        outbox_batch_size=7,
    )
    bus = SyncRedisBus("redis://unused", stream_key=settings.orders_stream_key, group="g2")

    components = assemble(gateway=object(), store=object(), bus=bus, settings=settings)

    assert components.relay._batch == 7
    assert components.consumer._stream == "s2"
    assert components.consumer._consumer == "c2"
    assert components.consumer._channel == "ch2"
    assert components.consumer._stream == components.bus._stream == "s2"


def test_a05_04_explicit_args_beat_settings():
    """T-A05-04 | oracle=boundary：显式 batch 覆盖 settings（None 哨兵语义）"""
    settings = LoopSettings(outbox_batch_size=7)

    assert (
        assemble(gateway=object(), store=object(), batch=100, settings=settings).relay._batch == 100
    )
    assert assemble(gateway=object(), store=object(), batch=3, settings=settings).relay._batch == 3


def test_a05_05_main_equivalent_custom_stream_consumed(monkeypatch):
    """T-A05-05 | oracle=state：custom stream 消息被消费（E2 反例 0），bus 同源"""
    settings = LoopSettings(
        orders_stream_key="custom:stream",
        consumer_group="g2",
        consumer_name="c2",
        orders_channel="ch2",
    )
    memory = InMemoryBus()
    adapter = InMemoryBusAdapter(memory, stream=settings.orders_stream_key)
    adapter.add(StreamMessage(seq=1, event_id="e", event_type="t", payload="{}"))

    components = assemble(gateway=object(), store=_Store(), bus=adapter, settings=settings)
    assert components.consumer.run_once() == 1

    fake = _FakeRedis()
    _install_redis(monkeypatch, fake)
    redis_bus = SyncRedisBus(
        "redis://unused",
        stream_key=settings.orders_stream_key,
        group=settings.consumer_group,
    )
    assert redis_bus._stream == "custom:stream"
    assert redis_bus._group == "g2"


def test_a05_06_market_settings_and_symbol_fallback(monkeypatch):
    """T-A05-06 | oracle=boundary：settings 的 channel/hz/symbols 生效；空回退默认"""
    monkeypatch.setattr("services.bus.SyncRedisBus", lambda url, **kwargs: object())

    gateway, hz, _bus = _build_from_env(
        settings=LoopSettings(market_channel="mc", market_tick_hz=5.0, market_symbols=("A", "B"))
    )
    assert gateway._channel == "mc"
    assert hz == 5.0
    assert gateway._source._symbols == ("A", "B")

    gateway, hz, _bus = _build_from_env(settings=LoopSettings())
    assert gateway._channel == "p054:market"
    assert hz == 2.0
    assert gateway._source._symbols == ("600000.SH",)


def test_a05_07_defaults_unchanged_without_settings():
    """T-A05-07 | oracle=regression：不传 settings/env 时命令参数与基线一致"""
    components = assemble(gateway=object(), store=object())

    assert components.consumer._stream == "p054:orders"
    assert components.consumer._consumer == "trading-1"
    assert components.consumer._channel == "p054:orders:events"
    assert components.consumer._autoclaim_idle_ms == 60_000
    assert components.relay._batch == 100
    assert components.relay._poll_interval == 0.2
    assert components.bus.stream == "p054:orders"


def test_a05_08_settings_layering(monkeypatch):
    """T-A05-08 | oracle=contract：LoopSettings 无鉴权可加载；ServiceSettings 仍需 key"""
    monkeypatch.delenv("P054_API_KEY", raising=False)

    loop_settings = LoopSettings.from_env()
    assert loop_settings.redis_url == "redis://127.0.0.1:6379/0"
    assert loop_settings.orders_stream_key == "p054:orders"

    with pytest.raises(ValidationError):
        ServiceSettings.from_env()
