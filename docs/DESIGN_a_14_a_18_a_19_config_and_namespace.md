# DESIGN — A-14 + A-18 + A-19：死配置清理 / 运行产物路径环境化 / Redis 键前缀环境化（Step 3）

> **批次**：A-14 + A-18 + A-19（P3×3 合批；终审整改顺序的「P3 配置组」）
> **日期**：2026-12-09
> **上游**：[RESEARCH](RESEARCH_a_14_a_18_a_19_config_and_namespace.md)（Step 2 独立复审 **PASS-WITH-COMMENTS** 0 P1 / 2 P2 / 3 P3 全落回；F4 表 8/8 已验证，见 RESEARCH §10）
> **下游**：[IMPL](IMPL_a_14_a_18_a_19_config_and_namespace.md)（Step 5 已创建：C1-C9 / I-1..I-15 / S0-S4 + S1 红态 18/18 / 低效排除表）→ [CHECKLIST](CHECKLIST_a_14_a_18_a_19_config_and_namespace.md)（Step 7 已创建：79 验收项 + 13 登记 + 6 占位）
> **基线**：`c8fdfbd`；collect **1874** / 全量 **1873 passed + 1 skipped** / mypy **169 files 0** / black **362** / lint **3 kept** / `uv lock --check` exit 0
> **状态**：**Step 3-4 完成**（D1-D7 定稿 + 第 1 轮复审 **PASS-WITH-COMMENTS** 0 P1/1 P2/4 P3 全落回 + 第 2 轮单点复核 **PASS** 放行 Step 5；归因扭曲未发现、红态预测 18/18 实证成立，见 §12）；**批次关闭**：feat `915d605` + CI run `48238543556` 五 job 全绿（验收定稿 86/86）。
> **用户裁决输入（2026-12-09）**：U-1 不删 `config_v2.py` 三字段；U-2 新字段优先、旧 `P054_ORDER_CSV` fallback；U-3 `model_validator` 派生 + 属性出口（**机制经 Step 6 P1-1 更正为 `mode="before"`**，见 §12.4）；U-4 不修 `EventLog` 默认值。

---

## 1. 结论先行与变更清单

| ID | 文件 | 改动 | 类型 |
|---|---|---|---|
| **C1** | `core/config.py` | 删除 `enable_parallel` / `max_workers` / `cache_size_mb` 三字段（L509/L510/L512）；保留 `enable_cache`（L511，唯一有消费点） | 修改（−3/+1 注释替换，Step 8 P3-4 对齐 IMPL 口径） |
| **C2** | `tests/_scenarios_builder.py` | 删除 `enable_parallel=False,`（L119） | 修改（−1 行） |
| **C3** | `services/config.py` | `LoopSettings` 增 `event_log_path` / `orders_csv_path` / `safety_state_path` / `namespace` 四字段；`namespace` 校验器 + 派生 `model_validator`；`from_env` 增旧 `P054_ORDER_CSV` fallback；新增 4 个键属性 | 修改（约 +55 行） |
| **C4** | `services/trading_worker.py` | `main`：EventLog / orders CSV / heartbeat key 改用 settings；`_build_gate(event_log, *, settings)` 增参并读 `safety_state_path`；`Heartbeat` 增 `heartbeat_key` 参数、`beat_once(key=None)` 解析；`assemble` 向 `ConsumerLoop` 传 `heartbeat_key` | 修改（约 +14/−8 行，Step 8 P2-3 对齐 IMPL） |
| **C5** | `services/outbox_relay.py` | `ConsumerLoop.__init__` 增 `heartbeat_key`；`run(heartbeat_key=None)` 解析实例默认 | 修改（约 +6/−3 行） |
| **C6** | `services/api_worker.py` | `RedisTicketStore(..., prefix=settings.ticket_prefix)`；心跳读取改用 getattr 防御（`trading_heartbeat_key` / `consumer_heartbeat_key`，Step 4 P2-1） | 修改（约 +6/−3 行，Step 8 P2-3 对齐 IMPL） |
| **C7** | `services/market_gateway.py` | `main` 构造 `LoopSettings.from_env()` 并传 `_build_from_env(settings=...)` / `run_embedded(settings=...)`；两处 `serve` 传 `heartbeat_key=settings.market_heartbeat_key` | 修改（约 +8/−5 行） |
| **C8** | `tests/` | 新增 `tests/test_a14_a18_a19_config_namespace.py` **18 例**；2 处既有 monkeypatch 签名适配（`test_a02_thread_resilience.py L493`、`test_p060b_trading_worker.py L96`） | 新增 + 修改（2 行） |
| **C9** | `CHANGELOG.md` / `docs/DESIGN_p054_service_layer.md` / `docs/PROGRESS.md` | CHANGELOG 一条（A-14 字段删除 + A-18/A-19 新 env + 行为说明）；DESIGN_p054 §3.8 配置块补 4 字段 + namespace 说明；PROGRESS 台账 | 修改（Step 9/10） |

