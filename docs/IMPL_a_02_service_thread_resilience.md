# IMPLEMENTATION — A-02 服务层守护线程容错、存活监控与 readiness

> **批次**：A-02（架构审计 P1）
> **日期**：2026-12-06
> **上游**：[RESEARCH](RESEARCH_a_02_service_thread_resilience.md)（Step 2 PASS）/ [DESIGN](DESIGN_a_02_service_thread_resilience.md)（Step 4 两轮 PASS-WITH-COMMENTS，P1/P2 清零）
> **下游**：[CHECKLIST](CHECKLIST_a_02_service_thread_resilience.md)（Step 7 验收清单）
> **基线**：`c0920e3`；collect 1798；`-k p060b` 38；全量 1797 passed + 1 skipped（A-01c 收口读数）
> **状态**：Step 5-6 完成（两轮 PASS-WITH-COMMENTS，P1/P2 清零，见 §8）；未写代码、未提交。

---

## 1. 改动清单（C1-C8）

| ID | 文件 | 改动 | 类型 |
|---|---|---|---|
| **C1** | `services/runtime.py` | 新增 `LoopGuard` / `ThreadHealth` / `DEFAULT_BACKOFF` / `THREAD_STALL_SECONDS` / `log_event` | 新增 |
| **C2** | `services/outbox_relay.py` | relay 全量异常隔离；consumer 心跳段纳入 `try`；统一退避与健康登记 | 修改 |
| **C3** | `services/market_gateway.py` | `serve` 守卫 + 可选 `health`；`run_embedded` 透传 | 修改 |
| **C4** | `services/trading_worker.py` | `Heartbeat` 快照/守卫；`start_threads` 注册；`run_main_loop` 巡检；`shutdown` 返回卡死；`main` 退出码 | 修改 |
| **C5** | `services/api_worker.py` | reader 解析快照 / `relay_last_unsent` / `threads_required` | 修改 |
| **C6** | `services/api.py` | `evaluate_readiness` 增加线程/停滞/缺失原因与观测 body | 修改 |
| **C7** | `services/config.py` | `threads_snapshot_key` / `threads_snapshot_required` | 修改 |
| **C8** | 测试 | 新增 `tests/test_a02_thread_resilience.py`（T-A02-01..14）；p060b `_FakeThread` 支持 `kwargs` | 新增/微调 |

> **无新增第三方依赖**：仅使用 stdlib（`json` / `sys` / `threading` / `time` / `dataclasses`）与既有 pydantic / redis；Step 6 无需 PyPI 版本核验。

---

## 2. 文件级落码

### 2.1 `services/runtime.py`（新增）

