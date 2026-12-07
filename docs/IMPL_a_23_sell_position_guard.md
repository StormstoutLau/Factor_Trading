# IMPL — A-23：卖出持仓校验（Step 5-6）

> **批次**：A-23（P2 现金账户卖出无持仓校验）
> **日期**：2026-12-07
> **上游**：[RESEARCH](RESEARCH_a_23_sell_position_guard.md)（Step 2 两轮复审 P1/P2 清零）/ [DESIGN](DESIGN_a_23_sell_position_guard.md)（Step 4 两轮复审 P1/P2 清零，见 §11）
> **下游**：[CHECKLIST](CHECKLIST_a_23_sell_position_guard.md)（Step 7 完成）
> **基线**：`3fa32f7`；全量 1819 passed + 1 skipped / collect 1820 / mypy 168·0 / black 356 / lint 3 kept / `uv lock --check` exit 0
> **状态**：Step 5-9 完成（复审见 §10；Step 9 读数见 §5/§7）；未提交。

---

## 1. 改动清单（C1-C4）

| ID | 文件 | 改动 | 类型 |
|---|---|---|---|
| **C1** | `live/gateway.py` | `submit` 步⑤ coid 生成后、步⑥ BUY reserve 前插入 SELL 持仓预检；超卖返回 `SubmitResult(False, REJECTED, reasons=("position_insufficient",))` + `AUDIT_ORDER rejected` | 修改 |
| **C2** | `live/ledger.py` | `apply_fill` SELL 分支（L130 `else:` 内）现金计算前插入硬守卫：`fill.quantity > held + _EPS` → `raise LedgerError` | 修改 |
| **C3** | `tests/test_a23_sell_position_guard.py` | 新增 10 例（T-A23-01..10），复用 P-053/P-054 夹具形态 | 新增 |
| **C4** | `CHANGELOG.md` / `docs/PROGRESS.md` | CHANGELOG `[Unreleased] → Changed` 一条；PROGRESS §3.x 工作记录 + §1.4.1 A-23 状态翻转（Step 9/10 完成后回填实测读数） | 修改 |

> **无新增依赖、无新增运行时模块、无配置变更**；生产代码净增约 27 行（gateway +21 / ledger +6），测试新增约 310 行。
> **不改**：`core/guard_pipeline.py`、`live/safety_gate.py`、`live/orders.py`、`live/channel.py`、`services/*`、`_apply_lot`、`replay/resume`。

---

## 2. 工程细节

### 2.1 技术栈与版本核验

| 组件 | 声明 / 用法 | 版本 | 验证方式 | 状态 |
|---|---|---|---|---|
| Python | 本地解释器 | 3.12.11（`.venv\Scripts\python.exe`） | `python --version` | ✅ E1 |
| pytest | 测试执行 | 仓内既有（dev extra） | `pytest --version` | ✅ E1 |
| black | 格式门禁 | 仓内既有；`line-length=100`（pyproject L104-106） | `black --check` | ✅ E1 |
| mypy | 类型门禁 | CI 目标**不含** `tests/`（tests.yml L46） | `grep tests.yml` | ✅ E1 |
| `_EPS` / `LedgerError` | 账本既有符号 | `live/ledger.py` L14 / L17 | 读码 | ✅ E3 |
| 新增三方依赖 | — | **无** | — | N/A |

> 本批不新增依赖，无版本存在性风险；`LedgerError` 与 `_EPS` 均为同模块既有符号，`PositionLot` 已在该模块定义（L21-26），无需新增 import。

### 2.2 文件结构（受影响面）

```
Factor_Trading_v3.0/
├── live/
│   ├── gateway.py                 # C1（L258 后插入 21 行）
│   └── ledger.py                  # C2（L130 else 分支 +6 行）
├── tests/
│   └── test_a23_sell_position_guard.py   # C3（新增，10 例）
├── CHANGELOG.md                   # C4
└── docs/PROGRESS.md               # C4
```

---

## 3. 文件级落码

### 3.1 `live/gateway.py` — SELL 预检（C1）

插入位置：L258 `request = replace(request, client_order_id=coid)` 之后、L259 `if request.side == "BUY":  # ⑥` 之前。

