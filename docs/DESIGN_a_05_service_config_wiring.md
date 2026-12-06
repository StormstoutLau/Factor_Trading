# DESIGN — A-05 服务配置贯通（bus / loop / settings）

> **批次**：A-05（架构审计 P2）
> **日期**：2026-12-06
> **上游**：[RESEARCH](RESEARCH_a_05_service_config_wiring.md)（Step 2 两轮 PASS-WITH-COMMENTS，P1/P2 清零）
> **下游**：[IMPL](IMPL_a_05_service_config_wiring.md) / [CHECKLIST](CHECKLIST_a_05_service_config_wiring.md)
> **基线**：`6a4e197`；collect 1812；service 子集 25 passed；全量 1811 passed + 1 skipped（A-02 收口读数）
> **状态**：Step 3-4 完成（复审记录见 §11）。

---

## 1. 目标与非目标

### 1.1 目标

1. **settings 字段真实生效**：`orders_stream_key` / `consumer_group` / `consumer_name` / `autoclaim_idle_ms` / `market_channel` / `market_tick_hz` / `market_symbols` 被实际代码路径读取；改配置即改变 stream/group/channel/autoclaim 行为。
2. **trading 不依赖 API 鉴权**：拆出无鉴权 `LoopSettings` 基类；`trading_worker.main` 用它加载同一 `P054_` 前缀，保持「trading 无 API key 也能启动」（F-A3）。
3. **默认路径零漂移**：所有默认值不变；p055/p060b/p054 既有断言不改（唯一例外为 p060b 一个测试替身签名 `**kwargs`，见 D10）；默认构造的命令参数仍为 `p054:orders` / `p054-relay` / `trading-1` / `60_000`。
4. **可机械验收**：新增 `tests/test_a05_service_config_wiring.py`（T-A05-01..08），覆盖「改配置 → 参数变化」与「默认不变」两侧。

### 1.2 非目标

- Redis 键前缀环境化（`p054:` → 环境 + 部署 ID）——A-19。
- `stream_pending` 10k 上限修正（A-06，`bus.py` 同一方法但独立语义）。
- 心跳 key 名（`p054:trading:heartbeat` / `p054:consumer:heartbeat` / `p054:market:heartbeat`）参数化——非现有 settings 字段，随 A-19（D9）。
- `market_source="none"` 启动语义（O-A05-2：归口待定，不随 A-14）。
- `autoclaim_every`（每 30s 触发一次）配置化（O-A05-1）。
- `P054_POLL_SECONDS` / `P054_PATROL_SECONDS` / `P054_ORDER_CSV` 配置化（O-A05-5，非 settings 字段）。
- 真实 Redis 多环境联调；Step 9 用 fake redis / 内存替身固化。

---

## 2. 设计依据

### 2.1 RESEARCH 结论 → 设计决策

| RESEARCH 结论 | 设计承载 |
|---|---|
| K1 stream/group 是命令参数，必须成组一致 | bus 实例字段 + 单一 `_ensure_group`（D2） |
| K2 `min-idle-time` 是逐次参数，写死 60s 使 `autoclaim_idle_ms` 失效 | `ConsumerLoop(autoclaim_idle_ms=...)` + `run_once` 读取实例值（D3） |
| K3 consumer name 是组内身份，写死 `trading-1` 无法多实例区分 | `assemble` 注入 `consumer_name`；bus 为 stream 真值源（D3/D7） |
| K4 「有字段、可解析、无读取点」= 死配置 | 全部目标字段接线 + T-A05 双向验收（D1-D6） |
| K5 默认值不得漂移（p060b/p054 断言） | 默认值表 + 默认回归锚点（D8） |
| K6 `ServiceSettings` 鉴权必填 vs trading 无鉴权 | `LoopSettings` / `ServiceSettings` 分层（D1） |
| C-A05-20 方法级 `stream` 参数已被测试使用 | `stream_add`/`stream_read` 显式参数优先，后者改可选（D2） |