> **无新增依赖**（仅 stdlib `re` / `pathlib` / `os`）；**无新模块**（除测试文件）；**无数据迁移**；**无 schema 变更**。
> **不改**：`core/config_v2.py`（冻结，O-1）、`core/event_log.py` 默认值（O-2）、`services/auth.py`（调用方注入 prefix）、`services/bus.py`（构造默认值保留）、`services/ws_routes.py` / `services/api.py`（`settings is None` fallback 逐字保留）、`pyproject.toml`、`uv.lock`、golden 基线。

---

## 2. 裁决记录（承接 RESEARCH §5/§6 与用户 U-1..U-4）

| ID | 决策 | 裁决 | 理由（含被拒替代与代价） |
|---|---|---|---|
| **D1** | A-14 修复形态 | **删除生产配置三字段**（`core/config.py`）；`config_v2.py` **不删**（O-1） | 三字段 AST 消费点 = 0（C-A14-06），唯一接线开关 `enable_cache` 保留（C-A14-02）。**拒 M-A14-A 接线**：新增并行执行器/LRU 缓存语义，线程安全与 golden 影响面大，P3 不成比例（代价：新运行时行为 + 新测试体系）。**拒 M-A14-C 仅注释**：审计判据「有消费点或被删除」未满足（代价：缺陷仍在，后续误用）。**代价**：公开 dataclass 字段移除，外部脚本若以 `BacktestConfig(enable_parallel=...)` 构造会 `TypeError`（仓内 0 处；`create_from_dict` 用 `hasattr` 守卫，字典配置不受影响——C-A14-03 + `core/config.py L581-L591`）。**Step 4 P3-2 语义明示**：dict 配置含已删键时被 `hasattr` 守卫**静默忽略**（无报错），与 `_apply_overrides` 的显式 `ValueError`（`_scenarios_builder.py L84-L85`）不同——CHANGELOG 将写明「改用 `create_from_dict` 的旧配置含已删键会静默忽略」。 |
| **D2** | A-18 字段形态 | **三个独立 `Path` 字段**（`event_log_path` / `orders_csv_path` / `safety_state_path`），默认值与现字面量逐字相同；`trading_worker.main` 三处改 settings | 单一职责、逐产物可配；`sqlite_path` 已有先例（C-A18-01）。**拒 M-A18-B `runtime_dir` 派生**：隐式规则 + 与 `sqlite_path` 双真值源（代价：排障困难、兼容歧义）。**拒 M-A18-C 仅文档**：不满足「所有路径来自 settings」（C-A18-02/03 实证）。**代价**：settings 字段 +3、装配点 +1 文件（3 行）。 |
| **D3** | 旧 `P054_ORDER_CSV` 兼容 | `from_env` 内 fallback：**新 `P054_ORDERS_CSV_PATH` > 旧 `P054_ORDER_CSV` > 默认 `orders.csv`**；空字符串视为未设；本批不设弃用窗口 | 旧 env 已被生产脚本使用（C-A18-02），直接改名会静默丢配置。fallback 放 `from_env` 保持 settings 单一真值源。**拒仅旧 env**（无法统一 settings）/ **仅新 env**（破坏兼容）/ **worker 内 fallback**（双真值源，回归 A-18 病根）。**代价**：`from_env` +4 行、1 条优先级测试。 |
| **D4** | A-19 命名空间形态 | **单字段 `namespace: str = "p054"`**；`model_validator(mode="before")` 在输入 dict 上派生——仅当 `namespace != "p054"` 且键**未显式传入**时注入 `<namespace><legacy 后缀>`（显式传入优先，含 legacy 等值）；4 个新键用属性出口 | 默认 `p054` 输出逐字不变（A-05 回归锁零改动，C-A19-05）；单一真值源。**拒 M-A19-B 逐字段注入**：~20 个构造点易漏，正是 A-19 病根（代价：漏改即键空间分裂）。**拒 M-A19-C 仅文档**：不满足「前缀含环境 + 部署 ID」（C-A19-01/06）。**代价**：`services/config.py` +validator/属性约 40 行；`namespace` 非法在启动时 fail-fast。**Step 6 P1-1 更正**：原 `mode="after"`+`model_copy` 在 pydantic 2.13.4 实测不生效（`__init__` 校验路径忽略返回值 + UserWarning），改 `mode="before"` 输入 dict 派生，语义从「值等于 legacy」微调为「键未显式传入」（更贴合 D6 显式优先；T-A19-03 补 legacy 等值边界断言） |
| **D5** | A-19 接线点 | 票据前缀、三类心跳、market channel、heartbeat reader 全部经 settings/property；`settings is None` fallback 逐字保留 | 字面量面见 C-A19-02/03/04；漏一处即混合命名空间（P-A19-8 实证）。属性作为新键唯一出口，避免「字段可用但没人传」。**代价**：6 个文件、约 15 处传参/读取。 |
| **D6** | 兼容与失败语义 | 默认值逐字不变（6 键 + 4 路径 + 票据/心跳键）；显式字段覆盖优先；`namespace` 非法 → `ValidationError` 启动失败 | 与 A-05/A-10 的 fail-fast 风格一致（显式配置错误早失败优于运行期串键）。**代价**：无（新增字段默认关闭派生）。 |
| **D7** | 既有测试适配 | 仅改 2 处 monkeypatch lambda 签名（`lambda event_log: object()` → `lambda event_log, **kwargs: object()`）；其余测试**零改动**——C6 心跳读取采用 `getattr` 防御（Step 4 P2-1 落定），鸭子 fixture（`test_p055_runtime` L94 / `test_a08` L68-L73）不受影响 | `_build_gate` 增 `settings` 关键字参数（C4），两处打桩会 `TypeError`（实测锚点 `test_a02 L493` / `test_p060b L96`）。**代价**：2 行测试改动；getattr 静默兜底沿用现状 L115/L119 防御风格。 |

