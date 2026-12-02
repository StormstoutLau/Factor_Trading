"""P-060b 行情网关集成测试（T-B01..B05，13 例）。

对应 [IMPL_p060b §4.1](../../docs/IMPL_p060b_implementation.md)：零生产改动，
全部测试侧替身；RNG 与时钟均在测试内注入。
"""

from __future__ import annotations

import pytest

import services.market_gateway as mg
from services.market_gateway import MarketGateway, SyntheticSource, Tick


class _Publisher:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    def publish(self, channel: str, message: dict) -> None:
        self.calls.append((channel, message))


class _Source:
    def __init__(self, ticks: list[Tick]) -> None:
        self._ticks = list(ticks)

    def poll(self) -> list[Tick]:
        return list(self._ticks)


class _Gateway:
    def __init__(self) -> None:
        self.calls = 0

    def run_once(self) -> int:
        self.calls += 1
        return 0


class _Stop:
    def __init__(self, preset: bool = False) -> None:
        self._set = preset
        self.waits: list[float] = []

    def is_set(self) -> bool:
        return self._set

    def wait(self, timeout: float) -> bool:
        self.waits.append(float(timeout))
        self._set = True
        return True


class _HeartbeatBus:
    def __init__(self) -> None:
        self.keys: list[tuple[str, str, int]] = []

    def set_key(self, key: str, value: str, ttl: int) -> None:
        self.keys.append((key, value, ttl))


class _StubRng:
    def gauss(self, mu: float, sigma: float) -> float:
        del mu, sigma
        return -1e6


# ---------------------------------------------------------------------------
# T-B01 确定性 / 单调 / 价格下限
# ---------------------------------------------------------------------------


def test_p060b_b01a_same_seed_identical():
    """T-B01a | oracle=invariant：同 seed 两实例 3 帧逐值相等"""
    left = SyntheticSource(("A", "B"), hz=2.0, seed=7)
    right = SyntheticSource(("A", "B"), hz=2.0, seed=7)
    for _ in range(3):
        left_ticks = [(t.symbol, t.last, t.ts, t.tick_seq) for t in left.poll()]
        right_ticks = [(t.symbol, t.last, t.ts, t.tick_seq) for t in right.poll()]
        assert left_ticks == right_ticks


def test_p060b_b01b_tick_seq_strictly_increasing():
    """T-B01b | oracle=invariant：tick_seq 从 1 严格递增，双标的同帧共用 seq"""
    source = SyntheticSource(("A", "B"), seed=3)
    frames = [source.poll() for _ in range(5)]
    assert [frame[0].tick_seq for frame in frames] == [1, 2, 3, 4, 5]
    for frame in frames:
        assert {tick.tick_seq for tick in frame} == {frame[0].tick_seq}


def test_p060b_b01c_price_floor_and_default_symbols():
    """T-B01c | oracle=boundary：极端负 shock 夹到 0.01；空 symbols 回退默认"""
    source = SyntheticSource(("A",), seed=1)
    source._rng = _StubRng()  # type: ignore[assignment]
    assert source.poll()[0].last == pytest.approx(0.01)

    defaulted = SyntheticSource(())
    ticks = defaulted.poll()
    assert len(ticks) == 1
    assert ticks[0].symbol == "600000.SH"


# ---------------------------------------------------------------------------
# T-B02 ts 口径
# ---------------------------------------------------------------------------


def test_p060b_b02a_ts_hz_positive():
    """T-B02a | oracle=closed-form：hz=2 → ts = seq/2"""
    source = SyntheticSource(("A",), hz=2.0)
    assert [source.poll()[0].ts for _ in range(2)] == [0.5, 1.0]


def test_p060b_b02b_ts_hz_zero():
    """T-B02b | oracle=closed-form：hz=0 → ts = float(seq)"""
    source = SyntheticSource(("A",), hz=0)
    assert [source.poll()[0].ts for _ in range(2)] == [1.0, 2.0]


def test_p060b_b02c_ts_default_hz():
    """T-B02c | oracle=closed-form：默认 hz=2.0"""
    source = SyntheticSource(("A",))
    assert source.poll()[0].ts == 0.5


# ---------------------------------------------------------------------------
# T-B03 run_once 载荷契约
# ---------------------------------------------------------------------------


