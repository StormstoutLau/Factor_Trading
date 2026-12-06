# DESIGN — A-02 服务层守护线程容错、存活监控与 readiness

> **批次**：A-02（架构审计 P1）
> **日期**：2026-12-06
> **上游**：[RESEARCH](RESEARCH_a_02_service_thread_resilience.md)（Step 2 PASS-WITH-COMMENTS，P1/P2 清零）
> **下游**：[IMPL](IMPL_a_02_service_thread_resilience.md) / [CHECKLIST](CHECKLIST_a_02_service_thread_resilience.md)
> **基线**：`c0920e3`；collect 1798；`-k p060b` 38；全量 1797 passed + 1 skipped（A-01c 收口读数）
> **状态**：Step 3-4 完成（两轮 PASS-WITH-COMMENTS，P1/P2 清零，见 §11）。

---

## 1. 目标与非目标

### 1.1 目标

1. **循环不因瞬时异常退出**：relay / consumer / market / heartbeat 四类守护循环统一「每轮异常隔离 + 指数退避 + 连续失败计数 + 结构化日志」；`PublisherFailure` 的既有退避语义保持不变。
2. **线程死亡与停滞跨进程可见**：心跳线程周期性写线程存活快照（独立 Redis key，JSON + TTL）；`/health/ready` 增加 `thread_dead:<name>` / `thread_stalled:<name>` / `threads_unavailable` 原因（30s 无成功即 stalled），并在 body 回显 `relay_last_unsent`（仅观测）。
3. **关停可验证**：`shutdown` 在 `join(timeout=5)` 后检查 `is_alive()`，返回卡死线程名；`main` 以非零退出码收尾；主循环巡检守护线程，发现死亡即 fail-fast。
4. **默认路径零行为漂移**：既有心跳 key 名称与 `<ts>:<int>` 格式不变；`evaluate_readiness` 既有调用不变；`WorkerComponents` / `Heartbeat` / `shutdown` 的既有测试替身兼容。

### 1.2 非目标

- 自动重启已死线程、进程内 supervisor、主从切换（O-A02-1）。
- asyncio / 单事件循环重构（O-A02-2）。
- A-05 的 bus/loop/settings 全量参数化；本批只新增两个只读配置键。
- A-12 的「非时间戳心跳负载判新鲜」修复。
- 新增 Prometheus 指标（O-A02-8）。
- 真实 Redis 断连 / SQLite 锁竞争的端到端故障演练；Step 9 用真实线程 + 内存替身覆盖。
- 独立 market 进程的 readiness 纳入（本批只覆盖 `--with-market` 内嵌线程）。

---

## 2. 设计依据

### 2.1 RESEARCH 结论 → 设计决策

| RESEARCH 结论 | 设计承载 |
|---|---|
| K1 未捕获异常只杀线程、进程继续 | 守卫循环（D1/D11）+ 主循环 fail-fast（D7） |
| K2 daemon 线程被强制终止、join 不代表已退出 | `shutdown` 返回卡死列表 + 非零退出（D6） |
| K3 readiness 是「能否接流量」 | `thread_dead:<name>` 纳入判定（D4） |
| K4 TTL key 到期删除，但必须有读取方 | 心跳快照 key + reader 解析（D2/D3/D10） |
| K5 心跳写者 ≠ 业务执行者 | 每线程 `alive/last_ok/failures` 快照（D2/D10） |
| K6 局部容错先例存在但退避不一致 | 统一 `LoopGuard` + `DEFAULT_BACKOFF`（D1/D11） |
| K7 consumer 自写心跳约 3s 转 stale；relay 永久假绿 | 快照覆盖 relay/consumer/market/heartbeat（D2/D5） |

**单源声明**：K8s 文档（S2）只提供 readiness 的通用语义；把 relay/consumer/market 纳入 readiness 是本仓设计选择（K3 + 审计建议），不是外部共识。

### 2.2 职责边界

**职责内**：进程内循环异常隔离、失败计数与退避、线程存活快照、readiness 信号、关停校验与退出码。

**职责外**：
- 进程级监督（k8s/systemd 重启）、跨进程主备切换（O-A02-1/O-A02-5）。
- Redis 客户端重连策略、SQLite 锁恢复（A-11 独立条目）。
- 业务积压阈值告警（`relay_last_unsent` 只观测；A-06/O-A02-7）。
- 指标暴露与告警规则（O-A02-8）。
- 监控看板与告警规则（只提供日志字段与快照结构）。

---

## 3. 决策表（D1-D12）

