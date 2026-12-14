# IMPL — A-06：`stream_pending` 精确计数 + 积压阈值告警（Step 5）

> **批次**：A-06（P3；审计整改 A-01..A-23 最后一项）｜**日期**：2026-12-13
> **状态**：**Step 5-6 完成**（C-A06-1..7 + S0-S4 + §3 完整源码块 + §4 回退点 + §5 测试源码 + §6 低效排除 8 条 + §7 T-R1..5 + §8 G1-G8；Step 6 实施复审 **PASS-WITH-COMMENTS（0 P1 / 2 P2 / 4 P3 全部落回）**：版本可查到 / 签名可实现 / 红态预测订正 8+2，见 §11；**Step 8 机械实测回填 T-R5 = 25**，推翻 Step 6 静态推算 22）。**Step 9 已按本文件实现并实测**：S1 **8 failed + 2 passed** → S2 **10 passed** → 全量 **1929 passed + 1 skipped** → 门禁 G1 **1930** / G4 **170 files 0** / G5 **367 unchanged** / G6 **3 kept** / G7 **EXIT=0**；可进 Step 10。
> **上游**：[DESIGN D-A06-1..8 / INV×8 / T×10 / R×4](DESIGN_a_06_stream_pending_count.md)（含 Step 4 P2-1/P2-2 与 P3-1..7 订正）；[RESEARCH §3-§7 + §10.1](RESEARCH_a_06_stream_pending_count.md)。
> **基线**：`beb7564`（工作树 = RESEARCH + DESIGN 两文档未跟踪）；collect **1920** / 全量 **1919 passed + 1 skipped** / mypy **170 files 0** / black **366** / lint **3 kept, 0 broken** / `uv lock --check` exit 0 / coverage **90.35%**。
> **档案位**：T1（`services/` 行为 + `tests/`）。

---

## 1. 变更清单（C-A06-1..7）

| ID | 文件 | 变更 | 对应决策 |
|---|---|---|---|
| **C-A06-1** | `services/bus.py` L192-196 | `SyncRedisBus.stream_pending` 改 `xinfo_consumers` 按名取 `pending`，未知消费者返 0 | D-A06-1 / D-A06-2 / D-A06-3 |
| **C-A06-2** | `services/outbox_relay.py` L108（构造） | `ConsumerLoop.__init__` 新增关键字参数 `pending_warn_threshold: int = 10_000` | D-A06-4 |
| **C-A06-3** | `services/outbox_relay.py` L120-125（初始化） | 新增 `self._pending_warn_threshold` / `self._pending_high = False` | D-A06-4 |
| **C-A06-4** | `services/outbox_relay.py` L174-178 + 新方法 | `run` 内追加 `_check_pending_alert(pending)`；新增私有 `_check_pending_alert`（状态机） | D-A06-4 / D-A06-5 |
| **C-A06-5** | `services/config.py` L57 后 | `LoopSettings` 新增 `consumer_pending_warn_threshold: int = 10_000`（≤0 关闭） | D-A06-4 |
| **C-A06-6** | `services/trading_worker.py` L80 后 | 装配处传 `pending_warn_threshold=settings.consumer_pending_warn_threshold`（`settings is None` 时 10_000） | D-A06-4 |
| **C-A06-7** | `tests/test_a05_service_config_wiring.py`、`tests/test_p060b_bus_protocol.py` | 两个 `_FakeRedis` 各增 `xinfo_consumers`（保留 `xpending_range` 双支持）；两处 setup 补 `fake.consumers`（断言不动） | R-A06-4 / Step 4 P2-1 |

**新增文件**：`tests/test_a06_stream_pending_count.py`（T-A06-01..10，见 §5）。

## 2. TDD 步骤（S0-S4）