```python
"""A-02：守护循环守卫与线程健康快照（无外部依赖）。"""

from __future__ import annotations

import json
import sys
import threading
import time
from dataclasses import dataclass
from typing import Callable

DEFAULT_BACKOFF: tuple[float, ...] = (1.0, 2.0, 4.0, 8.0, 16.0, 30.0)
THREAD_STALL_SECONDS: float = DEFAULT_BACKOFF[-1]


def log_event(event: str, **fields: object) -> None:
    """结构化日志：固定 ts/event + 业务字段，stderr 一行。"""
    print(
        json.dumps({"ts": time.time(), "event": event, **fields}, ensure_ascii=False, sort_keys=True),
        file=sys.stderr,
        flush=True,
    )


@dataclass
class _HealthState:
    started_ts: float
    last_ok_ts: float | None = None
    failures: int = 0
    last_error: str | None = None


class ThreadHealth:
    """线程存活/失败注册表；snapshot() 返回可 JSON 序列化的内层映射（不含 ts）。"""

    def __init__(self, *, clock: Callable[[], float] = time.time) -> None:
        self._clock = clock
        self._lock = threading.Lock()
        self._threads: dict[str, threading.Thread] = {}
        self._state: dict[str, _HealthState] = {}

    def register(self, name: str, thread: threading.Thread) -> None:
        with self._lock:
            self._threads[name] = thread
            if name not in self._state:  # 不覆盖 start 后已 record_ok 的状态
                self._state[name] = _HealthState(started_ts=self._clock())

    def record_ok(self, name: str) -> None:
        now = self._clock()
        with self._lock:
            state = self._state.get(name)
            if state is None:
                state = _HealthState(started_ts=now)
                self._state[name] = state
            state.last_ok_ts = now
            state.failures = 0
            state.last_error = None

    def record_error(self, name: str, exc: BaseException) -> None:
        with self._lock:
            state = self._state.get(name)
            if state is None:
                state = _HealthState(started_ts=self._clock())
                self._state[name] = state
            state.failures += 1
            state.last_error = repr(exc)

    def snapshot(self, *, now: float | None = None) -> dict[str, dict[str, object]]:
        current = self._clock() if now is None else now
        with self._lock:
            threads = dict(self._threads)
            states = dict(self._state)
        result: dict[str, dict[str, object]] = {}
        for name, thread in threads.items():
            state = states.get(name) or _HealthState(started_ts=current)
            checker = getattr(thread, "is_alive", None)
            alive = bool(checker()) if callable(checker) else False
            last_ok = state.last_ok_ts
            result[name] = {
                "alive": alive,
                "uptime_s": round(max(0.0, current - state.started_ts), 3),
                "last_ok_ts": None if last_ok is None else round(last_ok, 3),
                "last_ok_age_s": (
                    None if last_ok is None else round(max(0.0, current - last_ok), 3)
                ),
                "failures": state.failures,
                "last_error": state.last_error,
            }
        return result


class LoopGuard:
    """单循环失败计数 + 指数退避 + 健康登记 + 结构化日志。"""

    def __init__(
        self,
        name: str,
        health: ThreadHealth | None = None,
        *,
        backoff: tuple[float, ...] = DEFAULT_BACKOFF,
        logger: Callable[..., None] = log_event,
    ) -> None:
        self._name = name
        self._health = health
        self._backoff = tuple(backoff) or DEFAULT_BACKOFF
        self._logger = logger
        self.failures = 0

    def record_ok(self) -> None:
        self.failures = 0
        if self._health is not None:
            self._health.record_ok(self._name)

    def record_error(
        self,
        exc: BaseException,
        *,
        delay: float | None = None,
        log: bool = True,
    ) -> float:
        self.failures += 1
        if self._health is not None:
            self._health.record_error(self._name, exc)
        wait = (
            self._backoff[min(self.failures - 1, len(self._backoff) - 1)]
            if delay is None
            else delay
        )
        if log:
            self._logger(
                "thread_fault",
                thread=self._name,
                failures=self.failures,
                delay=wait,
                error=repr(exc),
            )
        return wait
```

**要点**：`snapshot()` 在锁内只复制字典，`is_alive()` 在锁外调用；`register` 不覆盖已有状态（market 先跑后注册的竞态）；`last_error` 固定 `repr(exc)`。

### 2.2 `services/outbox_relay.py`

**导入**：

```python
from services.runtime import DEFAULT_BACKOFF, LoopGuard, ThreadHealth
```

**RelayLoop**：构造器末尾新增 `health: ThreadHealth | None = None`，保存为 `self._health`；`run` 改为：

```python
def run(self, stop_event=None) -> None:
    guard = LoopGuard("relay", self._health, backoff=self._backoff)
    while not (stop_event.is_set() if stop_event is not None else self.stop):
        try:
            sent = self.run_once()
        except PublisherFailure as exc:
            _log("relay_publisher_failure", error=str(exc))
            guard.record_error(exc, delay=0.0, log=False)  # run_once 内已退避
            continue
        except Exception as exc:
            delay = guard.record_error(exc)
            if stop_event is not None:
                stop_event.wait(delay)
            else:
                self._sleep(delay)
            continue
        guard.record_ok()
        if sent == 0:
            if stop_event is not None:
                stop_event.wait(self._poll_interval)
            else:
                self._sleep(self._poll_interval)
```

**ConsumerLoop**：构造器末尾新增 `health: ThreadHealth | None = None` 与 `backoff: tuple[float, ...] = DEFAULT_BACKOFF`；`run` 改为：