| ID | 决策 | 被拒绝的替代方案 | 拒绝理由 / 代价 |
|---|---|---|---|
| **D1** | 新增 `services/runtime.py`：`LoopGuard`（失败计数/退避/日志）、`ThreadHealth`（存活注册/快照）、`DEFAULT_BACKOFF`、`log_event` | ① 各文件重复 10 行；② 通用 `guarded_loop` 全循环包装 | ① 三处退避易漂移；② 四类循环节拍不同（relay 条件 sleep、consumer autoclaim+心跳、market 帧间隔、heartbeat `Event.wait`），通用包装会引入回调复杂度。代价：新模块 +1（mypy/black 计数 +1） |
| **D2** | 存活信号载体 = **独立快照 key**（`p054:threads:trading`，JSON + TTL） | ① 扩展 trading 心跳 value；② 每线程独立 key | ① 破坏 `<ts>:<int>` 解析（A-12 邻近），旧 reader 会把 JSON 判为新鲜；② 多 key 且缺少 `failures/last_error` 聚合。代价：每心跳多一次 `SET` |
| **D3** | 快照写者 = **既有 Heartbeat 线程** | ① 新增 reporter 线程；② 每个循环写自己的存活 | ① 多一个线程/关停竞态；② 死掉的循环无法写自己的死亡。代价：死亡检测延迟 ≤ 1 个 heartbeat interval |
| **D4** | readiness：`alive=false` → 503 `thread_dead:<name>`；`alive=true` 且 30s 无成功（`last_ok_age_s` / `uptime_s` > `THREAD_STALL_SECONDS`）→ 503 `thread_stalled:<name>`；快照缺失仅在 `threads_snapshot_required=True` 时 → 503 `threads_unavailable`；`relay_last_unsent` 仅 body 回显 | ① 快照缺失一律 503；② 持续失败不转 503（仅日志） | ① 滚动升级旧 worker 不写快照会误红；② 审计「停止扇出仍绿」也覆盖持续失败，仅 alive 不足（Step 4 P2-1）。代价：阈值固定 30s、不配置化；`heartbeat` 排除在 stall 判定外（避免自引用） |
| **D5** | market：`--with-market` 启动后由 `main` 注册线程；`serve` 接受可选 `health` 记录 `ok/error`；未启动不登记 | ① 无条件要求 market；② 单独 market 快照 | ① 单机/独立 API 模式永久误红；② 两套存活来源。代价：独立 market 进程仍只有 `p054:market:heartbeat`，本批无 API 读取 |
| **D6** | `shutdown` 返回卡死线程 `list[str]`；`main` 清理后 `SystemExit(1)`；`is_alive` 通过 `getattr` 兼容测试替身 | ① 强制 kill；② 在 `shutdown` 内直接 raise | ① Python 无安全强杀；② 会掩盖 `run_main_loop` 的原始异常。代价：`main` 退出码语义新增 |
| **D7** | `run_main_loop(threads=...)` 每轮巡检；发现死亡 → `stop_event.set()` + `RuntimeError` | ① 自动重启线程；② 静默继续 | ① 状态重建（consumer group / `last_unsent`）复杂且掩盖根因；② 就是当前缺陷。代价：进程退出依赖外层 supervisor |
| **D8** | 既有心跳 key 与 `<ts>:<int>` 格式不变；快照独立 key | 把心跳 value 改为 JSON | 旧 reader / A-12 语义会被破坏；升级窗口不可控。代价：每心跳两个 `SET` + 一次 JSON 序列化 |
| **D9** | `ServiceSettings` 新增 `threads_snapshot_key`、`threads_snapshot_required`；reader 用 `getattr(..., default)` 兼容测试 `SimpleNamespace` | ① 硬编码 key；② 新建独立配置类 | ① A-05 无法接管；② 过度设计。代价：+2 配置字段 |
| **D10** | 快照 schema：`{ts, threads:{name:{alive,uptime_s,last_ok_ts,last_ok_age_s,failures,last_error}}}`；`last_error` 固定 `repr(exc)`；不重复存 `relay_last_unsent`（从心跳 raw 解析） | ① 嵌套历史环形缓冲；② msgpack | ① Redis 内存与解析复杂度；② JSON 已足够（~400B/次）。代价：API body 只暴露 `alive` 映射，不暴露 `last_error` |
| **D11** | 统一 `DEFAULT_BACKOFF=(1,2,4,8,16,30)`；relay `PublisherFailure` 记失败但 `delay=0`（`run_once` 内已退避）；不改 `run_once` 公开语义 | ① 删除 `run_once` 内 sleep 统一由外层退避；② 维持 consumer 固定 1s | ① 会改变既有 `run_once` 契约与测试；② 三处口径不一致。代价：relay 保留 `_failures`（发布退避）与 guard failures（健康）两个计数器 |
| **D12** | 新增 `tests/test_a02_thread_resilience.py`（T-A02-01..14）；不修改既有 p055/p060b 断言（靠 `getattr` 与默认参数兼容）；**唯一例外** = p060b `_FakeThread` 增加 `kwargs or {}` 透传（C4 的 `market_kwargs` 需要，断言不变） | ① 只扩既有测试；② 先改替身再写新测 | ① 存活/快照是独立回归面；② 会制造无关变更。代价：新文件 +1 + `_FakeThread` 最小微调 |

