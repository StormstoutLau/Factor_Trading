# IMPL — A-08 + A-09 + A-12：服务层静默降级（Step 5-6）

> **批次**：A-08 + A-09 + A-12（P2×3 合批，「静默降级三连」）
> **日期**：2026-12-08
> **上游**：[RESEARCH](RESEARCH_a_08_a_09_a_12_silent_degradation.md)（Step 2 两轮闭环）/ [DESIGN](DESIGN_a_08_a_09_a_12_silent_degradation.md)（Step 4 两轮闭环：第 1 轮 FAIL 2 P1 → 全落回 → 第 2 轮 PASS-WITH-COMMENTS，见 §11）
> **下游**：[CHECKLIST](CHECKLIST_a_08_a_09_a_12_silent_degradation.md)（Step 7，已创建；验收 61/71）
> **基线**：`0f8774c`；collect **1849** / 全量 **1848+1** / mypy **169·0** / black **360** / lint **3 kept** / `uv lock --check` exit 0
> **状态**：Step 5-6 完成（落码 TDD 红→绿 + 两轮异构复审闭环，见 §10；门禁 G1-G8 全绿）；C5 文档留 Step 9；未提交。

---

## 1. 改动清单（C1-C5）

| ID | 文件 | 改动 | 类型 |
|---|---|---|---|
| **C1** | `services/ws_hub.py` | `ConnectionState` +`gap_from`/`gap_to`；`ConnectionHub` +`dropped_orders`；`broadcast_orders` 满队列记计数/区间、成功分支先补 gap 帧（min/max 防御合并） | 修改 |
| **C2** | `services/api.py` | `api_broadcast_pause` 三路径 + `effective`（D4/D5）；`_readiness_body` / `evaluate_readiness` +`parse_errors`；`health_ready` isinstance 守卫透传 | 修改 |
| **C3** | `services/api_worker.py` | +`import logging` / `_log`；`_fresh(raw, key)` fail-closed + 计数 + warning；reader 返回体 +`heartbeat_parse_errors`（异常分支不清零） | 修改 |
| **C4** | `tests/test_a08_a09_a12_silent_degradation.py` | 新增 **14 例**：T-A08-01..06、T-A09-01..03、T-A12-01..05 | 新增 |
| **C5** | `CHANGELOG.md` / `docs/DESIGN_p054_service_layer.md` / `docs/PROGRESS.md` | CHANGELOG 一条；DESIGN_p054 §3.6/L422/D13 回写；PROGRESS §3.153 记录（以上 Step 9）；PROGRESS §1.4.1 三行翻 done + 批次关闭（Step 10，CHECKLIST DOC3） | 修改（Step 9/10） |

> **无新增依赖**（`logging` 标准库）、**无新模块**（除测试文件）、**无数据迁移**、**无 import-linter 契约变更**。
> **不改**：`services/ws_routes.py`、`services/contracts.py`、`services/metrics.py`、`services/config.py`、`live/**`、`core/**`、`web/**`、`pyproject.toml`。

---

## 2. 工程细节

### 2.1 技术栈与版本核验

