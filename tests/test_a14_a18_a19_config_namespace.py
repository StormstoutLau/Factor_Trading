"""A-14 + A-18 + A-19：死配置清理 / 运行产物路径环境化 / 键前缀环境化（DESIGN §5）。"""

from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from pydantic import SecretStr, ValidationError

from core.config import BacktestConfig
from services.config import LoopSettings, ServiceSettings

# ---------------------------------------------------------------------------
# A-14：死配置清理（D1）
# ---------------------------------------------------------------------------


def test_a14_01_fields_removed_and_cache_kept():
    """T-A14-01 | oracle=contract：三字段已删、enable_cache 保留（INV-1 面）"""
    cfg = BacktestConfig()
    assert not hasattr(cfg, "enable_parallel")
    assert not hasattr(cfg, "max_workers")
    assert not hasattr(cfg, "cache_size_mb")
    assert cfg.enable_cache is True


def test_a14_02_kwargs_rejected_and_dict_key_ignored():
    """T-A14-02 | oracle=boundary：kwargs 构造 TypeError；create_from_dict 已删键静默忽略（D1 语义）"""
    with pytest.raises(TypeError):
        BacktestConfig(enable_parallel=False)
    cfg = BacktestConfig.create_from_dict({"enable_cache": False, "enable_parallel": False})
    assert cfg.enable_cache is False


# ---------------------------------------------------------------------------
# A-18：运行产物路径环境化（D2/D3）
# ---------------------------------------------------------------------------


def test_a18_01_default_paths_unchanged():
    """T-A18-01 | oracle=regression：四路径默认逐字不变（INV-2）"""
    s = LoopSettings()
    assert s.sqlite_path == Path("live_ledger.db")
    assert s.event_log_path == Path("events.jsonl")
    assert s.orders_csv_path == Path("orders.csv")
    assert s.safety_state_path == Path("safety_state.json")


def test_a18_02_new_env_wired(monkeypatch):
    """T-A18-02 | oracle=contract：三个新 env 经 from_env 生效"""
    monkeypatch.setenv("P054_EVENT_LOG_PATH", "log/events.jsonl")
    monkeypatch.setenv("P054_SAFETY_STATE_PATH", "state/safety.json")
    monkeypatch.setenv("P054_ORDERS_CSV_PATH", "out/orders.csv")
    s = LoopSettings.from_env()
    assert s.event_log_path == Path("log/events.jsonl")
    assert s.safety_state_path == Path("state/safety.json")
    assert s.orders_csv_path == Path("out/orders.csv")


def test_a18_03_legacy_order_csv_fallback(monkeypatch):
    """T-A18-03 | oracle=contract：仅旧 P054_ORDER_CSV 时采用旧值"""
    monkeypatch.setenv("P054_ORDER_CSV", "legacy/orders.csv")
    assert LoopSettings.from_env().orders_csv_path == Path("legacy/orders.csv")


def test_a18_04_env_priority_and_blank_legacy(monkeypatch):
    """T-A18-04 | oracle=boundary：新 env > 旧 env；旧 env 空串视为未设"""
    monkeypatch.setenv("P054_ORDER_CSV", "legacy/orders.csv")
    monkeypatch.setenv("P054_ORDERS_CSV_PATH", "new/orders.csv")
    assert LoopSettings.from_env().orders_csv_path == Path("new/orders.csv")
    monkeypatch.delenv("P054_ORDERS_CSV_PATH")
    monkeypatch.setenv("P054_ORDER_CSV", "")
    assert LoopSettings.from_env().orders_csv_path == Path("orders.csv")


def test_a18_05_build_gate_reads_settings(monkeypatch):
    """T-A18-05 | oracle=contract：_build_gate 经 settings 取 safety_state_path"""
    from live import safety_gate, safety_store
    from services import trading_worker as tw

    captured: dict = {}
    monkeypatch.setattr(
        safety_store, "SafetyStateStore", lambda path: captured.setdefault("store_path", path)
    )
    monkeypatch.setattr(safety_gate, "SafetyGate", lambda **kwargs: None)

    settings = LoopSettings(safety_state_path=Path("state") / "safety.json")
    tw._build_gate(object(), settings=settings)
    assert captured["store_path"] == Path("state") / "safety.json"