---

## 4. 详细设计

### 4.1 模块划分

| 模块 | 职责 | 依赖 |
|---|---|---|
| `services/runtime.py`（新） | `LoopGuard` 失败计数/退避/日志；`ThreadHealth` 线程注册/状态/快照；`DEFAULT_BACKOFF` | 仅 stdlib（`json` / `sys` / `threading` / `time` / `dataclasses`） |
| `services/outbox_relay.py` | relay / consumer 接入 guard；consumer 心跳写入纳入 `try` | `services.runtime` |
| `services/market_gateway.py` | `serve` 接入 guard；可选 `health` 记录 market 成败 | `services.runtime` |
| `services/trading_worker.py` | `Heartbeat` 写快照 + 守卫；`start_threads` 注册；`run_main_loop` 巡检；`shutdown` 返回卡死；`main` 退出码 | `services.runtime`、既有模块 |
| `services/api_worker.py` | reader 读取并解析快照；返回 `threads` / `relay_last_unsent` / `threads_required` | `services.bus` |
| `services/api.py` | `evaluate_readiness` 增加可选参数与原因；endpoint 解包 reader 结果 | 无新依赖 |
| `services/config.py` | `threads_snapshot_key` / `threads_snapshot_required` | pydantic 既有 |

### 4.2 数据流

```
relay/consumer/market/heartbeat 循环
        │  record_ok / record_error
        ▼
   ThreadHealth（进程内，Lock）
        │  snapshot()
        ▼
   Heartbeat 线程 ──SET──► p054:threads:trading (JSON, TTL=10s)
        │
        └──SET──► p054:trading:heartbeat (<ts>:<relay_last_unsent>, TTL=10s)

api_worker reader ──GET──► 两个 key ──► /health/ready
        │
        └──► evaluate_readiness(heartbeats, threads, relay_last_unsent)
```

### 4.3 守卫循环语义

**RelayLoop.run**：

```python
guard = LoopGuard("relay", health, backoff=self._backoff)
while not stopped:
    try:
        sent = self.run_once()
    except PublisherFailure as exc:
        _log("relay_publisher_failure", error=str(exc))
        guard.record_error(exc, delay=0.0, log=False)  # run_once 内已退避
        continue
    except Exception as exc:
        delay = guard.record_error(exc)
        _wait(stop_event, delay, self._sleep)
        continue
    guard.record_ok()
    if sent == 0:
        _wait(stop_event, self._poll_interval, self._sleep)
```

**ConsumerLoop.run**：

```python
guard = LoopGuard("consumer", health)
while not stopped:
    due = ...
    try:
        published = self.run_once(count=count, autoclaim=due)
        if due:
            last_autoclaim = time.monotonic()
        if self._bus is not None:
            pending = self._bus.stream_pending(self._consumer)
            self._bus.set_key(heartbeat_key, f"{int(time.time())}:{pending}", heartbeat_ttl)
    except Exception as exc:
        delay = guard.record_error(exc)
        _wait(stop_event, delay, sleep)
        continue
    guard.record_ok()
    if published == 0:
        _wait(stop_event, poll_interval, sleep)
```

**market_gateway.serve**：