```python
def run(
    self,
    stop_event=None,
    *,
    count: int = 100,
    autoclaim_every: float = 30.0,
    heartbeat_key: str = "p054:consumer:heartbeat",
    heartbeat_ttl: int = 10,
    poll_interval: float = 0.2,
    sleep=time.sleep,
) -> None:
    guard = LoopGuard("consumer", self._health, backoff=self._backoff)
    last_autoclaim = time.monotonic()
    while not (stop_event.is_set() if stop_event is not None else self.stop):
        due = (time.monotonic() - last_autoclaim) >= autoclaim_every
        try:
            published = self.run_once(count=count, autoclaim=due)
            if due:
                last_autoclaim = time.monotonic()
            if self._bus is not None:
                pending = self._bus.stream_pending(self._consumer)
                self._bus.set_key(
                    heartbeat_key, f"{int(time.time())}:{pending}", heartbeat_ttl
                )
        except Exception as exc:
            delay = guard.record_error(exc)
            (stop_event.wait(delay) if stop_event is not None else sleep(delay))
            continue
        guard.record_ok()
        if published == 0:
            (
                stop_event.wait(poll_interval)
                if stop_event is not None
                else sleep(poll_interval)
            )
```

**注意**：`run_once` 不改；`consumer_loop_error` 日志被 `thread_fault` 取代（无测试断言旧日志名）；relay 的 `relay_publisher_failure` 保留。

### 2.3 `services/market_gateway.py`

**导入**：`from services.runtime import DEFAULT_BACKOFF, LoopGuard, ThreadHealth`。

**serve**：

```python
def serve(
    stop_event,
    *,
    gateway: MarketGateway,
    hz: float,
    bus=None,
    heartbeat_key: str = "p054:market:heartbeat",
    heartbeat_ttl: int = 10,
    backoff: tuple[float, ...] = DEFAULT_BACKOFF,
    health: ThreadHealth | None = None,
) -> None:
    import time

    interval = 1.0 / hz if hz > 0 else 1.0
    guard = LoopGuard("market", health, backoff=backoff)
    while not stop_event.is_set():
        try:
            gateway.run_once()
            if bus is not None:
                bus.set_key(heartbeat_key, f"{time.time():.3f}", heartbeat_ttl)
        except Exception as exc:
            delay = guard.record_error(exc)
            stop_event.wait(delay)
            continue
        guard.record_ok()
        stop_event.wait(interval)
```

**run_embedded**：签名改为 `def run_embedded(stop_event=None, *, health: ThreadHealth | None = None) -> None`，两个分支的 `serve(...)` 均传 `health=health`；独立 `main` 的 `serve` 不传（默认 None）。

### 2.4 `services/trading_worker.py`

**导入**：`from services.runtime import LoopGuard, ThreadHealth`（`json` / `time` / `threading` 已有）。

**WorkerComponents / assemble**：

```python
@dataclass
class WorkerComponents:
    store: object
    gateway: object
    relay: RelayLoop
    consumer: ConsumerLoop
    bus: object
    health: ThreadHealth | None = None


def assemble(*, gateway, store, bus=None, metrics=None, batch=100,
             poll_interval=0.2, health: ThreadHealth | None = None) -> WorkerComponents:
    if bus is None:
        bus = InMemoryBusAdapter(InMemoryBus())
    if health is None:
        health = ThreadHealth()
    relay = RelayLoop(store, bus, batch=batch, poll_interval=poll_interval,
                      metrics=metrics, health=health)
    consumer = ConsumerLoop(store, bus, metrics=metrics, health=health)
    return WorkerComponents(store=store, gateway=gateway, relay=relay,
                            consumer=consumer, bus=bus, health=health)
```

**start_threads**：先建 relay/consumer（+heartbeat），注册后统一 start：

```python
relay_thread = threading.Thread(target=components.relay.run, args=(stop_event,),
                                name="p054-relay", daemon=True)
consumer_thread = threading.Thread(target=components.consumer.run, args=(stop_event,),
                                   name="p054-consumer", daemon=True)
threads = [relay_thread, consumer_thread]
heartbeat_thread = None
if heartbeat is not None:
    heartbeat_thread = threading.Thread(target=heartbeat.run, name="p054-heartbeat", daemon=True)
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
```

**Heartbeat**：

```python
class Heartbeat:
    def __init__(self, bus, *, interval=1.0, ttl=10, value_provider=None,
                 health: ThreadHealth | None = None,
                 snapshot_key: str = "p054:threads:trading") -> None:
        self._bus = bus
        self._interval = interval
        self._ttl = ttl
        self._value_provider = value_provider
        self._health = health
        self._snapshot_key = snapshot_key
        self._stop = threading.Event()

    def beat_once(self, *, key="p054:trading:heartbeat", value: str | None = None) -> None:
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

    def run(self) -> None:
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
```

**run_main_loop**：新增 `threads: Sequence[threading.Thread] | None = None`（`from collections.abc import Sequence`），循环开头：