| 步 | 动作 | 预期读数 |
|---|---|---|
| **S0** | 现场记录：`git status --short`、collect 基线 | 未跟踪 2 文档；collect **1920** |
| **S1（红）** | 只落 §5 测试文件（不改实现） | **8 failed + 2 passed**（Step 6 P2-1 订正：T-01/03/05/06 `assert 0 == N`——现实现对空 `xpending_range` 求得 len 0；T-02/04 红态天然通过，期望 0 与现实现行为一致；T-07..10 `TypeError: unexpected keyword 'pending_warn_threshold'`）。**不是 collection error**（新文件 import 的 `SyncRedisBus`/`ConsumerLoop`/`InMemoryBus` 均已存在） |
| **S2（绿）** | 落 C-A06-1..6 实现；扩展两个 fake（C-A06-7） | 新文件 **10 passed**；`-k a05` / `-k p060b` 全绿 |
| **S3（回归）** | `-k a05` / `-k p060b` / `-k p054` / 全量 / black / mypy | T-R1..T-R5 见 §7 |
| **S4（门禁）** | G1-G8（§8） | 全读数达标；collect **1930** |

> **Step 9 实测回填（2026-12-13）**：S0 HEAD `beb7564` + collect **1920**（未跟踪文档 4 个，含本文件与 CHECKLIST）→ S1 **8 failed + 2 passed in 0.36s**（失败形态与上表逐条一致：`assert 0 == N` ×4 + `TypeError` ×4，T-02/T-04 天然通过）→ S2 新文件 **10 passed**（三文件联跑 **25 passed in 0.45s**）→ S3 子集 `-k a05` **11** / `-k "p054 or p055"` **140 + 1 skipped** / `-k golden` **25**，black 首检 2 文件需格式化（本文件 §5.1 与 `outbox_relay.py`）→ 格式化后 **367 unchanged**，mypy **170 files 0** → S4 G1 **1930** / G2 **10** / G3 **1929 + 1 skipped（213.90s）** / G4 **170·0** / G5 **367** / G6 **3 kept, 0 broken** / G7 **EXIT=0** / G8 **90.36%**（1928 + 1 + 1 deselected）。

## 3. 完整源码块

### 3.1 `services/bus.py`（替换 L192-196）

```python
    def stream_pending(self, consumer: str) -> int:
        """该消费者 PEL 条数（精确、无上限）：XINFO CONSUMERS 的 pending 字段。

        A-06：原 ``xpending_range(count=10_000)`` 在积压 >1 万时读数封顶失真；
        改 O(1) 精确计数（Redis 5.0.0+）。未知/未创建消费者返回 0
        （与 ``InMemoryBus`` 同语义；NOGROUP 语义与原实现一致）。
        """
        for item in self._client.xinfo_consumers(self._stream, self._group):
            if item.get("name") == consumer:
                return int(item.get("pending", 0))
        return 0
```

### 3.2 `services/outbox_relay.py`

**构造签名（在 `heartbeat_key` 之后插入一行）**：

```python
        heartbeat_key: str = "p054:consumer:heartbeat",
        pending_warn_threshold: int = 10_000,
        metrics=None,
```

**初始化（在 `self._heartbeat_key = heartbeat_key` 之后插入两行）**：

```python
        self._pending_warn_threshold = pending_warn_threshold
        self._pending_high = False
```

**`run` 内（L174-178 块，末尾追加一行）**：

```python
                if self._bus is not None:
                    pending = self._bus.stream_pending(self._consumer)
                    self._bus.set_key(
                        resolved_heartbeat, f"{int(time.time())}:{pending}", heartbeat_ttl
                    )
                    self._check_pending_alert(pending)
```

**新方法（置于 `run` 之后、模块级 `_log` 之前）**：

```python
    def _check_pending_alert(self, pending: int) -> None:
        """积压阈值告警（A-06）：一个超阈 episode 恰好 1 high + 1 recovered。

        仅在常驻 ``run`` 内触发（``run_once`` 不告警，避免测试日志噪声）；
        阈值 ``<= 0`` 关闭。异常轮次整体跳过，由 thread_fault + 心跳陈旧度兜底。
        """
        threshold = self._pending_warn_threshold
        if threshold <= 0:
            return
        if pending >= threshold:
            if not self._pending_high:
                self._pending_high = True
                _log("consumer_pending_high", pending=pending, threshold=threshold)
        elif self._pending_high:
            self._pending_high = False
            _log("consumer_pending_recovered", pending=pending, threshold=threshold)
```

### 3.3 `services/config.py`（`LoopSettings` L57 后）