**单源声明**：Redis 文档只定义命令参数语义；「多环境必须可通过配置隔离 stream/group」是本仓审计 A-05 与 DESIGN_p054 字段设计意图，不是外部共识。

### 2.2 职责边界

**职责内**：服务层配置视图分层、bus/loop 参数化、trading/market 装配接线、配置生效与默认不变的测试。

**职责外**：
- 进程/部署编排与键前缀（A-19）、积压阈值（A-06）、API 鉴权策略（A-10）。
- Redis 客户端重连/超时策略（A-11）。
- 配置中心/热更新（本批只在进程启动时读取 env）。
- 独立 market 进程的 CLI 语义变更（保持 `--once` / `--embedded`）。

---

## 3. 决策表（D1-D10）

| ID | 决策 | 被拒绝的替代方案 | 拒绝理由 / 代价 |
|---|---|---|---|
| **D1** | `LoopSettings`（无鉴权基类，`frozen=True, extra="forbid"`）+ `ServiceSettings(LoopSettings)`（追加鉴权/TLS/host/port/ws）；`from_env` 定义在基类，子类继承后覆盖全部字段 | ① `api_key` 改可选；② trading 用独立手写 env 解析器 | ① 削弱模型级鉴权保证，与 A-10 收紧方向冲突；② 两套解析器易漂移。代价：配置类 +1，字段定义迁移 |
| **D2** | `SyncRedisBus(redis_url, *, stream_key="p054:orders", group="p054-relay")`；`_group_ready` 改为 `set[str]`，`_ensure_group(stream=None)` 对**目标 stream** 幂等建组；6 处命令统一用实例字段；`stream_add`/`stream_read` 保留方法级 `stream` 且显式优先，`stream_read` 的 `stream` 改 `str \| None = None`（None → 实例值） | ① 每个方法加 `group=` 参数；② 忽略方法级 `stream`；③ 保持单 bool `_group_ready` | ① 每处都要传 group，漏一处即 ack 到错误组；② 破坏 p060b b06a（C-A05-20）；③ 显式 stream 未建组 → 真实 Redis `NOGROUP`（fake 掩盖） |
| **D3** | `ConsumerLoop(..., channel=..., stream=..., consumer=..., autoclaim_idle_ms=60_000)`；`run_once(*, count=10, autoclaim=False)` 使用 `self._autoclaim_idle_ms` | autoclaim idle 继续硬编码；或从 env 直读 | 硬编码就是缺陷；env 直读绕过 settings 且不可测 |
| **D4** | `assemble(..., batch: int \| None = None, poll_interval: float \| None = None, settings: LoopSettings \| None = None)`；**None 哨兵**：显式参数 > settings > 默认；`bus is None` 且 `settings` 提供时，内部回退 bus 用 `InMemoryBusAdapter(InMemoryBus(), stream=settings.orders_stream_key)` | 默认值参与优先级判断（`batch=100` 无法区分）；bus 回退仍用默认 stream | 显式 100 会被 settings=7 覆盖；默认 stream 会造成 settings 与 bus 静默错配（D7） |
| **D5** | `trading_worker.main` 用 `LoopSettings.from_env()`；`store/bus/assemble/Heartbeat` 全部从 settings 取值；`P054_*` env 名不变 | 继续直读 env 并另传一份 settings | 双源必然漂移（E2 的根因） |
| **D6** | `market_gateway._build_from_env(channel=None, *, settings=None)`：有 settings 时读 `market_channel/market_tick_hz/market_symbols`（空 symbols → `("600000.SH",)`），否则维持 env 路径；`run_embedded(..., settings=None)` 透传 | 删除 `_build_from_env`，直接构造 gateway | 独立 market 进程仍走 env 入口；删除会扩大改动面 |
| **D7** | stream 真值源 = **bus 实例**；`ConsumerLoop.stream` 仅记录并用于一致性断言（`assemble` 构造时与 settings 同源）；不新增 bus `read(stream=...)` | 让 `ConsumerLoop.stream` 独立决定读取流 | 需改 bus 接口与 fake/real 双实现，且与 `read()` 既有签名冲突 |
| **D8** | 默认值表冻结（§4.7）；既有测试断言不改；新增默认回归锚点 T-A05-07 | 改默认值匹配新 env 语义 | 破坏 p060b/p054 契约与滚动兼容 |
| **D9** | 心跳 key 名保持字面量；本批不参数化 | A-05 顺手全部 key 化 | 与 A-19 前缀化重叠，二次改动成本高；代价：心跳 key 仍不可配（O-A05-4） |
| **D10** | 新增 `tests/test_a05_service_config_wiring.py`（T-A05-01..08）；**唯一既有测试改动** = p060b `_embedded(stop_event)` → `_embedded(stop_event, **kwargs)`（main 需向 market 线程传 `settings`，断言不变） | 把 settings 塞进全局变量避免改测试 | 隐式全局违背 D5；测试替身加 `**kwargs` 不影响任何断言 |