```python
        request = replace(request, client_order_id=coid)
        # A-23：现金账户卖出不得超过账本持仓（fail-closed；D15 无合法负持仓）
        if request.side == "SELL":
            held = {p.asset: p.quantity for p in self._ledger.snapshot().positions}.get(
                request.asset, 0.0
            )
            if request.quantity > held + 1e-9:
                self._audit(
                    EventType.AUDIT_ORDER,
                    coid,
                    "rejected",
                    reason="position_insufficient",
                    available=held,
                    requested=request.quantity,
                    ts=ts,
                )
                return SubmitResult(
                    False,
                    coid,
                    OrderState.REJECTED,
                    reasons=("position_insufficient",),
                )
        if request.side == "BUY":  # ⑥
```

要点（对应 DESIGN §4.1/§4.3）：

1. `SubmitResult` 为同文件 L61-67 定义；`EventType` 与 `OrderState` 已导入（L17 / L37-46），无需新增 import。
2. 判定源为 `self._ledger.snapshot().positions`（D2），**不读** `ctx.current_positions`。
3. 插入点位于 `_reserve_flow`（L268）与 `adapter.submit`（L285）之前 → 零发单、不耗 flow 槽；`coid` 已生成 → 审计可关联。
4. 不传 `decision`（风控已 allowed，执行层拒绝，D5 语义分离）。
5. 容差 `1e-9` 与 `_validate_args` L659 同款字面量；精确平仓放行（D6）。
6. black：按 L100 分行，保持上方骨架格式。

### 3.2 `live/ledger.py` — 硬不变量（C2）

将 L130-132：

```python
        else:
            cash += fill.quantity * fill.price  # 现金变动 = −amount（卖出 amount<0，F-I3）
            cash -= fill.fee
```

替换为：

```python
        else:
            held = self._positions.get(fill.asset, PositionLot(fill.asset, 0.0, 0.0)).quantity
            if fill.quantity > held + _EPS:
                raise LedgerError(
                    f"sell exceeds position {fill.asset}: "
                    f"hold {held:.6f} < sell {fill.quantity:.6f}"
                )
            cash += fill.quantity * fill.price  # 现金变动 = −amount（卖出 amount<0，F-I3）
            cash -= fill.fee
```

要点（对应 DESIGN §4.2）：

1. 位于 store append（L161-164）与内存更新（L166-174）之前 → 失败不落库、不改内存（C-A23-05）。
2. `_seen` 幂等检查在最前（L110-112）→ 重复 fill 返回 `False`，不触发守卫（C-A23-06）。
3. `PositionLot`（L21-26）与 `_EPS`（L14）同模块可用；`LedgerError`（L17）同模块。
4. 只影响 SELL 分支；BUY 预留/现金校验路径零改动。
5. black：`held` 行（12 空格缩进）实际约 94 字符，符合 L100；若 black 自动折行以格式化结果为准。

### 3.3 `tests/test_a23_sell_position_guard.py`（C3，新增）

