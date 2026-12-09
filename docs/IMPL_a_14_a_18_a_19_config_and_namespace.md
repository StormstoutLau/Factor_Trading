# IMPL — A-14 + A-18 + A-19：死配置清理 / 运行产物路径环境化 / Redis 键前缀环境化（Step 5）

> **批次**：A-14 + A-18 + A-19（P3×3 合批；终审整改顺序的「P3 配置组」）
> **日期**：2026-12-09
> **上游**：[RESEARCH](RESEARCH_a_14_a_18_a_19_config_and_namespace.md)（Step 2 复审 PASS-WITH-COMMENTS 全落回）/ [DESIGN](DESIGN_a_14_a_18_a_19_config_and_namespace.md)（Step 4 两轮闭环：第 1 轮 PASS-WITH-COMMENTS 0 P1/1 P2/4 P3 全落回 + 第 2 轮单点复核 PASS 放行，见 DESIGN §12）
> **下游**：[CHECKLIST](CHECKLIST_a_14_a_18_a_19_config_and_namespace.md)（Step 7 已创建：79 验收项 / 13 登记 / 6 占位 = 98 条；创建时 DoR 9/9 已验收）
> **基线**：`c8fdfbd`；collect **1874** / 全量 **1873 passed + 1 skipped** / mypy **169 files 0** / black **362** / lint-imports **3 kept** / `uv lock --check` exit 0
> **状态**：**Step 5-6 完成**（实施复审两轮闭环：第 1 轮 **FAIL** 1 P1/5 P3 → 派生机制改 `mode="before"` 实测可行全落回 → 第 2 轮 **PASS-WITH-COMMENTS** 0 P1/0 P2/4 P3 全落回，**放行 Step 7**；见 §10.1）；**Step 9 落码完成**（S1 红 **18 failed / 0 passed** → S2 绿 **18 passed** → S3 回归 **34 passed + 1 skipped** + golden **25 passed** → S4 collect **1892** / 全量 **1891 passed + 1 skipped**，门禁全绿）；**批次关闭**：feat `915d605` + CI run `48238543556` 五 job 全绿（验收定稿 86/86）。

---

## 1. 改动清单（C1-C9）

| ID | 文件 | 改动 | 类型 |
|---|---|---|---|
| **C1** | `core/config.py` | 删除 L509 `enable_parallel` / L510 `max_workers` / L512 `cache_size_mb`；L508 注释改写（保留 `enable_cache` L511） | 修改（−3/+1 注释替换） |
| **C2** | `tests/_scenarios_builder.py` | 删除 L119 `enable_parallel=False,` | 修改（−1） |
| **C3** | `services/config.py` | +`import re`；+4 字段（`event_log_path`/`orders_csv_path`/`safety_state_path`/`namespace`）；+`_NAMESPACE_PATTERN`/`_LEGACY_KEY_DEFAULTS` 模块常量；+`_validate_namespace` field_validator；+`_apply_namespace` model_validator；+4 键属性；`from_env` +旧 env fallback | 修改（约 +55） |
| **C4** | `services/trading_worker.py` | `main`：EventLog/adapter/gate/Heartbeat 四处接线 settings；`_build_gate(event_log, *, settings)` 增参；`assemble` 向 ConsumerLoop 传 `heartbeat_key`；`Heartbeat.__init__` +`heartbeat_key` 参数、`beat_once(key: str \| None = None)` | 修改（约 +14/−8） |
| **C5** | `services/outbox_relay.py` | `ConsumerLoop.__init__` +`heartbeat_key`；`run(heartbeat_key: str \| None = None)` +resolved 解析 | 修改（约 +6/−3） |
| **C6** | `services/api_worker.py` | `RedisTicketStore(..., prefix=settings.ticket_prefix)`；心跳三行 `getattr` 防御读取（Step 4 P2-1 落定） | 修改（约 +6/−3） |
| **C7** | `services/market_gateway.py` | `main` 构造 `LoopSettings.from_env()` 并下传；`run_embedded` 两处 `serve` 传 `heartbeat_key` | 修改（约 +8/−5） |
| **C8** | `tests/` | 新增 `tests/test_a14_a18_a19_config_namespace.py` **18 例**；2 处既有 monkeypatch 签名适配（`test_a02_thread_resilience.py L493` / `test_p060b_trading_worker.py L96`） | 新增 + 修改（2 行） |
| **C9** | `CHANGELOG.md` / `docs/DESIGN_p054_service_layer.md` / `docs/PROGRESS.md` | CHANGELOG 一条（Step 9）；DESIGN_p054 §3.8 配置块补 4 字段 + namespace 说明；PROGRESS 台账（Step 9/10） | 修改（Step 9/10） |