---

## 3. 接口与落码设计

### 3.1 `core/config.py`（C1）

```python
    # 性能优化配置（A-14：仅保留有消费点的缓存开关；并行/缓存上限已删除）
    enable_cache: bool = True  # 启用数据缓存
```

> 删除 L509 `enable_parallel`、L510 `max_workers`、L512 `cache_size_mb`。`enable_cache` 在 `core/data.py L51` 有唯一消费点，保留。
> **回退点**：`git checkout c8fdfbd -- core/config.py tests/_scenarios_builder.py`。

### 3.2 `services/config.py`（C3）

#### I-1 字段新增（L21-L22 路径段之后）

```python
    event_log_path: Path = Path("events.jsonl")
    orders_csv_path: Path = Path("orders.csv")
    safety_state_path: Path = Path("safety_state.json")
    namespace: str = "p054"  # A-19：键前缀根，允许冒号分段（env/deploy）
```

#### I-2 校验与派生（类内，`from_env` 之前）

```python
import re  # 文件头新增

_NAMESPACE_PATTERN = re.compile(r"[A-Za-z0-9_-]+(?::[A-Za-z0-9_-]+)*")

_LEGACY_KEY_DEFAULTS = {
    "threads_snapshot_key": "p054:threads:trading",
    "orders_stream_key": "p054:orders",
    "orders_channel": "p054:orders:events",
    "market_channel": "p054:market",
    "admin_channel": "p054:admin",
    "consumer_group": "p054-relay",
}

    @field_validator("namespace")
    @classmethod
    def _validate_namespace(cls, value: str) -> str:
        if not _NAMESPACE_PATTERN.fullmatch(value):
            raise ValueError(
                "namespace must be colon-separated tokens of [A-Za-z0-9_-]"
            )
        return value

    @model_validator(mode="before")
    @classmethod
    def _apply_namespace(cls, data: Any) -> Any:
        # Step 6 P1-1 实测更正：pydantic 2.13.4 下 mode="after" 返回新实例不生效，
        # 改为 before 在输入 dict 上派生（键未显式传入才注入，显式传入优先）。
        if not isinstance(data, dict):
            return data
        namespace = data.get("namespace", "p054")
        # None/非 str 交由 field_validator 报 ValidationError（Step 6 P3-d：避免 before 阶段 TypeError）
        if not isinstance(namespace, str) or namespace == "p054":
            return data
        updates = {
            field: namespace + legacy[len("p054"):]
            for field, legacy in _LEGACY_KEY_DEFAULTS.items()
            if field not in data
        }
        return {**updates, **data}
```

> **Step 6 P1-1 实现路径更正**：~~frozen 下 `model_copy(update=...)` 返回新实例~~——pydantic 2.13.4 实测 `__init__` 校验路径忽略 `mode="after"` 的返回值（UserWarning + 字段保持 p054 前缀）；`mode="wrap"` 同败。改为 `mode="before"` 在输入 dict 上派生，先于字段校验执行、零实例拷贝；派生语义从「值等于 legacy 默认」微调为「键未显式传入」（显式传入优先，含 legacy 等值——T-A19-03 已补边界断言）。`namespace` 非法值仍由 field_validator 在字段校验阶段拦截。
> **派生规则**：`consumer_group` 走同一后缀规则（`p054-relay` → `stage-relay`），其余为冒号键（`p054:orders` → `stage:orders`）。

#### I-3 键属性（`from_env` 之后）

```python
    @property
    def ticket_prefix(self) -> str:
        return f"{self.namespace}:ticket:"

    @property
    def trading_heartbeat_key(self) -> str:
        return f"{self.namespace}:trading:heartbeat"

    @property
    def consumer_heartbeat_key(self) -> str:
        return f"{self.namespace}:consumer:heartbeat"

    @property
    def market_heartbeat_key(self) -> str:
        return f"{self.namespace}:market:heartbeat"
```

> 属性不进入 `model_fields`，`from_env` / `model_copy` 行为不变；默认 `namespace="p054"` 时与现字面量逐字相同。

#### I-4 `from_env` 旧 env fallback

```python
        if "orders_csv_path" not in data:
            legacy = os.environ.get(prefix + "ORDER_CSV", "")
            if legacy:
                data["orders_csv_path"] = legacy
        return cls(**data)
```

> 优先级：`P054_ORDERS_CSV_PATH`（遍历字段时已入 `data`）> `P054_ORDER_CSV` > 默认。空字符串不覆盖默认（避免 `Path("")`）。
> **回退点**：`git checkout c8fdfbd -- services/config.py`。