```python
    consumer_name: str = "trading-1"
    consumer_pending_warn_threshold: int = 10_000  # A-06：积压告警阈值，<=0 关闭
    autoclaim_idle_ms: int = 60_000
```

### 3.4 `services/trading_worker.py`（L80 后）

```python
        autoclaim_idle_ms=settings.autoclaim_idle_ms if settings is not None else 60_000,
        pending_warn_threshold=(
            settings.consumer_pending_warn_threshold if settings is not None else 10_000
        ),
```

## 4. 回退点

| 回退点 | 粒度 | 操作 | 副作用 |
|---|---|---|---|
| **R-A06-1** | 读数 | §3.1 方法体整体恢复为 `xpending_range(count=10_000)` 两行；备注：RESP3 由客户端自动覆盖（response_callbacks.py L315/L469 双回调），无需处理；部署文档核验时补「pending 读数语义变化（可 >10 000）」提示（Step 4 P3-6/P3-7，Step 6 P3-2 同步） | 无（签名不变） |
| **R-A06-2** | 告警 | 删 `self._check_pending_alert(pending)` 一行 | 残留 `_pending_high` / 构造参数 / 配置字段（mypy/black 不拦）→ 完整回退须连删 |
| **R-A06-3** | 配置 | 删 `LoopSettings` 字段 + `trading_worker` 传参 + `ConsumerLoop` 构造参数（三处同 PR） | 回到 A-06 前 |
| **R-A06-4** | 测试 | 两个 fake 保留 `xpending_range` + `xinfo_consumers` 双支持、setup 同时设 `pending_rows`/`consumers` | 回退无需改测试 |

## 5. 测试源码

### 5.1 新文件 `tests/test_a06_stream_pending_count.py`