```python
"""A-23 卖出持仓校验：gateway 预检 + ledger 硬不变量（10 例）。"""

from __future__ import annotations

import pytest

from core.circuit_breaker import CircuitConfig
from core.compliance import RateLimitConfig
from core.event_log import EventLog, EventType
from core.execution_policy import OrderIntent
from core.guard_pipeline import GuardContext, GuardPipeline
from core.safety import default_fault_policy
from live.adapters.mock import FakeTransport, Frame, MockChannelAdapter
from live.channel import FillReport
from live.gateway import TradingGateway
from live.ledger import Ledger, LedgerError
from live.ledger_store import SqliteLedgerStore
from live.orders import FillRecord, OrderRequest, OrderState
from live.safety_gate import SafetyGate
from live.safety_store import SafetyStateStore

DAY = 1_700_000_000.0


def _build(tmp_path):
    log = EventLog(log_path=tmp_path / "events.jsonl")
    gate = SafetyGate(
        event_log=log,
        store=SafetyStateStore(tmp_path / "state.json"),
        rate_config=RateLimitConfig(max_per_second=0, max_per_day=0),
        circuit_config=CircuitConfig(),
        fault_policy=default_fault_policy(),
        pipeline=GuardPipeline([]),
    )
    store = SqliteLedgerStore(tmp_path / "ledger.db")
    ledger = Ledger(initial_cash=100_000.0)
    ledger.attach_store(store)
    transport = FakeTransport()
    adapter = MockChannelAdapter(transport)
    gateway = TradingGateway(
        adapter=adapter,
        gate=gate,
        ledger=ledger,
        store=store,
        event_log=log,
        clock=lambda: DAY,
        rate_config=RateLimitConfig(max_per_second=0, max_per_day=0),
    )
    return gateway, ledger, store, transport, adapter, log


def _fill(key, side, quantity, price, *, fee=0.0, asset="AAA", coid="co1", ts=DAY):
    return FillRecord(
        fill_key=key,
        client_order_id=coid,
        asset=asset,
        side=side,
        quantity=quantity,
        price=price,
        fee=fee,
        ts=ts,
    )


def _seed_buy(ledger, qty=100.0, price=10.0):
    ledger.apply_fill(_fill("b1", "BUY", qty, price), ts=DAY)


def _sell_intent(qty):
    return OrderIntent(asset="AAA", asset_type="stock", target_quantity=0.0, current_quantity=qty)


def _sell_request(qty, price=11.0):
    return OrderRequest(
        asset="AAA",
        side="SELL",
        quantity=qty,
        asset_type="stock",
        price=price,
        order_type="limit",
        account_id="ACC",
        strategy_id="S1",
        signal_ts=DAY,
    )


def _sell_ctx(qty, price=11.0):
    return GuardContext(
        action="SELL",
        symbol="AAA",
        quantity=qty,
        price=price,
        order_value=qty * price,
        current_positions={"AAA": qty},
        current_weights={"AAA": 0.0},
        portfolio_value=100_000.0,
        cash=99_000.0,
    )


def _lot(ledger, asset="AAA"):
    return {p.asset: p for p in ledger.snapshot().positions}[asset]


def test_a23_ledger_rejects_oversell(tmp_path):
    _gateway, ledger, store, _transport, _adapter, _log = _build(tmp_path)
    _seed_buy(ledger)
    with pytest.raises(LedgerError, match="sell exceeds position"):
        ledger.apply_fill(_fill("s1", "SELL", 150.0, 11.0), ts=DAY + 1.0)
    assert _lot(ledger).quantity == 100.0
    assert ledger.cash == pytest.approx(99_000.0)
    assert len(ledger.entries()) == 1
    assert len(store.entries()) == 1
    # 同 key 重试为合法数量 → 成功，证明失败未写入 _seen/持仓/现金
    ledger.apply_fill(_fill("s1", "SELL", 100.0, 11.0), ts=DAY + 2.0)
    assert _lot(ledger).quantity == 0.0
    store.close()


def test_a23_ledger_exact_and_zero_position(tmp_path):
    _gateway, ledger, store, _transport, _adapter, _log = _build(tmp_path)
    _seed_buy(ledger)
    ledger.apply_fill(_fill("s1", "SELL", 100.0, 11.0), ts=DAY + 1.0)
    lot = _lot(ledger)
    assert lot.quantity == 0.0
    assert lot.avg_cost == 0.0
    assert lot.realized_pnl == pytest.approx(100.0)
    with pytest.raises(LedgerError, match="sell exceeds position"):
        ledger.apply_fill(_fill("s2", "SELL", 1.0, 11.0), ts=DAY + 2.0)
    store.close()


def test_a23_ledger_duplicate_fill_idempotent(tmp_path):
    _gateway, ledger, store, _transport, _adapter, _log = _build(tmp_path)
    _seed_buy(ledger)
    assert ledger.apply_fill(_fill("s1", "SELL", 100.0, 11.0), ts=DAY + 1.0) is True
    assert ledger.apply_fill(_fill("s1", "SELL", 100.0, 11.0), ts=DAY + 1.0) is False
    assert len(ledger.entries()) == 2
    store.close()


def test_a23_gateway_rejects_oversell(tmp_path):
    gateway, ledger, store, transport, _adapter, log = _build(tmp_path)
    _seed_buy(ledger)
    result = gateway.submit(
        _sell_intent(150.0),
        _sell_request(150.0),
        _sell_ctx(150.0),
        account_id="ACC",
        strategy_id="S1",
        ts=DAY + 1.0,
    )
    assert result.accepted is False
    assert result.state is OrderState.REJECTED
    assert result.reasons == ("position_insufficient",)
    assert transport.sent == []
    assert result.client_order_id not in gateway._orders
    assert store.load_orders() == []
    assert store.pending_outbox() == []
    assert len(store.entries()) == 1
    audits = [
        entry
        for entry in log.read(event_type=EventType.AUDIT_ORDER)
        if entry.payload.get("action") == "rejected"
    ]
    assert len(audits) == 1
    payload = audits[0].payload
    assert payload["reason"] == "position_insufficient"
    assert payload["available"] == pytest.approx(100.0)
    assert payload["requested"] == pytest.approx(150.0)
    assert _lot(ledger).quantity == 100.0
    store.close()


def test_a23_gateway_allows_exact_position(tmp_path):
    gateway, ledger, store, transport, _adapter, _log = _build(tmp_path)
    _seed_buy(ledger)
    result = gateway.submit(
        _sell_intent(100.0),
        _sell_request(100.0),
        _sell_ctx(100.0),
        account_id="ACC",
        strategy_id="S1",
        ts=DAY + 1.0,
    )
    assert result.accepted is True
    transport.frames.append(
        Frame(
            "fill",
            {
                "fill_key": "s1",
                "client_order_id": result.client_order_id,
                "asset": "AAA",
                "side": "SELL",
                "quantity": 100.0,
                "price": 11.0,
                "fee": 0.0,
                "ts": DAY + 2.0,
            },
        )
    )
    assert len(gateway.poll(ts=DAY + 2.0)) == 1
    assert _lot(ledger).quantity == 0.0
    assert ledger.cash == pytest.approx(100_100.0)
    store.close()


def test_a23_poll_oversell_fill_raises(tmp_path):
    gateway, ledger, store, transport, _adapter, _log = _build(tmp_path)
    _seed_buy(ledger)
    transport.frames.append(
        Frame(
            "fill",
            {
                "fill_key": "s1",
                "client_order_id": "co-broker",
                "asset": "AAA",
                "side": "SELL",
                "quantity": 150.0,
                "price": 11.0,
                "fee": 0.0,
                "ts": DAY + 1.0,
            },
        )
    )
    with pytest.raises(LedgerError, match="sell exceeds position"):
        gateway.poll(ts=DAY + 1.0)
    assert _lot(ledger).quantity == 100.0
    assert ledger.cash == pytest.approx(99_000.0)
    assert len(store.entries()) == 1
    store.close()


def test_a23_ingest_fills_oversell_raises(tmp_path):
    gateway, ledger, store, _transport, _adapter, _log = _build(tmp_path)
    _seed_buy(ledger)
    with pytest.raises(LedgerError, match="sell exceeds position"):
        gateway.ingest_fills(
            [
                FillReport(
                    fill_key="s1",
                    client_order_id="co-broker",
                    asset="AAA",
                    side="SELL",
                    quantity=150.0,
                    price=11.0,
                    fee=0.0,
                    ts=DAY + 1.0,
                )
            ]
        )
    assert _lot(ledger).quantity == 100.0
    assert len(store.entries()) == 1
    store.close()


def test_a23_ledger_partial_fills_accumulate(tmp_path):
    _gateway, ledger, store, _transport, _adapter, _log = _build(tmp_path)
    _seed_buy(ledger)
    ledger.apply_fill(_fill("s1", "SELL", 60.0, 11.0), ts=DAY + 1.0)
    assert _lot(ledger).quantity == 40.0
    with pytest.raises(LedgerError, match="sell exceeds position"):
        ledger.apply_fill(_fill("s2", "SELL", 50.0, 11.0), ts=DAY + 2.0)
    assert _lot(ledger).quantity == 40.0
    ledger.apply_fill(_fill("s3", "SELL", 40.0, 11.0), ts=DAY + 3.0)
    assert _lot(ledger).quantity == 0.0
    store.close()


def test_a23_gateway_zero_position_and_epsilon(tmp_path):
    gateway, ledger, store, transport, _adapter, _log = _build(tmp_path)
    result = gateway.submit(
        _sell_intent(1.0),
        _sell_request(1.0),
        _sell_ctx(1.0),
        account_id="ACC",
        strategy_id="S1",
        ts=DAY + 1.0,
    )
    assert result.accepted is False
    assert result.reasons == ("position_insufficient",)
    assert transport.sent == []
    _seed_buy(ledger)
    ledger.apply_fill(_fill("s1", "SELL", 100.0 + 1e-10, 11.0), ts=DAY + 2.0)
    lot = _lot(ledger)
    assert lot.quantity == 0.0
    assert lot.avg_cost == 0.0
    store.close()


def test_a23_start_replay_oversell_fails_closed(tmp_path):
    gateway, _ledger, store, _transport, adapter, _log = _build(tmp_path)
    adapter.query_trades = lambda *, day: [
        FillReport(
            fill_key="s1",
            client_order_id="co-broker",
            asset="AAA",
            side="SELL",
            quantity=150.0,
            price=11.0,
            fee=0.0,
            ts=DAY,
        )
    ]
    with pytest.raises(LedgerError, match="sell exceeds position"):
        gateway.start()
    assert store.entries() == []
    store.close()
```