| 组件 | 声明 / 用法 | 验证方式 | 状态 |
|---|---|---|---|
| Python | `requires-python >=3.11`；本机 3.12.11 | pyproject L10 | ✅ E3 |
| 新增三方依赖 | — | 仅 `logging`（标准库） | N/A |
| mypy | CI 目标串含 `services`、不含 `tests` | [.github/workflows/tests.yml L46](../.github/workflows/tests.yml#L46) | ✅ E3 |
| black | `line-length=100` | pyproject L104-105 | ✅ E3 |
| WS 生产客户端 | 仓内**无**（仅测试 TestClient） | `Grep "ws/orders"`（2026-12-08） | ✅ E3 |
| `broadcast_orders` 调用面 | 唯一生产调用方 `orders_subscriber._handle`（忽略返回值） | [ws_routes.py L143-L147](../services/ws_routes.py#L143-L147) | ✅ E3 |
| `evaluate_readiness` 调用面 | api.py readiness 路由 2 处（L268/L278）+ `test_a02_thread_resilience.py` 9 处 + `test_p054_health_metrics.py` 3 处（全部关键字传参，均默认值兼容） | E3 + Step 4 复审必查项 5 | ✅ E3 |

### 2.2 文件结构（受影响面）

```
Factor_Trading_v3.0/
├── services/
│   ├── ws_hub.py                                # C1（约 +12/−2）
│   ├── api.py                                   # C2（约 +22/−6）
│   └── api_worker.py                            # C3（约 +16/−4）
├── tests/
│   └── test_a08_a09_a12_silent_degradation.py   # C4（新增，14 例，约 240 行）
├── CHANGELOG.md                                 # C5（Step 9）
└── docs/
    ├── DESIGN_p054_service_layer.md             # C5（§3.6 / L422 / D13）
    └── PROGRESS.md                              # C5
```

---

## 3. 文件级落码

### 3.1 `services/ws_hub.py`（C1）

#### C1-a `ConnectionState`（基线 L14-L32）

```python
@dataclass
class ConnectionState:
    orders_q: deque[dict] = field(default_factory=deque)
    market_q: deque[dict] = field(default_factory=deque)
    last_seq: int = 0
    slow_since: float | None = None
    closed: bool = False
    close_code: int = 0
    last_pong: float = 0.0
    gap_from: int | None = None      # A-08：待补发缺口起点
    gap_to: int | None = None        # A-08：待补发缺口终点
```

#### C1-b `ConnectionHub.__init__`（基线 L36-L50，`_latest` 之后）

```python
        self._latest: dict[str, dict[str, float]] = {}
        self.dropped_orders = 0      # A-08 D2：满队列丢弃计数
```

#### C1-c `broadcast_orders`（基线 L70-L94，整体替换）

```python
    def broadcast_orders(self, seq: int, event: dict, *, now: float | None = None) -> int:
        current = self._clock() if now is None else now
        delivered = 0
        for conn in self._connections:
            if conn.closed:
                continue
            if seq <= conn.last_seq:
                continue  # 连接内去重（I11）
            if len(conn.orders_q) >= self.orders_max:
                conn.slow_since = conn.slow_since if conn.slow_since is not None else current
                self.dropped_orders += 1  # D2
                # D1：区间合并（min/max 防御乱序；生产 seq 单调）
                conn.gap_from = seq if conn.gap_from is None else min(conn.gap_from, seq)
                conn.gap_to = seq if conn.gap_to is None else max(conn.gap_to, seq)
                if current - conn.slow_since >= self.slow_seconds:
                    conn.closed = True
                    conn.close_code = 1013
                    conn.orders_q.append(
                        {
                            "type": "error",
                            "code": ErrorCode.SLOW_CONSUMER,
                            "message": "order consumer too slow",
                        }
                    )
                continue  # 未超时前不丢队列内既有帧
            if conn.gap_from is not None:  # D1：下一可写时机先补 gap
                conn.orders_q.append(
                    {"type": "gap", "from_seq": conn.gap_from, "to_seq": conn.gap_to}
                )
                conn.gap_from = None
                conn.gap_to = None
            conn.last_seq = seq
            conn.orders_q.append({"type": "delta", "seq": seq, "events": [event]})
            delivered += 1
        return delivered
```

> 分支顺序、变量名、超时四要素（`closed`→`close_code`→error 帧→`continue`）与基线逐位一致；仅新增计数/区间与成功分支的 gap 前置两段。

### 3.2 `services/api.py`（C2）

#### C2-a `api_broadcast_pause`（基线 L342-L349）

```python
    @app.post("/api/admin/broadcast-pause", dependencies=[Depends(admin_dep)])
    def api_broadcast_pause(payload: dict) -> dict:
        paused = bool(payload.get("paused", True))
        app.state.paused = paused
        market_hub = app.state.market_hub
        if app.state.publisher is not None:  # F-I9：跨 worker 生效（api + ws_hub 同步）
            channel = settings.admin_channel if settings is not None else "p054:admin"
            app.state.publisher.publish(channel, {"paused": paused})
            effective = "published"
            if market_hub is not None:  # D5：本地同步（幂等）
                market_hub.set_paused(paused)
        elif market_hub is not None:  # D4：无 publisher 本地兜底
            market_hub.set_paused(paused)
            effective = "local"
        else:
            effective = "none"
        return {"paused": paused, "effective": effective}
```

#### C2-b `_readiness_body`（基线 L37-L58）

```python
def _readiness_body(
    status: str,
    reasons: list[str],
    threads: dict[str, dict[str, object]] | None,
    relay_last_unsent: int | None,
    *,
    degraded: bool = False,
    parse_errors: int = 0,
) -> dict:
    ...  # 既有 body 构造不变
    if relay_last_unsent is not None:
        body["relay_last_unsent"] = relay_last_unsent
    if parse_errors > 0:
        body["heartbeat_parse_errors"] = parse_errors
    return body
```

#### C2-c `evaluate_readiness`（基线 L61-L113）

```python
def evaluate_readiness(
    store,
    *,
    heartbeats: dict[str, bool] | None = None,
    threads: dict[str, dict[str, object]] | None = None,
    relay_last_unsent: int | None = None,
    threads_required: bool = False,
    parse_errors: int = 0,
) -> tuple[int, dict]:
    ...  # 判定逻辑不变
    # 三处 _readiness_body(...) 调用均追加 parse_errors=parse_errors
```

#### C2-d `health_ready`（基线 L252-L275）

```python
            unsent = payload.get("relay_last_unsent")
            errors_value = payload.get("heartbeat_parse_errors", 0)
            status, body = evaluate_readiness(
                app.state.store,
                heartbeats={key: bool(payload.get(key, True)) for key in ("trading", "consumer")},
                threads=threads,
                relay_last_unsent=unsent if isinstance(unsent, int) else None,
                threads_required=bool(payload.get("threads_required", False)),
                parse_errors=errors_value if isinstance(errors_value, int) else 0,
            )
```

### 3.3 `services/api_worker.py`（C3）

#### C3-a 导入与 logger（基线 L3-L11）

```python
import json
import logging
import os
import ssl
import time
from typing import Callable

DEFAULT_CIPHERS = "ECDHE+AESGCM:..."
_log = logging.getLogger(__name__)
```

#### C3-b `build_heartbeat_reader`（基线 L90-L132，`_fresh` 与 `read` 替换）

```python
def build_heartbeat_reader(settings) -> Callable[[], dict[str, object]]:
    """sync Redis 心跳读取器（D10/C-12）；增量返回线程快照与 relay_last_unsent。"""
    from services.bus import SyncRedisBus

    bus = SyncRedisBus(settings.redis_url)
    parse_errors = 0

    def _fresh(raw: str | None, key: str) -> bool:
        nonlocal parse_errors
        if raw is None:
            return False
        head = raw.split(":", 1)[0]
        try:
            ts = float(head)
        except ValueError:
            parse_errors += 1  # D7
            _log.warning(
                "heartbeat_parse_failed key=%s head=%r len=%d", key, head[:16], len(raw)
            )
            return False  # D6：fail-closed
        staleness = float(settings.ready_staleness_seconds)
        return (time.time() - ts) <= staleness

    def read() -> dict[str, object]:
        required = bool(getattr(settings, "threads_snapshot_required", False))
        try:
            trading_raw = bus.get_key("p054:trading:heartbeat")
            consumer_raw = bus.get_key("p054:consumer:heartbeat")
            snapshot_key = getattr(settings, "threads_snapshot_key", "p054:threads:trading")
            snapshot_raw = bus.get_key(snapshot_key)
        except Exception:  # Redis GET 异常 → 全 stale，readiness 503
            return {
                "trading": False,
                "consumer": False,
                "threads": None,
                "relay_last_unsent": None,
                "threads_required": required,
                "heartbeat_parse_errors": parse_errors,  # 不清零（P2-3）
            }
        return {
            "trading": _fresh(trading_raw, "trading"),
            "consumer": _fresh(consumer_raw, "consumer"),
            "threads": _parse_snapshot(
                snapshot_raw, staleness=float(settings.ready_staleness_seconds)
            ),
            "relay_last_unsent": _parse_unsent(trading_raw),
            "threads_required": required,
            "heartbeat_parse_errors": parse_errors,
        }

    return read
```

### 3.4 `tests/test_a08_a09_a12_silent_degradation.py`（C4，14 例）

**夹具**

```python
def _hub(orders_max=2, slow_seconds=5.0, clock=None) -> ConnectionHub:
    return ConnectionHub(orders_max=orders_max, slow_seconds=slow_seconds, clock=clock or (lambda: 0.0))

class _SnapshotStore:              # 仅 snapshot 用（落码定名；复审 P3-2 更正，删除未用的 _seed_store）
    def __init__(self, seq=0): self._seq = seq
    def snapshot(self): return SimpleNamespace(seq=self._seq, orders=(), entries=())
    def get_meta(self, key): return None

def _reader(monkeypatch, bus):
    import services.bus as bus_mod
    from services.api_worker import build_heartbeat_reader
    settings = SimpleNamespace(
        redis_url="redis://unused:6379/0",
        ready_staleness_seconds=3.0,
        threads_snapshot_required=False,
        threads_snapshot_key="p054:threads:trading",
    )
    monkeypatch.setattr(bus_mod, "SyncRedisBus", lambda _url: bus, raising=True)
    return build_heartbeat_reader(settings)
```

**用例与关键断言**

| ID | 构造 | 断言 |
|---|---|---|
| **T-A08-01** | `orders_max=2`；灌 1、2；`broadcast(3, now=1.0)` | `delivered==0`；`[f["seq"]]==[1,2]`；`last_seq==2`；`dropped_orders==1`；`(gap_from,gap_to)==(3,3)` |
| **T-A08-02** | 续 01：`next_frame()`×2 排空；`broadcast(4, now=2.0)` | 队列 `[{"type":"gap","from_seq":3,"to_seq":3},{"type":"delta","seq":4,...}]`；`last_seq==4` |
| **T-A08-03** | `slow_seconds=60`；灌 1、2；丢 3、4；排空；`broadcast(5)` | 丢后 `(gap_from,gap_to)==(3,4)`；补发帧序 `[gap(3,4), delta(5)]`（单帧合并） |
| **T-A08-04** | `orders_max=1, slow_seconds=5`；灌 1；`broadcast(2, now=0)`；`broadcast(3, now=6)` | `closed is True`；`close_code==1013`；队列含 `code=="slow_consumer"`；`delivered==0` |
| **T-A08-05** | 同 02 构造（队列 `[gap,delta4]`）；`snapshot_and_stream(_SnapshotStore(seq=4), conn)` | `pending==[]`（gap 不进 pending）；`[f["type"]]==["gap","delta"]`（保留队列）；新 `hub.register()` 队列空且 `gap_from is None`（不跨连接） |
| **T-A08-06** | `orders_max=1`；A、B 双连接；A 队列手工占满；`broadcast(1)` | B 收 `[1]` 且 `last_seq==1`；A `delivered` 不计、`(gap_from,gap_to)==(1,1)`、`last_seq==0`；`dropped_orders==1` |
| **T-A09-01** | `create_app(settings=None, publisher=None, market_hub=hub)`；`hub.register()`；暂停前 `broadcast_market==1` | 200；`body=={"paused":True,"effective":"local"}`；`hub.paused is True`；暂停后 `broadcast_market==0` |
| **T-A09-02** | `publisher=None, market_hub=None` | 200；`effective=="none"`；`paused is True` |
| **T-A09-03** | `RecordingPublisher` + `market_hub` | `published==[("p054:admin",{"paused":True})]`；`effective=="published"`；`market_hub.paused is True`（D5 本地同步） |
| **T-A12-01** | 替身 bus：trading=`"ok"`、consumer=`"not-a-timestamp"` | `trading/consumer is False`；`heartbeat_parse_errors==2` |
| **T-A12-02** | 同上，trading=`f"{int(time.time())}:3"` → 改 `"1700000000:3"` | 前者 `True`、后者 `False`（数字语义锁定） |
| **T-A12-03** | `evaluate_readiness(_ReadyStore(), parse_errors=3)` / `=0` | 前者 body 含 `heartbeat_parse_errors==3`；后者 body **不含**该键 |
| **T-A12-04** | `create_app(heartbeat_reader=lambda: {...False..., "heartbeat_parse_errors":2})` | `GET /health/ready` **503**；`reasons` 含 `stale_trading` 与 `stale_consumer`；body `heartbeat_parse_errors==2` |
| **T-A12-05** | `_RecordingBus`：首轮返回 `"ok"`（累计 1 次解析失败）→ 置 `fail=True` 再读 | `trading/consumer is False`；`threads is None`；`heartbeat_parse_errors==1`（不清零，P2-3 锁定） |

> `_ReadyStore` 为 `get_meta("recovery_state")` 返回 `"complete"` 且 `max_outbox_seq()` 返回 0 的极简替身（同 test_a02 模式）。

### 3.5 文档（C5，Step 9 执行）

| 文件 | 回写内容 |
|---|---|
| `CHANGELOG.md` | `### Changed` 首条：gap 帧协议（`{"type":"gap","from_seq","to_seq"}`）+ `dropped_orders` + `effective` + `heartbeat_parse_errors`；两处行为变更（无 publisher 本地生效；非 `<ts>:<int>` 心跳 → 503）；门禁读数 |
| `docs/DESIGN_p054_service_layer.md` | §3.6 帧契约 L404 附近补 `gap` 帧；L412 补「显式缺口」；L422 readiness 口径补解析失败；D13（L508）表述修订（宽限期内 gap 帧 + 计数，绝不静默丢） |
| `docs/PROGRESS.md` | §1.4.1 A-08/A-09/A-12 三行翻 done（Step 10）+ §3.153 各步记录 |

---

## 4. 接口签名与回退点

| 接口 | 变更 | 兼容性 |
|---|---|---|
| `ConnectionHub.broadcast_orders(seq, event, *, now=None) -> int` | 签名不变；满队列路径新增副作用（计数/区间） | 返回值语义不变（仅 delta 计数） |
| `ConnectionHub.dropped_orders: int` | 新增公开属性 | 增量 |
| WS `/ws/orders` 帧流 | 新增 `gap` 帧 | 增量帧类型；仓内无生产客户端 |
| `POST /api/admin/broadcast-pause` | 响应 +`effective` | 增量字段 |
| `build_heartbeat_reader(settings)()` | 返回体 +`heartbeat_parse_errors` | 增量键 |
| `evaluate_readiness(..., parse_errors: int = 0)` | 新增关键字参数 | 默认值兼容既有 14 处调用（api 2 / a02 9 / p054_health 3） |
| `_readiness_body(..., parse_errors: int = 0)` | 同上 | 内部函数 |

**回退点**

| 序 | 动作 | 恢复 |
|---|---|---|
| **R-I1** | `git checkout 0f8774c -- services/ws_hub.py` | A-08 基线（静默丢） |
| **R-I2** | `git checkout 0f8774c -- services/api.py` | A-09 空操作 + A-12 body 无计数 |
| **R-I3** | `git checkout 0f8774c -- services/api_worker.py` | A-12 `"ok"` 判新鲜 |
| 整体 | 上述三文件还原 + 删除 C4 测试文件 | 完整回退（无依赖/数据/持久化变更） |

---

## 5. 实施顺序（S0-S4，TDD 红→绿）

| 步 | 动作 | 命令 | 预期 |
|---|---|---|---|
| **S0** | 前置复核：HEAD / 工作树 / collect | `git rev-parse HEAD`；`git status --short`；`$env:MPLBACKEND="Agg"; .venv\Scripts\python.exe -m pytest tests --collect-only -q` | `0f8774c`；仅 docs 三文件；**1849** |
| **S1** | 落 **C4**（新测试文件 14 例），**不碰 C1/C2/C3** | `$env:MPLBACKEND="Agg"; .venv\Scripts\python.exe -m pytest tests/test_a08_a09_a12_silent_degradation.py -q` | **12 failed / 2 passed**（T-A08-04 超时语义与 T-A12-02 数字 ts 为防回归锁，基线即绿；其余 12 例因计数/区间/gap 帧/effective/parse_errors 未落码而红） |
| **S2** | 落 **C1+C2+C3**（§3.1-§3.3 全部），运行同一命令 | 同 S1 | **14 passed** |
| **S3** | 格式化 + 门禁 | `.venv\Scripts\python.exe -m black services/ws_hub.py services/api.py services/api_worker.py tests/test_a08_a09_a12_silent_degradation.py`；随后按 §6 逐项 | 见 §6 |
| **S4** | 落 C5 文档（Step 9 执行）；Step 6 记录回填本文件 §10 | — | — |

**S1 红态逐用例预期**：T-A08-01/02/03/05/06 fail（`AttributeError: dropped_orders` 或 gap 帧缺失）；T-A08-04 **pass**（超时基线语义）；T-A09-01/02/03 fail（缺 `effective` / 本地未生效）；T-A12-01 fail（`"ok"` 基线判 True）；T-A12-02 **pass**；T-A12-03 fail（`evaluate_readiness` 无 `parse_errors` 参数）；T-A12-04 fail（基线 200）；T-A12-05 fail（异常分支缺键）。

**S2 绿态关键确认**：
- T-A08-05 的 `pending==[]` 依赖 `snapshot_and_stream` 的 `> snapshot.seq` 过滤（gap 无 seq），若失败按 §7 F-2 处置；
- T-A08-06 的 A 连接手工占满需直接 `conn_a.orders_q.append(...)`（不经 broadcast）；
- T-A12-01 的 `heartbeat_parse_errors==2` 要求 trading 与 consumer 同轮解析失败各计 1。

---

## 6. 预期门禁（Step 6/9 目标值）

| ID | 项 | 目标 |
|---|---|---|
| G1 | collect | **1863**（1849 + 14） |
| G2 | 全量 | **1862 passed + 1 skipped** |
| G3 | mypy（CI 目标串） | **169 files, 0 errors** |
| G4 | black | **361 unchanged** |
| G5 | lint-imports | **3 kept, 0 broken** |
| G6 | `uv lock --check` | exit 0 |
| G7 | 本批定向 | **14 passed** |
| G8 | 相关回归子集 | `test_p054_ws_protocol + test_p055_ws + test_p060b_ws_api + test_p054_api_auth + test_p055_runtime + test_a02_thread_resilience` 全绿 |

---

## 7. 故障处理（若红/绿态不符）

| ID | 症状 | 处置 |
|---|---|---|
| **F-1** | S2 后 `dropped_orders` 仍 AttributeError | 确认 C1-b 落在 `_latest` 初始化之后（非 dataclass 内）、且 `broadcast_orders` 引用 `self.dropped_orders` 而非局部变量 |
| **F-2** | T-A08-05 `pending` 含 gap 帧 | 核对 `snapshot_and_stream` 未被改动（L183 `f.get("seq",0) > snapshot["seq"]`）；gap 帧必须**无** `seq` 键（若误写 `"seq": None` 会导致 `None > int` TypeError） |
| **F-3** | `test_p055_ws.py::test_slow_consumer_1013` 红 | 检查超时分支：error 帧须在 `conn.closed=True` 之后、`continue` 之前 append（基线顺序），gap 记录不得插入 error 帧与 close_code 之间 |
| **F-4** | T-A09-01 `broadcast_market` 返回 1（暂停未生效） | 确认 `market_hub.set_paused` 在 `elif` 分支被调用；`create_app` 的 `market_hub` 已注入；`settings=None` 时 admin key 为 `admin-key-0000000` |
| **F-5** | T-A12-04 返回 200 | 确认 `create_app(heartbeat_reader=...)` 注入生效（非 `build_heartbeat_reader`）；body 直传 dict 时才走 reader 分支 |
| **F-6** | T-A12-03 body 缺 `heartbeat_parse_errors` | 确认 `evaluate_readiness` 的**三处** `_readiness_body` 调用均透传 `parse_errors`（含 store is None 的提前返回分支） |
| **F-7** | black 格式化失败 | `line-length=100`；`_log.warning` 长行按 black 输出折行；不得手动压行规避 |

---

## 8. 与 DESIGN 风险对照

| DESIGN 风险 | 落码承载 |
|---|---|
| R-1 gap 帧被外部客户端视为未知 | 仓内无生产客户端；Step 9 DESIGN_p054 §3.6 明示「未知帧类型应忽略」 |
| R-2 队列上界 max+2 | C1-c 不新增容量复检；INV-A08-4 已在 DESIGN 显式声明 |
| R-3 `"ok"` 部署转 503 | C3-b fail-closed；CHANGELOG 行为变更（C5） |
| R-4 本地同步与订阅重复 | `set_paused` 幂等赋值 |
| R-5 warning 刷屏 | `head[:16]` 截断；限流登记 O-6 |
| R-6 `slow_seconds=0` 用例 | C1-c 保持超时分支顺序（F-3 核验） |

---

## 9. 未决与派生需求承接

| ID | 处置 |
|---|---|
| U-1..U-4 | DESIGN 已全部定稿（D1/D2/D6/D5），本批落码即闭环 |
| O-1..O-3 | 不扩围（未变） |
| O-4 | `QUEUE_OVERFLOW` 保持预留（gap 用非致命帧） |
| O-5 | `dropped_orders` 的 `/metrics` 曝光延后 |
| O-6 | warning 日志限流延后 |
| P3-2（DESIGN Step 4 复审） | warning 日志断言（caplog）→ Step 6 落码时可选补 1 例（若补，C4 变 15 例，门禁 G1=1864/G2=1863+1，需在 Step 6 记录） |
| P3-3（DESIGN Step 4 复审） | gap 帧 `_pump` 端到端（TestClient WS）→ Step 6 可选补或登记后续 |

---

## 10. Step 6 复审记录（2026-12-08，两轮闭环）

| 轮次 | 范围 | 结论 | 处置 |
|---|---|---|---|
| 第 1 轮（独立 agent，只读） | 七条主线：落码与 IMPL §3 一致性（C1-a/b/c、C2-a..d、C3 逐行比对）；DESIGN INV-A08-1..7 逐条核验（7/7，含上界 max+2 可复算）；新测试质量（14 例逐例对应、T-A08-02 帧精确相等、T-A09-01 前后对照、T-A12-03 双向断言）；零回归重放（6 文件 **60 passed + 1 skipped**、a02 **14 passed**、g4/g7/g9/slow_consumer_1013 源码核查）；越界与遗漏（改动面仅三生产文件 + 新测试 + docs，C5 未落属 Step 9 预期；numstat api 23/3、api_worker 13/4、ws_hub 13/0 逐位复现）；黑盒语义抽验（delivered 仅算 delta / 超时后 gap 字段随 closed 消亡 / 双键计数 +2）；mypy 169·0 重放 + black 361 | **PASS**（0 P1 / 0 P2 / **3 P3**） | **P3-1** `health_ready` isinstance 守卫 bool 边缘（`isinstance(True, int)`）→ 记录不处置（与既有 unsent 守卫同构，生产 reader 恒 int）；**P3-2** IMPL §3.4 夹具示意与落码微偏差（`_Store`→落码 `_SnapshotStore`、`_seed_store` 死夹具删除、`threads_snapshot_key` 补齐）→ 已更正夹具段；**P3-3** warning caplog 断言维持可选未补 → 登记 §9 |
| 第 2 轮（同 agent 落位核验 + 二次盲区扫描） | 3 条 P3 处置核验（P3-2 部分落位 → 残留 P3-4）+ 六项新视角盲区（`_readiness_body` 恰三处调用无遗漏 / `current` 单次取钟无漂移 / `%r`+截断无日志注入面 / 新测试 import 卫生 / gap 字段经 orders_q 重组保留 / `seq=0` 手工帧与去重无交互）；定向重放 **14 passed**（0.65s）；工作树与第 1 轮逐位一致 | **PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 1 P3） | **P3-4** IMPL §3.4 用例表残留旧替身命名两处（T-A08-05 `_Store`、T-A12-05 `_FlakyBus`）→ 已即时同步为 `_SnapshotStore` / `_RecordingBus`。全部处置，零代码改动，可进 Step 7 |

> **门禁实测汇总（Step 6，2026-12-08）**：S1 红 **12 failed / 2 passed**（T-A08-04 与 T-A12-02 防回归锁基线绿，逐用例命中 §5 预期）→ S2 绿 **14 passed** → S3 门禁：collect **1863**（4.28s）/ 全量 **1862 passed + 1 skipped**（274.11s）/ mypy **169 files 0** / black **361 unchanged** / lint-imports **3 kept, 0 broken** / `uv lock --check` exit 0 / 本批定向 **14 passed** / 回归子集 **60 passed + 1 skipped**。G1-G8 全绿与 §6 目标精确一致。改动面：`services/api.py`（**+23/−3**）/ `services/api_worker.py`（**+13/−4**）/ `services/ws_hub.py`（**+13/−0**）/ 新测试文件（未跟踪）。
