# IMPL — A-05 服务配置贯通（bus / loop / settings）

> **批次**：A-05（架构审计 P2）
> **日期**：2026-12-06
> **上游**：[RESEARCH](RESEARCH_a_05_service_config_wiring.md)（Step 2 两轮 PASS-WITH-COMMENTS）/ [DESIGN](DESIGN_a_05_service_config_wiring.md)（Step 4 两轮 PASS-WITH-COMMENTS，P1/P2 清零）
> **下游**：[CHECKLIST](CHECKLIST_a_05_service_config_wiring.md)（Step 7）
> **基线**：`6a4e197`；collect 1812；service 子集 25 passed；全量 1811 passed + 1 skipped
> **状态**：Step 5-6 完成（复审见 §8）；未写生产代码、未提交。

---

## 1. 改动清单（C1-C7）

| ID | 文件 | 改动 | 类型 |
|---|---|---|---|
| **C1** | `services/config.py` | 拆 `LoopSettings`（无鉴权基类）+ `ServiceSettings(LoopSettings)`；`from_env` 基类实现（`Self`） | 修改 |
| **C2** | `services/bus.py` | `SyncRedisBus(stream_key, group)`；`_group_ready: set[str]` + `_ensure_group(stream)`；6 处命令改实例字段；`stream_read` stream 可选 | 修改 |
| **C3** | `services/outbox_relay.py` | `ConsumerLoop` 增 `autoclaim_idle_ms`；`run_once` 读取实例值 | 修改 |
| **C4** | `services/trading_worker.py` | `assemble(settings=..., None 哨兵)`；`main` 用 `LoopSettings.from_env()` 装配 bus/loop/heartbeat/market | 修改 |
| **C5** | `services/market_gateway.py` | `_build_from_env(settings=...)`；`run_embedded(settings=...)` 透传 | 修改 |
| **C6** | `tests/test_a05_service_config_wiring.py`（新） | T-A05-01..08 | 新增 |
| **C7** | `tests/test_p060b_trading_worker.py` | `_embedded(stop_event)` → `_embedded(stop_event, **kwargs)`（唯一既有测试改动） | 微调 |

> **无新增第三方依赖**：仅用 stdlib（`typing.Self` / `pathlib` / `os`）与既有 pydantic / redis；无需 PyPI 版本核验。
> **stdlib 下限**：`typing.Self` 为 3.11+；`pyproject.toml` requires-python ≥3.11（CI 3.11/3.12），可用。
> **预计变更规模**：生产代码约 +90/−45 行（5 文件）；测试约 +140 行（1 新文件 + 1 行替身签名）。
> **Step 9 实测规模**：生产 **+143/−81**（bus 27/16、config 38/27、market 23/14、outbox 5/1、trading_worker 50/23）；测试新文件 **212 行** + p060b **+2/−1**。

---

## 2. 文件级落码

### 2.1 `services/config.py`