要点：

1. `_sell_intent(qty)`：`target=0,current=qty` → `trade_quantity=-qty`、`action="SELL"`，通过 `_validate_args`（gateway L203/L650-668）。
2. `_sell_ctx` 的 `current_positions` 故意写成「声称值」；T-A23-04/09 证明判定源是 ledger（空/100）而非 ctx。
3. T-A23-10 `adapter.query_trades = lambda *, day: [...]` 为实例级替换，签名含 `day` 关键字（gateway L173 以 `day=day` 调用）。
4. 每个用例末尾 `store.close()`；断言失败时 pytest 仍会回收 tmp_path（沿用既有 live 测试惯例）。
5. 数值断言口径：期望值可由浮点精确表示处用 `==`（持仓 100.0/0.0/40.0、`avg_cost == 0.0`）；涉及价格×数量、realized、cash 的复合计算用 `pytest.approx`。

### 3.4 `CHANGELOG.md`（C4）

`[Unreleased] → ### Changed` 段首插入：

```markdown
- **A-23 卖出持仓校验（gateway 预检 + ledger 硬不变量）**: `TradingGateway.submit` 对 `SELL` 以 `ledger.snapshot()` 为权威持仓源预检，超卖返回 `SubmitResult(False, REJECTED, reasons=("position_insufficient",))` 并写 `audit.order` rejected（含 `available/requested`），不发单、不耗流控槽；`Ledger.apply_fill` 在 store append 前对 SELL 增加 `LedgerError` 硬守卫（覆盖 `poll` / `ingest_fills` / 启动回放），非法 fill 不落库。新增 `tests/test_a23_sell_position_guard.py` 10 例（TDD 红→绿）。门禁：collect 1830 / 全量 1829+1 / mypy 168·0 / black 357 / lint 3 kept。详见 [CHECKLIST_a_23](docs/CHECKLIST_a_23_sell_position_guard.md)
```