```python
dead = _dead_threads(threads)
if dead:
    _log("daemon_thread_dead", threads=dead)
    stop_event.set()
    raise RuntimeError(f"daemon threads dead: {dead}")
```

辅助：

```python
def _thread_alive(thread) -> bool:
    checker = getattr(thread, "is_alive", None)
    return bool(checker()) if callable(checker) else False


def _dead_threads(threads) -> list[str]:
    if not threads:
        return []
    return [getattr(t, "name", "unknown") for t in threads if not _thread_alive(t)]
```

**shutdown**：

```python
def shutdown(components, *, stop_event, heartbeat, threads, gateway) -> list[str]:
    stop_event.set()
    heartbeat.stop()
    for thread in threads:
        thread.join(timeout=5.0)
    stuck = [
        getattr(thread, "name", "unknown")
        for thread in threads
        if _thread_alive(thread)
    ]
    gateway.shutdown()
    if stuck:
        _log("shutdown_stuck_threads", threads=stuck)
    return stuck
```

**main** 关键接线：

```python
components = assemble(..., health=ThreadHealth())
health = getattr(components, "health", None)
heartbeat = Heartbeat(
    bus,
    interval=_env_f("P054_HEARTBEAT_INTERVAL_SECONDS", 1.0),
    ttl=_env_i("P054_HEARTBEAT_TTL_SECONDS", 10),
    value_provider=lambda: f"{int(time.time())}:{components.relay.last_unsent}",
    health=health,
    snapshot_key=os.environ.get("P054_THREADS_SNAPSHOT_KEY", "p054:threads:trading"),
)
threads = start_threads(components, stop_event=stop_event, heartbeat=heartbeat)
if args.with_market:
    from services.market_gateway import run_embedded

    market_kwargs = {"health": health} if health is not None else {}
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
    run_main_loop(gateway, stop_event=stop_event, once=args.once,
                  poll_seconds=_env_f("P054_POLL_SECONDS", 0.2),
                  patrol_seconds=_env_f("P054_PATROL_SECONDS", 6.0),
                  threads=threads)
finally:
    try:
        stuck = shutdown(components, stop_event=stop_event, heartbeat=heartbeat,
                         threads=threads, gateway=gateway)
    except Exception as exc:  # 关停异常不得掩盖 run_main_loop 的主异常
        _log("shutdown_failed", error=repr(exc))
        stuck = ["shutdown_error"]
if stuck:
    raise SystemExit(1)
```

> `assemble(..., health=ThreadHealth())` 与 `getattr(components, "health", None)` 兼容 p060b 的 `assemble` 替身（SimpleNamespace 无 health）。
> `market_kwargs` 在 `health is None` 时为空，兼容 p060b 的 `_embedded(stop_event)` 单参替身；非空时需要 `_FakeThread` 支持 `kwargs`（C8 微调），真实 `threading.Thread` 原生支持。

### 2.5 `services/api_worker.py`

**导入**：新增 `import json`。新增私有函数并改写 reader：

```python
def _parse_snapshot(raw, *, staleness: float, now: float | None = None):
    if raw is None:
        return None
    try:
        payload = json.loads(raw)
        threads = payload["threads"]
        ts = float(payload["ts"])
    except (ValueError, TypeError, KeyError):
        return None
    if not isinstance(threads, dict):
        return None
    current = time.time() if now is None else now
    if current - ts > staleness:
        return None
    return threads


def _parse_unsent(raw):
    if not raw:
        return None
    parts = raw.split(":", 1)
    if len(parts) != 2:
        return None
    try:
        return int(parts[1])
    except ValueError:
        return None


def build_heartbeat_reader(settings) -> Callable[[], dict[str, object]]:
    """sync Redis 心跳读取器（D10/C-12）；增量返回线程快照与 relay_last_unsent。"""
    from services.bus import SyncRedisBus

    bus = SyncRedisBus(settings.redis_url)

    def _fresh(raw: str | None) -> bool:
        ...  # 保持原实现不变（A-12 不在本批）

    def read() -> dict[str, object]:
        required = bool(getattr(settings, "threads_snapshot_required", False))
        try:
            trading_raw = bus.get_key("p054:trading:heartbeat")
            consumer_raw = bus.get_key("p054:consumer:heartbeat")
            snapshot_key = getattr(
                settings, "threads_snapshot_key", "p054:threads:trading"
            )
            snapshot_raw = bus.get_key(snapshot_key)
        except Exception:  # Redis GET 异常 → 全 stale，readiness 503，不向探针抛 500
            return {
                "trading": False,
                "consumer": False,
                "threads": None,
                "relay_last_unsent": None,
                "threads_required": required,
            }
        return {
            "trading": _fresh(trading_raw),
            "consumer": _fresh(consumer_raw),
            "threads": _parse_snapshot(
                snapshot_raw, staleness=float(settings.ready_staleness_seconds)
            ),
            "relay_last_unsent": _parse_unsent(trading_raw),
            "threads_required": required,
        }

    return read
```