def test_a18_06_main_wires_paths(monkeypatch, tmp_path):
    """T-A18-06 | oracle=state：main 装配把 settings 路径传给 EventLog/TerminalChannelAdapter（14 项打桩；B10a 16 项含 market 分支项，本例无 --with-market）"""
    from services import trading_worker as tw

    captured: dict = {}

    def _event_log_factory(*args, **kwargs):
        captured["event_log"] = kwargs.get("log_path")
        return SimpleNamespace()

    def _adapter_factory(*args, **kwargs):
        captured["adapter"] = args[0] if args else kwargs.get("path")
        return SimpleNamespace()

    monkeypatch.setenv("P054_EVENT_LOG_PATH", str(tmp_path / "ev.jsonl"))
    monkeypatch.setenv("P054_ORDERS_CSV_PATH", str(tmp_path / "orders.csv"))
    monkeypatch.setenv("P054_SQLITE_PATH", str(tmp_path / "ledger.db"))
    monkeypatch.setattr(tw, "install_stop_handlers", lambda event: None)
    monkeypatch.setattr(
        tw,
        "_parse_args",
        lambda argv=None: SimpleNamespace(bus="fake", with_market=False, once=True),
    )
    monkeypatch.setattr("live.ledger_store.SqliteLedgerStore", lambda *a, **k: SimpleNamespace())
    monkeypatch.setattr("core.event_log.EventLog", _event_log_factory)
    monkeypatch.setattr("live.adapters.terminal.TerminalChannelAdapter", _adapter_factory)
    monkeypatch.setattr(tw, "_build_gate", lambda event_log, **kwargs: object())
    monkeypatch.setattr(
        "live.gateway.TradingGateway",
        lambda **kwargs: SimpleNamespace(
            start=lambda: None, poll=lambda: None, shutdown=lambda: None
        ),
    )
    monkeypatch.setattr("live.ledger.Ledger", lambda **kwargs: SimpleNamespace())
    monkeypatch.setattr("live.query_scheduler.QueryScheduler", lambda: SimpleNamespace())
    monkeypatch.setattr(
        tw,
        "assemble",
        lambda **kwargs: SimpleNamespace(
            relay=SimpleNamespace(last_unsent=0), consumer=object(), bus=object(), health=None
        ),
    )
    monkeypatch.setattr(tw, "Heartbeat", lambda *a, **k: SimpleNamespace(stop=lambda: None))
    monkeypatch.setattr(tw, "start_threads", lambda *a, **k: [])
    monkeypatch.setattr(tw, "run_main_loop", lambda *a, **k: None)
    monkeypatch.setattr(tw, "shutdown", lambda *a, **k: [])

    tw.main([])

    assert captured["event_log"] == tmp_path / "ev.jsonl"
    assert captured["adapter"] == tmp_path / "orders.csv"


# ---------------------------------------------------------------------------
# A-19：键前缀环境化（D4/D5）
# ---------------------------------------------------------------------------


def test_a19_01_default_namespace_intact():
    """T-A19-01 | oracle=regression：默认 namespace 下六键 + 四属性逐字不变（INV-1）"""
    s = LoopSettings()
    assert s.threads_snapshot_key == "p054:threads:trading"
    assert s.orders_stream_key == "p054:orders"
    assert s.orders_channel == "p054:orders:events"
    assert s.market_channel == "p054:market"
    assert s.admin_channel == "p054:admin"
    assert s.consumer_group == "p054-relay"
    assert s.ticket_prefix == "p054:ticket:"
    assert s.trading_heartbeat_key == "p054:trading:heartbeat"
    assert s.consumer_heartbeat_key == "p054:consumer:heartbeat"
    assert s.market_heartbeat_key == "p054:market:heartbeat"


def test_a19_02_namespace_derives_all():
    """T-A19-02 | oracle=contract：namespace=stage 时六键全部派生"""
    s = LoopSettings(namespace="stage")
    assert s.orders_stream_key == "stage:orders"
    assert s.orders_channel == "stage:orders:events"
    assert s.market_channel == "stage:market"
    assert s.admin_channel == "stage:admin"
    assert s.threads_snapshot_key == "stage:threads:trading"
    assert s.consumer_group == "stage-relay"
    assert s.ticket_prefix == "stage:ticket:"
    assert s.trading_heartbeat_key == "stage:trading:heartbeat"
    assert s.consumer_heartbeat_key == "stage:consumer:heartbeat"
    assert s.market_heartbeat_key == "stage:market:heartbeat"


def test_a19_03_explicit_override_wins():
    """T-A19-03 | oracle=contract：显式覆盖不被派生改写（INV-3；含显式传 legacy 等值边界——Step 6 P1-1 语义）"""
    s = LoopSettings(namespace="stage", orders_stream_key="custom:stream")
    assert s.orders_stream_key == "custom:stream"
    assert s.orders_channel == "stage:orders:events"
    legacy = LoopSettings(namespace="stage", orders_stream_key="p054:orders")
    assert legacy.orders_stream_key == "p054:orders"


def test_a19_04_namespace_validation_and_service_settings():
    """T-A19-04 | oracle=boundary：合法多段值派生成功；非法值 ValidationError；ServiceSettings 派生 + TLS 校验共存（R-1）"""
    derived = LoopSettings(namespace="stage:dep01")
    assert derived.orders_stream_key == "stage:dep01:orders"
    for bad in ("", "a b", ":a", "a:", "a::b", None):
        with pytest.raises(ValidationError):
            LoopSettings(namespace=bad)
    svc = ServiceSettings(api_key=SecretStr("x" * 16), namespace="stage")
    assert svc.orders_stream_key == "stage:orders"


