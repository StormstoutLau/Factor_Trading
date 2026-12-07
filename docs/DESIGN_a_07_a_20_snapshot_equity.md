# DESIGN — A-07 + A-20：只读快照权益估值与公司行为（Step 3-4）

> **批次**：A-07 + A-20（P2，合批；终审 §6 整改顺序第 5 位）
> **日期**：2026-12-07
> **上游**：[RESEARCH](RESEARCH_a_07_a_20_snapshot_equity.md)（Step 2 两轮异构复审：PASS-WITH-COMMENTS → PASS，P1/P2 清零）
> **下游**：[IMPL](IMPL_a_07_a_20_snapshot_equity.md)（Step 5-6，已创建）← 本文件
> **基线**：`3263de3`；collect 1830 / 全量 1829+1 / mypy 168·0 / black 357 / lint 3 kept / uv lock exit 0
> **状态**：Step 3-4 完成（复审见 §11）；未写业务代码、未提交。

---

## 1. 目标与非目标

### 1.1 目标

1. **A-07 权益估值**：WS `snapshot` 与 REST `/api/snapshot`、`/api/account`、`/api/positions` 的账户视图统一为
   `market_value = Σ(qty×last)`、`equity = cash + market_value`，并以 `equity_estimate` 作为 `equity` 的兼容别名；
   缺价时给出 `pricing_degraded=true` 与 `missing_prices`，不得把「有持仓但无价」伪装成正常。
2. **A-07 最新价真值源**：`ConnectionHub` 增最新价缓存（`broadcast_market` 更新、`latest_ticks()` 只读复制）；
   WS `/ws/orders` 从 `market_hub.latest_ticks()` 注入，REST `_snapshot` 从 `app.state.market_hub` 注入。
3. **A-20 公司行为**：只读快照持仓聚合从「仅 `kind=="fill"`」改为 `kind ∈ {"fill","corporate_action"}`，
   与 `LedgerSnapshot.positions` 一致；现金重建口径不变（E2 L3 已证现金正确）。
4. **双路径单源**：新增 services 层纯函数 `build_account_view`，WS 与 REST 共用，消除两份重复重建（A-20 的共同根因）。
5. **回归保护**：新增 `tests/test_a07_a20_snapshot_equity.py` 10 例（TDD 红→绿），覆盖估值正例/缺价边界/拆分/送转/现金分红/混合分录等价性。
6. **契约同步**：`SnapshotDTO` 增 `market` 字段；`/api/snapshot` 与 WS 快照同 DTO；DESIGN_p054 L398-400/L423/L427 的口径回写由 Step 9 执行（D9）。

### 1.2 非目标

- `reserved_cash` 持久化（U-A07-1）；行情陈旧阈值/价格质量分级（U-A07-2）；symbol 映射模糊匹配（U-A07-3）；
  部分缺价时 `equity` 的替代口径（U-A07-4）；`pricing_as_of`（U-A07-5）。
- `market` 映射补帧级 `tick_seq`（O-A07-2）；每持仓 `last`/`market_value` 字段（O-A07-1）；
  `/api/account` 与 WS 的运行时一致性校验（O-A07-3）。
- 反向拆分（`adjust_position` 对 `share_ratio<=0` 为 no-op，当前不可表达；O-A20-1 登记）。
- 不改 `live/ledger.py`、`live/ledger_store.py`、`live/gateway.py`；不改 `GuardContext`/`SafetyGate`/订单路径；
  不新增依赖、不改 import-linter 契约。
- 期货/融券负持仓语义（A-23 已限定现金账户，本批只读快照同样不涉及）；`recovery_state` 语义本身不改
  （顶层 `degraded` 保持恢复态含义，D3/§4.5）。

---

## 2. 依据与职责边界