---

## 4. 详细设计

### 4.1 模块划分

| 模块 | 职责 | 依赖 |
|---|---|---|
| `services/config.py` | `LoopSettings`（无鉴权）+ `ServiceSettings(LoopSettings)`；`from_env` 基类实现 | pydantic 既有 |
| `services/bus.py` | `SyncRedisBus` 增 `stream_key`/`group`；6 处命令改用实例字段；`stream_read` stream 可选 | 无新依赖 |
| `services/outbox_relay.py` | `ConsumerLoop` 增 channel/stream/consumer/autoclaim_idle_ms 构造参数；`run_once` 读取实例值 | 无新依赖 |
| `services/trading_worker.py` | `assemble(settings=...)`；`main` 用 `LoopSettings.from_env` 装配 bus/loop/heartbeat/market | `services.config` |
| `services/market_gateway.py` | `_build_from_env(settings=...)`、`run_embedded(settings=...)` | `services.config`（仅类型） |
| `tests/test_a05_service_config_wiring.py`（新） | T-A05-01..08 | pytest 既有 |

### 4.2 配置分层

```text
LoopSettings（frozen / extra=forbid / from_env）
├─ redis_url, sqlite_path
├─ heartbeat_interval_seconds, heartbeat_ttl_seconds, ready_staleness_seconds
├─ threads_snapshot_key, threads_snapshot_required
├─ outbox_batch_size, outbox_poll_interval_seconds,
│  outbox_retention_days, outbox_publish_timeout_seconds
├─ orders_stream_key, orders_channel, market_channel, admin_channel,
│  consumer_group, consumer_name, autoclaim_idle_ms
└─ market_source, market_tick_hz, market_symbols
ServiceSettings(LoopSettings)
├─ api_key, operator_api_key, admin_api_key, cors_origins, metrics_require_auth
├─ ws_ticket_ttl_seconds, ws_orders_queue_max, ws_market_queue_max,
│  ws_slow_consumer_seconds, ws_snapshot_orders_limit
└─ tls_* / allow_plaintext_loopback / api_host / api_port
   + validators `_key_length`、`_tls_consistency`（留子类）
```

`from_env` 保持现实现（遍历 `cls.model_fields`）；pydantic v2 继承后 `model_fields` 含基类字段，`ServiceSettings.from_env()` 的 env 名与字段全集不变。`api_key` 校验只在子类，`LoopSettings.from_env()` 不要求 `P054_API_KEY`。

### 4.3 bus 参数化与命令矩阵