### 3.3 `services/trading_worker.py`（C4）

#### I-5 `main` 装配（L239-L246 / L249 / L273-L280）

```python
    settings = LoopSettings.from_env()
    store = SqliteLedgerStore(str(settings.sqlite_path))
    event_log = EventLog(log_path=settings.event_log_path)
    adapter = TerminalChannelAdapter(
        settings.orders_csv_path,
        event_log=event_log,
        ts_provider=time.time,
    )
    gateway = TradingGateway(
        ...
        gate=_build_gate(event_log, settings=settings),
        ...
    )
    heartbeat = Heartbeat(
        bus,
        interval=settings.heartbeat_interval_seconds,
        ttl=settings.heartbeat_ttl_seconds,
        value_provider=lambda: f"{int(time.time())}:{components.relay.last_unsent}",
        health=health,
        snapshot_key=settings.threads_snapshot_key,
        heartbeat_key=settings.trading_heartbeat_key,
    )
```

#### I-6 `_build_gate` 签名（L323）

```python
def _build_gate(event_log, *, settings: LoopSettings):
    ...
    return SafetyGate(
        event_log=event_log,
        store=SafetyStateStore(settings.safety_state_path),
        ...
    )
```

#### I-7 `assemble` 传 consumer 心跳键（L74-L83）

```python
    consumer = ConsumerLoop(
        store,
        bus,
        channel=settings.orders_channel if settings is not None else "p054:orders:events",
        consumer=settings.consumer_name if settings is not None else "trading-1",
        stream=settings.orders_stream_key if settings is not None else "p054:orders",
        autoclaim_idle_ms=settings.autoclaim_idle_ms if settings is not None else 60_000,
        heartbeat_key=(
            settings.consumer_heartbeat_key if settings is not None else "p054:consumer:heartbeat"
        ),
        metrics=metrics,
        health=health,
    )
```

#### I-8 `Heartbeat` 参数（L341-L374）

```python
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
        ...
        self._heartbeat_key = heartbeat_key

    def beat_once(self, *, key: str | None = None, value: str | None = None) -> None:
        if key is None:
            key = self._heartbeat_key
        ...
```

> `beat_once(key=...)` 显式覆盖继续生效（T-B12a 兼容）；不传时用实例键（默认字面量保持测试兼容）。

> **回退点**：`git checkout c8fdfbd -- services/trading_worker.py`。

### 3.4 `services/outbox_relay.py`（C5）

```python
    def __init__(
        self,
        store,
        bus,
        *,
        channel: str = "p054:orders:events",
        consumer: str = "trading-1",
        stream: str = "p054:orders",
        autoclaim_idle_ms: int = 60_000,
        heartbeat_key: str = "p054:consumer:heartbeat",
        metrics=None,
        clock=time.time,
        health: ThreadHealth | None = None,
        backoff: tuple[float, ...] = DEFAULT_BACKOFF,
    ) -> None:
        ...
        self._heartbeat_key = heartbeat_key

    def run(
        self,
        stop_event=None,
        *,
        count: int = 100,
        autoclaim_every: float = 30.0,
        heartbeat_key: str | None = None,
        heartbeat_ttl: int = 10,
        poll_interval: float = 0.2,
        sleep=time.sleep,
    ) -> None:
        resolved_heartbeat = self._heartbeat_key if heartbeat_key is None else heartbeat_key
        ...
                    self._bus.set_key(resolved_heartbeat, f"{int(time.time())}:{pending}", heartbeat_ttl)
```

> 显式 `run(heartbeat_key=...)` 继续生效；默认实例键 `p054:consumer:heartbeat` 逐字不变。
> **回退点**：`git checkout c8fdfbd -- services/outbox_relay.py`。

### 3.5 `services/api_worker.py`（C6）

```python
    tickets = RedisTicketStore(
        redis.Redis.from_url(settings.redis_url, decode_responses=True),
        prefix=settings.ticket_prefix,
    )
```

```python
            trading_raw = bus.get_key(
                getattr(settings, "trading_heartbeat_key", "p054:trading:heartbeat")
            )
            consumer_raw = bus.get_key(
                getattr(settings, "consumer_heartbeat_key", "p054:consumer:heartbeat")
            )
            snapshot_key = getattr(settings, "threads_snapshot_key", "p054:threads:trading")
```

> **Step 4 P2-1 落定（getattr 防御方案）**：心跳三行保持 `getattr` 防御式读取（与现状 L115 `threads_snapshot_required` / L119 `threads_snapshot_key` 同型），兼容既有鸭子 fixture——`test_p055_runtime.py L94` SimpleNamespace 仅含 `redis_url/ready_staleness_seconds`、`test_a08_a09_a12.py L68-L73` 缺两个新心跳键属性；直接属性访问会使两处测试 `AttributeError`。`ticket_prefix` 保持直接访问：全仓唯一构造点 `main`（恒 `ServiceSettings` 实例，无测试构造）。`auth.py` 零改动（构造参数已支持 `prefix`）；默认 namespace 时前缀/键逐字不变。
> **回退点**：`git checkout c8fdfbd -- services/api_worker.py`。