> **无新增依赖**（`re`/`pathlib`/`os` 标准库 + 既有 pydantic≥2.9）；**无新模块**（除测试文件）；**无数据迁移**；**无 schema 变更**。
> **不改**：`core/config_v2.py`（冻结，O-1）、`core/event_log.py`（默认值不动，O-2）、`services/auth.py`、`services/bus.py`、`services/ws_routes.py`、`services/api.py`、`scripts/p055_bench_e2e.py`（O-8）、`pyproject.toml`、`uv.lock`、golden 基线。

---

## 2. 工程细节

### 2.1 技术栈与版本核验

| 组件 | 声明 / 用法 | 验证方式 | 状态 |
|---|---|---|---|
| Python | `requires-python >=3.11`；`Self` 类型注解 3.11+ | pyproject；本机 3.12.11 | ✅ E3 |
| pydantic | `>=2.9.0`（pyproject L34，锁定 2.13.4）；`field_validator` / `model_validator(mode="after"/"before")` / `model_copy` 均为 v2 核心 API——**本批派生最终采用 `mode="before"`**（见下行 P1-1 实测） | pyproject L34 + 复审员 .venv 实测 | ✅ E2 |
| **namespace 派生机制（Step 6 P1-1 实测更正）** | ~~`mode="after"` 返回 `model_copy`~~ → **`mode="before"` 输入 dict 派生**：after 返回新实例在 2.13.4 被 `__init__` 校验路径忽略（UserWarning + 字段保持 p054）；before 版本派生/显式覆盖/默认三态实测全对 | 复审员最小模型实证（等价模型在 .venv 实跑） | ✅ E2 |
| re | 标准库；`fullmatch` 3.4+ | stdlib | ✅ E3 |
| mypy CI 目标串 | 含 `core`/`services`/`live`，不含 `tests/` | [.github/workflows/tests.yml L46](../.github/workflows/tests.yml#L46) | ✅ E3 |
| black | `line-length=100` | pyproject L104-105 | ✅ E3 |
| `model_copy` 与 frozen | 仅作 v2 API 存在性记录；本批派生**不再依赖** model_copy（P1-1 更正为 before 机制） | services/config.py L19 | ✅ E3 |
| SafetyGate 构造 | keyword-only（`store=` 等，L72-L82）——`_build_gate` 增 `settings` 不影响其签名 | [safety_gate.py L69-L82](../live/safety_gate.py#L69-L82) | ✅ E3 |

### 2.2 文件结构（受影响面）

```
Factor_Trading_v3.0/
├── core/
│   └── config.py                                  # C1（−3）
├── services/
│   ├── config.py                                  # C3（+55）
│   ├── trading_worker.py                          # C4（+14/−8）
│   ├── outbox_relay.py                            # C5（+6/−3）
│   ├── api_worker.py                              # C6（+6/−3）
│   └── market_gateway.py                          # C7（+8/−5）
├── tests/
│   ├── _scenarios_builder.py                      # C2（−1）
│   ├── test_a02_thread_resilience.py              # C8（1 行）
│   ├── test_p060b_trading_worker.py               # C8（1 行）
│   └── test_a14_a18_a19_config_namespace.py       # C8（新增，18 例）
├── CHANGELOG.md                                   # C9（Step 9）
└── docs/
    ├── DESIGN_p054_service_layer.md               # C9（Step 9）
    └── PROGRESS.md                                # C9（Step 9/10）
```

### 2.3 调用面与护栏

| 面 | 事实 | 证据 |
|---|---|---|
| `_build_gate` 调用/打桩 | 生产 main L249 + 测试打桩 2 处（test_a02 L493 / test_p060b L96）；scripts 的 `_build_gate_cmd` 为无关同名 | DESIGN D7 / Step 4 复审 grep |
| `Heartbeat(` 构造点 | main L273 + test_a02 L300/L310/L352/L367 + test_p055 L96 + test_p060b L156——均不传 `heartbeat_key`，默认值逐字兜底 | Step 4 复审 §6 |
| `beat_once(` 调用点 | 全部无参或 keyword-only，无位置参数 | Step 4 复审 §6 |
| `build_heartbeat_reader` 测试调用 | test_p055 L94（SimpleNamespace 仅 2 属性）/ test_a08 L67-L75（缺两新键）→ C6 用 getattr 防御 | [test_p055_runtime.py L94](../tests/test_p055_runtime.py#L94)、[test_a08 L68-L73](../tests/test_a08_a09_a12_silent_degradation.py#L68-L73) |
| `RedisTicketStore(` 构造点 | 全仓唯一 api_worker.py L161（main 内恒 `ServiceSettings`）→ `ticket_prefix` 直接访问安全 | Step 4 第 2 轮复核 |
| A-05 回归锁 | `test_a05_service_config_wiring.py` L250-L275 锁默认 `p054:*` → INV-1 | C-A19-05 |

---

## 3. 文件级落码

### 3.1 `core/config.py`（C1）

```python
    # 性能优化配置（A-14：仅保留有消费点的缓存开关；enable_parallel/max_workers/cache_size_mb 已删除）
    enable_cache: bool = True  # 启用数据缓存
```

> 替换基线 L508-L512 五行为两行。**回退点**：`git checkout c8fdfbd -- core/config.py tests/_scenarios_builder.py`。

### 3.2 `services/config.py`（C3）

#### I-1 import 区（L5 `import os` 之后插入 `import re`，同 section 普通 import 先于 L6 from-import；`typing` 行加 `Any`）

```python
import os
import re
from pathlib import Path
from typing import Any, Literal, Self
```

#### I-2 模块常量（class 定义之前）

```python
_NAMESPACE_PATTERN = re.compile(r"[A-Za-z0-9_-]+(?::[A-Za-z0-9_-]+)*")

# A-19：namespace 派生仅作用于「未显式传入」的 legacy 键（显式覆盖优先，INV-3；Step 10 P3-1 对齐落码注释）
_LEGACY_KEY_DEFAULTS = {
    "threads_snapshot_key": "p054:threads:trading",
    "orders_stream_key": "p054:orders",
    "orders_channel": "p054:orders:events",
    "market_channel": "p054:market",
    "admin_channel": "p054:admin",
    "consumer_group": "p054-relay",
}
```

#### I-3 字段新增（L22 `sqlite_path` 之后）

```python
    event_log_path: Path = Path("events.jsonl")
    orders_csv_path: Path = Path("orders.csv")
    safety_state_path: Path = Path("safety_state.json")
    namespace: str = "p054"  # A-19：键前缀根，冒号分段（env/deploy），非 p054 时派生改写 legacy 键
```

#### I-4 校验与派生（`from_env` 之前，类体内）

```python
    @field_validator("namespace")
    @classmethod
    def _validate_namespace(cls, value: str) -> str:
        if not _NAMESPACE_PATTERN.fullmatch(value):
            raise ValueError("namespace must be colon-separated tokens of [A-Za-z0-9_-]")
        return value

    @model_validator(mode="before")
    @classmethod
    def _apply_namespace(cls, data: Any) -> Any:
        # Step 6 P1-1 实测更正：pydantic 2.13.4 下 mode="after" 返回新实例不生效
        # （__init__ 校验路径忽略返回值 + UserWarning），改为 before 在输入 dict 上派生。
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

> **派生语义（Step 6 P1-1 修正）**：「键未显式传入」（`field not in data`）→ 注入派生值；显式传入（含恰好等于 legacy 默认值）→ 不动。比原「值等于 legacy」语义更贴合 D6 显式优先，且 before 阶段先于字段校验执行、无 after 返回链问题。`namespace` 非法值照常由 `_validate_namespace` 在字段校验阶段拦截。

#### I-5 键属性（`from_env` 之后、`ServiceSettings` 之前）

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

#### I-6 `from_env` 旧 env fallback（`return cls(**data)` 之前）

```python
        if "orders_csv_path" not in data:
            legacy = os.environ.get(prefix + "ORDER_CSV", "")
            if legacy:
                data["orders_csv_path"] = legacy
        return cls(**data)  # type: ignore[arg-type]
```

> 优先级（D3）：`P054_ORDERS_CSV_PATH`（字段遍历已入 data）> `P054_ORDER_CSV` > 默认；空串 falsy 不覆盖。
> **回退点**：`git checkout c8fdfbd -- services/config.py`。

### 3.3 `services/trading_worker.py`（C4）

#### I-7 `main` 四处接线（L240-L249 / L273-L280）

```python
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
        ...
    )
```

```python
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

#### I-8 `assemble` 向 ConsumerLoop 传键（L74-L83）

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

> `assemble` 的 bus=None 分支（L52）与 RelayLoop 不动（fallback 字面量保留，INV-4）。

#### I-9 `_build_gate` 签名（L323 / L333）

```python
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
        ...
    )
```

#### I-10 `Heartbeat` 参数（L341-L374）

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

> 显式 `beat_once(key=...)` 继续生效（T-B12a 兼容，Step 4 复审核过 L157/L160 断言）。
> **回退点**：`git checkout c8fdfbd -- services/trading_worker.py`。

### 3.4 `services/outbox_relay.py`（C5）

#### I-11 `ConsumerLoop.__init__`（L99-L123）+`heartbeat_key`；`run`（L151-L180）resolved 解析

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
                    self._bus.set_key(
                        resolved_heartbeat, f"{int(time.time())}:{pending}", heartbeat_ttl
                    )
```

> 显式 `run(heartbeat_key=...)` 继续生效；构造默认逐字不变。
> **回退点**：`git checkout c8fdfbd -- services/outbox_relay.py`。

### 3.5 `services/api_worker.py`（C6）

#### I-12 ticket 前缀注入（L161）

```python
    tickets = RedisTicketStore(
        redis.Redis.from_url(settings.redis_url, decode_responses=True),
        prefix=settings.ticket_prefix,
    )
```

#### I-13 心跳读取 getattr 防御（L117-L119，Step 4 P2-1 落定）

```python
            trading_raw = bus.get_key(
                getattr(settings, "trading_heartbeat_key", "p054:trading:heartbeat")
            )
            consumer_raw = bus.get_key(
                getattr(settings, "consumer_heartbeat_key", "p054:consumer:heartbeat")
            )
            snapshot_key = getattr(settings, "threads_snapshot_key", "p054:threads:trading")
```

> 防御式读取与现状 L115/L119 同型；fallback 仅服务鸭子 fixture（真 settings 恒全字段，Step 4 第 2 轮复核确认 INV-4 一致）。
> **回退点**：`git checkout c8fdfbd -- services/api_worker.py`。

### 3.6 `services/market_gateway.py`（C7）

#### I-14 `main` 构造 settings 下传（L141-L169）

```python
def main(argv=None) -> None:  # pragma: no cover - 进程入口
    """独立进程默认 = 信号 + serve；``--once`` 单帧；``--embedded`` 交给 run_embedded。"""
    import threading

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
    from services.trading_worker import install_stop_handlers

    stop_event = threading.Event()
    install_stop_handlers(stop_event)
    serve(
        stop_event,
        gateway=gateway,
        hz=hz,
        bus=bus,
        heartbeat_key=settings.market_heartbeat_key,
        heartbeat_ttl=int(os.environ.get("P054_MARKET_HEARTBEAT_TTL_SECONDS", "10")),
    )
```

#### I-15 `run_embedded` 两处 `serve` 传键（L180-L187 / L194-L201）

```python
        serve(
            stop_event,
            gateway=gateway,
            hz=hz,
            bus=bus,
            heartbeat_key=(
                settings.market_heartbeat_key
                if settings is not None
                else "p054:market:heartbeat"
            ),
            heartbeat_ttl=int(os.environ.get("P054_MARKET_HEARTBEAT_TTL_SECONDS", "10")),
            health=health,
        )
```

> CLI `--redis-url/--symbols/--hz` 先写 os.environ 再 `from_env`，与 `_build_from_env(settings=...)` 字段映射等价（Step 4 复审核过）。
> **回退点**：`git checkout c8fdfbd -- services/market_gateway.py`。

### 3.7 既有测试适配（C8/D7）

| 文件 | 位置 | 改动 |
|---|---|---|
| `tests/test_a02_thread_resilience.py` | L493 | `lambda event_log: object()` → `lambda event_log, **kwargs: object()` |
| `tests/test_p060b_trading_worker.py` | L96 | 同上 |

### 3.8 新测试文件 `tests/test_a14_a18_a19_config_namespace.py`（C8，18 例完整源码）

```python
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
    """T-A19-07 | oracle=state：build_heartbeat_reader 读 stage 前缀键"""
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
```

---

## 4. 接口与回退点汇总

| ID | 接口/变更 | 回退点 |
|---|---|---|
| I-1..I-6 | `LoopSettings` +4 字段 / 常量 / 校验派生 / 4 属性 / `from_env` fallback | R-I2（§7） |
| I-7..I-10 | `trading_worker.main` 四处接线 / `assemble` 传键 / `_build_gate(event_log, *, settings)` / `Heartbeat(+heartbeat_key)` / `beat_once(key=None)` | R-I3 |
| I-11 | `ConsumerLoop(+heartbeat_key)` / `run(heartbeat_key=None)` | R-I3 |
| I-12..I-13 | `RedisTicketStore(prefix=)` / 心跳 getattr 防御 | R-I3 |
| I-14..I-15 | `market_gateway.main` settings 下传 / `run_embedded` 两处 serve 传键 | R-I3 |
| C1/C2 | 三字段删除 | R-I1 |
| C8 | 测试适配 2 行 | R-I4 |

---

## 5. 执行序（S0-S4）与 S1 红态预测

| 步 | 内容 | 预期读数 |
|---|---|---|
| **S0** | 基线复核：`collect` / `mypy` / `black` / `lint-imports` / `uv lock --check` | 1874 / 169·0 / 362 / 3 kept / 0 |
| **S1** | 仅落 C8 新测试文件（18 例），不落任何实现 | **18 failed / 0 passed**（逐例见下表） |
| **S2** | 落 C1+C2+C3+C4+C5+C6+C7 → 18 例 | **18 passed** |
| **S3** | 适配 2 处既有 monkeypatch + `black` 新旧文件 + 定向回归（T-R1..T-R4） | 定向子集全绿 / black unchanged |
| **S4** | 门禁 G1-G7（§8） | 全绿 |

**S1 红态逐用例预测（18/18 FAIL，Step 4 复审实证无意外 PASS）**：

| 用例 | 红因 |
|---|---|
| T-A14-01 | 字段仍存在 → `hasattr` 为 True |
| T-A14-02 | `pytest.raises(TypeError)` 不抛（字段存在则正常构造） |
| T-A18-01 | 三字段不存在 → `AttributeError` |
| T-A18-02/03/04 | 构造成功但三属性不存在 → 断言处 `AttributeError`（from_env 无字段可写） |
| T-A18-05 | `_build_gate` 现签名无 `settings` → `TypeError` |
| T-A18-06 | EventLog/adapter 收字面量而非 tmp 路径 |
| T-A19-01 | 四属性不存在 → `AttributeError` |
| T-A19-02/05/10 | `namespace` 非声明字段 + `extra="forbid"` → `ValidationError` |
| T-A19-03 | 同上（构造即失败） |
| T-A19-04 | 合法值构造先失败（整例红，无 extra_forbidden 误绿——复审确认） |
| T-A19-06/07 | 同 T-A19-02（构造失败） |
| T-A19-08 | `Heartbeat` 无 `heartbeat_key` 参数 → `TypeError` |
| T-A19-09 | `ConsumerLoop` 无 `heartbeat_key` 参数 → `TypeError` |

---

## 6. 故障处置（F-1..F-8）

| ID | 症状 | 处置 |
|---|---|---|
| F-1 | T-A19-02 派生未生效 | 核 `_LEGACY_KEY_DEFAULTS` 键名与 `model_validator(mode="before")` 未被子类遮蔽 |
| F-2 | namespace 派生未生效 | 机制 = `mode="before"` 输入 dict 派生（§3.2 I-4）；若回归 `mode="after"`+`model_copy` 形态会**静默不生效**（pydantic 2.13.4 忽略 after 返回值，P1-1）——CHANGELOG 与代码注释已固定 before 形态 |
| F-3 | T-A18-06 main 真实起线程/写文件 | 核对 14 项打桩清单（§3.8 T-A18-06；B10a 16 项含 market 分支项）逐项在位 |
| F-4 | `-k a05` 红（默认键漂移） | 派生条件 `namespace != "p054"` 与 legacy 逐字比对；默认路径不得进入派生分支 |
| F-5 | mypy 报错（派生/属性相关） | `_apply_namespace` 签名 `(cls, data: Any) -> Any`（`Any` 已 import）；`{**updates, **data}` 返回 dict 与 before 契约一致（Step 8 P3-1：派生已无 model_copy） |
| F-6 | black 重排 | S3 落码后跑 `black` 于 7 个改动文件 |
| F-7 | getattr 兜底键与 I-3 属性串漂移 | C6 三行默认值与 I-3 f-string 输出逐字一致（`p054:` 前缀） |
| F-8 | collect 偏离 1892±2 | 核 18 例是否全收集（文件命名无冲突、无 `__init__` 导入问题） |

---

## 7. 回归子集（T-R1..T-R4）

| ID | 子集 | 命令 | 守护点 |
|---|---|---|---|
| T-R1 | A-05 默认锁 | `pytest tests/test_a05_service_config_wiring.py` | INV-1（**8 passed**；文件口径——`-k a05` 为 11 系含其他文件同名匹配，Step 8 P2-2 对齐） |
| T-R2 | p060b 面含 T-B12a/B10a/B11b | `pytest tests/test_p060b_trading_worker.py` + `tests/test_p060b_bus_protocol.py` | beat_once 兼容 + bus 链 |
| T-R3 | 鸭子 fixture 面 | `pytest tests/test_p055_runtime.py tests/test_a02_thread_resilience.py` | C6 getattr 兼容 |
| T-R4 | golden + p054 | `pytest -k golden` + `pytest -k p054` | 零行为漂移 |

---

## 8. 目标门禁（G1-G7）

| ID | 项 | 目标 |
|---|---|---|
| G1 | collect | **1892**（1874+18） |
| G2 | 本批定向 | 18 passed |
| G3 | 全量 | **1891 passed + 1 skipped** |
| G4 | mypy | **169 files 0 errors** |
| G5 | black | **363 unchanged** |
| G6 | lint-imports | **3 kept, 0 broken** |
| G7 | `uv lock --check` | exit 0 |

---

## 9. 未决与观察承接

- **U-1..U-4 已裁决**（DESIGN §2 D1-D4 落定）。
- **O-1**（config_v2 冻结不动）/ **O-2**（EventLog 双口径）/ **O-4**（已纳入 C7）/ **O-8**（bench 脚本不改）/ **O-9**（空串语义登记）随批登记；**O-6/O-7** 由 DESIGN §9 承接。
- CHANGELOG（C9）须含：A-14 字段删除（kwargs 构造 TypeError + dict 静默忽略语义）、A-18 三个新 env + 旧 `P054_ORDER_CSV` 兼容（新优先）、A-19 `P054_NAMESPACE`（派生规则 + 非法值 fail-fast + 切换=换键空间不迁移）。

---

## 10. 复审记录

### 10.1 Step 6 实施文档 review（2026-12-09，独立 agent 只读）

- **判定（第 1 轮）**：**FAIL**（**1 P1** / 5 P3）——复审员以等价最小模型在 .venv（pydantic 锁定 2.13.4）实跑验证，拦断了会导致 S2 后 13 passed / 5 failed 的机制缺陷。
- **版本核验表**：§2.1 已按实测更正（pydantic 2.13.4 / model_copy update 跳过校验 / after-wrap 返回值被忽略 / before 三态全对 / stdlib 下限 / mypy 串 / black / SafetyGate / collect 1874 实测复核）。
- **无虚构抽查**：20 处行号锚点全 hit；DESIGN→IMPL 转写忠实（I-6 补 `# type: ignore` 为现状修正非虚构）。
- **兼容性**：继承面（4 字段/4 属性/2 validator）✅；validator 链顺序 field → 父 after → 子 after ✅；I-13 fallback 逐字一致 ✅；beat_once/run 显式调用兼容 ✅；§12 六行非空 ✅；§11 零新增依赖 ✅；S1 红 18/18 成立 ✅。
- **P1-1（已修）**：I-4 原 `model_validator(mode="after")` 返回 `model_copy(update=...)` 在 pydantic 2.13.4 **不生效**——实测构造 `namespace="stage"` 输出 `UserWarning`（"Returning anything other than self from a top level model validator isn't supported when validating via __init__"）且字段保持 `p054` 前缀；`mode="wrap"` 同败。**修法（复审员实测可行）**：改 `mode="before"` 在输入 dict 上派生（键未显式传入才注入），§3.2 I-4 已重写；连带更正 §2.1 两行 / F-2 / §12 末行；DESIGN D4/I-2/R-1/R-2/§12.4 同步（语义从「值等于 legacy」微调为「键未显式传入」，T-A19-03 补 legacy 等值边界断言）。
- **P3-1（已修）**：T-A19-09 全等断言存在二次写交错竞态 → membership 断言（同 test_a02 L289 模式）。
- **P3-2（已修）**：T-A19-07 补 `stage:threads:trading` snapshot 键捕获断言（锁 snapshot 派生路径）。
- **P3-3（已修）**：T-A18-06 打桩计数注明 14 项（B10a 16 项含 market 分支项）；F-3 同步。
- **P3-4（已修）**：I-1 import 表述更正（`import re` 插在 L5 之后、L6 from-import 之前；`typing` 行加 `Any`）。
- **P3-5（已修）**：§2.3 正文 test_p055 L95 → L94（锚点本已正确）。
- **红态预测**：S1 18/18 FAIL 维持（namespace 仍非声明字段，extra_forbidden 红因不变）。
- **第 2 轮**：复审员要求较完整复核（P1 改变派生机制牵动 D4/I-4/§2.1/F-2/§12/相关用例）——结果见 §10.1 末。

- **第 2 轮结果（同一复审员，2026-12-09）：PASS-WITH-COMMENTS（0 P1 / 0 P2 / 4 P3）→ 放行 Step 7**——11 项实证矩阵闭环：I-4 before 机制最小模型实跑 11 项全绿（派生 6 键 / 显式覆盖 / **legacy 等值边界保持** / 默认逐字 + frozen 只读 / 多段派生 / 5 组非法值 ValidationError / ServiceSettings 继承链三共存）；红态 18/18 维持（grep 确认未落码）；P3-2 断言经 `_parse_snapshot`（api_worker L54-L77）核验可实现；P3-1 漏检风险低可接受；§10.1 记录与落回一致。**P3 残留 4 项已即时落回**：P3-a I-1 代码块 fence 补闭合 / P3-b F-1 措辞改 before / P3-c §12 第 1 行改 before / P3-d **None 守卫**（`LoopSettings(namespace=None)` 原会在 before 阶段 TypeError——I-4/I-2 加 `isinstance(namespace, str)` 守卫，None 交由 field_validator 报 ValidationError；无生产/测试路径传 None，fail-fast 语义不变）。

### 10.2 落码后代码复审（Step 9 证据）

- 待回填。

## 11. 外部复用声明（Step 6 核验项）

- **零新增第三方依赖**：`re`/`os`/`pathlib` 标准库；`pydantic` 的 `model_copy`/`field_validator`/`model_validator` 为既有依赖（pyproject `pydantic>=2.9.0`）核心 API，非新引入外部包/工具/skill。
- 待 Step 6 复审按七条核验（版本存在性 / 签名可实现 / 无虚构 / 兼容性 / 低效排除 / 外部复用 / ADR-0010 三问复核）。

---

## 12. 低效排除表（非空，契约要求）

| 候选实现 | 排除理由 |
|---|---|
| 每个 legacy 键字段单独 `field_validator` 做派生 | 7 个 validator 逐字段重复执行；`model_validator(mode="before")` 一次派生 O(1) 遍历 |
| 4 个属性预计算缓存（`__init__` 或 `cached_property`） | 属性仅在构造点一次性读取（~10 处）；f-string 拼接纳秒级，`cached_property` 与 pydantic frozen 模型交互反增复杂度 |
| `from_env` 内 `os.environ.get(env_key)` 单次双查重构 | 既有实现（A-05）形态，不在本批扩围（禁顺手改） |
| namespace 校验用逐段 split + 字符集循环 | 一次 `fullmatch` 等价且更短；正则预编译模块级单次 |
| T-A19-09 直接调 `ConsumerLoop.run` 内部单步 | `run` 无单次入口（无限循环 + stop_event）；daemon 线程 + 轮询是仓内既有模式（test_a02 同型） |
| `_apply_namespace` 用 ~~`mode="after"` + `model_copy`~~（原设计） | pydantic 2.13.4 实测 `__init__` 校验路径忽略 after 返回值（Step 6 P1-1）→ 已改 `mode="before"` 输入 dict 派生：零实例拷贝开销、先于字段校验执行、无 after 返回链 |