| 方法 | 改造后参数来源 | 命令参数（改造后） |
|---|---|---|
| `_ensure_group(stream=None)` | `stream or self._stream` / `self._group`；`_group_ready` 记录已建组 stream 集合 | `XGROUP CREATE <stream> <group> 0 MKSTREAM` |
| `stream_add(stream, fields)` | 方法级 `stream` 优先 | `XADD <stream>` |
| `stream_read(stream=None, *, consumer)` | `stream or self._stream` | `XREADGROUP GROUP <group> <consumer> STREAMS <stream> >` |
| `stream_ack(consumer, message_id)` | `self._stream` / `self._group` | `XACK <stream> <group> <id>` |
| `stream_autoclaim(consumer, *, idle_ms, count)` | `self._stream` / `self._group` | `XAUTOCLAIM <stream> <group> <consumer> <idle_ms>` |
| `stream_pending(consumer)` | `self._stream` / `self._group` | `XPENDING <stream> <group>` |
| `add/read/ack/autoclaim`（adapter 形状） | `self._stream` | 同上（`ack` 委托） |

> 注：`stream_pending` 的 `count=10_000` 上限属 A-06，本批不改；`InMemoryBusAdapter` 无消费组语义，仅对齐 stream。
> 约束：`ack/autoclaim/pending` 恒用实例 stream；**非默认流的消费必须使用独立 bus 实例**（显式 stream 读取后不得与默认流 ack 混用，否则 PEL 不清）。

`InMemoryBusAdapter(stream=...)` 已支持；不新增 `group`（内存实现无消费组语义）。

### 4.4 consumer 与 assemble 注入

**ConsumerLoop**：

```text
__init__(store, bus, *, channel="p054:orders:events",
         consumer="trading-1", stream="p054:orders", autoclaim_idle_ms=60_000,
         metrics=None, clock=time.time, health=None, backoff=DEFAULT_BACKOFF)
run_once() → bus.autoclaim(consumer=self._consumer, idle_ms=self._autoclaim_idle_ms, count=...)
```

**assemble 解析顺序**（None 哨兵）：

```text
batch        = batch if batch is not None else settings.outbox_batch_size if settings else 100
poll         = poll_interval if poll_interval is not None else settings.outbox_poll_interval_seconds if settings else 0.2
channel      = settings.orders_channel if settings else "p054:orders:events"
stream       = settings.orders_stream_key if settings else "p054:orders"
consumer     = settings.consumer_name if settings else "trading-1"
autoclaim_ms = settings.autoclaim_idle_ms if settings else 60_000
```

**一致性约束（D7）**：`assemble` 不重建调用方传入的 bus；`bus is None` 时按 settings 的 stream 建内存 bus（D4）。调用方（`main`）必须用同一 settings 构造 bus。T-A05-03 断言 `components.consumer._stream == settings.orders_stream_key` 且 bus 的 `_stream` 一致。

### 4.5 main 装配流程

```text
settings = LoopSettings.from_env()
store    = SqliteLedgerStore(settings.sqlite_path)
bus      = InMemoryBusAdapter(InMemoryBus(), stream=settings.orders_stream_key)   # --bus fake
         | SyncRedisBus(settings.redis_url, stream_key=..., group=...)          # 默认 redis
components = assemble(..., health=ThreadHealth(), settings=settings)
heartbeat  = Heartbeat(bus, interval=settings.heartbeat_interval_seconds,
                       ttl=settings.heartbeat_ttl_seconds,
                       snapshot_key=settings.threads_snapshot_key, ...)
run_embedded(stop_event, health=health, settings=settings)   # --with-market
```

保持直读：`P054_ORDER_CSV`（L215-222）、`P054_POLL_SECONDS` / `P054_PATROL_SECONDS`（O-A05-5）。

### 4.6 market 接线

```text
_build_from_env(channel=None, *, settings=None):
    settings 优先：symbols = settings.market_symbols or ("600000.SH",)
                   hz = settings.market_tick_hz
                   channel = channel or settings.market_channel
                   redis_url = settings.redis_url
    否则：现 env 直读（P054_MARKET_*）
```

独立 `market_gateway.main` 不传 settings（行为不变）；embedded 由 trading `main` 透传。心跳 TTL 仍用 `P054_MARKET_HEARTBEAT_TTL_SECONDS`（O-A05-3）。

### 4.7 默认值冻结表（D8）