### 3.6 `services/market_gateway.py`（C7）

```python
def main(argv=None) -> None:  # pragma: no cover - 进程入口
    from services.config import LoopSettings

    args = _parse_args(argv)
    if args.redis_url:
        os.environ["P054_REDIS_URL"] = args.redis_url
    if args.symbols:
        os.environ["P054_MARKET_SYMBOLS"] = args.symbols
    if args.hz is not None:
        os.environ["P054_MARKET_TICK_HZ"] = str(args.hz)
    settings = LoopSettings.from_env()
    if args.embedded:
        run_embedded(None, settings=settings)
        return
    gateway, hz, bus = _build_from_env(settings=settings)
    if args.once:
        gateway.run_once()
        return
    ...
    serve(
        stop_event,
        gateway=gateway,
        hz=hz,
        bus=bus,
        heartbeat_key=settings.market_heartbeat_key,
        heartbeat_ttl=int(os.environ.get("P054_MARKET_HEARTBEAT_TTL_SECONDS", "10")),
    )
```

> `run_embedded` 两处 `serve` 同样补 `heartbeat_key=settings.market_heartbeat_key if settings is not None else "p054:market:heartbeat"`。
> `_build_from_env` 既有 settings 分支已用 `settings.market_channel`（L114），namespace 派生后自动生效；无 settings 的旧 env 分支保留。
> **回退点**：`git checkout c8fdfbd -- services/market_gateway.py`。

### 3.7 测试适配（C8/D7）

| 文件 | 位置 | 改动 |
|---|---|---|
| `tests/test_a02_thread_resilience.py` | L493 | `lambda event_log: object()` → `lambda event_log, **kwargs: object()` |
| `tests/test_p060b_trading_worker.py` | L96 | 同上 |

---

## 4. 不变量（兼容性硬约束）

| ID | 不变量 | 验证方式 |
|---|---|---|
| **INV-1** | `namespace="p054"` 时 6 个键字段逐字不变：`p054:threads:trading` / `p054:orders` / `p054:orders:events` / `p054:market` / `p054:admin` / `p054-relay` | T-A19-01 + A-05 回归 `-k a05` 11 passed |
| **INV-2** | 4 个路径默认逐字不变：`live_ledger.db` / `events.jsonl` / `orders.csv` / `safety_state.json` | T-A18-01 |
| **INV-3** | 显式字段覆盖优先：`LoopSettings(namespace="stage", orders_stream_key="custom:stream")` → stream 保持 `custom:stream` | T-A19-03 |
| **INV-4** | `settings is None` 的 `p054` fallback 逐字保留（`ws_routes` L133-L135 / `api.py` L365 / `trading_worker` L52/L77/L79） | T-R3 + 读回 |
| **INV-5** | `EventLog` 默认 `data/events.jsonl` 不变；仅 `LoopSettings.event_log_path` 默认 `events.jsonl` | 读回 + T-A18-01 |
| **INV-6** | `config_v2.py` 零改动；三字段仍存在但冻结豁免（O-1） | `git diff --stat core/config_v2.py` = 0 |
| **INV-7** | golden 25 条零 diff（A-14 删除无运行时读取；A-18/A-19 仅服务层） | `-k golden` |
| **INV-8** | 零新增依赖；mypy/black/lint/lock 读数按预估 | 门禁 G1-G7 |

---

## 5. 测试设计（18 例，红态预测）