> 读数以 Step 9 实测为准回填，不预填通过。

### 3.5 `docs/PROGRESS.md`（C4）

- §1.4.1 表 A-23 行状态：`pending` → `done（A-23 2026-12-07，E2 探针 + TDD 红绿；<提交 sha> 待回填）`。
- §3.x 新增工作记录：Step 1 E2 探针读数、Step 9 红/绿两读数、门禁实测、复审结论。
- 提交 sha 与 CI run 在 Step 10/提交后回填（本 IMPL 不预填）。

---

## 4. 接口签名与回退点

| 接口 ID | 签名 / 形态 | 契约来源 | 回退点 |
|---|---|---|---|
| **I-1** | `TradingGateway.submit(...) -> SubmitResult`：SELL 超卖 → `accepted=False, state=OrderState.REJECTED, reasons=("position_insufficient",)` | DESIGN §4.1/§5 | 删除 C1 插入块（回到无预检态；仅紧急回退） |
| **I-2** | `Ledger.apply_fill(...) -> bool`：SELL 超卖 → `raise LedgerError`；失败不改 `cash/positions/entries/_seen` | DESIGN §4.2/§5 | 删除 C2 守卫 6 行 |
| **I-3** | 审计：`EventType.AUDIT_ORDER` + `action="rejected"` + `reason="position_insufficient"` + `available` + `requested` | DESIGN §4.3 | 随 I-1 回退 |
| **I-4** | 既有 API：`GuardContext` / `SafetyGate` / `FillReport` / `OrderRequest` 签名零改动 | DESIGN §5 | 不适用（零改动） |
| **I-5** | 测试：新增 `tests/test_a23_sell_position_guard.py` 10 例，不改既有测试文件 | DESIGN §3 D7 / §8 | 删除新文件 |