| 字段 | 默认 | 现有断言锚点 |
|---|---|---|
| `orders_stream_key` | `p054:orders` | p060b bus（xack/autoclaim/xpending）、p054 relay |
| `consumer_group` | `p054-relay` | p060b bus `xgroup_create` / `xreadgroup` |
| `consumer_name` | `trading-1` | p060b e2e / p054 e2e |
| `orders_channel` | `p054:orders:events` | p054 relay publish |
| `autoclaim_idle_ms` | `60_000` | T-A05-07（`run_once` 未传时）；p054 relay adapter 直调不锚定该值 |
| `outbox_batch_size` | `100` | p055 assemble / p060b |
| `outbox_poll_interval_seconds` | `0.2` | p055 runtime |
| `market_channel` | `p054:market` | ws 订阅 |
| `market_tick_hz` | `2.0` | market serve |
| `market_symbols` | `()` → 运行时回退 `("600000.SH",)` | market 默认 symbol |
| `admin_channel` | `p054:admin` | ws admin 订阅 |
| `market_source` | `synthetic` | 本批不消费（O-A05-2） |
| `sqlite_path` | `live_ledger.db` | p060b b11b（env 覆盖） |
| `heartbeat_interval_seconds` / `heartbeat_ttl_seconds` | `1.0` / `10` | trading 心跳 |
| `threads_snapshot_key` / `threads_snapshot_required` | `p054:threads:trading` / `False` | A-02 T-A02-10 |

---

## 5. 接口定义

```python
# services/config.py
class LoopSettings(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    # 字段见 §4.2；默认见 §4.7
    @classmethod
    def from_env(cls, prefix: str = "P054_") -> Self: ...   # typing.Self（3.11+）

class ServiceSettings(LoopSettings):
    api_key: SecretStr
    operator_api_key: SecretStr | None = None
    admin_api_key: SecretStr | None = None
    # ws_* / tls_* / api_host / api_port
    @field_validator("api_key", "operator_api_key", "admin_api_key")
    @classmethod
    def _key_length(cls, value): ...
    @model_validator(mode="after")
    def _tls_consistency(self): ...
```

```python
# services/bus.py
class SyncRedisBus:
    def __init__(self, redis_url: str, *, stream_key: str = "p054:orders",
                 group: str = "p054-relay") -> None: ...
    def stream_read(self, stream: str | None = None, *, consumer: str,
                    count: int = 10, block_ms: int = 1000) -> list[StreamMessage]: ...
    def stream_ack(self, consumer: str, message_id: str) -> None: ...
    def stream_autoclaim(self, consumer: str, *, idle_ms: int,
                         count: int) -> list[StreamMessage]: ...
    def stream_pending(self, consumer: str) -> int: ...
```

```python
# services/outbox_relay.py
class ConsumerLoop:
    def __init__(self, store, bus, *, channel: str = "p054:orders:events",
                 consumer: str = "trading-1", stream: str = "p054:orders",
                 autoclaim_idle_ms: int = 60_000, metrics=None,
                 clock=time.time, health: ThreadHealth | None = None,
                 backoff: tuple[float, ...] = DEFAULT_BACKOFF) -> None: ...
    def run_once(self, *, count: int = 10, autoclaim: bool = False) -> int: ...
```

```python
# services/trading_worker.py
def assemble(*, gateway, store, bus=None, metrics=None,
             batch: int | None = None, poll_interval: float | None = None,
             health: ThreadHealth | None = None,
             settings: LoopSettings | None = None) -> WorkerComponents: ...
```

```python
# services/market_gateway.py
def run_embedded(stop_event=None, *, health: ThreadHealth | None = None,
                 settings: LoopSettings | None = None) -> None: ...
def _build_from_env(channel: str | None = None, *,
                    settings: LoopSettings | None = None): ...
```