### 2.6 `services/api.py`

**导入**：`from services.runtime import THREAD_STALL_SECONDS`。

**evaluate_readiness**：

```python
def evaluate_readiness(
    store,
    *,
    heartbeats: dict[str, bool] | None = None,
    threads: dict[str, dict[str, object]] | None = None,
    relay_last_unsent: int | None = None,
    threads_required: bool = False,
) -> tuple[int, dict]:
    """ready 判定：Redis 心跳 TTL + 线程存活/停滞 + recovery_state + SQLite 可读。"""
    reasons: list[str] = []
    if heartbeats is not None:
        if not heartbeats.get("trading", True):
            reasons.append("stale_trading")
        if not heartbeats.get("consumer", True):
            reasons.append("stale_consumer")
    if threads_required and threads is None:
        reasons.append("threads_unavailable")
    if threads is not None:
        for name in sorted(threads):
            state = threads[name] if isinstance(threads[name], dict) else {}
            if not state.get("alive", True):
                reasons.append(f"thread_dead:{name}")
                continue
            if name == "heartbeat":
                continue
            age = state.get("last_ok_age_s")
            if age is None:
                age = state.get("uptime_s")
            try:
                age_value = float(age) if age is not None else None
            except (TypeError, ValueError):
                age_value = None
            if age_value is not None and age_value > THREAD_STALL_SECONDS:
                reasons.append(f"thread_stalled:{name}")

    if store is None:
        reasons.append("db_uninitialized")
        return 503, _readiness_body("not_ready", reasons, threads, relay_last_unsent)
    state = store.get_meta("recovery_state")
    try:
        store.max_outbox_seq()
    except Exception:  # pragma: no cover - 防御式
        reasons.append("db_unreadable")
    if state not in ("complete", "degraded_positions"):
        reasons.append("recovery_incomplete")
    if state == "failed":
        reasons.append("recovery_failed")
    if reasons:
        return 503, _readiness_body("not_ready", reasons, threads, relay_last_unsent)
    return 200, _readiness_body(
        "ok", reasons, threads, relay_last_unsent,
        degraded=state == "degraded_positions",
    )


def _readiness_body(status, reasons, threads, relay_last_unsent, *, degraded=False) -> dict:
    body: dict[str, object] = {"status": status}
    if status == "ok":
        body["degraded"] = degraded
    else:
        body["reasons"] = reasons
    if threads is not None:
        body["threads"] = {
            name: bool(state.get("alive", True))
            for name, state in threads.items()
            if isinstance(state, dict)
        }
    if relay_last_unsent is not None:
        body["relay_last_unsent"] = relay_last_unsent
    return body
```

**endpoint**：

```python
@app.get("/health/ready")
def health_ready() -> Any:
    from fastapi.responses import JSONResponse

    reader = app.state.heartbeat_reader
    payload = reader() if reader is not None else None
    if payload is None:
        status, body = evaluate_readiness(app.state.store)
    else:
        threads = payload.get("threads")
        unsent = payload.get("relay_last_unsent")
        status, body = evaluate_readiness(
            app.state.store,
            heartbeats={
                key: bool(payload.get(key, True)) for key in ("trading", "consumer")
            },
            threads=threads if isinstance(threads, dict) else None,
            relay_last_unsent=unsent if isinstance(unsent, int) else None,
            threads_required=bool(payload.get("threads_required", False)),
        )
    return JSONResponse(status_code=status, content=body)
```

**兼容**：200 仍含 `degraded`；503 仍含 `reasons`；新增观测字段仅在数据存在时出现。

**mypy**：reader 返回 `dict[str, object]`；endpoint 对 `threads` 做 `isinstance(..., dict)` 后传入，必要时用 `typing.cast(dict[str, dict[str, object]], threads)` 消除不变性告警（Step 9 处理，不改运行时语义）。