```python
from typing import Literal, Self

class LoopSettings(BaseModel):
    """服务层无鉴权配置：trading / market / 公共参数。"""
    model_config = ConfigDict(frozen=True, extra="forbid")

    redis_url: str = "redis://127.0.0.1:6379/0"
    sqlite_path: Path = Path("live_ledger.db")

    heartbeat_interval_seconds: float = 1.0
    heartbeat_ttl_seconds: int = 10
    ready_staleness_seconds: float = 3.0
    threads_snapshot_key: str = "p054:threads:trading"
    threads_snapshot_required: bool = False

    outbox_batch_size: int = 100
    outbox_poll_interval_seconds: float = 0.2
    outbox_retention_days: int = 7
    outbox_publish_timeout_seconds: float = 2.0

    orders_stream_key: str = "p054:orders"
    orders_channel: str = "p054:orders:events"
    market_channel: str = "p054:market"
    admin_channel: str = "p054:admin"
    consumer_group: str = "p054-relay"
    consumer_name: str = "trading-1"
    autoclaim_idle_ms: int = 60_000

    market_source: Literal["synthetic", "none"] = "synthetic"
    market_tick_hz: float = 2.0
    market_symbols: tuple[str, ...] = ()

    @classmethod
    def from_env(cls, prefix: str = "P054_") -> Self:
        data: dict[str, object] = {}
        for field in cls.model_fields:
            env_key = prefix + field.upper()
            if env_key not in os.environ:
                continue
            raw = os.environ[env_key]
            if field in ("cors_origins", "market_symbols"):
                data[field] = tuple(x.strip() for x in raw.split(",") if x.strip())
            else:
                data[field] = raw
        return cls(**data)  # type: ignore[arg-type]


class ServiceSettings(LoopSettings):
    """API / WS 配置：鉴权、TLS、监听地址、WS 限额。"""

    api_key: SecretStr
    operator_api_key: SecretStr | None = None
    admin_api_key: SecretStr | None = None
    cors_origins: tuple[str, ...] = ()
    metrics_require_auth: bool = True

    ws_ticket_ttl_seconds: int = 30
    ws_orders_queue_max: int = 1000
    ws_market_queue_max: int = 200
    ws_slow_consumer_seconds: float = 5.0
    ws_snapshot_orders_limit: int = 200

    tls_ciphers: str = "ECDHE+AESGCM:ECDHE+CHACHA20:!aNULL:!MD5:!RC4:!3DES"
    tls_certfile: Path | None = None
    tls_keyfile: Path | None = None
    tls_ca_certs: Path | None = None
    tls_require_client_cert: bool = False
    allow_plaintext_loopback: bool = False
    api_host: str = "127.0.0.1"
    api_port: int = 8054

    @field_validator("api_key", "operator_api_key", "admin_api_key")
    @classmethod
    def _key_length(cls, value): ...   # 保持原实现

    @model_validator(mode="after")
    def _tls_consistency(self): ...    # 保持原实现
```

**要点**：字段与 env 名逐字不变；`from_env` 从子类继承后 `model_fields` 含基类字段（pydantic 2.13 实测）；`ServiceSettings.from_env()` 无 `P054_API_KEY` 仍 `ValidationError`，`LoopSettings.from_env()` 不校验鉴权。

### 2.2 `services/bus.py`

```python
class SyncRedisBus:
    def __init__(
        self,
        redis_url: str,
        *,
        stream_key: str = "p054:orders",
        group: str = "p054-relay",
    ) -> None:
        import redis
        self._client = redis.Redis.from_url(redis_url, decode_responses=True)
        self._stream = stream_key
        self._group = group
        self._group_ready: set[str] = set()

    def _ensure_group(self, stream: str | None = None) -> None:
        target = stream or self._stream
        if target in self._group_ready:
            return
        import redis
        try:
            self._client.xgroup_create(target, self._group, id="0", mkstream=True)
        except redis.exceptions.ResponseError as exc:
            if "BUSYGROUP" not in str(exc):
                raise
        self._group_ready.add(target)

    def stream_add(self, stream: str, fields: dict) -> str:
        self._ensure_group(stream)
        return str(self._client.xadd(stream, fields, maxlen=200_000, approximate=True))

    def stream_read(
        self, stream: str | None = None, *, consumer: str,
        count: int = 10, block_ms: int = 1000,
    ) -> list[StreamMessage]:
        target = stream or self._stream
        self._ensure_group(target)
        rows = self._client.xreadgroup(
            self._group, consumer, {target: ">"}, count=count, block=block_ms
        )
        return _decode_rows(rows)

    def stream_ack(self, consumer: str, message_id: str) -> None:
        del consumer
        self._client.xack(self._stream, self._group, message_id)

    def stream_autoclaim(self, consumer: str, *, idle_ms: int, count: int) -> list[StreamMessage]:
        self._ensure_group()
        result = self._client.xautoclaim(
            self._stream, self._group, consumer, min_idle_time=idle_ms, count=count
        )
        rows = result[1]
        return [_to_stream_message(mid, fields) for mid, fields in rows]

    def add(self, message: StreamMessage) -> str:
        return self.stream_add(self._stream, {...})       # 字段不变

    def read(self, *, consumer: str, count: int = 10, block_ms: int = 1000):
        return self.stream_read(self._stream, consumer=consumer, count=count, block_ms=block_ms)

    def ack(self, message_id: str) -> None:
        self.stream_ack("consumer", message_id)

    def autoclaim(self, *, consumer: str, idle_ms: int, count: int):
        return self.stream_autoclaim(consumer, idle_ms=idle_ms, count=count)

    def stream_pending(self, consumer: str) -> int:
        rows = self._client.xpending_range(
            self._stream, self._group, min="-", max="+", count=10_000, consumername=consumer
        )
        return len(rows)
```