```python
# tests/test_a05_service_config_wiring.py（新）
T-A05-01 bus 参数化（含方法级 stream 优先）
T-A05-02 consumer 参数 + autoclaim_idle_ms 生效
T-A05-03 assemble(settings=...) 注入 + bus/consumer 一致
T-A05-04 None 哨兵：显式 batch=100 / 3 覆盖 settings=7
T-A05-05 模拟 main 接线：custom stream 消息被消费
T-A05-06 market settings 接线 + 空 symbols 回退
T-A05-07 默认构造全链路回归（与基线一致）
T-A05-08 LoopSettings.from_env 无 key 成功；ServiceSettings 仍失败
```

---

## 6. 边界与不变量

| 项 | 界 / 不变量 |
|---|---|
| 配置读取时机 | 进程启动一次（`from_env`）；运行期不支持热更新 |
| 命令参数一致性 | `_stream` / `_group` 是默认值；`stream_add`/`stream_read` 显式传 stream 时以显式值为准（调用方责任），其余命令恒用默认 |
| 显式 stream 的消费组 | `_ensure_group(target_stream)` 对每个目标 stream 各建一次组（`_group_ready: set[str]`） |
| 显式 stream 的 ack 边界 | 非默认流的消费须用独立 bus 实例；`ack/autoclaim/pending` 不接收 stream，禁止跨流混用 |
| 方法级 stream 覆盖 | 仅 `stream_add` / `stream_read`；`ack/autoclaim/pending` 无方法级 stream |
| assemble 优先级 | 显式（非 None）> settings > 默认 |
| 默认路径 | 不传 settings / 不设 env 时，全部参数与基线逐字段相等 |
| market symbols 空值 | `()` → `("600000.SH",)`；非空按顺序使用 |
| `P054_API_KEY` | 仅 `ServiceSettings` 需要；`LoopSettings` 不校验 |
| 心跳 key | 本批不变（D9） |

---

## 7. 兼容性与风险

| 风险/兼容点 | 等级 | 缓解 |
|---|---|---|
| `ServiceSettings` 拆基类 | P2 | 构造点均为关键字传参（test_p054_api_auth / HM / p055）；pydantic v2 继承后 `model_fields` 含基类；validators 留子类 |
| `ServiceSettings.from_env` 字段全集 | P2 | 基类+子类字段名与 env 名不变；T-A05-08 断言无鉴权可加载、有鉴权仍校验 |
| `stream_read` 首个位置参数改可选 | P2 | 既有调用继续传 stream（位置/关键字均可）；None 才取实例值 |
| `SyncRedisBus` 新增关键字参数 | P3 | `SyncRedisBus(url)` 既有调用不变（默认值） |
| `assemble` 默认值改为 None | P3 | 不传时解析为 100 / 0.2，与旧默认相同；p055 断言不变 |
| consumer.stream 与 bus 不一致 | P2 | D7：bus 为真值源；main 同源构造；T-A05-03/05 断言一致 |
| `main` 新增 `settings` kw 传给 market 线程 | P2 | p060b `_embedded` 加 `**kwargs`（D10 唯一测试改动，断言不变） |
| independent market 进程 | P3 | 不传 settings，保持 env 入口 |
| `market_symbols` 空值 | P3 | 回退默认 symbol，行为与现状一致 |
| `P054_SQLITE_PATH` 改由 settings 读取 | P3 | env 名与默认不变；p060b b11b 仍触发 `OperationalError` |
| 键前缀仍写死 `p054:` | P3 | 本批只参数化值，不改前缀来源（A-19） |
| 显式 stream 未建组 | P2 | `_ensure_group(target)` 按 stream 建组；T-A05-01 断言 `xgroup_create("s3","g2",...)`（fake redis） |
| 非法数值 env | P3 | `from_env` 走 pydantic 校验，`P054_OUTBOX_BATCH_SIZE=abc` 由「静默默认」变「启动 ValidationError」（fail-fast，属行为收紧，登记） |
| `assemble(bus=None, settings=...)` | P2 | 内部回退 bus 用 settings stream（D4），避免静默错配 |
| `P054_MARKET_SOURCE` 入基类 | P3 | `Literal` 校验但不消费（O-A05-2）；非法值启动失败 |
| 心跳 key 仍不可配 | P3 | O-A05-4，随 A-19 |
| 新增配置类 | P3 | 仅拆分类，无新第三方依赖；mypy **168 不变**；black 因新增测试文件 **355 → 356** |