```python
guard = LoopGuard("market", health)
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

**Heartbeat.run**：

```python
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
```

**`_wait(stop_event, delay, sleep)`**：`stop_event is not None` 时用 `stop_event.wait(delay)`（可被信号立即唤醒），否则用注入的 `sleep(delay)`。所有延迟 ≤ 30s（`DEFAULT_BACKOFF` 末项）。

**`Heartbeat.beat_once` 写序**：先写快照 key，再写 trading 心跳（fail-closed）。快照序列化/写入失败时 trading 心跳也不刷新，readiness 通过 `stale_trading` 转红；`last_error` 固定 `repr(exc)`，保证 JSON 可序列化（Step 4 P2-2）。

### 4.4 线程健康快照

`ThreadHealth` 内部结构（进程内）：

```python
class ThreadHealth:
    _lock: threading.Lock
    _threads: dict[str, threading.Thread]     # relay/consumer/heartbeat[/market]
    _state: dict[str, _HealthState]           # started_ts/last_ok_ts/failures/last_error

    def register(self, name: str, thread: threading.Thread) -> None
    def record_ok(self, name: str) -> None
    def record_error(self, name: str, exc: BaseException) -> None
    def snapshot(self, *, now: float | None = None) -> dict[str, dict[str, object]]
```

`ThreadHealth.snapshot()` 返回内层 `threads` 映射（`dict[str, dict[str, object]]`，不含 `ts`）；`Heartbeat.beat_once` 包装为 `{ts, threads}` 后写入 Redis（TTL = heartbeat ttl）：

```json
{
  "ts": 1796543784.123,
  "threads": {
    "relay":     {"alive": true,  "uptime_s": 120.4, "last_ok_ts": 1796543784.0, "last_ok_age_s": 0.123, "failures": 0, "last_error": null},
    "consumer":  {"alive": true,  "uptime_s": 120.3, "last_ok_ts": 1796543783.9, "last_ok_age_s": 0.223, "failures": 0, "last_error": null},
    "heartbeat": {"alive": true,  "uptime_s": 120.6, "last_ok_ts": 1796543783.5, "last_ok_age_s": 0.623, "failures": 0, "last_error": null},
    "market":    {"alive": false, "uptime_s": 8.9,   "last_ok_ts": 1796543780.2, "last_ok_age_s": 3.923, "failures": 2, "last_error": "RuntimeError('source poll failed')"}
  }
}
```

- `alive` 由 `thread.is_alive()` 计算；`market` 只在 `--with-market` 启动后注册。
- `ThreadHealth.register` 记录 `started_ts`，**不覆盖已有状态**（market 先跑后注册 / 重复注册不丢失 `last_ok`）；`snapshot` 输出 `uptime_s`（注册至今）与 `last_ok_ts/last_ok_age_s`（`round(., 3)`），用于「从未成功」的 stall 判定。
- **派生需求登记（Step 8 P3-5）**：以下实施级决策未在上文显式声明，在此登记并随 T-A02 验收——
  1. `main` 的 `market_kwargs` 在 `health is None` 时为空 dict，兼容 p060b 单参 `_embedded(stop_event)` 替身；
  2. reader `read()` 对 Redis `GET` 异常整体兜底：返回 `trading/consumer=False`、`threads=None`（全 stale → 503，不向探针抛 500）；
  3. `_parse_unsent(trading_raw)`：无 `:` 段或尾段非 int → `None`（观测字段）；
  4. `snapshot` 数值字段 `round(., 3)`，仅影响展示精度；
  5. `evaluate_readiness` 对 `threads[name]` 非 dict、`age` 非数值做 `isinstance`/`float` 兜底（坏快照不 500）；
  6. consumer 循环日志名由 `consumer_loop_error` 改为统一 `thread_fault`（无既有断言依赖旧名）。
- `last_error` 固定 `repr(exc)`，只写入 Redis 快照，供运维读取；`/health/ready` body 只暴露 `alive` 布尔映射与 `relay_last_unsent`，不回显异常文本。
- 心跳线程自身登记为 `heartbeat`；若它死亡，快照停止刷新，`ts` 老化 + trading 心跳 stale 形成双重兜底（T-A02-14）。
- stall 判定：`alive=true` 且 `age = last_ok_age_s if last_ok_age_s is not None else uptime_s` > `THREAD_STALL_SECONDS` → `thread_stalled:<name>`；`heartbeat` 线程排除（避免自引用）。

### 4.5 readiness 判定

`build_heartbeat_reader(settings)` 返回：

```python
{
    "trading": bool,
    "consumer": bool,
    "threads": dict | None,          # 快照 threads
    "relay_last_unsent": int | None, # 从 trading raw 第二段解析
    "threads_required": bool,        # getattr(settings, "threads_snapshot_required", False)
}
```

- 快照解析：`json.loads` 成功、`threads` 为 dict、`ts` 年龄 ≤ `ready_staleness_seconds` 才返回 dict；否则 `None`（坏快照不外抛 500）。
- 旧测试的 `SimpleNamespace(redis_url, ready_staleness_seconds)` 无新字段 → `getattr` 默认值，不抛错。
- `relay_last_unsent` 解析失败 → `None`（观测字段，不影响判定）。

`evaluate_readiness` 判定顺序：

```python
reasons = []
if heartbeats is not None:
    if not heartbeats.get("trading", True): reasons.append("stale_trading")
    if not heartbeats.get("consumer", True): reasons.append("stale_consumer")