| ID | 断言 | 红态（S1，仅测试） |
|---|---|---|
| **T-A14-01** | `hasattr(BacktestConfig(), "enable_parallel"/"max_workers"/"cache_size_mb")` 均为 `False` | FAIL（字段仍存在） |
| **T-A14-02** | `BacktestConfig(enable_parallel=False)` 抛 `TypeError`；`BacktestConfig(enable_cache=False).enable_cache is False` | FAIL（无 TypeError） |
| **T-A18-01** | `LoopSettings()` 四路径默认逐字等于 `live_ledger.db`/`events.jsonl`/`orders.csv`/`safety_state.json` | FAIL（三字段不存在） |
| **T-A18-02** | `P054_EVENT_LOG_PATH` / `P054_SAFETY_STATE_PATH` / `P054_ORDERS_CSV_PATH` 经 `from_env` 生效 | FAIL |
| **T-A18-03** | 仅设 `P054_ORDER_CSV` → `orders_csv_path` 采用旧值 | FAIL |
| **T-A18-04** | 新旧同时设置 → 新值胜；旧 env 为空串 → 默认值 | FAIL |
| **T-A18-05** | `_build_gate(event_log, settings=LoopSettings(safety_state_path=...))` 的 `SafetyStateStore` 收到该路径（monkeypatch 捕获） | FAIL（`_build_gate` 无 settings 参数） |
| **T-A18-06** | `trading_worker.main` 装配把 `event_log_path` / `orders_csv_path` 传给 `EventLog` / `TerminalChannelAdapter`（复用 test_p060b 打桩模式 `--once --bus fake`；**Step 4 P3-3 增强**：fake 需为**捕获型**——现 `_Plain`/`_EventLog`（test_p060b L63-L70）不记录构造实参，测试内定义记录 `kwargs` 的捕获类；打桩清单 14 项——B10a 16 项含 market 分支 threading/run_embedded，本例无 --with-market） | FAIL（字面量路径） |
| **T-A19-01** | 默认六字段 + 四属性：`p054:...`（含 `p054:ticket:` / 三类心跳） | FAIL（无 namespace/属性） |
| **T-A19-02** | `LoopSettings(namespace="stage")` → 六字段全部 `stage:...`（consumer_group `stage-relay`） | FAIL（extra_forbidden） |
| **T-A19-03** | 显式覆盖不被派生改写（INV-3；含显式传 legacy 等值边界——Step 6 P1-1 语义） | FAIL |
| **T-A19-04** | `namespace="stage:dep01"` 合法且派生为 `stage:dep01:...`；`""` / `"a b"` / `":a"` / `"a:"` → `ValidationError` | FAIL（合法值先失败） |
| **T-A19-05** | `P054_NAMESPACE=stage` 经 `from_env` 生效；同时显式 `P054_ORDERS_STREAM_KEY=custom:stream` 优先 | FAIL |
| **T-A19-06** | `RedisTicketStore(fake, prefix=LoopSettings(namespace="stage").ticket_prefix)` 写入 `stage:ticket:<token>` | FAIL（无属性） |
| **T-A19-07** | `build_heartbeat_reader(settings=namespace stage)` 读 `stage:trading:heartbeat` / `stage:consumer:heartbeat` / `stage:threads:trading`（fake bus 捕获 key） | FAIL（字面量 p054） |
| **T-A19-08** | `Heartbeat(fake_bus, heartbeat_key="stage:trading:heartbeat").beat_once()` 写 stage 键与 stage 快照键 | FAIL（无参数） |
| **T-A19-09** | `ConsumerLoop(..., heartbeat_key="stage:consumer:heartbeat")`；`run` 一次写入 stage 键后置停 | FAIL（无参数） |
| **T-A19-10** | `_build_from_env(settings=LoopSettings(namespace="stage"))` → `gateway._channel == "stage:market"` | FAIL（无 namespace） |

- **红态合计预测：18 failed / 0 passed**（S1 仅落测试，不落实现）；T-A19-04 先断言合法值成功，确保红态不因 `extra_forbidden` 误绿。
- **绿态**：S2 落 C1-C7 → **18 passed**；S3 适配 2 处既有测试 → 定向子集全绿；S4 门禁 G1-G7。
- **回归**：`-k a05` **11** / `-k p054` / `-k p055` / `-k p060b` **38** / `-k golden` **25**（零 diff）/ 全量。

---

## 6. 风险与缓解

| ID | 风险 | 缓解 |
|---|---|---|
| **R-1** | namespace 派生（mode="before"）与 `ServiceSettings._tls_consistency`（mode="after"）共存 | before 先于字段校验执行、仅处理输入 dict，与 after 校验器无返回链交互；T-A19-04 实测覆盖（16 位 api_key + TLS 校验 + 派生共存） |
| **R-2** | 派生值绕过校验 | before 注入值进入正常字段校验流程；`namespace` 非法由 field_validator 拦截（启动 fail-fast） |
| **R-3** | `_build_gate` 增参破坏 2 处 monkeypatch | D7 显式改 2 行；Step 9 定向跑 `test_a02` + `test_p060b` |
| **R-4** | 场景配置若含 `enable_parallel`，`_apply_overrides` 会因 `hasattr` 失败抛 `ValueError` | 全仓场景/JSON 零命中（C-A14-03）；CHANGELOG 明示字段移除 |
| **R-5** | 外部部署仅设旧 `P054_ORDER_CSV` | D3 fallback 保留；新 env 可选 |
| **R-6** | namespace 变更 = 新键空间，旧 Redis 数据不迁移 | 部署文档明示「切 namespace 等同换命名空间」；本批不做数据迁移 |
| **R-7** | `P054_MARKET_HEARTBEAT_TTL_SECONDS` 仍是裸 env（未 namespaced） | 不属 A-19 范围（键前缀而非 TTL）；登记 O-6 |
| **R-8** | `consumer_name` 未随 namespace 派生（消费组内名称） | `consumer_group` 已派生，组内名称无需全局唯一；登记 O-7 |

---

## 7. 回退点（整体与分文件）

| ID | 范围 | 回退命令 |
|---|---|---|
| **R-I1** | A-14 | `git checkout c8fdfbd -- core/config.py tests/_scenarios_builder.py` |
| **R-I2** | settings 面 | `git checkout c8fdfbd -- services/config.py` |
| **R-I3** | 服务装配面 | `git checkout c8fdfbd -- services/trading_worker.py services/outbox_relay.py services/api_worker.py services/market_gateway.py` |
| **R-I4** | 测试面 | `git checkout c8fdfbd -- tests/test_a02_thread_resilience.py tests/test_p060b_trading_worker.py`；删除新测试文件 |
| **R-I5** | 整体 | `git checkout c8fdfbd -- core/config.py services/config.py services/trading_worker.py services/outbox_relay.py services/api_worker.py services/market_gateway.py tests/_scenarios_builder.py tests/test_a02_thread_resilience.py tests/test_p060b_trading_worker.py && rm tests/test_a14_a18_a19_config_namespace.py` |