**回退顺序**：C1（gateway 预检）→ C2（ledger 守卫）→ C3（删测试文件）→ C4（文档）。无依赖变更、无数据迁移、无持久化格式变化；已落库分录不受影响。

---

## 5. 实施顺序（S0-S6，TDD 红→绿）

| 步骤 | 动作 | 验证 / 读数（Step 9 实测，禁止预填） |
|---|---|---|
| **S0** | 基线确认：`git status --short` 仅 4 份文档；`pytest --collect-only -q` = 1820；目标测试文件不存在 | **4 份文档**（RESEARCH/DESIGN/IMPL/CHECKLIST）；**1820 collected**（42.47s）；目标文件不存在 ✅ |
| **S1（红）** | 只落 C3 测试文件（生产代码不动）→ `pytest tests/test_a23_sell_position_guard.py -q` | **8 failed / 2 passed**（1.02s）；失败原文：T-A23-01/02/06/07/08/10 `DID NOT RAISE`，T-A23-04/09 `assert True is False`；T-A23-03/05 通过 ✅ |
| **S2（ledger 绿）** | 落 C2 → `pytest tests/test_a23_sell_position_guard.py -q` | **8 passed / 2 failed**（1.04s）；仅 T-A23-04/09 因缺 C1 预检红 ✅ |
| **S3（gateway 绿）** | 落 C1 → 目标文件 **10/10 passed** | **10 passed**（0.88s）✅ |
| **S4（全量门禁）** | 全量 pytest / mypy / black / lint-imports / `uv lock --check` / 子集 | **1829 passed + 1 skipped**（427.68s）/ collect **1830** / mypy **168·0** / black **357** / lint **3 kept** / lock exit 0 / 子集 **11/38/8/25/80** / p053+p054 **26 passed** / P-015 **28+1** exit 0 ✅ |
| **S5（文档）** | C4：CHANGELOG + PROGRESS（状态、E2 读数、红绿读数、门禁、复审） | CHANGELOG A-23 一条 + PROGRESS §1.4.1 行 + §3.150 已落盘，读数与实测一致 ✅ |
| **S6（收尾）** | `git status --short` 核对仅预期文件；记录最终 diff 规模 | **4 修改 + 5 新增**（修改 CHANGELOG/PROGRESS/gateway/ledger，+43/−1；新增 4 文档 + 测试文件）；无构建残留 ✅ |

> **TDD 纪律**：S1 的红读数必须在生产代码未改前真实采集；S2/S3 的绿读数逐级记录；不得以后续全量结果替代目标文件的红/绿两读数。

---

## 6. 低效排除

| 潜在低效 | 排除措施 |
|---|---|
| `submit` 每次 SELL 都排序全持仓 | `snapshot()` 为既有 API（排序在 `LedgerSnapshot` 构造内，O(n log n)，持仓规模小）；不为单标的查询新增账本方法，避免扩大 API 面 |
| ledger 守卫重复实现持仓查找 | 直接复用内存 `self._positions`（O(1)），不调用 `snapshot()`/store |
| 预检重复风控检查 | 只做持仓比较；kill/circuit/rate/Guard 仍由 `pre_trade_check` 单点负责 |
| 新增异常类型 | 复用 `LedgerError`，不新增异常/错误码体系 |
| 测试重复搭网关夹具 | 单文件一个 `_build` + 6 个 helper（`_fill`/`_seed_buy`/`_sell_intent`/`_sell_request`/`_sell_ctx`/`_lot`），10 例复用；不复制 P-053 测试文件 |
| 文档/测试重复锁同一行为 | 10 例按层分工（ledger 4 例：01/02/03/08；gateway 5 例：04/05/06/07/09；启动回放 1 例：10），无重复断言 |
| 全量测试与目标测试并发 | 顺序执行（历史教训：并发触发 MemoryError） |