```python
"""A-06：stream_pending 精确计数 + 积压阈值告警（T-A06-01..10）。"""

from __future__ import annotations

import re

from services.bus import InMemoryBus, SyncRedisBus
from services.outbox_relay import ConsumerLoop


class _FakeRedis:
    """只提供 XINFO CONSUMERS：consumers 为服务端应答形状。"""

    def __init__(self, consumers: list[dict] | None = None) -> None:
        self.consumers = consumers if consumers is not None else []
        self.xinfo_calls = 0
        self.xpending_calls = 0

    def xinfo_consumers(self, stream: str, group: str) -> list[dict]:
        del stream, group
        self.xinfo_calls += 1
        return self.consumers

    def xpending_range(self, *args, **kwargs) -> list[dict]:
        del args, kwargs
        self.xpending_calls += 1
        return []


def _install_redis(monkeypatch, fake: _FakeRedis) -> None:
    import redis

    class _Factory:
        @classmethod
        def from_url(cls, url: str, decode_responses: bool = True):
            del url, decode_responses
            return fake

    monkeypatch.setattr(redis, "Redis", _Factory)


def _build(monkeypatch, consumers: list[dict]) -> tuple[SyncRedisBus, _FakeRedis]:
    fake = _FakeRedis(consumers)
    _install_redis(monkeypatch, fake)
    return SyncRedisBus("redis://unused"), fake


def test_t_a06_01_pending_beyond_ten_thousand(monkeypatch):
    """T-A06-01 | 封顶消除：12_000 条 PEL → 读数 12_000。"""
    bus, _ = _build(monkeypatch, [{"name": "c1", "pending": 12_000}])
    assert bus.stream_pending("c1") == 12_000


def test_t_a06_02_unknown_consumer_returns_zero(monkeypatch):
    """T-A06-02 | 未知/未创建消费者 → 0。"""
    bus, _ = _build(monkeypatch, [{"name": "other", "pending": 5}])
    assert bus.stream_pending("c1") == 0


def test_t_a06_03_multi_consumer_isolation(monkeypatch):
    """T-A06-03 | 多消费者各取各值，不串味。"""
    bus, _ = _build(
        monkeypatch, [{"name": "c1", "pending": 5_000}, {"name": "c2", "pending": 3}]
    )
    assert bus.stream_pending("c1") == 5_000
    assert bus.stream_pending("c2") == 3


def test_t_a06_04_empty_pel_returns_zero(monkeypatch):
    """T-A06-04 | 消费者在列但 PEL 空 → 0。"""
    bus, _ = _build(monkeypatch, [{"name": "c1", "pending": 0}])
    assert bus.stream_pending("c1") == 0


def test_t_a06_05_memory_vs_redis_parity(monkeypatch):
    """T-A06-05 | 同状态两实现读数一致（INV-A06-3）。"""
    memory = InMemoryBus()
    memory.stream_add("p054:orders", {"seq": 1, "event_id": "e1", "event_type": "t", "payload": "{}"})
    memory.stream_add("p054:orders", {"seq": 2, "event_id": "e2", "event_type": "t", "payload": "{}"})
    memory.stream_read("p054:orders", consumer="c1", count=10, block_ms=0)
    bus, _ = _build(monkeypatch, [{"name": "c1", "pending": 2}])
    assert bus.stream_pending("c1") == memory.stream_pending("c1") == 2


def test_t_a06_06_single_roundtrip_per_call(monkeypatch):
    """T-A06-06 | 单次调用 = 1 次 XINFO CONSUMERS，不走明细接口（INV-A06-4）。"""
    bus, fake = _build(monkeypatch, [{"name": "c1", "pending": 1}])
    for _ in range(3):
        bus.stream_pending("c1")
    assert fake.xinfo_calls == 3
    assert fake.xpending_calls == 0


# ---------- 告警状态机 ----------


class _Store:
    def inbox_has(self, event_id: str) -> bool:
        return False

    def mark_inbox(self, event_id: str, ts: float) -> None:
        return None


class _PendingBus:
    """read 恒空（published=0 → 每轮进 sleep）；pending 按序列给出。"""

    def __init__(self, pending_seq: list[int]) -> None:
        self._seq = list(pending_seq)
        self.heartbeats: list[str] = []

    def read(self, *, consumer: str, count: int = 10, block_ms: int = 1000) -> list:
        del consumer, count, block_ms
        return []

    def autoclaim(self, *, consumer: str, idle_ms: int, count: int) -> list:
        del consumer, idle_ms, count
        return []

    def publish(self, channel: str, message: dict) -> None:
        return None

    def ack(self, message_id: str) -> None:
        return None

    def stream_pending(self, consumer: str) -> int:
        del consumer
        if len(self._seq) > 1:
            return self._seq.pop(0)
        return self._seq[0]

    def set_key(self, key: str, value: str, ttl: int) -> None:
        del key, ttl
        self.heartbeats.append(value)


def _drive(rounds: int, seq: list[int], threshold: int = 10_000) -> _PendingBus:
    bus = _PendingBus(seq)
    loop = ConsumerLoop(_Store(), bus, pending_warn_threshold=threshold)
    state = {"n": 0}

    def _sleep(_delay: float) -> None:
        state["n"] += 1
        if state["n"] >= rounds:
            loop.stop = True

    loop.run(poll_interval=0.0, sleep=_sleep)
    return bus


def test_t_a06_07_below_threshold_no_log(capsys):
    """T-A06-07 | 9_999 < 10_000 → 零告警日志（INV-A06-5）。"""
    _drive(3, [9_999])
    assert "consumer_pending_high" not in capsys.readouterr().err


def test_t_a06_08_alert_once_per_episode(capsys):
    """T-A06-08 | 连续 3 轮 10_000 → 仅 1 条 high；心跳 ts:10000（INV-A06-6/8）。"""
    bus = _drive(3, [10_000])
    err = capsys.readouterr().err
    assert err.count("consumer_pending_high") == 1
    head, pending = bus.heartbeats[-1].split(":", 1)
    assert head.isdigit() and pending == "10000"


def test_t_a06_09_recovered_log(capsys):
    """T-A06-09 | 超阈后回落 → 1 条 recovered（INV-A06-8）。"""
    _drive(3, [10_000, 10_000, 9_000])
    err = capsys.readouterr().err
    assert err.count("consumer_pending_high") == 1
    assert err.count("consumer_pending_recovered") == 1


def test_t_a06_10_threshold_disabled(capsys):
    """T-A06-10 | 阈值 <=0 → 零日志，读数仍精确（INV-A06-7）。"""
    bus = _drive(2, [12_000], threshold=0)
    assert re.search(r":12000$", bus.heartbeats[-1]) is not None
    assert "consumer_pending" not in capsys.readouterr().err
```