def test_p060b_b03a_payload_contract():
    """T-B03a | oracle=contract：载荷键与 tick 子键固定，返回 len(ticks)"""
    publisher = _Publisher()
    gateway = MarketGateway(_Source([Tick("A", 10.0, 0.5, 1), Tick("B", 20.0, 0.5, 1)]), publisher)
    assert gateway.run_once() == 2
    assert len(publisher.calls) == 1
    channel, payload = publisher.calls[0]
    assert channel == "p054:market"
    assert set(payload) == {"type", "tick_seq", "ticks"}
    assert payload["type"] == "market"
    assert payload["tick_seq"] == 1
    assert all(set(tick) == {"symbol", "last", "ts"} for tick in payload["ticks"])


def test_p060b_b03b_empty_ticks_no_publish():
    """T-B03b | oracle=boundary：空 ticks 不 publish 且返回 0"""
    publisher = _Publisher()
    gateway = MarketGateway(_Source([]), publisher)
    assert gateway.run_once() == 0
    assert publisher.calls == []


# ---------------------------------------------------------------------------
# T-B04 serve 循环 / 心跳
# ---------------------------------------------------------------------------


def test_p060b_b04a_interval_hz_zero():
    """T-B04a | oracle=closed-form：hz<=0 → interval=1.0，跑一轮"""
    gateway = _Gateway()
    stop = _Stop()
    mg.serve(stop, gateway=gateway, hz=0, bus=None)  # type: ignore[arg-type]
    assert gateway.calls == 1
    assert stop.waits == [1.0]


def test_p060b_b04b_stop_event_preset_zero_rounds():
    """T-B04b | oracle=boundary：预置 stop → 零轮、零 wait"""
    gateway = _Gateway()
    stop = _Stop(preset=True)
    mg.serve(stop, gateway=gateway, hz=2.0, bus=None)  # type: ignore[arg-type]
    assert gateway.calls == 0
    assert stop.waits == []


def test_p060b_b04c_heartbeat_optional():
    """T-B04c | oracle=contract：bus=None 不写心跳；bus 有则写 key/value/ttl"""
    gateway = _Gateway()
    mg.serve(_Stop(), gateway=gateway, hz=2.0, bus=None)  # type: ignore[arg-type]

    bus = _HeartbeatBus()
    mg.serve(  # type: ignore[arg-type]
        _Stop(),
        gateway=gateway,
        hz=2.0,
        bus=bus,
        heartbeat_key="hb",
        heartbeat_ttl=7,
    )
    assert len(bus.keys) == 1
    key, value, ttl = bus.keys[0]
    assert (key, ttl) == ("hb", 7)
    assert value


# ---------------------------------------------------------------------------
# T-B05 env / CLI
# ---------------------------------------------------------------------------


def test_p060b_b05a_env_overrides(monkeypatch):
    """T-B05a | oracle=contract：env 空段过滤 / hz / channel 覆盖"""
    monkeypatch.setenv("P054_MARKET_SYMBOLS", "A, ,B")
    monkeypatch.setenv("P054_MARKET_TICK_HZ", "4.5")
    monkeypatch.setenv("P054_MARKET_CHANNEL", "chan")
    monkeypatch.setenv("P054_REDIS_URL", "redis://example:6379/1")

    class _Bus:
        def __init__(self, url: str) -> None:
            self.url = url

    monkeypatch.setattr("services.bus.SyncRedisBus", _Bus)
    gateway, hz, bus = mg._build_from_env()
    assert gateway._source._symbols == ("A", "B")
    assert hz == pytest.approx(4.5)
    assert gateway._channel == "chan"
    assert bus.url == "redis://example:6379/1"


def test_p060b_b05b_parse_args():
    """T-B05b | oracle=contract：CLI 五参数与默认值"""
    args = mg._parse_args(
        [
            "--once",
            "--embedded",
            "--hz",
            "3",
            "--symbols",
            "A,B",
            "--redis-url",
            "redis://x",
        ]
    )
    assert args.once is True
    assert args.embedded is True
    assert args.hz == pytest.approx(3.0)
    assert args.symbols == "A,B"
    assert args.redis_url == "redis://x"

    defaults = mg._parse_args([])
    assert defaults.once is False
    assert defaults.embedded is False
    assert defaults.hz is None
    assert defaults.symbols is None
    assert defaults.redis_url is None