### 2.7 `services/config.py`

在 `ready_staleness_seconds` 之后新增：

```python
threads_snapshot_key: str = "p054:threads:trading"
threads_snapshot_required: bool = False
```

`from_env` 无需特判：pydantic v2 将 `"0"/"1"` 解析为 bool；`threads_snapshot_key` 为字符串。

### 2.8 `tests/test_a02_thread_resilience.py`（新增）

| ID | 场景 | 关键替身 / 断言 |
|---|---|---|
| T-A02-01 | `LoopGuard` 退避/归零 | 假 logger + 连续 `record_error`；延迟 1/2/4/8/16/30/30；`record_ok` 后 failures=0 |
| T-A02-02 | relay store 异常 | `pending_outbox`/`mark_sent` 各抛一次后成功；`backoff=(0.01,0.02)`；线程存活、health.failures 先增后归零、继续发件 |
| T-A02-03 | relay `PublisherFailure` | 发布失败一次；`sleep` 注入列表；只睡 1 次；guard 不二次等待；线程存活 |
| T-A02-04 | consumer `stream_pending` / `set_key` | 各失败一次；心跳恢复写入；线程存活；failures 递增后归零 |
| T-A02-05 | market `run_once` / `set_key` | 各失败一次；心跳恢复写入；线程存活 |
| T-A02-06 | heartbeat 失败与 fail-closed | `set_key` 仅对 snapshot key 抛错 → trading key 不写；恢复后两 key 均写；线程存活 |
| T-A02-07 | `ThreadHealth.snapshot` / Heartbeat 信封 | 未启动线程 `alive=false`；启动后 true；内层 6 字段；`clock` 注入；`record_ok/error` 状态；Heartbeat 写入 `{ts,threads}` 信封 |
| T-A02-08 | relay 线程死亡 → readiness | 真实 `Thread`（`lambda: None` 或 `SystemExit`）+ 心跳写快照；503 含 `thread_dead:relay`；`relay_last_unsent` 回显 |
| T-A02-09 | market 启动/未启动 | 注册后死亡 → `thread_dead:market`；未注册无该原因 |
| T-A02-10 | 快照缺失 + required | `threads=None` + `threads_required=False` → 200；True → 503 `threads_unavailable` |
| T-A02-11 | shutdown / main 退出码 | 卡死 fake 返回名字；无 `is_alive` 的 p055 `_Thread` 不算卡死；monkeypatch `shutdown→["p054-relay"]` + `run_main_loop` 正常返回 → `SystemExit(1)`；`RuntimeError` 路径断言异常类型 |
| T-A02-12 | `run_main_loop` 巡检 | 死线程 → `stop_event` 置位 + `RuntimeError`；`threads=None` 不巡检 |
| T-A02-13 | 线程存活但停滞 | `last_ok_age_s=31` → 503 `thread_stalled:relay`；heartbeat 不报；`last_ok_age_s=None + uptime_s=31` 同样 stalled |
| T-A02-14 | heartbeat 真死 / 快照老化 | `_parse_snapshot` 注入 `now=ts+4` → None；`threads_required=True` → 503；trading stale → 503 |

**p060b 微调**：`tests/test_p060b_trading_worker.py::_FakeThread` 增加 `kwargs=None` → `self.kwargs = kwargs or {}`；`start()` 调 `self.target(*self.args, **self.kwargs)`；目标身份断言不变。

---

## 3. 实施顺序（S0-S7，TDD 红→绿）

| 步骤 | 动作 | 验证 |
|---|---|---|
| S0 | 基线确认：`git status`（仅 A-02 文档）、collect 1798、`-k p060b` 38 | E1 |
| S1 | 只写 `tests/test_a02_thread_resilience.py` + p060b `_FakeThread` kwargs；不改生产 | 新文件红（`services.runtime` 不存在）；既有测试全绿 |
| S2 | C1 runtime + C7 config | T-A02-01/07 绿；config 字段可构造 |
| S3 | C2 relay/consumer | T-A02-02/03/04 绿 |
| S4 | C3 market + C4 Heartbeat | T-A02-05/06/14 绿 |
| S5 | C5 reader + C6 readiness | T-A02-08/09/10/13 绿 |
| S6 | C4 shutdown/main/run_main_loop | T-A02-11/12 绿 |
| S7 | 全量门禁 + Step 9 读数 | §5 目标 |