if threads_required and threads is None:
    reasons.append("threads_unavailable")
if threads is not None:
    for name in sorted(threads):
        state = threads[name]
        if not state.get("alive", True):
            reasons.append(f"thread_dead:{name}")
            continue
        if name == "heartbeat":
            continue
        age = state.get("last_ok_age_s")
        if age is None:
            age = state.get("uptime_s")
        if age is not None and float(age) > THREAD_STALL_SECONDS:
            reasons.append(f"thread_stalled:{name}")
# 既有 store/recovery 检查不变
```

- `threads` / `relay_last_unsent` 为可选关键字参数，既有调用 `evaluate_readiness(store, heartbeats=...)` 行为不变（TA-8）。
- `THREAD_STALL_SECONDS = 30.0`（= `DEFAULT_BACKOFF` 末项），本批不配置化；`heartbeat` 不参与 stall 判定。
- 200 body：`{"status":"ok","degraded":...,"threads":{name: alive},"relay_last_unsent":n}`（后两项仅在数据存在时出现）。
- 503 body：`{"status":"not_ready","reasons":[...], ...同上观测字段}`。

### 4.6 shutdown、主循环与退出码

```python
def shutdown(...) -> list[str]:
    stop_event.set()
    heartbeat.stop()
    for thread in threads:
        thread.join(timeout=5.0)
    stuck = [getattr(t, "name", "unknown") for t in threads if _thread_alive(t)]
    gateway.shutdown()
    if stuck:
        _log("shutdown_stuck_threads", threads=stuck)
    return stuck


def _thread_alive(thread) -> bool:
    checker = getattr(thread, "is_alive", None)
    return bool(checker()) if callable(checker) else False
```

`main`：

```python
stuck: list[str] = []
try:
    run_main_loop(gateway, stop_event=stop_event, ..., threads=threads)
finally:
    stuck = shutdown(...)
if stuck:
    raise SystemExit(1)
```

`run_main_loop` 每轮开头：

```python
dead = [getattr(t, "name", "unknown") for t in threads if not _thread_alive(t)] if threads else []
if dead:
    _log("daemon_thread_dead", threads=dead)
    stop_event.set()
    raise RuntimeError(f"daemon threads dead: {dead}")
```

- `threads` 默认 `None`，既有调用/测试不变。
- `once=True` 也在首轮巡检后返回；发现死亡先 raise。
- `RuntimeError` 经 `finally` 清理后传播，Python 以非零码退出（与 `SystemExit(1)` 同向）。
- `finally` 内的 `shutdown` 异常必须捕获并记 `shutdown_failed`，不得掩盖 `run_main_loop` 的主异常；正常路径下将 `stuck` 置为 `["shutdown_error"]`，仍以非零码退出（Step 6 P3）。

### 4.7 配置项

| 字段 | 默认 | env | 用途 |
|---|---|---|---|
| `threads_snapshot_key` | `"p054:threads:trading"` | `P054_THREADS_SNAPSHOT_KEY` | 心跳线程写入 / API 读取 |
| `threads_snapshot_required` | `False` | `P054_THREADS_SNAPSHOT_REQUIRED` | 缺失快照是否 503；默认关闭以兼容滚动升级 |

既有 `heartbeat_interval_seconds=1.0` / `heartbeat_ttl_seconds=10` / `ready_staleness_seconds=3.0` 复用：快照 TTL 跟随 heartbeat ttl；快照 stale 判定跟随 ready staleness。A-05 后续把这些键纳入统一配置贯通。

`trading_worker.main` 直读 `P054_THREADS_SNAPSHOT_KEY` 并传给 `Heartbeat(snapshot_key=...)`，与 API reader 使用同一 env，避免两侧不一致（Step 4 P3-1）。

---

## 5. 接口定义

```python
# services/runtime.py
DEFAULT_BACKOFF: tuple[float, ...] = (1.0, 2.0, 4.0, 8.0, 16.0, 30.0)
THREAD_STALL_SECONDS: float = 30.0  # = DEFAULT_BACKOFF[-1]