| 依据 | 用途 |
|---|---|
| [RESEARCH §2](RESEARCH_a_07_a_20_snapshot_equity.md) C-A07-01..08 / C-A20-01..06 | 双份重建、无 latest 缓存、C3 禁直接导入 `live.ledger`、CA 分录事实 |
| [RESEARCH §3](RESEARCH_a_07_a_20_snapshot_equity.md) L1/L2/L3/W1/W2/A1/A2/A3/M1 | E2 全链实证（拆分 200 vs 100、equity 99000 vs 101400、现金分红 99050） |
| [RESEARCH §4](RESEARCH_a_07_a_20_snapshot_equity.md) R1-R4 | 权益=现金+市值（Alpaca/IBKR）、拆股改变股数（SEC/上交所） |
| [RESEARCH §5/§6](RESEARCH_a_07_a_20_snapshot_equity.md) M-A / D1-D9 | 方案与裁决输入 |
| [终审 §2](REVIEW_framework_audit_final_2026-12-04.md#L45-L58) / [复核 §2-§3](REVIEW_framework_audit_recheck_2026-12-04.md#L111-L229) | 审计口径：现金正确、权益缺市值；快照只统计 fill |
| [DESIGN_p054 L398-400/L423/L427](DESIGN_p054_service_layer.md#L398-L430) | 上游契约：`market` 映射、`/api/snapshot` 同 DTO、`/api/account` 口径 |

**职责边界**：只改 `services/ws_hub.py`、`services/api.py`、`services/ws_routes.py`、`services/contracts.py`
（`SnapshotDTO` 增字段），新增 `services/account_snapshot.py`；测试新增一个文件；文档三处（CHANGELOG / PROGRESS / DESIGN_p054）。
**不改** `live/` 任何文件、`core/`、`services/config.py`、`services/bus.py`、`services/auth.py`、`services/runtime.py`。

---

## 3. 决策（D1-D9）

| ID | 决策 | 采纳 | 被拒绝替代方案 + 理由 + 代价 |
|---|---|---|---|
| **D1** | 修复路线 | **M-A**：services 层共享只读投影 `build_account_view` + `ConnectionHub` latest 缓存 + 两处接线 | ① **M-B 两处字面量补丁**：A-20 之所以同时命中 WS/REST，正是双份重建并存；补丁不消除漂移根因（下一个分录 kind/费用口径仍会两边忘改）→ 拒绝；代价=最小 diff，但留下结构性风险<br>② **M-C 直接复用 `Ledger.replay`**：C3（pyproject L123-136）禁止 `services.api/ws_hub/ws_routes` 直接导入 `live.ledger`，本批不弱化门禁；若强行需另立 ADR + 改 import-linter → 拒绝；代价=保留一份投影语义，需等价性测试对齐<br>③ **M-D 客户端自算**：`market` 当前为空、WS/REST 双客户端重复实现、契约字段无法自动修正 → 拒绝。**采纳代价**=新增一个纯函数模块 + Hub 缓存 + 两处接线 + 10 例测试 |
| **D2** | 最新价真值源 | `ConnectionHub` 内 `_latest: dict[str, dict]`；`broadcast_market` 先 `normalize_tick` 更新缓存，再走 pause/推送；`latest_ticks()` 返回副本。WS 用 `market_hub.latest_ticks()` 显式注入；REST 读 `app.state.market_hub` | ① 每次快照从 Redis `GET` 行情：无键约定、引入外部依赖、快照线程阻塞 → 拒绝；② market gateway 单独持久化最新价：新增写路径/生命周期/清理，收益为负 → 拒绝；③ 让 orders_hub 自己接收行情：需把 `p050:market` 订阅同时挂到 orders_hub，重复消费且语义混乱 → 拒绝。代价=Hub 增 ~20 行缓存逻辑 |
| **D3** | 缺价语义 | `account.pricing_degraded: bool` + `account.missing_prices: list[str]`；顶层 `degraded` **保持** `recovery_state=="degraded_positions"` 语义不变；**采纳代价**=新增两个账户字段（增量兼容），客户端需同时检查两个降级标记 | ① 复用顶层 `degraded`：与恢复态混义，客户端无法区分「账本恢复不完整」与「行情缺价」→ 拒绝；② `equity` 返回 `None`：破坏数值型消费方与 JSON schema → 拒绝；③ 缺价按 `avg_cost` 回退：混合成本/市值口径、掩盖缺价 → 拒绝 |
| **D4** | `equity_estimate` 口径 | **市值权益**：`equity = cash + market_value`；`equity_estimate` 与 `equity` 同值（兼容别名）；新增 `market_value`；DESIGN_p054 L427「成本口径，非市值」按此回写 | ① 保持 `equity_estimate=cash` 只加新字段：审计缺陷仍在（旧字段继续误导）→ 拒绝；② 改成本口径 `cash + Σ(qty×avg_cost)`：与审计/外部权益定义（R1/R4）不符，且需重建 avg_cost → 拒绝；③ 新增 `cost_basis_equity` 并行字段：无消费方、增加认知负担 → 拒绝。代价=`equity_estimate` 语义变更（仓内零读取点，契约外部消费方需 CHANGELOG 告知） |
| **D5** | `market` 映射 | `{asset: {"last": float, "ts": float}}`，**仅持仓标的且价格有效**；WS 与 REST `/api/snapshot` 同含该字段；`tick_seq` 不写入（tick 载荷无此键）；**采纳代价**=快照只覆盖持仓标的，全市场行情仍需 `/ws/market` | ① 全市场最新价全量下发：快照体积随订阅符号增长、与 `/ws/market` 职责重叠 → 拒绝；② 扩 tick 协议补 `tick_seq`：改 market_gateway/subscriber + 既有断言，本批膨胀 → 拒绝，登记 O-A07-2；③ 不实现 `market`：与 DESIGN_p054 L398-400 契约冲突 → 拒绝 |
| **D6** | pause 与缓存 | 缓存更新在 `if self.paused: return 0` **之前**：pause 只停推送，不停估值数据摄入；**采纳代价**=缓存写入先于暂停分支，需保持 `latest_ticks()` 复制语义 | ① 缓存更新在 pause 之后：暂停期间估值冻结在旧价，恢复推送后权益跳变 → 拒绝；② 暂停时清空缓存：权益退化为缺价 → 拒绝 |
| **D7** | A-20 分录白名单 | `_POSITION_KINDS = frozenset({"fill","corporate_action"})`；`cash_adjust.quantity` 恒 0 无需特殊分支；`fee` 只影响现金；**采纳代价**=新分录 kind 需显式加入白名单（当前仅四种 kind） | ① 聚合所有非 fee 分录的 `quantity`：未来新增 kind（如期权行权）可能被误计 → 拒绝；② 按 `amount != 0` 判断：与股数变动无关 → 拒绝 |
| **D8** | 共享投影位置 | **新增 `services/account_snapshot.py`**（仅 stdlib：`math`/`dataclasses`/`collections.abc`/`typing`）；`services/contracts.py` 只保留 DTO/Protocol/错误码；**采纳代价**=新增一个 services 模块（mypy/black +1 文件），需维护 `LedgerEntryLike` 结构契约 | ① 放进 `services/contracts.py`：该模块定位「纯契约」，投影逻辑会破坏职责边界 → 拒绝；② 新建 `live/` 模块由 services 导入：C3 语义上把读投影放交易层，且需评估新增 public surface → 拒绝（本批不扩 live 层）；③ 放 `services/ws_hub.py`：REST 复用需跨模块私有导入 → 拒绝。**类型约束**：`LedgerEntryLike` 用本地 Protocol/duck-typing，禁止 `import live.ledger`（含 `TYPE_CHECKING`）。**门禁边界**：C3 source_modules（pyproject.toml L129-135）不含 `services.account_snapshot`，C1 分层允许 services→live——新模块禁令**无机械防线**（arch-check 不覆盖），为约定 + 评审把关（R-11） |
| **D9** | 文档与契约同步 | CHANGELOG 一条（读路径权益/市值/公司行为，行为变更）；PROGRESS §3.x + §1.4.1 状态；DESIGN_p054 L398-400（market 示例去 `tick_seq`）、L423（同 DTO 含 market）、L427（市值口径 + `reserved_cash` 边界）；**不新开 ADR**（属 P-054 既有契约的实现修正，非新架构选择）；**采纳代价**=三处文档同批回写，DESIGN_p054 契约措辞变更 | ① 新开 ADR：决策无跨模块/不可逆影响，ADR 编号膨胀 → 拒绝；② 只改 CHANGELOG 不改 DESIGN_p054：契约文档继续自相矛盾 → 拒绝 |

> **编号映射（对 RESEARCH §6）**：D1-D9 同号同义；RESEARCH D4 的「a + 新增字段」在本设计落为「`equity_estimate` = `equity` 兼容别名 + 新增 `market_value`/`equity`」。两处显式语义增量：D5 收紧至「仅持仓标的且价格有效」（RESEARCH D5 无此限制，登记为新增 O-A20-2）；O-A20-1 舍弃 RESEARCH 中「零持仓公司行为」半句（白名单聚合下零持仓分录两侧均 no-op，行为无影响，仅保留反向拆分）。

---

## 4. 实施细节

### 4.1 共享投影 `services/account_snapshot.py`（新增）

```python
"""只读账户投影：ledger entries + 最新行情 → 快照账户视图（A-07/A-20）。"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Protocol

_EPS = 1e-12
_POSITION_KINDS = frozenset({"fill", "corporate_action"})


class LedgerEntryLike(Protocol):
    kind: str
    asset: str
    quantity: float
    amount: float
    fee: float
    ts: float


@dataclass(frozen=True)
class AccountView:
    cash: float
    positions: tuple[dict, ...]
    market: dict[str, dict[str, float]]
    market_value: float
    equity: float
    pricing_degraded: bool
    missing_prices: tuple[str, ...]
    as_of: float


def normalize_tick(tick: Mapping[str, object]) -> tuple[str, dict[str, float]] | None:
    """合法 tick → (symbol, {"last","ts"})；symbol 空 / last 非有限正数 → None。"""
    symbol = tick.get("symbol")
    last = _positive_float(tick.get("last"))
    if not isinstance(symbol, str) or not symbol or last is None:
        return None
    ts = _finite_float(tick.get("ts"))
    return symbol, {"last": last, "ts": 0.0 if ts is None else ts}


def build_account_view(
    entries: Iterable[LedgerEntryLike],
    *,
    initial_cash: float,
    latest_ticks: Mapping[str, Mapping[str, object]] | None = None,
) -> AccountView:
    cash = float(initial_cash)
    as_of = 0.0
    lots: dict[str, float] = {}
    for entry in entries:
        cash -= entry.amount + entry.fee
        as_of = max(as_of, float(entry.ts))
        if entry.kind in _POSITION_KINDS:
            lots[entry.asset] = lots.get(entry.asset, 0.0) + entry.quantity

    positions: list[dict] = []
    market: dict[str, dict[str, float]] = {}
    market_value = 0.0
    missing: list[str] = []
    ticks = latest_ticks or {}
    for asset, qty in sorted(lots.items()):
        if abs(qty) <= _EPS:
            continue
        positions.append({"asset": asset, "quantity": qty})
        tick = ticks.get(asset)
        last = _positive_float(tick.get("last")) if isinstance(tick, Mapping) else None
        if last is None:
            missing.append(asset)
            continue
        ts = _finite_float(tick.get("ts")) if isinstance(tick, Mapping) else None
        market[asset] = {"last": last, "ts": 0.0 if ts is None else ts}
        market_value += qty * last

    return AccountView(
        cash=cash,
        positions=tuple(positions),
        market=market,
        market_value=market_value,
        equity=cash + market_value,
        pricing_degraded=bool(missing),
        missing_prices=tuple(missing),
        as_of=as_of,
    )


def _positive_float(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number) or number <= 0.0:
        return None
    return number


def _finite_float(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None
```

要点：

1. **现金口径不变**：`cash -= entry.amount + entry.fee` 对 fill/fee/corporate_action/cash_adjust 与现状逐位一致（E2 L1/L3）。
2. **A-20 单点修复**：`_POSITION_KINDS` 白名单聚合 `fill` 与 `corporate_action`；`cash_adjust.quantity=0` 不参与、`fee.quantity=0` 不参与。
3. **缺价降级**：`last` 非有限正数（含 0/负/NaN/inf/bool）→ 不计市值、列入 `missing_prices`；`pricing_degraded = bool(missing)`。
4. **零持仓过滤**：`abs(qty) <= 1e-12` 不输出（沿用现状阈值）。
5. **类型边界**：`LedgerEntryLike` 为本地 Protocol；不导入 `live.ledger`，mypy 以结构类型检查。
6. **纯函数**：无 I/O、无全局状态、无依赖；WS 线程与 REST 同步路径均可安全调用。

### 4.2 `ConnectionHub` 最新价缓存（`services/ws_hub.py`）

- 新增构造态：`self._latest: dict[str, dict[str, float]] = {}`。
- 新增方法：

```python
    def latest_ticks(self) -> dict[str, dict[str, float]]:
        """最新价只读副本（跨线程安全：复制后不再引用内部 dict）。"""
        return {symbol: dict(tick) for symbol, tick in self._latest.items()}

    def _remember(self, tick: dict) -> None:
        normalized = normalize_tick(tick)
        if normalized is not None:
            symbol, payload = normalized
            self._latest[symbol] = payload
```

- `broadcast_market` 首行改为 `self._remember(tick)`，**随后**才 `if self.paused: return 0`（D6）；其余推送/合并/丢旧逻辑零改动。
- `snapshot` 签名扩展：

```python
    def snapshot(
        self,
        store,
        *,
        limit: int = 200,
        recovery_state: str | None = None,
        latest_ticks: Mapping[str, Mapping[str, object]] | None = None,
    ) -> dict:
        ...
        ticks = self.latest_ticks() if latest_ticks is None else latest_ticks
        view = build_account_view(snap.entries, initial_cash=initial, latest_ticks=ticks)
        ...
        return {
            "type": "snapshot",
            "seq": snap.seq,
            "recovery_state": state,
            "degraded": state == "degraded_positions",
            "orders": orders,
            "positions": list(view.positions),
            "account": {
                "cash": view.cash,
                "reserved_cash": 0.0,
                "market_value": view.market_value,
                "equity": view.equity,
                "equity_estimate": view.equity,
                "pricing_degraded": view.pricing_degraded,
                "missing_prices": list(view.missing_prices),
                "as_of": view.as_of,
            },
            "market": dict(view.market),
        }
```

- `snapshot_and_stream` 增 `latest_ticks` 关键字参数并透传（默认 `None` → 使用本 hub 缓存；WS 路由显式传 `market_hub` 缓存）。
- `_remember` 只接受合法 tick：`normalize_tick` 返回 `None` 时保留上一条有效价，避免坏 tick（last=0/NaN）污染估值。

### 4.3 REST `_snapshot` 与 `SnapshotDTO`（`services/api.py` / `services/contracts.py`）

- `SnapshotDTO` 增字段（追加在末尾，带默认值，兼容既有位置参数）；**contracts.py 导入行同步**：现仅 `from dataclasses import dataclass`（L5），须增 `field`：

```python
@dataclass(frozen=True)
class SnapshotDTO:
    seq: int
    orders: tuple[dict, ...]
    positions: tuple[dict, ...]
    account: dict
    recovery_state: str
    degraded: bool = False
    market: dict = field(default_factory=dict)
```

- `_snapshot`：

```python
        market_hub = app.state.market_hub
        ticks = market_hub.latest_ticks() if market_hub is not None else {}
        view = build_account_view(snap.entries, initial_cash=initial, latest_ticks=ticks)
        return SnapshotDTO(
            seq=snap.seq,
            orders=orders_to_dicts(snap.orders),
            positions=view.positions,
            account={
                "cash": view.cash,
                "reserved_cash": 0.0,
                "market_value": view.market_value,
                "equity": view.equity,
                "equity_estimate": view.equity,
                "pricing_degraded": view.pricing_degraded,
                "missing_prices": list(view.missing_prices),
                "as_of": view.as_of,
            },
            recovery_state=(store.get_meta("recovery_state") or "incomplete"),
            degraded=(store.get_meta("recovery_state") == "degraded_positions"),
            market=dict(view.market),
        )
```

- `/api/snapshot` 返回增 `"market": snap.market`；`/api/account` 继续代理 `_snapshot` 自动获得新账户字段；`/api/positions` 同样代理 `_snapshot`，但响应仅含 `positions` 键——其变化为**持仓口径修正**（含 corporate_action），不暴露 account 字段。
- `store is None` 分支保持 `SnapshotDTO(0, (), (), {}, "incomplete")`（`market` 默认 `{}`）。

### 4.4 WS 路由注入（`services/ws_routes.py`）

`/ws/orders` 读取快照前取 `market_hub` 缓存并通过 `partial` 传入：

```python
            market_hub = app.state.market_hub
            latest_ticks = market_hub.latest_ticks() if market_hub is not None else {}
            snapshot, pending = await anyio.to_thread.run_sync(
                partial(
                    hub.snapshot_and_stream,
                    app.state.store,
                    conn,
                    limit=limit,
                    resume_last_seq=resume_last_seq,
                    latest_ticks=latest_ticks,
                )
            )
```

- 复制发生在事件循环线程、传入工作线程；快照构建期间缓存继续更新不影响本次读数（一致性快照语义）。
- `market_hub` 为 `None` 时传 `{}`，走缺价降级，不抛异常。

### 4.5 账户字段契约与语义

WS `/ws/orders` 快照与 REST `/api/snapshot` 的 `account` 统一为：

| 字段 | 类型 | 语义 |
|---|---|---|
| `cash` | float | `initial_cash − Σ(entry.amount + entry.fee)`；**总现金**（含未消耗预留，因 reserve 不写分录） |
| `reserved_cash` | float | 恒 `0.0`（只读进程无法重建写进程内存预留；U-A07-1 能力边界） |
| `market_value` | float | `Σ(qty×last)`，仅计有效价持仓；缺价标的不计 |
| `equity` | float | `cash + market_value`（规范字段） |
| `equity_estimate` | float | 与 `equity` 同值（兼容别名；D4 口径变更） |
| `pricing_degraded` | bool | 存在有效持仓但至少一个缺有效价 |
| `missing_prices` | list[str] | 缺价标的（按 asset 排序；与 `positions` 的过滤口径一致） |
| `as_of` | float | 分录最大 `ts`（沿用现状；无分录为 `0.0`） |

`market`（WS 与 REST `/api/snapshot` 同含）：

```json
{"AAA": {"last": 12.0, "ts": 2.5}}
```

- 仅含**持仓标的**且价格有效的最新 tick；全市场行情仍走 `/ws/market`。
- `tick_seq` 不写入（tick 载荷无此键；O-A07-2）。
- 顶层 `degraded` 继续表示 `recovery_state=="degraded_positions"`，与 `account.pricing_degraded` 正交，客户端应分别检查。
- **口径区分**：`LedgerSnapshot.equity` 为**成本口径**（`cash + reserved_cash + Σ(qty×avg_cost)`，供风控/账本）；快照 `equity` 为**市值口径**（`cash + Σ(qty×last)`）；二者不可互相替代，`equity_estimate` 也不是 `LedgerSnapshot.equity` 的别名。

### 4.6 边界语义

| 场景 | 行为 |
|---|---|
| 无持仓 + 无行情 | `positions=[]`、`market={}`、`market_value=0`、`equity=cash`、`pricing_degraded=false` |
| 有持仓 + 无行情 | `market={}`、`market_value=0`、`equity=cash`、`pricing_degraded=true`、`missing_prices=[...]` |
| 部分持仓缺价 | `market_value` 只计有价标的；`equity` 为已知部分；`missing_prices` 列全缺价标的 |
| tick `last` 为 0/负/NaN/inf/bool | `normalize_tick` 拒绝入缓存；投影侧再次校验 → 视为缺价 |
| 拆分（share_ratio=1.0） | 持仓 100→200；现金不变；快照与账本一致 |
| 送股（share_ratio=0.5） | 持仓 100→150；现金不变 |
| 现金分红 | 现金 +`cash_per_share×qty`；持仓数量不变 |
| 配股（rights_issue） | 持仓 `qty×(1+ratio)`；现金不变（不自动扣款，U-P053-12） |
| 反向拆分（share_ratio<=0） | `adjust_position` 当前 no-op（O-A20-1）；本批不构造该分录 |
| `cash_adjust` / `fee` | 只影响现金，不产生持仓数量 |
| `qty=0` 的持仓 | 不输出、不参与市值/缺价判断 |
| `paused=true` | 不推送行情帧，但 latest 缓存继续更新（D6） |
| `store is None`（WS） | `ServiceError(NOT_READY)`（现状不变）；REST 返回空 DTO |
| `initial_cash` meta 缺失 | 基准 `0.0`（现状不变） |

---

## 5. 接口与契约

| 契约 | 内容 |
|---|---|
| `services.account_snapshot.build_account_view` | `(entries, *, initial_cash, latest_ticks=None) -> AccountView`；纯函数、无 I/O、仅 stdlib |
| `services.account_snapshot.normalize_tick` | `(tick: Mapping[str, object]) -> tuple[str, dict[str,float]] | None`；合法 tick 归一化 |
| `AccountView` | `cash/positions/market/market_value/equity/pricing_degraded/missing_prices/as_of`（§4.1） |
| `ConnectionHub.latest_ticks` | `() -> dict[str, dict[str, float]]`，副本 |
| `ConnectionHub.snapshot` | 新增 `latest_ticks` 关键字参数；返回帧结构 §4.2 |
| `ConnectionHub.snapshot_and_stream` | 新增 `latest_ticks` 关键字参数并透传 |
| `SnapshotDTO` | 新增 `market: dict = field(default_factory=dict)`（追加末尾，默认兼容） |
| REST `/api/snapshot` | 增 `market`；`account` 字段集 §4.5 |
| REST `/api/account` | 代理 `_snapshot`，account 字段集随 §4.5 增量 |
| REST `/api/positions` | 代理 `_snapshot`；响应仅含 `positions` 键，变化为持仓口径修正（A-20），不含 account 字段 |
| 既有 API | `Ledger`/`LedgerSnapshot`/`LedgerStore`/`gateway`/`GuardContext` 零改动 |

---

## 6. 数据流

```
行情: market_gateway ──publish p054:market──→ market_subscriber
                                                └─ market_hub.broadcast_market(tick)
                                                     ├─ normalize_tick → _latest（D6：pause 之前）
                                                     └─ 逐连接 market_q（推送/合并/丢旧，不变）

WS /ws/orders 连接:
  hub.register(conn)
    → latest_ticks = market_hub.latest_ticks()（副本）
    → to_thread(hub.snapshot_and_stream(store, conn, latest_ticks=...))
         → build_account_view(store.snapshot().entries, initial_cash, latest_ticks)
              ├─ cash = initial − Σ(amount+fee)
              ├─ lots += fill + corporate_action
              ├─ market_value = Σ(qty×last)
              ├─ equity = cash + market_value
              └─ missing_prices / pricing_degraded
         → snapshot 帧（account + positions + market）

REST /api/snapshot / /api/account / /api/positions:
  _snapshot()
    → ticks = app.state.market_hub.latest_ticks()（None → {}）
    → build_account_view(...)
    → SnapshotDTO(..., market=view.market)
```

---

## 7. 风险与缓解

| ID | 风险 | 概率 | 缓解 |
|---|---|---|---|
| R-1 | `equity_estimate` 语义变更（cash → equity）影响契约外部消费方 | 中 | 仓内零读取点（grep 仅两处生产点）；CHANGELOG 明示行为变更 + DESIGN_p054 L427 回写；`cash` 字段仍在，消费方可明确选择 |
| R-2 | 缺价时 `equity` 为部分和，消费方误读为完整权益 | 中 | `pricing_degraded=true` + `missing_prices` 显式标记；§4.5/§4.6 文档化；T-A07-02 锁定 |
| R-3 | 行情陈旧（last 有效但 ts 很旧）仍被计入 | 中 | 本批二元降级不做陈旧阈值；登记 U-A07-2；`market.ts` 供客户端自行判断 |
| R-4 | 持仓 symbol 与行情 symbol 命名不一致（`600000` vs `600000.SH`） | 中 | 不模糊匹配；缺价即降级并列 `missing_prices`（U-A07-3） |
| R-5 | 缓存与快照跨线程读写竞态 | 低 | `latest_ticks()` 返回深复制；快照拿到不可变视图；GIL 保护 dict 读写 |
| R-6 | A-20 未来再次漂移（新增第三种分录 kind） | 低 | 共享投影单源 + T-A20-05 与 `Ledger.replay` 等价性测试；白名单显式 |
| R-7 | 坏 tick（last=0/NaN）覆盖好价 | 低 | `normalize_tick` 拒绝非法值、保留上一条有效价；投影二次校验 |
| R-8 | 既有快照测试形状断言回归 | 低 | 新字段均为增量；G1 为键子集断言；J4 无持仓；Step 9 全量复验 |
| R-9 | 新增 services 模块触发 mypy/black 计数变化 | 确定 | 预期 mypy 168→169、black 357→359（新模块 + 新测试文件），Step 9 实测入档 |
| R-10 | `reserved_cash=0` 被误解为「无预留」 | 中 | §4.5 明确「cash 为总现金、reserved 不可重建」；U-A07-1 登记 |
| R-11 | 新模块 `services/account_snapshot.py` 误导入 `live.ledger`（C3 不覆盖新模块） | 低 | D8 类型约束为约定 + 评审把关（无机械防线）；IMPL/CODE_REVIEW 时人工核验 import 面；如需机械化另批扩 C3 source_modules |

---

## 8. 测试设计（`tests/test_a07_a20_snapshot_equity.py`，10 例）

**夹具**（本地 helper，不新增生产代码）：

- `_store(tmp_path)`：`SqliteLedgerStore(tmp_path/"ledger.db")` + `set_meta("recovery_state","complete")` + `set_meta("initial_cash","100000")`。
- `_ledger(store)`：`Ledger(store, initial_cash=100000.0)`。
- `_buy(ledger, *, quantity=100.0, price=10.0, fee=0.0)`：`ledger.apply_fill(FillRecord(..., side="BUY", ...), ts=1.0)`。
- `_corporate(ledger, action_type, **kwargs)`：`ledger.apply_corporate_action(CorporateAction(...), ts=...)`。
- `_latest(symbol="AAA", last=12.0, ts=2.5)`：返回 `{symbol: {"last": last, "ts": ts}}` 形态的 latest_ticks 映射。
- REST 夹具：`create_app(settings=None, store=store, orders_hub=ConnectionHub(), market_hub=market_hub)` + `TestClient`；WS 路由夹具复用 `test_p055_ws.py` 的 `ServiceSettings`/`FakeAsyncBus`/`InMemoryTicketStore` 形态（ticket `t1`）。
- **导入约束**：测试文件顶层不导入 `services.account_snapshot`（保证 S1 红态是断言失败而非 collection error）；仅 T-A20-05 在函数体内 `from services.account_snapshot import build_account_view`。
- **夹具简写说明**：上表 `CASH_DIVIDEND(cash_per_share=0.5)` / `SPLIT(share_ratio=1.0)` 为简写——`CorporateAction` 构造须补必填 `action_id`/`asset`/`ex_date`（corporate_actions.py L24-32）；`cash_adjust` 签名为 `(*, asset, delta, ref, ts)`（ledger.py L209-219），实现时按此补全。

| ID | 用例 | 断言 | S1 红态（Step 9 记录） |
|---|---|---|---|
| **T-A07-01** | WS 投影：BUY 100@10 + tick last=12 | `hub.snapshot(store, latest_ticks={"AAA":{"last":12,"ts":2.5}})` → `positions qty=100`；`market_value=1200`；`equity=100200`；`market={"AAA":{"last":12,"ts":2.5}}`；`pricing_degraded=false`；`equity_estimate==equity` | S1 首错 `TypeError`（现 `snapshot` 无 `latest_ticks` 形参，ws_hub.py L119）；S2 落 C1+C3 后通过 |
| **T-A07-02** | 缺价：BUY 100、无 tick；再推 last=0.0 | 快照 `market={}`、`market_value=0`、`equity=cash`、`pricing_degraded=true`、`missing_prices=["AAA"]`；顶层 `degraded=false`；last=0 不入缓存 | 无 `pricing_degraded`/`missing_prices` → `KeyError` |
| **T-A07-03** | REST 三端点 + market（BUY 100 → SPLIT 2:1） | `GET /api/snapshot`/`/api/account`/`/api/positions`：账户字段与 WS 同值；`snapshot["market"]` 含 AAA；持仓 200（A-20 的 REST 面；positions 响应仅持仓口径修正） | S1 首错 `AssertionError`（positions 100≠200 先于键缺失断言）；S3 后通过 |
| **T-A07-04** | WS 路由接线（BUY 100 → SPLIT 2:1） | `market_hub.broadcast_market(tick)` 后连 `/ws/orders`，首帧 snapshot 的 `account.market_value/equity` 非现金值、`market` 非空、持仓 200 | S1 首错 `AssertionError`（positions 100≠200）；S2 后转「路由未注入最新价 → `market_value=0`」断言失败；S3 后通过 |
| **T-A07-05** | pause 与缓存 | 注册连接；`set_paused(True)` 后 `broadcast_market(valid)` 返回 0、队列不增；`latest_ticks()` 已更新；`snapshot` 用新价 | 无 `latest_ticks` 方法 → `AttributeError` |
| **T-A20-01** | 拆分 2:1 | BUY 100 → SPLIT(share_ratio=1.0)：WS 快照 `qty=200`，与 `ledger.snapshot().positions` 相等；现金 99000 | 快照 `qty=100` |
| **T-A20-02** | 送股 0.5 | BUY 100 → STOCK_DIVIDEND(share_ratio=0.5)：快照 `qty=150` | 快照 `qty=100` |
| **T-A20-03** | 现金分红 | BUY 100 → CASH_DIVIDEND(cash_per_share=0.5)：快照 `cash=99050`、`positions qty=100`（**仅既有键**，不断言新字段，防回归锁） | **通过**（防回归锁） |
| **T-A20-04** | `cash_adjust` / `fee` | BUY 100(fee=5) → `cash_adjust(asset="AAA", delta=-100, ref="adj1", ts=3.0)`：快照 `qty=100`、`cash=98895`；无多计持仓 | **通过**（防回归锁） |
| **T-A20-05** | 混合分录等价性 | BUY 100(fee=5) → SPLIT → `cash_adjust(-100)`：`build_account_view` 的 `cash/positions` 与 `Ledger.replay(store.snapshot().entries, initial_cash=100000)` 逐项一致（cash 98895、qty 200） | `ImportError`（模块未创建） |

> 覆盖说明：反向拆分不单列（`adjust_position` 对 `share_ratio<=0` 为 no-op，当前不可表达，O-A20-1）；`market` 全市场符号与 `tick_seq` 不在本批（O-A20-2 / O-A07-2）；每持仓 `last`/`market_value` 字段不在本批（O-A07-1）。
>
> **T 编号映射（对 RESEARCH §7.2）**：T-A07-01/02/05、T-A20-01..05 与 RESEARCH 候选同号同义；**T-A07-03/04 为 Step 3 重定义**——RESEARCH 候选的「REST 三端点同值」落为本表 T-A07-03，RESEARCH 的「market_hub 未注入/空行情降级不抛异常」负例并入本表 T-A07-04 的 `market_hub=None → {}` 行为（DESIGN §4.4），**该降级行为无专测用例**，由 §4.4 实现声明 + Step 9 S2 红态（T-A07-04 走 orders_hub 空缓存不抛异常、走缺价路径）间接覆盖，显式登记为无专测行为声明。

**红→绿设计（Step 9 TDD）**：

- **S1 红**：先落测试文件 → `pytest tests/test_a07_a20_snapshot_equity.py -q`：预期 **8 failed / 2 passed**（T-A20-03/04 为防回归锁本就通过；T-A07-01/02/03/04/05、T-A20-01/02 断言失败，T-A20-05 `ImportError` 失败）。
- **S2 绿（投影 + Hub）**：落 §4.1/§4.2 → 预期 **8 passed / 2 failed**（T-A07-01/02/05、T-A20-01..05 绿；T-A07-03/04 因 REST/WS 路由未接线仍红）。
- **S3 绿（REST + WS 路由）**：落 §4.3/§4.4 → **10 passed**。
- **S4 全量门禁**：collect `1830 + 10 = 1840`；全量 `1829 + 10 = 1839 passed + 1 skipped`；mypy `168 → 169 files 0`（新 services 模块；tests 不在目标）；black `357 → 359`（新模块 + 新测试文件）；lint-imports **3 kept**、`uv lock --check` exit 0 不变；golden 25 / HM 8 / p060b 38 / a05 11 / NUMBA 80 / P-015 28+1 不变；p053/p054 子集现场读数不回归。

---

## 9. ADR-0010 三问

1. **放哪层？** Layer-1（services 读路径）：新增 `services/account_snapshot.py` 纯投影 + `ConnectionHub` 缓存；不新增外部服务、不新增依赖、不触碰 `live/` 交易层。
2. **激活条件？** 恒定激活：每次 WS 连接快照、每次 REST `/api/snapshot|/api/account|/api/positions`、每条行情 tick 各执行一次 O(entries+positions/symbols) 计算；无配置开关、无后台线程、无持久化。
3. **未激活副作用 = 0？** 结构上无「未激活」态；无持仓/无行情时仅返回零市值与空 market，推送/订单/账本路径零改动。缓存内存 O(行情符号数)，由既有市场订阅范围决定。

---

## 10. 未决与观察承接

| ID | 事项 | 本批处置 |
|---|---|---|
| U-A07-1 | `reserved_cash` 持久化 | 不实现；§4.5 明确 `cash` 为总现金、`reserved_cash=0` 为只读能力边界 |
| U-A07-2 | 行情陈旧阈值 | 不实现；二元缺价降级，`market.ts` 供客户端判断 |
| U-A07-3 | symbol 命名不一致 | 不模糊匹配；缺价列 `missing_prices` |
| U-A07-4 | 部分缺价时 `equity` 数值口径 | 定义为「已知有价部分之和」，`pricing_degraded` 标记；T-A07-02 锁定 |
| U-A07-5 | `pricing_as_of` | 不新增；`as_of` 语义不变 |
| O-A07-1 | 每持仓 `last`/`market_value` | 登记不实现 |
| O-A07-2 | `market` 缺 `tick_seq` | 登记不实现；DESIGN_p054 示例去 `tick_seq` |
| O-A07-3 | `/api/account` 与 WS 运行时一致性校验 | 共享投影 + T-A07-03 同值断言覆盖，不新增运行时校验 |
| O-A20-1 | 反向拆分（`share_ratio<=0` 当前 no-op） | 登记不实现；T-A20-05 不构造该形态 |
| O-A20-2 | `market` 是否应含全市场符号 | 本批仅持仓标的；登记观察 |

---

## 11. Step 4 复审记录

**第一轮（2026-12-08，独立 agent，未参与写作，只读复审，反证式核验）**：**PASS-WITH-COMMENTS**——0 P1 / 1 P2 / 7 P3。核验结论：D1-D9 与 RESEARCH 同号同义、范围未静默缩扩；`LedgerEntryLike` 结构子类型兼容（多余字段 entry_id/price/ref 不影响匹配，Protocol 非 runtime_checkable 运行时零风险）；现金/持仓/权益数学与 `Ledger.replay` 等价性复算全部通过（100200/99000/150/99050/98895）；S2/S3/S4 算术与门禁输入（mypy 目标含 services 不含 tests）成立；夹具签名可行性核对通过；R-1「零读取点」grep 复证；编号连续、交叉引用一致、§11 未预填。

| 级别 | 发现 | 处置 |
|---|---|---|
| P2-1 | S1 红态算术自相矛盾：T-A20-03 断言含 `market_value=0`，未落码时该键不存在必 KeyError，不可能「本就通过」 | 已改：T-A20-03 断言收窄为「`cash=99050`、`positions qty=100`（**仅既有键**，不断言新字段，防回归锁）」；S1 保持 **8 failed / 2 passed** |
| P3-1 | D8「arch-check 可拦」失实：C3 source_modules 不含 `services.account_snapshot`，C1 允许 services→live，新模块禁令无机械防线 | 已改：D8 补「门禁边界」（约定 + 评审把关）；§7 新增 R-11 风险行 |
| P3-2 | §8 覆盖说明「market 全市场」引用 O-A07-1 错位（应为 O-A20-2） | 已改：改为「（O-A20-2 / O-A07-2）」并补「每持仓字段（O-A07-1）」 |
| P3-3 | `SnapshotDTO` 增 `field(default_factory=dict)` 但 contracts.py 未导入 `field` | 已改：§4.3 补「导入行同步增 `field`」 |
| P3-4 | §1.2 未承接 RESEARCH 非目标的「期货/融券负持仓语义」「recovery_state 语义不改」两条 | 已补录两条 |
| P3-5 | T-A07-01/T-A07-04 S1 首错机理与实际不符（01 应 TypeError、04 应 KeyError 而非断言失败） | 已改：红态列注明「S1 首错 → S2 后转断言失败」两阶段机理 |
| P3-6 | 夹具简写缺 `CorporateAction` 必填字段与 `cash_adjust(*, asset, delta, ref, ts)` 签名 | 已改：§8 夹具区补「夹具简写说明」；T-A20-04 行补全 `cash_adjust` 参数 |
| P3-7 | 映射注未披露 D5 语义收紧与 O-A20-1 舍弃零持仓半句 | 已改：映射注补两句显式披露 |

**第二轮（2026-12-08，同一 agent resume 复核）**：**PASS**——0 P1 / 0 P2 / 0 P3。第一轮 8 项逐条判定**全部落回**：P2-1 收窄后 S1 算术自洽（T-A20-03 现快照 cash=99050/qty=100、T-A20-04 cash=98895/qty=100 复算成立）；P3-1 D8 门禁边界披露准确（pyproject L129-135 实测）、原「arch-check 可拦」失实已移除；P3-5 两阶段红态机理与源码逐点吻合；其余 5 项落位忠实。§11 第一轮记录无夸大、第二轮未预填；全文其余章节零误改，编号/交叉引用维持，零代码文件触碰（`git diff --stat HEAD -- ':!docs'` 零输出）。

**Step 4 闭环：两轮复审 P1/P2 清零，可进 Step 5（IMPL）。**