**要点**：全部引用点替换为 7 处（6 处 `p054:orders` 字面量 L118/147/152/163/173/183 + 1 处 `p054-relay` 字面量 L141）；`stream_add/stream_read` 显式 stream 优先且各自建组；`ack/autoclaim/pending` 恒用实例 stream；`stream_pending` 的 10k 上限不动（A-06）。

### 2.3 `services/outbox_relay.py`

```python
class ConsumerLoop:
    def __init__(
        self, store, bus, *,
        channel: str = "p054:orders:events",
        consumer: str = "trading-1",
        stream: str = "p054:orders",
        autoclaim_idle_ms: int = 60_000,
        metrics=None, clock=time.time,
        health: ThreadHealth | None = None,
        backoff: tuple[float, ...] = DEFAULT_BACKOFF,
    ) -> None:
        ...
        self._autoclaim_idle_ms = autoclaim_idle_ms

    def run_once(self, *, count: int = 10, autoclaim: bool = False) -> int:
        if autoclaim:
            messages = self._bus.autoclaim(
                consumer=self._consumer, idle_ms=self._autoclaim_idle_ms, count=count
            )
        else:
            messages = self._bus.read(consumer=self._consumer, count=count)
        ...
```

### 2.4 `services/trading_worker.py`

> 模块级新增 `from services.config import LoopSettings`（`assemble` 注解需要；不能只写在 `main` 内）。

```python
def assemble(
    *, gateway, store, bus=None, metrics=None,
    batch: int | None = None,
    poll_interval: float | None = None,
    health: ThreadHealth | None = None,
    settings: LoopSettings | None = None,
) -> WorkerComponents:
    if bus is None:
        stream = settings.orders_stream_key if settings is not None else "p054:orders"
        bus = InMemoryBusAdapter(InMemoryBus(), stream=stream)
    if health is None:
        health = ThreadHealth()
    resolved_batch = (
        batch if batch is not None
        else (settings.outbox_batch_size if settings is not None else 100)
    )
    resolved_poll = (
        poll_interval if poll_interval is not None
        else (settings.outbox_poll_interval_seconds if settings is not None else 0.2)
    )
    relay = RelayLoop(
        store, bus, batch=resolved_batch, poll_interval=resolved_poll,
        metrics=metrics, health=health,
    )
    consumer = ConsumerLoop(
        store, bus,
        channel=settings.orders_channel if settings is not None else "p054:orders:events",
        consumer=settings.consumer_name if settings is not None else "trading-1",
        stream=settings.orders_stream_key if settings is not None else "p054:orders",
        autoclaim_idle_ms=settings.autoclaim_idle_ms if settings is not None else 60_000,
        metrics=metrics, health=health,
    )
    return WorkerComponents(..., bus=bus, health=health)
```

`main`：

```python
settings = LoopSettings.from_env()
store = SqliteLedgerStore(str(settings.sqlite_path))
...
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
    gateway=gateway, store=store, bus=bus,
    health=ThreadHealth(), settings=settings,
)
health = getattr(components, "health", None)
heartbeat = Heartbeat(
    bus,
    interval=settings.heartbeat_interval_seconds,
    ttl=settings.heartbeat_ttl_seconds,
    value_provider=lambda: f"{int(time.time())}:{components.relay.last_unsent}",
    health=health, snapshot_key=settings.threads_snapshot_key,
)
...
market_kwargs = {"health": health, "settings": settings}   # health 恒非 None
```