---

## 8. 部署/运维说明（Step 9 写入 CHANGELOG）

| env | 作用 | 默认 |
|---|---|---|
| `P054_EVENT_LOG_PATH` | 事件日志路径（建议挂卷绝对路径） | `events.jsonl` |
| `P054_ORDERS_CSV_PATH` | 订单 CSV 路径 | `orders.csv` |
| `P054_SAFETY_STATE_PATH` | 安全状态路径 | `safety_state.json` |
| `P054_ORDER_CSV` | 旧订单 CSV env（兼容；新 env 优先） | — |
| `P054_NAMESPACE` | 键前缀根，如 `p054:stage:dep01` | `p054` |

> 切换 `P054_NAMESPACE` 会同时改变 stream / channel / group / ticket / 三类心跳键；旧键空间数据不自动迁移。
> `P054_NAMESPACE` 只接受 `[A-Za-z0-9_-]` 冒号分段；非法值启动即 `ValidationError`。

---

## 9. 承接未决与观察项

| ID | 状态 | 说明 |
|---|---|---|
| **U-1** | **已裁决**（D1） | 不删 `config_v2.py` 三字段 |
| **U-2** | **已裁决**（D3） | 新字段优先 + 旧 env fallback |
| **U-3** | **已裁决**（D4；机制经 Step 6 P1-1 更正） | `model_validator(mode="before")` 输入 dict 派生 + 4 属性出口（after/model_copy 实测不可用，见 §12.4） |
| **U-4** | **已裁决**（D2） | 不修 `EventLog` 默认值 |
| **O-1** | 承接 | `config_v2.py` 三字段冻结保留，随后续配置层统一处理 |
| **O-2** | 承接 | `EventLog` 默认 `data/events.jsonl` 与 `event_log_path` 默认 `events.jsonl` 双口径，文档登记 |
| **O-3** | 承接 | `agents/multi_strategy_engine.py` 的 multiprocessing 不属 A-14 |
| **O-4** | 已纳入 D5 | `market_gateway` 裸读 `P054_MARKET_CHANNEL` 收敛到 settings（`main` 走 settings；无 settings 的旧 env 分支保留） |
| **O-5** | 承接 | 审计原文锚点漂移，本批引用实测行号 |
| **O-6** | 新增 | `P054_MARKET_HEARTBEAT_TTL_SECONDS` 仍为裸 env（TTL 面），不属 A-19 |
| **O-7** | 新增 | `consumer_name` 不随 namespace 派生（组内名称），`consumer_group` 已派生 |
| **O-8** | 新增（Step 4 P3-1） | `scripts/p055_bench_e2e.py` 三处键字面量（L104 `subscribe("p054:orders:events")`、L168/L169 `delete_key("p054:orders")/("p054:consumer:heartbeat")`）不随 namespace——bench 工具限默认命名空间；namespace=stage 时 bench 读不到事件/清理错键。本批不改（脚本面，非服务链路） |
| **O-9** | 新增（Step 4 P3-4） | 新 env `P054_ORDERS_CSV_PATH=""` 空串会经 model_fields 遍历入 data → `Path("")`（= `.`），与既有 `P054_SQLITE_PATH=""` 同模式（非本批引入）；D3 的空串豁免仅覆盖旧 env fallback 路径 |

---

## 10. ADR-0010 三问（新增面审查）

| 问题 | 回答 |
|---|---|
| **① 放哪层？** | **Layer-0**（纯配置字段 / 属性 / 校验逻辑），非工具 / 服务 / 依赖；无新增模块（除测试）。 |
| **② 激活条件？** | 随 `LoopSettings.from_env()` 在进程启动时即时生效；无独立开关、无延迟激活。`namespace` 未设置时派生路径不执行（`namespace == "p054"` 直接 return）。 |
| **③ 未激活副作用 = 0？** | 默认 `namespace="p054"` 时 6 键输出逐字不变；三路径默认等于旧字面量；4 个新属性仅字符串拼接、无 I/O；不 import 新三方模块；`config_v2.py` 零改动。 |

> 结论：**无新增工具/服务/依赖**，三问全部满足；本批不触发 Layer-1 立项。

---

## 11. 门禁预估

| 项 | 基线 `c8fdfbd` | 预估终态 | 依据 |
|---|---|---|---|
| collect | 1874 | **1892 ± 2** | 新文件 **18 例**（相对 RESEARCH 13-15 上调：A-19 接线点拆分 10 例） |
| 全量 | 1873 passed + 1 skipped | 同幅 | — |
| mypy | 169 files 0 | **169 files 0** | 改动均在 CI 目标串内；无新依赖 |
| black | 362 | **363** | +1 新测试文件 |
| lint-imports | 3 kept | **3 kept** | 无新跨层依赖 |
| `uv lock --check` | exit 0 | **exit 0** | 零依赖变更 |
| 定向 | `-k a05` 11 / `-k p060b` 38 / `-k p054` / `-k p055` | 全绿 | 兼容不变量 INV-1..INV-4 |
| golden | 25 零 diff | 同 | A-14 删除无读取方 |