---

## 4. 低效排除

| 潜在低效 | 排除措施 |
|---|---|
| 失败后忙等重试 | `LoopGuard` 指数退避（1→30s）；`stop_event.wait` 可被信号立即唤醒 |
| 每次循环写 Redis 快照 | 快照只在 heartbeat（默认 1s）写一次；循环只更新内存 `ThreadHealth` |
| 快照保留历史导致内存增长 | 只保留每线程最新状态；无环形缓冲 |
| readiness 每次请求扫描全 Key | 只 `GET` 3 个固定 key；JSON 解析 O(#threads) |
| 锁内做 I/O / 序列化 | `snapshot` 锁内只复制字典；`json.dumps` 与 Redis 写在锁外 |
| 为监控新增线程 | 复用既有 heartbeat 线程，不新增线程 |
| 每个循环独立 Redis 存活 key | 单快照 key，减少往返 |
| 测试真实等待 30s | 注入 `clock` / `now` / `backoff=(0.01,...)`，最长等待 <1s |
| 重复解析 trading 心跳 | reader 内 `trading_raw` 只取一次，复用于 `_fresh` 与 `_parse_unsent` |

---

## 5. 预期门禁（Step 9 目标值）

| 门禁 | 预期 |
|---|---|
| 新增文件 | `services/runtime.py` + `tests/test_a02_thread_resilience.py` |
| collect | 1798 → 约 **1812-1816**（14 函数，参数化可能展开） |
| 全量 | 1797 + 1 skipped + 新增全绿，无回归 |
| `-k a02` | 约 **14** 收集项全绿 |
| `-k p060b` | **38** 不变 |
| HM 健康测试 | **8** 不变 |
| golden | **25** 零重录 / `tests/golden/` 零 diff |
| mypy | 167 → **168 files 0 errors**（`services` 目标含新模块） |
| black | 353 → 约 **355 unchanged**（新增 runtime + 测试文件） |
| lint-imports | **3 kept / 0 broken**（runtime 仅 stdlib，C1/C2/C3 不破） |
| `uv lock --check` | exit 0（无新依赖） |
| `NUMBA_DISABLE_JIT=1` 子集 | **80 passed** 不变（本批不触 numba） |
| P-015 | 28+1 读数不变（本批不触 P-015） |

**行为变更声明**：
- 线程死亡/停滞（≥30s 无成功）时 `/health/ready` 可能由 200 转 503；仅在快照存在时生效；旧 worker 无快照时行为不变。
- `shutdown` 由返回 `None` 变为返回卡死线程列表；`main` 在线程卡死或 `shutdown` 自身异常时退出码 1。
- consumer 心跳写失败从「杀线程」变为「退避重试 + `thread_fault` 日志」。
- relay 的 `PublisherFailure` 退避次数不变；新增 guard 健康计数不计入发布退避。

---

## 6. 回退点

| 改动 | 回退方式 |
|---|---|
| C1 runtime | 删除 `services/runtime.py`，移除各文件 import |
| C2 relay/consumer | 还原 `run` 方法与构造器 `health/backoff` 参数；删除 guard 调用 |
| C3 market | 还原 `serve`/`run_embedded` 签名与循环；移除 health 透传 |
| C4 trading_worker | 还原 Heartbeat/start_threads/run_main_loop/shutdown/main、`assemble`/`WorkerComponents.health`；`main` 恢复无退出码 |
| C5/C6 readiness | reader 只返回 `trading/consumer`；`evaluate_readiness` 移除线程参数与原因 |
| C7 config | 删除两个字段 |
| C8 测试 | 删除新测试文件；p060b `_FakeThread` 恢复无 kwargs（若同时回退 C4） |

**回退顺序**：先回退 API 侧（C5/C6/C7，关闭 `threads_snapshot_required`），再回退 trading 侧（C1-C4）。新快照 key 由 TTL 10s 自然过期，无数据迁移；旧心跳 key 始终未变，回退无兼容窗口。

**接口-回退点绑定**：`LoopGuard/ThreadHealth` → C1；`RelayLoop/ConsumerLoop.run` → C2；`serve/run_embedded` → C3；`Heartbeat/start_threads/run_main_loop/shutdown/main/assemble/WorkerComponents.health` → C4；`build_heartbeat_reader` → C5；`evaluate_readiness` → C6；`ServiceSettings` → C7。

---

## 7. 未决项与派生需求承接

本 IMPL 不新增未决项；沿用 DESIGN §10 / RESEARCH §5 的 U-A02-1..10。U-A02-9 的滚动升级规则在 §5 行为变更与 §6 回退顺序中落地：默认 `threads_snapshot_required=False`，启用前先升级 trading。

**派生需求登记**：实施级决策（`market_kwargs` 空参兜底、reader Redis GET 异常全 stale、`_parse_unsent` 解析规则、snapshot `round(3)`、`evaluate_readiness` isinstance/float 兜底、`register` 不覆盖已有状态、`consumer_loop_error`→`thread_fault` 改名）统一登记于 **DESIGN §4.4 派生需求登记**，随 T-A02-01/05/07/08/13 验收；回退点见 §6。

---

## 8. Step 6 复审记录

**第一轮（2026-12-06，独立 agent，未参与写作）**：**PASS-WITH-COMMENTS**——0 P1 / 1 P2 / 4 P3。

| 级别 | 发现 | 处置 |
|---|---|---|
| P2 | relay guard 未传 `backoff=self._backoff`，T-A02-02 的 `(0.01,0.02)` 不生效 | §2.2 改为 `LoopGuard("relay", self._health, backoff=self._backoff)`；DESIGN §4.3 同步 |
| P3-1 | `finally` 中 shutdown 异常会掩盖 RuntimeError | `main` 的 finally 包 `try/except` + `shutdown_failed` 日志；DESIGN §4.6 注明 |
| P3-2 | `_FakeThread` 的 `kwargs=None` 直接 `**kwargs` 会 TypeError | 改为 `self.kwargs = kwargs or {}` |
| P3-3 | `bus.get_key` 传输异常可能 500 | reader `read()` 外层 try/except → 全 stale + 503 |
| P3-4 | T-A02-07 缺 `{ts,threads}` 信封；回退表缺 `assemble/health` | 测试行与 §6 回退表/绑定补全 |

**第二轮（同日，同一审查 agent 复核修订）**：**PASS-WITH-COMMENTS**——0 P1 / 0 P2 / 1 P3。

| 级别 | 发现 | 处置 |
|---|---|---|
| P3 | 正常路径下 `shutdown` 异常时 `stuck=[]`，可能以 0 退出掩盖关停失败 | `except` 内补 `stuck = ["shutdown_error"]`；正常路径仍 `SystemExit(1)` |

**状态**：Step 5-6 完成；P1/P2 清零，可进 Step 7 CHECKLIST。

---

## 9. Step 9 实测读数

| 项 | 目标 | 实测 |
|---|---|---|
| S1 红 | 新文件红、既有全绿 | **14 failed**（`ModuleNotFoundError: services.runtime`；`evaluate_readiness()`/`run_main_loop()` 不识别 `threads`；`shutdown` 返回 None；`_parse_snapshot` ImportError）；同阶段 `-k p060b` 抽跑 **5 passed** |
| 红→绿阶段 | S2/S3/S4/S5 | T-01 **1** → T-02/03/04 **3** → T-05/06/07/11/12 **5** → 新文件 **14 passed**（全绿） |
| 新文件 / `-k a02` | 约 14 | **14 passed**；`-k a02` **18 passed**（14 新增 + 4 既有同名匹配：p060a `a02a/b/c` + p061 `t_a02`） |
| collect / 全量 | 约 1812-1816 / 无回归 | **1812 collected** / **1811 passed + 1 skipped**（216.08s） |
| mypy / black / lint / uv | 168 / ~355 / 3 / 0 | **168 files 0 errors** / **355 unchanged** / **3 kept** / exit **0**（Resolved 139 packages） |
| golden / NUMBA / P-015 | 25 零 diff / 80 / 28+1 | **25 passed** + `tests/golden` 空 diff / **80 passed** / **28 断言 0 失败 + 1 豁免**，exit 0，读数与 APPENDIX §2 一致 |
| 兼容 / 导入 | p060b 38、HM 8、import smoke | **p060b 38 passed**；**HM 8 passed**；**import-smoke-ok**（G15 exit 0） |

**红态说明**：S1 的 14 项失败全部为预期失败（缺失模块/参数/返回值），无「实现已存在而测试通过」项；S3 首跑暴露的 `KeyError: 'relay'` 与线程泄漏属测试夹具缺陷，修复后复跑 3 passed，详见 CHECKLIST §6。