保持直读：`P054_ORDER_CSV`（L219）、`P054_POLL_SECONDS` / `P054_PATROL_SECONDS`（L276-277）。
删除 `_env_i`（改造后无调用点）；`_env_f` 仍用于 poll/patrol。

### 2.5 `services/market_gateway.py`

> 注解需要 `LoopSettings`：模块顶部 `from __future__ import annotations` 已有；补 `TYPE_CHECKING` 导入避免运行期依赖。

```python
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from services.config import LoopSettings
```

```python
def _build_from_env(channel: str | None = None, *, settings: LoopSettings | None = None):
    from services.bus import SyncRedisBus

    if settings is not None:
        redis_url = settings.redis_url
        symbols = settings.market_symbols or ("600000.SH",)
        hz = settings.market_tick_hz
        resolved_channel = channel or settings.market_channel
    else:
        redis_url = os.environ.get("P054_REDIS_URL", "redis://127.0.0.1:6379/0")
        symbols = tuple(
            s.strip() for s in os.environ.get("P054_MARKET_SYMBOLS", "600000.SH").split(",") if s.strip()
        )
        hz = float(os.environ.get("P054_MARKET_TICK_HZ", "2.0"))
        resolved_channel = channel or os.environ.get("P054_MARKET_CHANNEL", "p054:market")
    bus = SyncRedisBus(redis_url)
    gateway = MarketGateway(SyntheticSource(symbols, hz=hz), bus, channel=resolved_channel)
    return gateway, hz, bus


def run_embedded(
    stop_event=None, *, health: ThreadHealth | None = None,
    settings: LoopSettings | None = None,
) -> None:
    ...
    gateway, hz, bus = _build_from_env(settings=settings)
```

独立 `main` / `--once` 仍调 `_build_from_env()`（不传 settings），行为不变。

### 2.6 `tests/test_a05_service_config_wiring.py`（新增）

骨架（fake redis 需在 p060b `_FakeRedis` 基础上扩展 `groups` / `xreadgroup_calls` / `xack_calls` 记录）：

