"""交易进程装配：writer store + gateway + relay/consumer/heartbeat 三守护线程（D20）。"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from services.bus import InMemoryBus, InMemoryBusAdapter, SyncRedisBus
from services.config import LoopSettings
from services.outbox_relay import ConsumerLoop, RelayLoop
from services.runtime import LoopGuard, ThreadHealth


@dataclass
class WorkerComponents:
    store: object
    gateway: object
    relay: RelayLoop
    consumer: ConsumerLoop
    bus: object
    health: ThreadHealth | None = None


def write_heartbeat(bus, key: str, value: str, ttl: int) -> None:
    """心跳走 Redis TTL，不落 SQLite（D20/F-D2）。"""
    bus.set_key(key, value, ttl)


def assemble(
    *,
    gateway,
    store,
    bus=None,
    metrics=None,
    batch: int | None = None,
    poll_interval: float | None = None,
    health: ThreadHealth | None = None,
    settings: LoopSettings | None = None,
) -> WorkerComponents:
    """装配 relay/consumer（F-A4）：gateway.start() 由调用方先执行（写 recovery/initial_cash meta）。

    解析顺序（D4 None 哨兵）：显式参数 > ``settings`` > 基线默认；``bus is None`` 时按
    settings 的 stream 建内存 bus（D7：bus 是 stream 真值源，调用方须同源构造）。
    """
    if bus is None:
        stream = settings.orders_stream_key if settings is not None else "p054:orders"
        bus = InMemoryBusAdapter(InMemoryBus(), stream=stream)
    if health is None:
        health = ThreadHealth()
    resolved_batch = (
        batch
        if batch is not None
        else (settings.outbox_batch_size if settings is not None else 100)
    )
    resolved_poll = (
        poll_interval
        if poll_interval is not None
        else (settings.outbox_poll_interval_seconds if settings is not None else 0.2)
    )
    relay = RelayLoop(
        store,
        bus,
        batch=resolved_batch,
        poll_interval=resolved_poll,
        metrics=metrics,
        health=health,
    )
    consumer = ConsumerLoop(
        store,
        bus,
        channel=settings.orders_channel if settings is not None else "p054:orders:events",
        consumer=settings.consumer_name if settings is not None else "trading-1",
        stream=settings.orders_stream_key if settings is not None else "p054:orders",
        autoclaim_idle_ms=settings.autoclaim_idle_ms if settings is not None else 60_000,
        pending_warn_threshold=(
            settings.consumer_pending_warn_threshold if settings is not None else 10_000
        ),
        heartbeat_key=(
            settings.consumer_heartbeat_key if settings is not None else "p054:consumer:heartbeat"
        ),
        metrics=metrics,
        health=health,
    )
    return WorkerComponents(
        store=store, gateway=gateway, relay=relay, consumer=consumer, bus=bus, health=health
    )


def install_stop_handlers(stop_event: threading.Event) -> None:
    """主线程注册停止信号：handler **只置位**，清理统一在 ``finally``（C-2/A11）。"""
    import signal

    def _handle(signum, frame):  # noqa: ANN001
        stop_event.set()

    for name in ("SIGINT", "SIGTERM"):
        sig = getattr(signal, name, None)
        if sig is not None:
            signal.signal(sig, _handle)
    sigbreak = getattr(signal, "SIGBREAK", None)  # 仅 Windows 存在
    if sigbreak is not None:
        signal.signal(sigbreak, _handle)


def start_threads(
    components: WorkerComponents,
    *,
    stop_event: threading.Event | None = None,
    heartbeat=None,
) -> list[threading.Thread]:
    """relay + consumer + heartbeat 三守护线程（G1）；heartbeat 缺省不启。"""
    relay_thread = threading.Thread(
        target=components.relay.run, args=(stop_event,), name="p054-relay", daemon=True
    )
    consumer_thread = threading.Thread(
        target=components.consumer.run, args=(stop_event,), name="p054-consumer", daemon=True
    )
    threads = [relay_thread, consumer_thread]
    heartbeat_thread = None
    if heartbeat is not None:
        heartbeat_thread = threading.Thread(
            target=heartbeat.run, name="p054-heartbeat", daemon=True
        )
        threads.append(heartbeat_thread)
    health = getattr(components, "health", None)
    if health is not None:
        health.register("relay", relay_thread)
        health.register("consumer", consumer_thread)
        if heartbeat_thread is not None:
            health.register("heartbeat", heartbeat_thread)
    for thread in threads:
        thread.start()
    return threads


def _env_f(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return default


def _parse_args(argv=None):
    import argparse

    parser = argparse.ArgumentParser(prog="trading_worker")
    parser.add_argument("--bus", choices=("redis", "fake"), default="redis")
    parser.add_argument("--with-market", action="store_true", dest="with_market")
    parser.add_argument("--once", action="store_true")
    return parser.parse_args(argv)


def _log(event: str, **fields) -> None:
    print(
        json.dumps(
            {"ts": time.time(), "event": event, **fields}, ensure_ascii=False, sort_keys=True
        ),
        file=sys.stderr,
        flush=True,
    )


def _safe_patrol(gateway) -> None:  # pragma: no cover - 需真实 gateway
    try:
        gateway.reconcile(ts=time.time(), nav=0.0)
    except Exception as exc:  # 巡检失败不得杀主循环（DESIGN §2.6.1 要点 3）
        _log("patrol_failed", error=repr(exc))


def _thread_alive(thread) -> bool:
    checker = getattr(thread, "is_alive", None)
    return bool(checker()) if callable(checker) else False


def _dead_threads(threads) -> list[str]:
    if not threads:
        return []
    return [getattr(thread, "name", "unknown") for thread in threads if not _thread_alive(thread)]


def run_main_loop(
    gateway,
    *,
    stop_event: threading.Event,
    once: bool = False,
    poll_seconds: float = 0.2,
    patrol_seconds: float = 6.0,
    threads: Sequence[threading.Thread] | None = None,
) -> None:
    """主循环：``stop_event.wait`` 非忙等（G4/D11）+ 周期巡检 + 守护线程存活巡检。"""
    next_patrol = time.monotonic() + patrol_seconds
    while not stop_event.is_set():
        dead = _dead_threads(threads)
        if dead:
            _log("daemon_thread_dead", threads=dead)
            stop_event.set()
            raise RuntimeError(f"daemon threads dead: {dead}")
        gateway.poll()
        if time.monotonic() >= next_patrol:
            _safe_patrol(gateway)
            next_patrol = time.monotonic() + patrol_seconds
        if once:
            return
        stop_event.wait(poll_seconds)


def shutdown(
    components: WorkerComponents,
    *,
    stop_event: threading.Event,
    heartbeat,
    threads,
    gateway,
) -> list[str]:
    """固定收尾顺序（C-4/F-D6）：置位 → 停心跳 → join → 校验 → gateway.shutdown。"""
    stop_event.set()
    heartbeat.stop()
    for thread in threads:
        thread.join(timeout=5.0)
    stuck = [getattr(thread, "name", "unknown") for thread in threads if _thread_alive(thread)]
    gateway.shutdown()
    if stuck:
        _log("shutdown_stuck_threads", threads=stuck)
    return stuck


def main(argv=None) -> None:  # pragma: no cover - 进程入口（env 直读，无 api_key 依赖，F-A3）
    from core.event_log import EventLog
    from live.adapters.terminal import TerminalChannelAdapter
    from live.gateway import TradingGateway
    from live.ledger import Ledger
    from live.ledger_store import SqliteLedgerStore
    from live.query_scheduler import QueryScheduler

    args = _parse_args(argv)
    stop_event = threading.Event()
    install_stop_handlers(stop_event)

    settings = LoopSettings.from_env()
    store = SqliteLedgerStore(str(settings.sqlite_path))
    event_log = EventLog(log_path=settings.event_log_path)
    adapter = TerminalChannelAdapter(
        settings.orders_csv_path,
        event_log=event_log,
        ts_provider=time.time,
    )
    gateway = TradingGateway(
        adapter=adapter,
        gate=_build_gate(event_log, settings=settings),
        ledger=Ledger(store=store, initial_cash=100_000.0),
        store=store,
        event_log=event_log,
        scheduler=QueryScheduler(),  # 巡检与启动恢复共用（DESIGN §2.6.1 要点 3）
    )
    gateway.start()
    bus = (
        InMemoryBusAdapter(InMemoryBus(), stream=settings.orders_stream_key)
        if args.bus == "fake"
        else SyncRedisBus(
            settings.redis_url,
            stream_key=settings.orders_stream_key,
            group=settings.consumer_group,
        )
    )
    components = assemble(
        gateway=gateway,
        store=store,
        bus=bus,
        health=ThreadHealth(),
        settings=settings,
    )
    health = getattr(components, "health", None)
    heartbeat = Heartbeat(
        bus,
        interval=settings.heartbeat_interval_seconds,
        ttl=settings.heartbeat_ttl_seconds,
        value_provider=lambda: f"{int(time.time())}:{components.relay.last_unsent}",
        health=health,
        snapshot_key=settings.threads_snapshot_key,
        heartbeat_key=settings.trading_heartbeat_key,
    )
    threads = start_threads(components, stop_event=stop_event, heartbeat=heartbeat)
    if args.with_market:
        from services.market_gateway import run_embedded

        market_kwargs = {"health": health, "settings": settings}
        market_thread = threading.Thread(
            target=run_embedded,
            args=(stop_event,),
            kwargs=market_kwargs,
            name="p054-market",
            daemon=True,
        )
        market_thread.start()
        if health is not None:
            health.register("market", market_thread)
        threads.append(market_thread)
    stuck: list[str] = []
    try:
        run_main_loop(
            gateway,
            stop_event=stop_event,
            once=args.once,
            poll_seconds=_env_f("P054_POLL_SECONDS", 0.2),
            patrol_seconds=_env_f("P054_PATROL_SECONDS", 6.0),
            threads=threads,
        )
    finally:
        try:
            stuck = shutdown(
                components,
                stop_event=stop_event,
                heartbeat=heartbeat,
                threads=threads,
                gateway=gateway,
            )
        except Exception as exc:  # 关停异常不得掩盖主异常
            _log("shutdown_failed", error=repr(exc))
            stuck = ["shutdown_error"]
    if stuck:
        raise SystemExit(1)


def _build_gate(event_log, *, settings: LoopSettings):  # pragma: no cover - 进程装配辅助
    from core.circuit_breaker import CircuitConfig
    from core.compliance import RateLimitConfig
    from core.guard_pipeline import GuardPipeline
    from core.safety import default_fault_policy
    from live.safety_gate import SafetyGate
    from live.safety_store import SafetyStateStore

    return SafetyGate(
        event_log=event_log,
        store=SafetyStateStore(settings.safety_state_path),
        rate_config=RateLimitConfig(max_per_second=0, max_per_day=0),
        circuit_config=CircuitConfig(),
        fault_policy=default_fault_policy(),
        pipeline=GuardPipeline([]),
    )


class Heartbeat:
    def __init__(
        self,
        bus,
        *,
        interval: float = 1.0,
        ttl: int = 10,
        value_provider=None,
        health: ThreadHealth | None = None,
        snapshot_key: str = "p054:threads:trading",
        heartbeat_key: str = "p054:trading:heartbeat",
    ) -> None:
        self._bus = bus
        self._interval = interval
        self._ttl = ttl
        self._value_provider = value_provider
        self._health = health
        self._snapshot_key = snapshot_key
        self._heartbeat_key = heartbeat_key
        self._stop = threading.Event()

    def beat_once(self, *, key: str | None = None, value: str | None = None) -> None:
        if key is None:
            key = self._heartbeat_key
        if value is None:
            value = (
                self._value_provider()
                if self._value_provider is not None
                else f"{int(time.time())}:0"
            )
        if self._health is not None:
            snapshot = {"ts": time.time(), "threads": self._health.snapshot()}
            self._bus.set_key(
                self._snapshot_key,
                json.dumps(snapshot, ensure_ascii=False, sort_keys=True),
                self._ttl,
            )
        self._bus.set_key(key, value, self._ttl)

    def run(self) -> None:  # pragma: no cover - 线程循环
        guard = LoopGuard("heartbeat", self._health)
        while not self._stop.is_set():
            if self._stop.wait(self._interval):
                break
            try:
                self.beat_once()
            except Exception as exc:
                delay = guard.record_error(exc)
                self._stop.wait(delay)
            else:
                guard.record_ok()

    def stop(self) -> None:
        self._stop.set()


if __name__ == "__main__":  # pragma: no cover
    main()