---

## 8. 测试设计（T-A05-01..08）

| ID | 场景 | oracle | 断言要点 |
|---|---|---|---|
| T-A05-01 | `SyncRedisBus(stream_key="s2", group="g2")` + fake redis；另 `stream_add("s",...)` / `stream_read("s3",...)` | contract | 默认路径（`read/ack/autoclaim/pending`）用 `s2`/`g2`；显式 `stream_add("s")` 在 `s` 建组并用 `s`，`stream_read("s3")` 在 `s3` 建组并读 `s3`（组均为 `g2`） |
| T-A05-02 | `ConsumerLoop(..., stream="s2", consumer="c2", channel="ch2", autoclaim_idle_ms=1234)` | state | `run_once(autoclaim=True)` → `bus.autoclaim(idle_ms=1234)`；publish 到 `ch2`；`_stream`/`_consumer` 记录正确 |
| T-A05-03 | `SyncRedisBus` + fake redis + `assemble(settings=...)`（bus 同源构造） | contract | relay batch=7；consumer 三字段来自 settings；`consumer._stream == bus._stream == settings.orders_stream_key` |
| T-A05-04 | 显式 `batch=100` / `batch=3` + settings=7 | boundary | 均为显式优先（100 / 3），验证 None 哨兵 |
| T-A05-05 | 模拟 main：`settings_custom = LoopSettings(orders_stream_key="custom:stream", consumer_group="g2", ...)`；`InMemoryBusAdapter(stream=settings_custom.orders_stream_key)` + settings；另 `SyncRedisBus(stream_key=..., group=settings_custom.consumer_group)` | state | `run_once()=1`（与 E2 的 0 相反）；bus 的 `_stream`/`_group` 来自同一 settings（`custom:stream`/`g2`） |
| T-A05-06 | `_build_from_env(settings=LoopSettings(market_channel="mc", market_tick_hz=5, market_symbols=("A","B")))`；空 symbols | boundary | gateway channel / hz / symbols 正确；空 → `("600000.SH",)` |
| T-A05-07 | 默认构造（无 settings / 无 env） | regression | 命令参数 `p054:orders`/`p054-relay`/`trading-1`/`60_000`；relay batch=100；p060b/p054 子集 25 passed |
| T-A05-08 | `LoopSettings.from_env()` 无 `P054_API_KEY`；`ServiceSettings.from_env()` 无 key | contract | 前者成功；后者 `ValidationError`；env 名与字段一致 |

> Step 9 先写 T-A05-01..08 红例（当前代码应因缺参数/未接线失败），再实现；默认回归 T-A05-07 同时锚定「红态不是因为默认值被改」。
>
> **用例细节**：T-A05-02 调 `run_once(autoclaim=True)`；T-A05-03 断言 bus 属性 `_stream`（非 `_stream_key`）；T-A05-06 monkeypatch `services.bus.SyncRedisBus` 为 fake（`_build_from_env` 内部导入）；T-A05-08 用 `monkeypatch.delenv("P054_API_KEY", raising=False)` 隔离宿主 env。

---

## 9. ADR-0010 三问

1. **放哪层？** **Layer-1**（`services/config.py` + bus/loop/装配），无新外部服务/依赖，无新配置字段（只拆分类、接现有字段）。
2. **激活条件？** `trading_worker.main` 启动即用 `LoopSettings.from_env()` 装配；测试/独立 market 进程不传 settings 时走原 env 路径。
3. **未激活副作用 = 0？** 默认（不传 settings、不设 env）下命令参数、batch、channel、market 源与基线逐字段相等；`ServiceSettings` 公开字段/env 名不变。

---

## 10. 未决项承接（U-A05-1..8）