---

## 7. 预期门禁（Step 9 目标值）

| 门禁 | 预期 | 实测（Step 9） |
|---|---|---|
| 目标测试文件 | **10 passed** | **10 passed**（0.88s） |
| 全量 pytest（`MPLBACKEND=Agg`） | **1829 passed + 1 skipped** | **1829 passed + 1 skipped**（427.68s） |
| collect | **1830**（1820 + 10） | **1830 collected**（4.34s） |
| mypy（CI 同款目标） | **168 files, 0 errors** | **168 files, 0 errors** |
| black | **357 files**（356 + 1 新文件） | **357 files unchanged** |
| lint-imports | **3 kept / 0 broken** | **3 kept / 0 broken** |
| `uv lock --check` | exit 0（无依赖变更） | **exit 0**（Resolved 124 packages） |
| golden / HM / p060b / a05 子集 | **25 / 8 / 38 / 11** 不变 | **25 / 8 / 38 / 11**（golden 零 diff） |
| p053/p054 三文件 | S0 基线计数不变 | **26 passed** |
| NUMBA_DISABLE_JIT 子集 | **80 passed** 不变 | **80 passed** |
| P-015 复放 | 28 断言 + 1 豁免 不变 | **28 断言 0 失败 + 1 豁免**，exit 0 |

**行为变更声明**：

1. `submit(SELL)` 超卖由「接受并发单」变为「本地拒绝」——调用方（当前仅测试）可见 `accepted=False`。
2. `Ledger.apply_fill` 超卖 fill 由「静默产生负持仓」变为 `LedgerError`——`poll`/`ingest_fills`/`start` 回放路径 fail-closed（worker 进程终止；store 干净）。
3. 合法 SELL（持仓足额/精确平仓）行为不变；BUY/公司行为/现金调整零变化。
4. fresh-DB 且账本无持仓时的启动回放 SELL 会失败（DESIGN §4.4/U-A23-4 运维约束）。

---

## 8. 与 DESIGN 风险对照

| DESIGN 风险 | 本 IMPL 的实施级措施 |
|---|---|
| R-1 预检误杀合法卖出 | `1e-9` 容差 + T-A23-02/05/09 边界用例；公司行为以事发后快照判定 |
| R-2 启动回放误伤 | §3.5/§7 行为变更声明；T-A23-10 锁定「账本持仓不足 + SELL 回放」fail-closed |
| R-3 超卖 fill 导致 worker 退出 | 接受 D4=a；store-first 保证重启干净；`LedgerError` 消息含 asset/hold/sell 便于定位 |
| R-4 历史库负持仓分录 | 不改 `replay/resume`；修复后新分录不可再产生负持仓 |
| R-5 并发/陈旧快照 | 单写者前提（U-A23-6）；第二层 ledger 守卫兜底 |
| R-6 side 契约 | `_validate_args` 首行强制 `request.side == intent.action`（L203/L657）；预检逐字比较 `"SELL"` |
| R-7 格式/类型门禁 | 新增代码仅函数内分支；mypy 目标不含 tests；S4 全量复验 |

**新增实施风险**：`snapshot()` 在 SELL submit 时构建全持仓字典（持仓规模小，`O(n log n)` 排序，可接受）；本批不引入账本单标的查询 API，避免扩大接口面。

---

## 9. 未决与派生需求承接

沿用 DESIGN §10 的 U/O 清单（U-A23-1..6 / O-A23-1..5），本 IMPL 不新增未决项。实施级决策均已在 DESIGN 显式声明：D2（`ledger.snapshot()` 权威源）、D3（store append 前守卫）、D4（两入口传播）、D5（`coid` 后/BUY reserve 前 + `position_insufficient`）、D6（`1e-9`/`_EPS` 边界）、D7（独立测试文件）。