def log_event(event: str, **fields: object) -> None: ...

class ThreadHealth:
    def __init__(self, *, clock: Callable[[], float] = time.time) -> None: ...
    def register(self, name: str, thread: threading.Thread) -> None: ...
    def record_ok(self, name: str) -> None: ...
    def record_error(self, name: str, exc: BaseException) -> None: ...
    def snapshot(self, *, now: float | None = None) -> dict[str, dict[str, object]]: ...

class LoopGuard:
    def __init__(
        self,
        name: str,
        health: ThreadHealth | None = None,
        *,
        backoff: tuple[float, ...] = DEFAULT_BACKOFF,
        logger: Callable[..., None] = log_event,
    ) -> None: ...
    def record_ok(self) -> None: ...
    def record_error(
        self,
        exc: BaseException,
        *,
        delay: float | None = None,
        log: bool = True,
    ) -> float: ...   # 返回本次应等待的秒数
```

```python
# services/outbox_relay.py
class RelayLoop:
    def __init__(..., backoff=DEFAULT_BACKOFF, health: ThreadHealth | None = None) -> None: ...
    def run(self, stop_event=None) -> None: ...

class ConsumerLoop:
    def __init__(..., health: ThreadHealth | None = None, backoff=DEFAULT_BACKOFF) -> None: ...
    def run(self, stop_event=None, *, count=100, autoclaim_every=30.0,
            heartbeat_key="p054:consumer:heartbeat", heartbeat_ttl=10,
            poll_interval=0.2, sleep=time.sleep) -> None: ...
```

```python
# services/market_gateway.py
def serve(stop_event, *, gateway, hz, bus=None,
          heartbeat_key="p054:market:heartbeat", heartbeat_ttl=10,
          backoff=DEFAULT_BACKOFF, health: ThreadHealth | None = None) -> None: ...

def run_embedded(stop_event=None, *, health: ThreadHealth | None = None) -> None: ...
```

```python
# services/trading_worker.py
@dataclass
class WorkerComponents:
    store: object
    gateway: object
    relay: RelayLoop
    consumer: ConsumerLoop
    bus: object
    health: ThreadHealth | None = None

class Heartbeat:
    def __init__(self, bus, *, interval=1.0, ttl=10, value_provider=None,
                 health: ThreadHealth | None = None,
                 snapshot_key: str = "p054:threads:trading") -> None: ...
    def beat_once(self, *, key="p054:trading:heartbeat", value: str | None = None) -> None: ...
    def run(self) -> None: ...

def start_threads(components, *, stop_event=None, heartbeat=None) -> list[threading.Thread]: ...
def run_main_loop(gateway, *, stop_event, once=False, poll_seconds=0.2,
                  patrol_seconds=6.0, threads: Sequence[threading.Thread] | None = None) -> None: ...
def shutdown(components, *, stop_event, heartbeat, threads, gateway) -> list[str]: ...
```

```python
# services/api_worker.py
def build_heartbeat_reader(settings) -> Callable[[], dict[str, object]]: ...