def test_a19_05_env_namespace_and_priority(monkeypatch):
    """T-A19-05 | oracle=contract：P054_NAMESPACE 生效；显式 stream env 优先于派生"""
    monkeypatch.setenv("P054_NAMESPACE", "stage")
    assert LoopSettings.from_env().orders_stream_key == "stage:orders"
    monkeypatch.setenv("P054_ORDERS_STREAM_KEY", "custom:stream")
    assert LoopSettings.from_env().orders_stream_key == "custom:stream"
    assert LoopSettings.from_env().orders_channel == "stage:orders:events"


def test_a19_06_ticket_prefix_injection():
    """T-A19-06 | oracle=contract：RedisTicketStore 接收 settings.ticket_prefix（auth.py 零改动）"""
    from services.auth import RedisTicketStore

    class _FakeRedis:
        def __init__(self) -> None:
            self.keys: list[str] = []

        def set(self, key: str, value: str, *, nx: bool = False, ex: int = 0) -> bool:
            self.keys.append(key)
            return True

    fake = _FakeRedis()
    prefix = LoopSettings(namespace="stage").ticket_prefix
    assert RedisTicketStore(fake, prefix=prefix).issue("tok", 30) is True
    assert fake.keys == ["stage:ticket:tok"]


def test_a19_07_reader_reads_namespaced_keys(monkeypatch):
    """T-A19-07 | oracle=state：build_heartbeat_reader 读 stage 前缀键（含 snapshot）"""
    from services.api_worker import build_heartbeat_reader

    class _RecordingBus:
        def __init__(self) -> None:
            self.keys: dict[str, str] = {}

        def get_key(self, key: str) -> str | None:
            return self.keys.get(key)

        def set_key(self, key: str, value: str, ttl: int) -> None:
            self.keys[key] = value

    bus = _RecordingBus()
    monkeypatch.setattr("services.bus.SyncRedisBus", lambda _url: bus)
    settings = LoopSettings(namespace="stage", ready_staleness_seconds=3.0)
    reader = build_heartbeat_reader(settings)
    now = str(int(time.time()))
    bus.keys["stage:trading:heartbeat"] = f"{now}:0"
    bus.keys["stage:consumer:heartbeat"] = f"{now}:0"
    bus.keys["stage:threads:trading"] = json.dumps({"ts": time.time(), "threads": {}})
    snapshot = reader()
    assert snapshot["trading"] is True
    assert snapshot["consumer"] is True
    assert snapshot["threads"] is not None  # Step 6 P3-2：snapshot 键随 namespace 派生


def test_a19_08_heartbeat_uses_namespaced_key():
    """T-A19-08 | oracle=state：Heartbeat 写 stage 心跳键与 stage 快照键（显式 beat_once(key=) 仍生效）"""
    from services.runtime import ThreadHealth
    from services.trading_worker import Heartbeat

    class _Bus:
        def __init__(self) -> None:
            self.writes: list[tuple[str, str, int]] = []

        def set_key(self, key: str, value: str, ttl: int) -> None:
            self.writes.append((key, value, ttl))

    bus = _Bus()
    hb = Heartbeat(
        bus,
        ttl=10,
        health=ThreadHealth(),
        snapshot_key="stage:threads:trading",
        heartbeat_key="stage:trading:heartbeat",
    )
    hb.beat_once(value="1700000000:3")
    assert [w[0] for w in bus.writes] == ["stage:threads:trading", "stage:trading:heartbeat"]
    hb.beat_once(key="p054:trading:heartbeat", value="1700000000:3")
    assert bus.writes[-1][0] == "p054:trading:heartbeat"


def test_a19_09_consumer_loop_namespaced_heartbeat():
    """T-A19-09 | oracle=state：ConsumerLoop 写 stage consumer 心跳键（显式 run(heartbeat_key=) 仍生效）"""
    from services.outbox_relay import ConsumerLoop

    class _Bus:
        def __init__(self) -> None:
            self.writes: list[str] = []

        def read(self, *, consumer: str, count: int = 10):
            return []

        def autoclaim(self, **kwargs):
            return []

        def set_key(self, key: str, value: str, ttl: int) -> None:
            self.writes.append(key)

        def stream_pending(self, consumer: str) -> int:
            return 0

    bus = _Bus()
    loop = ConsumerLoop(object(), bus, heartbeat_key="stage:consumer:heartbeat")
    stop = threading.Event()
    thread = threading.Thread(
        target=loop.run, kwargs={"stop_event": stop, "poll_interval": 0.01}, daemon=True
    )
    thread.start()
    deadline = time.monotonic() + 5
    while not bus.writes and time.monotonic() < deadline:
        time.sleep(0.01)
    stop.set()
    thread.join(timeout=5)
    # membership 断言防二次写交错（Step 6 P3-1，同 test_a02 L289 模式）
    assert "stage:consumer:heartbeat" in bus.writes


def test_a19_10_market_gateway_namespaced(monkeypatch):
    """T-A19-10 | oracle=state：_build_from_env(settings=stage) → channel=stage:market"""
    from services.market_gateway import _build_from_env

    monkeypatch.setattr("services.bus.SyncRedisBus", lambda url, **kwargs: object())
    gateway, _hz, _bus = _build_from_env(settings=LoopSettings(namespace="stage"))
    assert gateway._channel == "stage:market"