**派生需求**：**DR-1** DESIGN §8 T-A23-08 红态读数修正——原写「SELL 50 落成 qty=-10，最终 qty=-50」，实际 `pytest.raises` 未抛错即中止，SELL 40 不执行，红态停在 qty=-10；已同步修正 DESIGN §8（Step 6 第一轮 P3 连带）。**DR-2** PROGRESS §1.4.1 A-23 行状态形态与 §3.5 声明偏离——§3.5 原声明翻转形态为 `done（…<提交 sha> 待回填）`，实际落盘为 `in_progress（Step 9 TDD 红→绿完成，待 Step 10 提交）`：未提交态下 `in_progress` 更准确（done 须以提交 + CI 为凭），提交收口时再翻转 `done` 并回填 sha/CI run（Step 10 提交前复审 P3-1 处置）。其余无。若实施再现偏差，登记于 CHECKLIST §11 并单独验收，不静默吸收。

---

## 10. Step 6 复审记录

**第一轮（2026-12-07，独立 agent，未参与写作，只读复审）**：**PASS-WITH-COMMENTS**——0 P1 / 1 P2 / 11 P3。核验结论：HEAD `3fa32f7`；§3.1/§3.2 插入点、行号、缩进与符号可用性逐条吻合；10 例逐例推演可执行；S1=8/2、S2=8/2、S3=10/10、S4 算术自洽；black 26.10.1 对落码骨架与测试全文试排无 diff；无幻觉 API。

| 级别 | 发现 | 处置 |
|---|---|---|
| P2-1 | `PositionLot` 行范围写 L21-25，实际到 L26 | 已改两处为 L21-26 |
| P3-1 | 行数读数矛盾：gateway 实为 +21（非 16）、ledger +6（非 7）、合计约 +27（非 17）；I-2 守卫 6 行（非 4）；测试约 310 行（非 230） | 已全部按实测修正（§1/§2.2/§4-I-2） |
| P3-2 | `held` 行实际约 94 字符（非 99） | 已改 |
| P3-3 | 「所有浮点断言用 approx」与代码不符（多处精确 `==`） | 已改为：可精确表示处 `==`，复合计算用 `approx` |
| P3-4 | §6 helper 数量写 4，实际 6 | 已改并列名 |
| P3-5 | §6 分层计数写反（实际 ledger 4 / gateway 5 / 启动 1） | 已改 |
| P3-6 | S1 要求记录「qty=-50」为失败断言原文，实际应为 `DID NOT RAISE` | 已改 S1 描述 |
| P3-7 | DESIGN §8 T-A23-08 红态「最终 qty=-50」不可观察（raises 未抛即中止） | 已修正 DESIGN §8，并登记 DR-1 |
| P3-8 | S2 称「T-A23-04/09 的 gateway 零持仓段」，04 实为超卖段 | 已改为「04 超卖拒绝 / 09 零持仓拒绝」 |
| P3-9 | §9「不新增未决项」与 §8「登记观察」矛盾 | 已删「登记观察」，改为「本批不引入单标的查询 API」 |
| P3-10 | CHANGELOG 链接缺 `docs/` 前缀 | 已改 `docs/CHECKLIST_a_23_sell_position_guard.md` |
| P3-11 | 「SubmitResult 已在顶部导入」不准确（同文件定义）；§2.1 `_EPS/LedgerError` 行号顺序相反 | 已改：SubmitResult 同文件 L61-67；`_EPS` L14 / `LedgerError` L17 |

**第二轮（2026-12-07，同一 agent resume 复核）**：**PASS-WITH-COMMENTS**——0 P1 / 1 P2 / 1 P3。12 条中 10 条判定落回；2 条残留（§2.1 漏改 `PositionLot` 行号且 §10 记录称「已改两处」失准；DESIGN §8 S2 仍残留旧表述）。残留均为同步遗漏，已处置：

| 级别 | 发现 | 处置 |
|---|---|---|
| P2-2 | §2.1 L39 仍写 `PositionLot`（L21-25），与 §3.2 的 L21-26 不一致；§10 P2-1 记录「已改两处」夸大 | 已改 §2.1 为 L21-26，两处一致，记录成立 |
| P3-12 | DESIGN §8 S2 仍写「T-A23-04/09 的 gateway 零持仓段仍红」（04 实为超卖拒绝） | 已同步为「T-A23-04（超卖拒绝）/09（零持仓拒绝）」 |

**Step 6 闭环：两轮复审 P1/P2 清零（第二轮 2 项残留修正后），可进 Step 7（CHECKLIST）。**