| ID | 设计处置 |
|---|---|
| U-A05-1 | 拆 `LoopSettings` 基类（D1）；validators 留子类；T-A05-08 验收 |
| U-A05-2 | `market_source="none"` 不接线（§1.2）；O-A05-2 归口待定 |
| U-A05-3 | `autoclaim_every` 保持 `run()` 参数默认 30s（O-A05-1） |
| U-A05-4 | 心跳 key 不参数化（D9） |
| U-A05-5 | `market_symbols` 空 → `("600000.SH",)`（D6） |
| U-A05-6 | `InMemoryBusAdapter` 保持可注入，不增 group（§4.3） |
| U-A05-7 | `P054_HEARTBEAT_*` 经 settings 读取，env 名不变（D5） |
| U-A05-8 | market 心跳 TTL 保持独立 env（O-A05-3） |

---

## 11. Step 4 复审记录

**第一轮（2026-12-06，独立 agent，未参与写作）**：**PASS-WITH-COMMENTS**——0 P1 / 4 P2 / 6 P3。

| 级别 | 发现 | 处置 |
|---|---|---|
| P2-1 | §5 `run_once(autoclaim=True)` 与实际 `(*, count=10, autoclaim=False)` 不符，照抄会破坏 p054 relay / p055 | §5 改为实际签名（D3/§4.4 同步） |
| P2-2 | `from_env` 返回 `LoopSettings` 会让 `api_worker` 用 `ServiceSettings` 处 mypy 报错 | 返回类型改 `Self`（typing.Self，3.11+） |
| P2-3 | §6「(stream,group) 恒等」与 D2 方法级 stream 冲突；单 bool `_group_ready` 对显式 stream 不建组 → 真实 Redis NOGROUP | D2 改 `_ensure_group(stream)` + `_group_ready: set[str]`；§6 不变量重写；T-A05-01 增建组断言 |
| P2-4 | `assemble(settings=...)` 且 `bus=None` 时回退默认 stream，静默错配 | D4/§4.4：回退 bus 用 settings stream；§7 增风险行 |
| P3-1 | T-A05-03 属性名 `_stream_key` 不存在 | 改 `_stream` |
| P3-2 | T-A05-08 需 `delenv` 隔离 | 补用例细节 |
| P3-3 | T-A05-06 需 fake `SyncRedisBus` | 补用例细节 |
| P3-4 | T-A05-02 需 `autoclaim=True` | 补用例细节 |
| P3-5 | `from_env` 严格化使非法数值 env 由静默默认变启动失败 | §7 登记为行为收紧 |
| P3-6 | `P054_MARKET_SOURCE` 入基类成新校验点；InMemory 无 group；`stream_pending` 10k 未注明 | §7/§4.3 补注 |

**第二轮（同日，同一审查 agent 复核修订）**：**PASS-WITH-COMMENTS**——0 P1 / 1 P2 / 4 P3；核对通过（`run_once` 签名、`Self` 与 requires-python>=3.11、assemble 回退 bus 一致性）。

| 级别 | 发现 | 处置 |
|---|---|---|
| P2-1 | T-A05-01 断言「xgroup_create/xreadgroup 均用 s2/g2」与「显式流在目标流建组」矛盾 | 改为主路径用 `s2/g2`、显式 `s`/`s3` 在目标流建组并读目标流 |
| P3-1 | T-A05-03 仍写 `bus._stream_key`；InMemory 属性是 `stream` | 用例限定 `SyncRedisBus`+fake redis，断言 `_stream` |
| P3-2 | 显式流 ack 仍落实例流，PEL 不清 | §4.3/§6 明示「非默认流消费须独立 bus 实例，禁止跨流 ack」 |
| P3-3 | §4.7 autoclaim 锚点失实、漏 heartbeat/threads/sqlite | 锚点改 T-A05-07；补 5 行默认值 |
| P3-4 | §5 `ConsumerLoop.__init__` 漏 `clock` | 已补 |

**状态**：Step 3-4 完成（两轮均 PASS-WITH-COMMENTS，P1/P2 清零）；可进 Step 5 IMPLEMENTATION。