### 5.2 两个既有 fake 的补丁（C-A06-7）

**`tests/test_a05_service_config_wiring.py`**（`_FakeRedis` L32 后增属性、L63-65 后增方法）：

```python
        self.consumers: list[dict] = []
```

```python
    def xinfo_consumers(self, stream: str, group: str) -> list[dict]:
        del stream, group
        return self.consumers
```

**setup 补一行**（T-A05-01，L160 附近；断言 `== 1` 不动）：

```python
    fake.pending_rows = [{"id": "1-0"}]
    fake.consumers = [{"name": "c", "pending": 1}]
```

**`tests/test_p060b_bus_protocol.py`**（`_FakeRedis` L30 后增属性、L59-61 后增方法）：

```python
        self.consumers: list[dict] = []
```

```python
    def xinfo_consumers(self, stream: str, group: str) -> list[dict]:
        del stream, group
        return self.consumers
```

**setup 补一行**（L138；断言 `== 2` 不动）：

```python
    fake.pending_rows = [{"id": "1-0"}, {"id": "2-0"}]
    fake.consumers = [{"name": "c", "pending": 2}]
```

> 双支持理由：R-A06-4 要求「回退实现时无需改测试」——两 fake 同时提供 `xpending_range` 与 `xinfo_consumers`，且两条数据同值。

## 6. 低效排除表（非空）

| # | 被排除做法 | 排除理由 |
|---|---|---|
| 1 | `XPENDING` 分页累加（循环到空页） | N 轮往返，高积压时每轮 ≤1 万明细；游标须 `(` 前缀，边界易错 |
| 2 | 组级 `XPENDING` 汇总后过滤 | 语义是**组级**且仅列 pending>0 的消费者；多消费者时易误读 |
| 3 | 在 `stream_pending` 内 `_ensure_group()` | 多一次往返；`read()` 已建组，NOGROUP 语义与原实现一致 |
| 4 | 每轮告警（无状态机） | `poll_interval=0.2s` → 5 条/秒，日志淹没磁盘 |
| 5 | 新增 `p054_consumer_pending_high_total` Counter | 改动面扩至 metrics + 测试；Gauge 已可外部告警（登记 O-A06-2） |
| 6 | 为 `InMemoryBus` 也加告警钩子 | 其计数本已精确，无缺陷；只会污染测试日志 |
| 7 | 缓存 / 记忆化 pending 读数 | 引入陈旧读数，与 A-12「不静默降级」反模式同类 |
| 8 | 心跳负载改 JSON | 破坏 A-12 已定型的 `<ts>:<int>` 容错面与读取方 |

## 7. 回归项（T-R）

| ID | 命令 | 预期 |
|---|---|---|
| **T-R1** | `pytest -q -k a05` | **11 passed**（含 T-A05-01，fake 双支持后不变） |
| **T-R2** | `pytest -q tests/test_p060b_bus_protocol.py` | 全 passed（含 `stream_pending == 2`） |
| **T-R3** | `pytest -q -k "p054 or p055"` | 全 passed（relay/consumer/runtime） |
| **T-R4** | 全量 `pytest -q` | **1929 passed + 1 skipped**（1919+10） |
| **T-R5** | `pytest -q -k golden` | **25 passed**（Step 8 机械实测：`--collect-only -k golden` → **25/1920 collected（1895 deselected）**；Step 6 静态推算 22 被推翻，见 §11 P2-2 订正） |

## 8. 门禁（G1-G8，沿用 A-13 口径）