```python
# T-A05-01 bus 参数化 + 显式流建组
bus = SyncRedisBus("redis://unused", stream_key="s2", group="g2")
bus._client = fake
bus.read(consumer="c")
assert ("s2", "g2") in fake.groups and fake.xreadgroup_calls[-1][0] == "g2"
bus.stream_add("s", {"k": "v"})
assert "s" in {g[0] for g in fake.groups}
bus.stream_read("s3", consumer="c")
assert "s3" in {g[0] for g in fake.groups}
assert fake.xreadgroup_calls[-1] == ("g2", "c", {"s3": ">"}, 10, 1000)
bus.stream_ack("c", "1-0"); bus.autoclaim(consumer="c", idle_ms=10, count=2)
assert fake.xack_calls[-1][:2] == ("s2", "g2")

# T-A05-02 consumer autoclaim idle
loop = ConsumerLoop(_Store(), adapter, stream="s2", consumer="c2",
                    channel="ch2", autoclaim_idle_ms=1234)
assert loop.run_once(autoclaim=True) == 1
assert adapter.autoclaim_calls[-1] == ("c2", 1234)
assert adapter.published[-1][0] == "ch2"          # publish 到 ch2
assert (loop._stream, loop._consumer) == ("s2", "c2")

# T-A05-03 assemble settings 注入
settings = LoopSettings(orders_stream_key="s2", consumer_group="g2",
                        consumer_name="c2", orders_channel="ch2",
                        outbox_batch_size=7)
components = assemble(gateway=object(), store=object(),
                      bus=SyncRedisBus("redis://unused", stream_key="s2", group="g2"),
                      settings=settings)
assert components.relay._batch == 7
assert components.consumer._stream == "s2"
assert components.bus._stream == "s2"

# T-A05-04 None 哨兵
assert assemble(..., batch=100, settings=settings).relay._batch == 100
assert assemble(..., batch=3, settings=settings).relay._batch == 3

# T-A05-05 main 等价接线：custom stream 消息被消费 + group 来自 settings
settings_custom = LoopSettings(
    orders_stream_key="custom:stream", consumer_group="g2",
    consumer_name="c2", orders_channel="ch2",
)
memory = InMemoryBus()
adapter = InMemoryBusAdapter(memory, stream=settings_custom.orders_stream_key)
adapter.add(StreamMessage(...))
components = assemble(gateway=object(), store=_Store(), bus=adapter, settings=settings_custom)
assert components.consumer.run_once() == 1

redis_bus = SyncRedisBus("redis://unused", stream_key=settings_custom.orders_stream_key,
                         group=settings_custom.consumer_group)
assert redis_bus._stream == "custom:stream" and redis_bus._group == "g2"

# T-A05-06 market settings
monkeypatch.setattr("services.bus.SyncRedisBus", lambda url, **kw: object())
gw, hz, bus = _build_from_env(settings=LoopSettings(
    market_channel="mc", market_tick_hz=5.0, market_symbols=("A", "B")))
assert gw._channel == "mc" and hz == 5.0 and gw._source._symbols == ("A", "B")
# 空 symbols → ("600000.SH",)

# T-A05-07 默认回归
components = assemble(gateway=object(), store=object())
assert (components.consumer._stream, components.consumer._consumer,
        components.consumer._autoclaim_idle_ms, components.relay._batch) == \
       ("p054:orders", "trading-1", 60_000, 100)

# T-A05-08 配置分层
monkeypatch.delenv("P054_API_KEY", raising=False)
assert LoopSettings.from_env().redis_url
with pytest.raises(ValidationError):
    ServiceSettings.from_env()
```

> 测试用私有属性做 contract 断言（与 p060b 现有风格一致）；不新增生产可观测接口。

---

## 3. 实施顺序（S0-S6，TDD 红→绿）

| 步骤 | 动作 | 验证 |
|---|---|---|
| S0 | 基线：`git status`（A-05 文档）、collect 1812、service 子集 25 passed | E1 |
| S1 | 只写 `tests/test_a05_service_config_wiring.py` + C7 `_embedded(**kwargs)` | 新文件红（`LoopSettings` 不存在 / `assemble` 不接受 settings / `ConsumerLoop` 无 `autoclaim_idle_ms`）；既有子集全绿 |
| S2 | C1 config 分层 | T-A05-08 绿 |
| S3 | C2 bus 参数化 | T-A05-01 绿 |
| S4 | C3 consumer + C4 assemble | T-A05-02/03/04/05/07 绿 |
| S5 | C5 market | T-A05-06 绿；新文件 8 项全绿 |
| S6 | 全量门禁 + Step 9 读数 | §5 |

**Step 9 实测**：S0 collect **1812** / service 子集 **25 passed**；S1 新文件 **1 error**（`ImportError: LoopSettings`），既有 service 子集 **30 passed**；S2 T-A05-08 **1 passed**；S3 T-A05-01 **1 passed** + p060b bus **7 passed**；S4/S5 新文件 **8 passed**（首跑 1 失败为测试自身 `bus._stream` 误用，改 `bus.stream` 后全绿）；S6 全门禁见 §5。

---

## 4. 低效排除

| 潜在低效 | 排除措施 |
|---|---|
| 每次命令重复读 env | `LoopSettings.from_env()` 仅启动一次；命令路径零 env 访问 |
| 每次 `stream_add/read` 重复建组 | `_group_ready: set[str]` 进程内幂等，成功建组后零往返 |
| 为 settings 额外新增 Redis 往返 | 无新命令；参数只替换字面量 |
| 配置热更新引入轮询线程 | 不支持热更新（§1.2），无轮询 |
| 测试真实 Redis 等待 | fake redis / InMemoryBus；无网络、无 sleep |
| `assemble` 每次重建 bus | 仅 `bus is None` 时建；调用方传入不重建 |
| 字符串重复拼接 env key | `from_env` 遍历 `model_fields`，与现状一致 |