# services/api.py
def evaluate_readiness(
    store,
    *,
    heartbeats: dict[str, bool] | None = None,
    threads: dict[str, dict[str, object]] | None = None,
    relay_last_unsent: int | None = None,
    threads_required: bool = False,
) -> tuple[int, dict]: ...
```

---

## 6. 边界与时延

| 项 | 界 |
|---|---|
| relay/consumer/market 真死 → 快照 `alive=false` | ≤ 1 个 heartbeat interval（默认 1s） |
| heartbeat 线程死亡 → trading 心跳 stale | ≤ `ready_staleness_seconds`（默认 3s） |
| 快照 key 缺失/过期 | TTL = 10s；reader 还按 `ts` ≤ 3s 判定；默认不要求存在 |
| 瞬时失败 | 线程存活，退避 1→2→4→8→16→30s；成功一轮归零 |
| 持续失败但线程存活 | >30s 无成功 → 503 `thread_stalled:<name>`（`heartbeat` 除外）；`failures/last_ok_age_s` 在快照与日志可见 |
| 快照开销 | 4 threads × ~120B / 1s ≈ 480B/s |
| shutdown | 每线程 `join(5s)`；4 线程最坏 ~20s，之后返回卡死列表 |
| 快照/健康锁 | 单个 `threading.Lock`，临界区仅字典读写；无 I/O |

---

## 7. 兼容性与风险

| 风险/兼容点 | 等级 | 缓解 |
|---|---|---|
| 旧 `build_heartbeat_reader` 返回仅两个布尔键 | P2 | 新增键为增量；既有 `reader()["trading"]` 断言不变；`SimpleNamespace` 缺字段用 `getattr` |
| `evaluate_readiness` 签名扩展 | P2 | 全部新参数为可选；既有 8 例 HM 测试不改 |
| `shutdown` 由 `None` 变 `list[str]` | P3 | 既有调用忽略返回值；p055 `_Thread` 无 `is_alive` → `getattr` 兼容 |
| `WorkerComponents` 新增 `health` | P3 | 字段带默认 `None`；p055 五参数构造不变 |
| `main` 新增非零退出 | P2 | 仅在线程死亡/卡死时触发；正常 `once` 不触发 |
| 滚动升级：旧 trading 不写快照 + 新 api worker | P2 | `threads_snapshot_required` 默认 False；启用时先升级 trading（U-A02-9） |
| relay `PublisherFailure` 二次退避 | P2 | 捕获时 `delay=0`，保留 `run_once` 内既有 sleep；T-A02-03 断言只睡一次 |
| consumer 心跳写失败被计为循环失败 | P3 | 退避后继续；Redis 恢复即恢复；不改变已完成的发布/ack |
| 持续失败但线程存活（SQLite 锁等） | P2 | 30s 无成功 → `thread_stalled` 503；空闲循环每 0.2s 成功，不误报 |
| 快照写失败 | P2 | `beat_once` 先快照后心跳（fail-closed）；快照失败 → trading 心跳不刷新 → `stale_trading` 503 |
| 心跳线程真死 | P2 | 快照停更 + trading 心跳 stale；T-A02-14 覆盖 |
| market 独立进程无快照 | P3 | 本批只覆盖 `--with-market`；独立进程仍写 `p054:market:heartbeat`（读取方留待 A-05） |
| 快照 `last_error` 含内部信息 | P3 | 只写 Redis，不进 `/health/ready` body；body 只暴露 `alive` 映射 |
| 新增 `services/runtime.py` | P3 | 仅 stdlib；符合 `services > live > strategies > core` 契约；mypy/black 计数 +1 |

---

## 8. 测试设计（T-A02-01..14）

| ID | 场景 | oracle | 断言要点 |
|---|---|---|---|
| T-A02-01 | `LoopGuard` 连续失败/成功 | closed-form | 退避序列 1/2/4/8/16/30；成功归零；`delay=0` 覆盖不等待 |
| T-A02-02 | relay `pending_outbox`/`mark_sent` 抛异常 | state | 线程存活；`health.failures` 递增；退避被调用；恢复后继续发件 |
| T-A02-03 | relay `PublisherFailure` | state | 只发生 `run_once` 内一次 sleep；guard 不二次等待；线程存活 |
| T-A02-04 | consumer `stream_pending`/`set_key` 抛异常 | state | 线程存活；心跳恢复后继续写；失败计数递增 |
| T-A02-05 | market `run_once`/`set_key` 抛异常 | state | 线程存活；恢复后继续出帧/写心跳 |
| T-A02-06 | heartbeat `set_key` 抛异常 | state | 心跳线程存活；恢复后继续 beat；快照写失败时 trading key 不刷新（fail-closed） |
| T-A02-07 | `ThreadHealth.snapshot` / Heartbeat 信封 | contract | 内层线程状态 6 字段（含 `uptime_s`）；Heartbeat 写入 `{ts,threads}` 信封；`alive` 来自真实 `is_alive` |
| T-A02-08 | relay 线程死亡 → readiness | invariant | 快照 `relay.alive=false`；503 含 `thread_dead:relay`；`relay_last_unsent` 回显 |
| T-A02-09 | market 启动/未启动 | boundary | 启动后死亡 → `thread_dead:market`；未启动无该原因 |
| T-A02-10 | 快照缺失 + `threads_snapshot_required` | boundary | 默认 False → 200；True → 503 `threads_unavailable` |
| T-A02-11 | `shutdown` 卡死线程 / main 退出码 | state | 返回卡死名；`getattr` 兼容无 `is_alive` 的 fake；monkeypatch `shutdown→["p054-relay"]` + `run_main_loop` 正常返回 → `SystemExit(1)`；`RuntimeError` 路径断言异常类型而非 SystemExit |
| T-A02-12 | `run_main_loop` 巡检 | invariant | 线程死亡 → `stop_event` 置位 + `RuntimeError`；既有 readiness 8 例不变 |
| T-A02-13 | 线程存活但持续失败 | invariant | `alive=true` 且 `last_ok_age_s/uptime_s > 30s` → 503 `thread_stalled:<name>`；`heartbeat` 不报 stall |
| T-A02-14 | heartbeat 线程 `SystemExit` 真死 | invariant | 注入 `now`/时钟，不依赖真实 3s；快照停止刷新；trading 心跳 stale → 503；`threads_snapshot_required=True` 时 `threads_unavailable` |

> Step 9 先写 T-A02-01..14 红例，再实现；真实 relay 线程死亡用「启动后立即退出的 target」与「`SystemExit`（`BaseException`）退出」两路径覆盖（RESEARCH TA-5）。

---

## 9. ADR-0010 三问

1. **放哪层？** **Layer-1**（`services/runtime.py` + 服务循环改造），无新外部服务/依赖；只新增一个仓内模块与两个配置键。
2. **激活条件？** `trading_worker.main` 装配 `ThreadHealth` 后始终激活；测试/独立调用未传 `health` 时守卫仍工作但不写快照。无触发即不写快照、不新增 readiness 原因。
3. **未激活副作用 = 0？** `health=None` 时不新增 Redis key、不解析快照、`evaluate_readiness` 默认行为不变；`services/runtime.py` 只被服务层导入，core/live/strategies 无感知。

---

## 10. 未决项承接（U-A02-1..10）

| ID | 设计处置 |
|---|---|
| U-A02-1 | 瞬时失败继续 + 计数 + 退避；真死由主循环 fail-fast；持续失败 30s 无成功 → `thread_stalled` 503（Step 4 P2-1 补强；固定阈值不配置化） |
| U-A02-2 | 独立快照 key（D2/D10） |
| U-A02-3 | market 按启动登记（D5） |
| U-A02-4 | shutdown 不杀，返回列表 + 非零退出（D6） |
| U-A02-5 | 不自动重启，fail-fast（D7） |
| U-A02-6 | 本批统一常量退避；A-05 再配置化（D11） |
| U-A02-7 | 不改心跳 value；快照独立（D8） |
| U-A02-8 | consumer 心跳失败计入 failures；瞬时失败不红，≥30s 无成功 → `thread_stalled:consumer` 503（D4） |
| U-A02-9 | 快照校验默认关闭；启用后缺失 503；先升级 trading（D4/D9） |
| U-A02-10 | 本批结构化日志 + 快照 failures；Prometheus 指标留 O-A02-8 |

---

## 11. Step 4 复审记录

**第一轮（2026-12-06，独立 agent，未参与写作）**：**PASS-WITH-COMMENTS**——0 P1 / 2 P2 / 4 P3。

| 级别 | 发现 | 处置 |
|---|---|---|
| P2-1 | D4 只覆盖线程死亡，持续失败仍绿 | 增加 30s `thread_stalled` → 503（heartbeat 除外）；D4/§4.5/§6/§7/T-A02-13 同步 |
| P2-2 | 快照与 trading 心跳写序未定 | `beat_once` 先快照后心跳（fail-closed）；`last_error=repr(exc)`；D10/§4.3/§4.4/T-A02-06/§7 同步 |
| P3-1 | snapshot key 配置单侧生效 | `main` 直读同一 env 传给 Heartbeat；§4.7 注明 |
| P3-2 | main 退出码缺 seam | T-A02-11 明确 monkeypatch 两路径 |
| P3-3 | heartbeat 真死无测试 | T-A02-14 |
| P3-4 | D8 缺代价；未复述单源声明 | D8 补代价；§2.1 补单源声明 |

**第二轮（同日，同一审查 agent 复核修订）**：**PASS-WITH-COMMENTS**——0 P1 / 0 P2 / 4 P3（收口为措辞/类型细节）。

| 级别 | 发现 | 处置 |
|---|---|---|
| P3-1 | `ThreadHealth.snapshot()` 返回类型与 §4.4 的 `{ts,threads}` 不一致 | 明确 snapshot 只返回内层 threads；`ts` 由 Heartbeat 包装 |
| P3-2 | `_state` 注释漏 `started_ts` | 已补 |
| P3-3 | U-A02-8 措辞与 D4 stall 冲突 | 改为「瞬时失败不红，≥30s 才 `thread_stalled`」 |
| P3-4 | reader 只校验 `ts`；T-A02-14 依赖真实 3s | 增加 `threads` isinstance 兜底；测试注入 `now`/时钟 |

**状态**：Step 3-4 完成；P1/P2 清零，可进 Step 5 IMPLEMENTATION。