| 门 | 命令 | 目标 |
|---|---|---|
| **G1** | `pytest --collect-only -q` | **1930**（1920+10） |
| **G2** | `pytest -q tests/test_a06_stream_pending_count.py` | **10 passed** |
| **G3** | 全量 `pytest -q`（`MPLBACKEND=Agg`） | 1929 passed + 1 skipped |
| **G4** | CI 原文（tests.yml L41，Step 6 P3-1 订正）：`uv run python -m mypy --explicit-package-bases --check-untyped-defs core agents filter scripts batch_backtest strategy_evaluation strategies cli.py order_strategy web factor_library tools examples live services` | **170 files 0**（范围不含 tests/，新增测试文件不改 files 数） |
| **G5** | `uv tool run --from black==26.5.1 black --check .` | **367 unchanged**（基线 366 + 新增测试文件 1），exit 0 |
| **G6** | `lint-imports` | **3 kept, 0 broken** |
| **G7** | `uv lock --check` | exit 0 |
| **G8** | coverage（`$env:COVERAGE_FILE` 指仓外 + `-p no:cacheprovider` + 既有 deselect） | **≥ 85%**（基线 90.35%） |

## 9. 台账订正（O-A06-6，随 Step 9 落）

| 文件 | 现文（精确） | 改为 |
|---|---|---|
| `docs/PROGRESS.md` L245 | `**pending（2026-12-04 建行；A-01..A-03 为阻断项）**` | `**done（2026-12-13 收口；A-01..A-23 全关闭：22 项先期 done + A-06 本批 done）**` |
| `docs/PROGRESS.md` L237 | `建议与 **U-TSP-1** 合并（未来数据检查报告即天然载体）` | `U-TSP-1 已于 2026-12-02 完成（`core/lookahead.py`），本项独立立项（原合并建议已过期）` |

## 10. 外部复用

**N/A**——纯仓内行为修复，无外部框架/skill/MCP 复用。

## 11. Step 6 实施复审记录

> **复审方式**：独立 general-purpose agent 只读（禁预填通过、要求反向证据）。**总判定：PASS-WITH-COMMENTS（0 P1 / 2 P2 / 4 P3）**。

**版本核验表**：redis 8.0.0（uv.lock L2625-2626）/ black 26.5.1（uv.lock L220-221，pyproject `black~=26.0` 一致）/ `xinfo_consumers`（core.py L7339-7341 双位置参匹配）/ `xpending_range(..., consumername=)`（core.py L7529-7537）——全 PASS。

**签名可实现性**：§3.1/§3.2/§3.3/§3.4 全部 PASS（`self._client/_stream/_group` L111-113 齐备；`_log` L188-193 且 capsys 可捕获——`file=sys.stderr` 运行时求值；InMemoryBus 无参 L16；`stream_read` keyword-only L47-49 匹配；`_PendingBus.set_key` 三参匹配；`loop.run(poll_interval=0.0, sleep=_sleep)` 与 run 签名 L153-163 匹配，stop_event=None 走 `self.stop` 退出）；fake 补丁全仓 `stream_pending` 调用点 10 处排查无漏项。

**P2 落回**：

| 级别 | 发现 | 处置 |
|---|---|---|
| P2-1 | S1 红态预测「10 failed」错：T-02/T-04 红态天然通过（现实现对空 `xpending_range` 返 0 与期望一致）→ 实际 **8 failed + 2 passed** | **已落回** §2 S1 行 |
| P2-2 | T-R5 golden 预期 25（历史基线）vs 复审静态推算 22（pytest NodeKeywords 机制清点 9+9+4） | **Step 8 机械实测消解**：`--collect-only -k golden` = **25/1920（1895 deselected）** → **历史基线正确、静态推算 22 错误**；§7 已回填 25。教训：pytest keyword 匹配含 fixture/参数化展开，静态清点不可替代实跑 |

**P3 落回**：P3-1 G4 照抄 CI 原文（tests.yml L41，mypy 范围不含 tests/ → 170 不变）已改；P3-2 R-A06-1 补 RESP3/部署提示备注已改；P3-3 删未使用的 `import pytest` 已改；P3-4 基线读数为文档互证未实跑 → S0 实测为准（备忘）。

**一致性**：C-A06-1..7 覆盖全部决策（D-6/7/8 为零改动项无 C 项合理）；§4 与 DESIGN R-A06-1..4 同步；§9 两处 old_string 与 PROGRESS L245/L237 **逐字一致**（agent 亲自打开核对）；§6 低效排除表 8 条非空；T-R1 `-k a05` = 11 精确成立（8+2+1 构成清点）。

## 12. Step 7 验收清单记录（待填）