---

## 5. 预期门禁（Step 9 目标值）

| 门禁 | 预期 | 实测（Step 9） |
|---|---|---|
| 新增文件 | `tests/test_a05_service_config_wiring.py`（生产文件无新增） | 1 新文件（212 行）；生产无新模块 |
| collect | 1812 → 约 **1820**（+8） | **1820 collected** |
| 全量 | 1811 + 1 skipped + 新增全绿，无回归 | **1819 passed + 1 skipped**（终态复跑 162.57s） |
| `-k a05` | **11**（8 新增 + 3 既有同名匹配：p060a `a05a`/`a05b` + p061 `t_a05`）全绿 | **11 passed** |
| `-k p060b` | **38** 不变 | **38 passed** |
| HM 健康测试 | **8** 不变 | **8 passed** |
| service 子集（relay_consumer + p060b bus + e2e） | **25** 不变 | **25 passed** |
| golden | **25** 零 diff | **25 passed**；`git status --short tests/golden` 空输出 |
| mypy | **168 files 0 errors**（无新模块） | **168 files, 0 errors** |
| black | **356 unchanged**（+1 测试文件） | **356 files unchanged**（首检 2 文件待格式化，格式化后达标） |
| lint-imports | **3 kept / 0 broken**（无新跨层依赖） | **3 kept / 0 broken** |
| `uv lock --check` | exit 0（无新依赖） | **exit 0**（Resolved 139 packages） |
| `NUMBA_DISABLE_JIT=1` 子集 | **80 passed** 不变 | **80 passed** |
| P-015 | 28+1 读数不变 | **28 项断言 0 失败 + 1 项豁免**；B4 `G2.qty max\|Δ\|=5.821e-11`、`I5 offset=-10000.000000`，与 APPENDIX §2 一致 |

> **执行注**：首轮将全量与 `--collect-only` 并发执行，触发 `MemoryError` 与原生崩溃（exit 3，188 个扩展模块栈）；改为串行后全绿——环境内存压力所致，非代码缺陷。black 首检把 `tests/test_a05_service_config_wiring.py` 与 `services/trading_worker.py` 列为待格式化，格式化后 `--check` 通过。

**行为变更声明**：
- 配置生效：设 `P054_ORDERS_STREAM_KEY` / `P054_CONSUMER_GROUP` / `P054_CONSUMER_NAME` / `P054_AUTOCLAIM_IDLE_MS` / `P054_OUTBOX_BATCH_SIZE` 后，trading 实际行为改变（修复 E2 的「配置无效」）。
- 非法数值 env（如 `P054_OUTBOX_BATCH_SIZE=abc`）由「静默默认」变为启动 `ValidationError`（fail-fast）。
- `P054_API_KEY` 对 trading 仍非必需（`LoopSettings` 不校验），API 侧不变。
- 默认路径（不设 env）命令参数与基线逐字段一致，无行为漂移。

---

## 6. 回退点

| 改动 | 回退方式 |
|---|---|
| C1 config 分层 | 合并 `LoopSettings` 字段回 `ServiceSettings`；删除基类；`from_env` 返回类型恢复 |
| C2 bus | 移除 `stream_key/group` 参数与 `_group_ready` set；6 处恢复字面量；`stream_read` 首参恢复必填 |
| C3 consumer | 删除 `autoclaim_idle_ms`；`run_once` 恢复 `idle_ms=60_000` |
| C4 trading_worker | `assemble` 恢复 `batch=100`/`poll_interval=0.2` 与无 settings；`main` 恢复 env 直读 |
| C5 market | 移除 `settings` 参数；恢复 env 直读 |
| C6 测试 | 删除新测试文件 |
| C7 p060b 替身 | `_embedded(stop_event)` 去掉 `**kwargs`（需与 C4 的 settings 透传同时回退） |