---

## 12. Step 4 复审记录（2026-12-09，独立 agent 只读）

### 12.1 判定与执行摘要

- **判定**：**PASS-WITH-COMMENTS**（**0 P1 / 1 P2 / 4 P3**）；复审员确认 HEAD `c8fdfbd`、设计方向正确、引用真实。
- **A 维度（逐条核「是否基于已验证结论」）**：D1-D7 / I-1..I-8 / INV-1..INV-8 全部引用编号实测命中（C-*/P-*/R-*/U-* 与 RESEARCH 一致；D7 部分成立 → P2-1）。
- **归因扭曲**：**未发现**——A-18 归因装配点字面量/裸 env（C-A18-02 实证）、A-19 归因构造点字面量 + 无单一真值源（P-A19-8 实证）；A-05 成果明确作为既有基线引用。
- **红态预测复核**：**18/18 必红成立、无意外 PASS**；T-A19-04「先断言合法值」设计有效（现状 extra_forbidden 下整例先红）；collect 算术 1874+18=1892 ✓，与 RESEARCH §7 差异已披露。
- **兼容性独立 grep**：`beat_once` 调用点全 keyword-only ✓；`Heartbeat(` 构造点默认兜底逐字兼容 ✓；p054 字面量生产面唯一漏项 = bench 脚本三处（→ O-8）；bus 链一致 ✓；mypy `model_copy` 无需 type: ignore ✓。

### 12.2 发现与落回

| ID | 级 | 发现 | 落回（2026-12-09） |
|---|---|---|---|
| P2-1 | P2 | C6 影响面低估：`test_p055_runtime.py L94` / `test_a08_a09_a12.py L68-L73` SimpleNamespace 缺新心跳键属性，直接属性访问 → `AttributeError`，D7「其余测试零改动」不成立 | **采纳方案②**：C6 心跳三行改 `getattr` 防御（与现状 L115/L119 同型、鸭子 fixture 兼容）；`ticket_prefix` 保持直接访问（唯一构造点 main 恒真 settings）；§3.5/D7 已更新 |
| P3-1 | P3 | `scripts/p055_bench_e2e.py` 三处键字面量未登记（namespace=stage 时 bench 失效） | 新增 **O-8**（本批不改，脚本面） |
| P3-2 | P3 | D1「字典配置不受影响」未明示 `create_from_dict` 对已删键**静默忽略**（无报错），与 `_apply_overrides` 显式 ValueError 语义不同 | D1 代价补语义明示 + CHANGELOG 写明 |
| P3-3 | P3 | T-A18-06 复用 B10a 打桩但现 `_Plain`/`_EventLog` 不记录构造实参，无法断言 settings 路径 | §5 T-A18-06 补「捕获型 fake」增强 + 打桩清单 16 项 |
| P3-4 | P3 | 新 env 空串语义不对称（`P054_ORDERS_CSV_PATH=""` → `Path("")`，与 `P054_SQLITE_PATH=""` 同模式） | 新增 **O-9**（非本批引入，登记） |

### 12.3 第 2 轮复核（单点，P2-1 落定核验）

> 复审员裁定：P2-1 落定「SimpleNamespace 补属性 vs getattr 防御」二选一后，仅核对该单点即可放行 Step 5。
> **落定方案**：getattr 防御（方案②）。单点复核结果（同一复审员，2026-12-09）：**PASS**——§3.5 fallback 默认与现状 L117-L118 字面量逐字一致、与 L115/L119 防御风格同型；两处鸭子 fixture 实测自洽；INV-4 语义一致（真 settings 恒全字段、fallback 仅服务 fixture，T-A19-07 用真实 LoopSettings 无键空间分裂）；`ticket_prefix` 独立 grep 全仓仅 api_worker.py L161 一处构造，直接访问安全。**放行 Step 5**。

### 12.4 Step 6 实施复审更正回写（2026-12-09）

- **P1-1（IMPL §10.1）**：I-2 原 `mode="after"` + `model_copy(update=...)` 机制被 pydantic 2.13.4 实测**推翻**（`__init__` 校验路径忽略 after 返回值 + UserWarning，`mode="wrap"` 同败）→ 本文件 D4/I-2/R-1/R-2 已同步改写为 `mode="before"` 输入 dict 派生；语义从「值等于 legacy」微调为「键未显式传入」（显式传入优先，含 legacy 等值——T-A19-03 补边界断言）。**教训**：Step 4 复审的「frozen 下 model_copy 合法」是理论推断，未经运行时实证；Step 6 的版本可实现性核验正是为此设岗。
- 红态预测不受影响：S1 时 `namespace` 仍非声明字段（extra_forbidden 先行失败），T-A19-02/03/04/05/10 红因不变，**18/18 FAIL 预测维持**。