**回退顺序**：C4（停止传 settings）→ C5 → C3 → C2 → C1 → C6/C7。默认值始终未变，回退无数据迁移；配置只在启动时读取，无运行期残留。

**接口-回退点绑定**：`LoopSettings/ServiceSettings.from_env` → C1；`SyncRedisBus.__init__/_ensure_group/stream_read` → C2；`ConsumerLoop.autoclaim_idle_ms` → C3；`assemble(settings)` / `main` → C4；`_build_from_env/run_embedded(settings)` → C5；`T-A05-*` → C6；p060b `_embedded` → C7。

---

## 7. 未决项与派生需求承接

本 IMPL 不新增未决项；沿用 DESIGN §10（U-A05-1..8）。实施级决策均已在 DESIGN 显式声明：
- `_group_ready: set[str]` 与按目标 stream 建组（D2）；
- `assemble(bus=None, settings=...)` 用 settings stream 回退（D4）；
- `from_env` 返回 `Self`（D1/§5）；
- 非法 env fail-fast（§7 风险行）。

**派生需求**：无新增。若 Step 9 出现实施偏差，登记于 CHECKLIST §11 并单独验收。

---

## 8. Step 6 复审记录

**第一轮（2026-12-06，独立 agent，未参与写作）**：**PASS-WITH-COMMENTS**——0 P1 / 3 P2 / 8 P3。

| 级别 | 发现 | 处置 |
|---|---|---|
| P2-1 | §2.5 `LoopSettings` 仅注解无导入，mypy 报 name-defined | 补 `TYPE_CHECKING` 导入 |
| P2-2 | §2.4 `LoopSettings` 写在 main 内，模块级注解无法解析 | 改为模块级导入（§2.4 注） |
| P2-3 | T-A05-01 缺 `stream_read("s3")` 显式流建组断言（NOGROUP 风险无验收） | 补 `s3` 建组与 `xreadgroup` 参数断言 |
| P3-1 | §2.2「6 处」漏 L141 `xreadgroup` group 字面量 | 改为「7 处（6 stream + 1 group）」 |
| P3-2 | §2.4 省略 `health = getattr(components, "health", None)` | 已补 |
| P3-3 | §2.5 `run_embedded` 丢 `health` 注解 | 已恢复 `ThreadHealth \| None` |
| P3-4 | 测试骨架 fake 属性名与 p060b `_FakeRedis` 不符 | 注明需扩展 `groups/xreadgroup_calls/xack_calls` |
| P3-5 | `-k a05` 应为 11 | §5 已改（8 新 + 3 既有） |
| P3-6 | `_env_i` 变死代码 | §2.4 注明删除 |
| P3-7 | 缺预计行数 | §1 补 |
| P3-8 | `consumer_group` 无测试锚点 | T-A05-05 增 bus `_group` 断言 |

**第二轮（同日，同一审查 agent 复核修订）**：**PASS-WITH-COMMENTS**——0 P1 / 1 P2 / 3 P3（收口为测试骨架细节）。
| 级别 | 发现 | 处置 |
|---|---|---|
| P2-1 | T-A05-01 `xreadgroup_calls[-1][1]` 索引错（streams 在 [2]） | 改为断言完整 5 元组 `("g2","c",{"s3":">"},10,1000)` |
| P3-1 | `settings_custom` 未定义、`_group=="g2"` 前提缺失 | 显式构造 `settings_custom(consumer_group="g2")` |
| P3-2 | DESIGN/IMPL 对 T-A05-05 stream 值不统一 | 两文档统一为 `custom:stream`/`g2`，并强调「来自同一 settings」 |
| P3-3 | `main` 代码块重复导入 `LoopSettings` | 删除块内重复导入，仅保留模块级 |

**状态**：Step 5-6 完成（两轮均 PASS-WITH-COMMENTS，P1/P2 清零）；可进 Step 7 CHECKLIST。
