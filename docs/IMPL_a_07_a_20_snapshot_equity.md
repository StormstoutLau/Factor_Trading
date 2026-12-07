# IMPL — A-07 + A-20：只读快照权益估值与公司行为（Step 5-6）

> **批次**：A-07 + A-20（P2，合批；终审 §6 整改顺序第 5 位）
> **日期**：2026-12-08
> **上游**：[RESEARCH](RESEARCH_a_07_a_20_snapshot_equity.md)（Step 2 两轮复审 PASS）/ [DESIGN](DESIGN_a_07_a_20_snapshot_equity.md)（Step 4 两轮复审 PASS，见 §11）
> **下游**：[CHECKLIST](CHECKLIST_a_07_a_20_snapshot_equity.md)（Step 7，已创建）
> **基线**：`3263de3`；collect 1830 / 全量 1829+1 / mypy 168·0 / black 357 / lint 3 kept / `uv lock --check` exit 0
> **状态**：Step 5-6 完成（复审见 §10）；Step 9 读数已回填（§5/§7）；未提交。

---

## 1. 改动清单（C1-C7）

| ID | 文件 | 改动 | 类型 |
|---|---|---|---|
| **C1** | `services/account_snapshot.py` | 新增纯投影模块：`AccountView` / `build_account_view` / `normalize_tick`（仅 stdlib） | 新增 |
| **C2** | `services/contracts.py` | `SnapshotDTO` 追加 `market: dict = field(default_factory=dict)`；导入行增 `field` | 修改 |
| **C3** | `services/ws_hub.py` | `ConnectionHub` 增 `_latest` 缓存、`latest_ticks()`、`_remember()`；`broadcast_market` 先记缓存后 pause；`snapshot`/`snapshot_and_stream` 增 `latest_ticks` 参数并改用共享投影 | 修改 |
| **C4** | `services/ws_routes.py` | `/ws/orders` 从 `app.state.market_hub.latest_ticks()` 注入最新价 | 修改 |
| **C5** | `services/api.py` | `_snapshot` 改用共享投影 + `app.state.market_hub` 价格；`/api/snapshot` 增 `market` | 修改 |
| **C6** | `tests/test_a07_a20_snapshot_equity.py` | 新增 10 例（T-A07-01..05 / T-A20-01..05） | 新增 |
| **C7** | `CHANGELOG.md` / `docs/PROGRESS.md` / `docs/DESIGN_p054_service_layer.md` | CHANGELOG 一条；PROGRESS §3.151 + §1.4.1；DESIGN_p054 L398-400/L423/L427 口径回写 | 修改 |

> **无新增依赖、无数据迁移、无持久化格式变化、无 import-linter 契约变更**；新增 1 个生产模块 + 1 个测试文件。
> **不改**：`live/` 任何文件、`core/`、`services/config.py`、`services/bus.py`、`services/auth.py`、`services/runtime.py`、`services/api_worker.py`。

---

## 2. 工程细节

### 2.1 技术栈与版本核验

| 组件 | 声明 / 用法 | 版本 | 验证方式 | 状态 |
|---|---|---|---|---|
| Python | `requires-python >=3.11`；CI 3.11/3.12 | 3.11+ | pyproject L150 `python_version="3.11"` | ✅ E3 |
| 新增三方依赖 | — | **无** | `services/account_snapshot.py` 仅 `math`/`dataclasses`/`collections.abc`/`typing` | N/A |
| mypy | CI 目标含 `services`、不含 `tests` | 2.4.x（仓内锁定） | `.github/workflows/tests.yml` L46 | ✅ E3 |
| black | `line-length=100` | 仓内既有 | pyproject L104-105（`[tool.black]`） | ✅ E3 |
| `SnapshotDTO` | 仓内既有 dataclass（6 字段） | — | `services/contracts.py` L26-33 | ✅ E3 |
| `ConnectionHub` | 仓内既有类 | — | `services/ws_hub.py` L33-166 | ✅ E3 |

> 本批零版本存在性风险：全部为仓内既有模块 + Python 标准库；`Mapping`/`Protocol`/`dataclass` 均为 3.11 可用。

### 2.2 文件结构（受影响面）

```
Factor_Trading_v3.0/
├── services/
│   ├── account_snapshot.py        # C1（新增，~95 行）
│   ├── contracts.py               # C2（+1 字段 + field 导入）
│   ├── ws_hub.py                  # C3（缓存 + 投影接线，约 +30/−15 行）
│   ├── ws_routes.py               # C4（+3 行）
│   └── api.py                     # C5（_snapshot 重写 + /api/snapshot +1 键）
├── tests/
│   └── test_a07_a20_snapshot_equity.py   # C6（新增，10 例）
├── CHANGELOG.md                   # C7
└── docs/
    ├── PROGRESS.md                # C7
    └── DESIGN_p054_service_layer.md  # C7（契约口径回写）
```

---

## 3. 文件级落码

### 3.1 `services/account_snapshot.py`（C1，新增）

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
        if not isinstance(tick, Mapping):
            missing.append(asset)
            continue
        last = _positive_float(tick.get("last"))
        if last is None:
            missing.append(asset)
            continue
        ts = _finite_float(tick.get("ts"))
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

1. **现金口径零变化**：`cash -= entry.amount + entry.fee` 与现有 `ws_hub.snapshot`/`api._snapshot` 逐位一致（E2 L1/L3）。
2. **A-20 单点修复**：`_POSITION_KINDS` 聚合 `fill` 与 `corporate_action`；`cash_adjust.quantity=0`、`fee.quantity=0` 天然不参与。
3. **缺价降级**：`last` 非有限正数（0/负/NaN/inf/bool）→ 不计市值、列 `missing_prices`；`pricing_degraded=bool(missing)`。
4. **纯函数**：无 I/O、无全局状态；`LedgerEntryLike` 为结构 Protocol，不导入 `live.ledger`。
5. **black**：空行按 100 列两行分节；若 black 自动调整以格式化结果为准。

### 3.2 `services/contracts.py`（C2）

导入行（L5）：

```python
from dataclasses import dataclass
```

改为：

```python
from dataclasses import dataclass, field
```

`SnapshotDTO`（L26-33）末尾追加：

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

要点：`api.py` L222 的 `SnapshotDTO(0, (), (), {}, "incomplete")` 为位置参数调用，追加带默认值的 `market` 不破坏兼容。

### 3.3 `services/ws_hub.py`（C3）

**导入**（L3-9）：

```python
import time
from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass, field

from services.account_snapshot import build_account_view, normalize_tick
from services.contracts import ErrorCode, ServiceError, orders_to_dicts
```

**构造态**（L42-47）：`self._connections` 后增：

```python
        self._latest: dict[str, dict[str, float]] = {}
```

**新增方法**（放在“行情”段 `broadcast_market` 之前）：

```python
    def latest_ticks(self) -> dict[str, dict[str, float]]:
        """最新价只读副本（list() 快照消除 dict 迭代竞态，DR-3）。"""
        return {symbol: dict(tick) for symbol, tick in list(self._latest.items())}

    def _remember(self, tick: dict) -> None:
        normalized = normalize_tick(tick)
        if normalized is not None:
            symbol, payload = normalized
            self._latest[symbol] = payload
```

**`broadcast_market`**（L95-98）首行调整：

```python
    def broadcast_market(self, tick: dict, *, now: float | None = None) -> int:
        del now
        self._remember(tick)  # D6：pause 只停推送，不停估值数据摄入
        if self.paused:  # broadcast-pause：只停行情推送（D19）
            return 0
        delivered = 0
        symbol = tick.get("symbol")
        ...
```

**`snapshot`**（L119-153）整体替换为：

```python
    def snapshot(
        self,
        store,
        *,
        limit: int = 200,
        recovery_state: str | None = None,
        latest_ticks: Mapping[str, Mapping[str, object]] | None = None,
    ) -> dict:
        if store is None:
            raise ServiceError(ErrorCode.NOT_READY, "store missing")
        snap = store.snapshot()
        orders = list(orders_to_dicts(snap.orders[-limit:]))
        initial = float(store.get_meta("initial_cash") or 0.0)  # F-A1：writer 落 meta 基准
        ticks = self.latest_ticks() if latest_ticks is None else latest_ticks
        view = build_account_view(snap.entries, initial_cash=initial, latest_ticks=ticks)
        state = recovery_state or store.get_meta("recovery_state") or "incomplete"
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

**`snapshot_and_stream`**（L155-166）签名与首行：

```python
    def snapshot_and_stream(
        self,
        store,
        conn: ConnectionState,
        *,
        limit: int = 200,
        resume_last_seq: int = 0,
        latest_ticks: Mapping[str, Mapping[str, object]] | None = None,
    ) -> tuple[dict, list[dict]]:
        """先注册（已发生）→ 读快照 → 过滤队列中 seq > snapshot.seq（C-15）。"""
        snapshot = self.snapshot(store, limit=limit, latest_ticks=latest_ticks)
        ...
```

要点：

1. `latest_ticks=None` 时回退本 hub 缓存（便于单测/直连调用）；WS 路由显式传 `market_hub` 缓存（C4）。
2. `_remember` 只接受合法 tick，坏 tick（last=0/NaN）保留上一条有效价（D6/R-7）。
3. `degraded` 顶层语义不变；`pricing_degraded` 在 `account` 内（D3）。
4. 推送/合并/丢旧逻辑零改动。

### 3.4 `services/ws_routes.py`（C4）

`/ws/orders`（L47-57）在 `limit = ...` 后增：

```python
            market_hub = app.state.market_hub
            latest_ticks = market_hub.latest_ticks() if market_hub is not None else {}
```

`partial(...)` 增参数：

```python
                partial(
                    hub.snapshot_and_stream,
                    app.state.store,
                    conn,
                    limit=limit,
                    resume_last_seq=resume_last_seq,
                    latest_ticks=latest_ticks,
                )
```

要点：`market_hub` 可能为 `None`（默认 app），传 `{}` 走缺价降级；复制发生在事件循环线程，快照构建期间缓存继续更新不影响本次读数。

### 3.5 `services/api.py`（C5）

**导入**（L23-25 之间）：

```python
from services.account_snapshot import build_account_view
from services.contracts import SnapshotDTO, orders_to_dicts
```

**`_snapshot`**（L219-242）整体替换为：

```python
    def _snapshot() -> SnapshotDTO:
        store = app.state.store
        if store is None:
            return SnapshotDTO(0, (), (), {}, "incomplete")
        snap = store.snapshot()
        initial = float(store.get_meta("initial_cash") or 0.0)  # F-A1：writer 落 meta 基准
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

**`/api/snapshot`**（L273-283）返回 dict 增：

```python
            "market": snap.market,
```

要点：`app.state.market_hub` 在 `create_app` L164 恒被设置（可为 `None`；L163 为 `orders_hub`）；`/api/account` 代理 `_snapshot` 自动获得新账户字段；`/api/positions` 同样代理 `_snapshot`，但响应仅含 `positions` 键——其变化为**持仓口径修正**（含 corporate_action），不暴露 account 字段。

### 3.6 `tests/test_a07_a20_snapshot_equity.py`（C6，新增，10 例）

```python
"""A-07 + A-20 只读快照权益估值与公司行为（10 例）。"""

from __future__ import annotations

import asyncio

from fastapi.testclient import TestClient
from pydantic import SecretStr

from live.corporate_actions import ActionType, CorporateAction
from live.ledger import Ledger
from live.ledger_store import SqliteLedgerStore
from live.orders import FillRecord
from services.api import create_app
from services.auth import InMemoryTicketStore
from services.config import ServiceSettings
from services.ws_hub import ConnectionHub

READER = "reader-key-000000"

class _FakePubSub:
    async def listen(self):
        while True:
            await asyncio.sleep(0.05)
            if False:  # pragma: no cover - 保持 async generator 语义
                yield {}

    async def aclose(self) -> None:
        return None

class _FakeAsyncBus:
    async def subscribe(self, channel):
        del channel
        return _FakePubSub()

    async def publish(self, channel, message) -> None:
        del channel, message

    async def close(self) -> None:
        return None

def _store(tmp_path) -> SqliteLedgerStore:
    store = SqliteLedgerStore(tmp_path / "ledger.db")
    store.set_meta("recovery_state", "complete")
    store.set_meta("initial_cash", "100000")
    return store

def _ledger(store) -> Ledger:
    return Ledger(store, initial_cash=100000.0)

def _fill(key, side, quantity, price, *, fee=0.0, asset="AAA", coid="co1", ts=1.0):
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

def _buy(ledger, *, quantity=100.0, price=10.0, fee=0.0):
    ledger.apply_fill(_fill("b1", "BUY", quantity, price, fee=fee), ts=1.0)

def _corporate(
    ledger,
    action_type,
    *,
    action_id="ca1",
    asset="AAA",
    ex_date="2026-01-05",
    **kwargs,
):
    return ledger.apply_corporate_action(
        CorporateAction(
            action_id=action_id,
            asset=asset,
            action_type=action_type,
            ex_date=ex_date,
            **kwargs,
        ),
        ts=2.0,
    )

def _latest(symbol="AAA", last=12.0, ts=2.5):
    return {symbol: {"last": last, "ts": ts}}

def _rest_app(store, market_hub):
    return create_app(settings=None, store=store, market_hub=market_hub)

def _ws_app(tmp_path, store, market_hub):
    settings = ServiceSettings(sqlite_path=tmp_path / "ledger.db", api_key=SecretStr(READER))
    tickets = InMemoryTicketStore()
    app = create_app(
        settings=settings,
        store=store,
        ticket_store=tickets,
        orders_hub=ConnectionHub(),
        market_hub=market_hub,
        bus=_FakeAsyncBus(),
    )
    return app, tickets

def test_a07_01_ws_snapshot_market_value(tmp_path):
    store = _store(tmp_path)
    _buy(_ledger(store))
    frame = ConnectionHub().snapshot(store, latest_ticks=_latest())
    assert frame["positions"] == [{"asset": "AAA", "quantity": 100.0}]
    account = frame["account"]
    assert account["market_value"] == 1200.0
    assert account["equity"] == 100200.0
    assert account["equity_estimate"] == account["equity"]
    assert account["pricing_degraded"] is False
    assert account["missing_prices"] == []
    assert frame["market"] == {"AAA": {"last": 12.0, "ts": 2.5}}
    store.close()

def test_a07_02_missing_price_degrades(tmp_path):
    store = _store(tmp_path)
    _buy(_ledger(store))
    hub = ConnectionHub()
    frame = hub.snapshot(store)
    account = frame["account"]
    assert account["market_value"] == 0.0
    assert account["equity"] == account["cash"] == 99000.0
    assert account["pricing_degraded"] is True
    assert account["missing_prices"] == ["AAA"]
    assert frame["market"] == {}
    assert frame["degraded"] is False
    hub.broadcast_market({"symbol": "AAA", "last": 0.0, "ts": 9.0})
    assert hub.latest_ticks() == {}
    store.close()

def test_a07_03_rest_endpoints_consistent(tmp_path):
    store = _store(tmp_path)
    ledger = _ledger(store)
    _buy(ledger)
    _corporate(ledger, ActionType.SPLIT, share_ratio=1.0)
    market_hub = ConnectionHub()
    market_hub.broadcast_market({"symbol": "AAA", "last": 12.0, "ts": 2.5})
    client = TestClient(_rest_app(store, market_hub))
    headers = {"X-API-Key": READER}
    snap = client.get("/api/snapshot", headers=headers).json()
    acct = client.get("/api/account", headers=headers).json()
    pos = client.get("/api/positions", headers=headers).json()
    assert snap["positions"] == [{"asset": "AAA", "quantity": 200.0}]
    assert snap["market"] == {"AAA": {"last": 12.0, "ts": 2.5}}
    assert snap["account"] == acct
    assert pos["positions"] == snap["positions"]
    assert acct["market_value"] == 2400.0
    assert acct["equity"] == 101400.0
    assert acct["equity_estimate"] == acct["equity"]
    store.close()

def test_a07_04_ws_route_uses_market_hub(tmp_path):
    store = _store(tmp_path)
    ledger = _ledger(store)
    _buy(ledger)
    _corporate(ledger, ActionType.SPLIT, share_ratio=1.0)
    market_hub = ConnectionHub()
    market_hub.broadcast_market({"symbol": "AAA", "last": 12.0, "ts": 2.5})
    app, tickets = _ws_app(tmp_path, store, market_hub)
    tickets.issue("t1", 60)
    with TestClient(app) as client:
        with client.websocket_connect("/ws/orders?ticket=t1&resume_last_seq=0") as ws:
            frame = ws.receive_json()
    assert frame["type"] == "snapshot"
    assert frame["positions"] == [{"asset": "AAA", "quantity": 200.0}]
    assert frame["account"]["market_value"] == 2400.0
    assert frame["account"]["equity"] == 101400.0
    assert frame["market"]["AAA"]["last"] == 12.0
    store.close()

def test_a07_05_pause_updates_cache_without_push(tmp_path):
    store = _store(tmp_path)
    _buy(_ledger(store))
    hub = ConnectionHub()
    conn = hub.register()
    hub.broadcast_market({"symbol": "AAA", "last": 10.0, "ts": 1.0})
    assert len(conn.market_q) == 1
    hub.set_paused(True)
    assert hub.broadcast_market({"symbol": "AAA", "last": 11.0, "ts": 2.0}) == 0
    assert len(conn.market_q) == 1
    assert hub.latest_ticks()["AAA"]["last"] == 11.0
    frame = hub.snapshot(store)
    assert frame["account"]["market_value"] == 1100.0
    assert frame["account"]["equity"] == 100100.0
    store.close()

def test_a20_01_split_matches_ledger(tmp_path):
    store = _store(tmp_path)
    ledger = _ledger(store)
    _buy(ledger)
    _corporate(ledger, ActionType.SPLIT, share_ratio=1.0)
    frame = ConnectionHub().snapshot(store)
    ledger_lot = {p.asset: p.quantity for p in ledger.snapshot().positions}
    assert frame["positions"] == [{"asset": "AAA", "quantity": 200.0}]
    assert frame["positions"][0]["quantity"] == ledger_lot["AAA"]
    assert frame["account"]["cash"] == 99000.0
    store.close()

def test_a20_02_stock_dividend_matches_ledger(tmp_path):
    store = _store(tmp_path)
    ledger = _ledger(store)
    _buy(ledger)
    _corporate(ledger, ActionType.STOCK_DIVIDEND, share_ratio=0.5)
    frame = ConnectionHub().snapshot(store)
    ledger_lot = {p.asset: p.quantity for p in ledger.snapshot().positions}
    assert frame["positions"] == [{"asset": "AAA", "quantity": 150.0}]
    assert frame["positions"][0]["quantity"] == ledger_lot["AAA"]
    store.close()

def test_a20_03_cash_dividend_regression(tmp_path):
    store = _store(tmp_path)
    ledger = _ledger(store)
    _buy(ledger)
    _corporate(ledger, ActionType.CASH_DIVIDEND, cash_per_share=0.5)
    frame = ConnectionHub().snapshot(store)
    assert frame["account"]["cash"] == 99050.0
    assert frame["positions"] == [{"asset": "AAA", "quantity": 100.0}]
    store.close()

def test_a20_04_cash_adjust_and_fee_no_position(tmp_path):
    store = _store(tmp_path)
    ledger = _ledger(store)
    _buy(ledger, fee=5.0)
    ledger.cash_adjust(asset="AAA", delta=-100.0, ref="adj1", ts=3.0)
    frame = ConnectionHub().snapshot(store)
    assert frame["account"]["cash"] == 98895.0
    assert frame["positions"] == [{"asset": "AAA", "quantity": 100.0}]
    store.close()

def test_a20_05_projection_matches_ledger_replay(tmp_path):
    store = _store(tmp_path)
    ledger = _ledger(store)
    _buy(ledger, fee=5.0)
    _corporate(ledger, ActionType.SPLIT, share_ratio=1.0)
    ledger.cash_adjust(asset="AAA", delta=-100.0, ref="adj1", ts=3.0)
    from services.account_snapshot import build_account_view

    entries = store.snapshot().entries
    view = build_account_view(entries, initial_cash=100000.0)
    replay = Ledger.replay(entries, initial_cash=100000.0)
    assert view.cash == replay.cash == 98895.0
    assert {p["asset"]: p["quantity"] for p in view.positions} == {
        p.asset: p.quantity for p in replay.positions
    } == {"AAA": 200.0}
    store.close()
```

> **S1 导入约束**：测试文件顶层不导入 `services.account_snapshot`（仅 T-A20-05 函数体内导入），保证红态是断言失败/ImportError 而非 collection error。

### 3.7 文档（C7）

- `CHANGELOG.md` `[Unreleased] → ### Changed` 段首插入一条（读数 Step 9 回填）：

```markdown
- **A-07 + A-20 只读快照权益估值与公司行为**: WS `snapshot` 与 REST `/api/snapshot`、`/api/account`、`/api/positions` 统一 `market_value = Σ(qty×last)`、`equity = cash + market_value`，`equity_estimate` 改为同值兼容别名；新增 `pricing_degraded` / `missing_prices` 缺价标记与 `market` 最新价映射（仅持仓标的）；`ConnectionHub` 增最新价缓存（pause 只停推送、不停估值）；快照持仓重建纳入 `corporate_action`（拆分/送转/配股），与账本一致。新增 `tests/test_a07_a20_snapshot_equity.py` 10 例（TDD 红→绿）。门禁：collect 1840 / 全量 1839+1 / mypy 169·0 / black 359 / lint 3 kept。详见 [CHECKLIST_a_07_a_20](docs/CHECKLIST_a_07_a_20_snapshot_equity.md)
```

- `docs/PROGRESS.md`：§1.4.1 A-07/A-20 状态在 Step 9 后置 `in-progress`，Step 10 提交+CI 后翻 `done` 并回填 sha/CI；§3.151 追加 Step 9 红/绿读数、门禁实测、复审结论，并补记 DR-1..3 登记（S5 指令）。
- `docs/DESIGN_p054_service_layer.md`：
  - L398-400：`account` 示例补 `market_value`/`equity`/`equity_estimate`/`pricing_degraded`/`missing_prices`；`market` 示例去 `"tick_seq":88`（tick 载荷无此键，O-A07-2）。
  - L423：`/api/snapshot` 说明补「同 DTO（含 `market`）」。
  - L427：`/api/account` 的「成本口径，非市值」改为「市值口径：`cash + market_value`；`reserved_cash` 恒 0 为只读边界」。

---

## 4. 接口签名与回退点

| 接口 ID | 签名 / 形态 | 契约来源 | 回退点 |
|---|---|---|---|
| **I-1** | `normalize_tick(tick: Mapping[str, object]) -> tuple[str, dict[str, float]] \| None` | DESIGN §4.1/§5 | 删除函数与 `ws_hub` 导入 |
| **I-2** | `build_account_view(entries: Iterable[LedgerEntryLike], *, initial_cash: float, latest_ticks: Mapping[str, Mapping[str, object]] \| None = None) -> AccountView` | DESIGN §4.1/§5 | 删除 `services/account_snapshot.py` 与两处导入 |
| **I-3** | `ConnectionHub.latest_ticks() -> dict[str, dict[str, float]]`；`_latest` 内部缓存 | DESIGN §4.2/§5 | 删除方法/字段/`_remember` |
| **I-4** | `ConnectionHub.snapshot(..., latest_ticks=None)` / `snapshot_and_stream(..., latest_ticks=None)` | DESIGN §4.2/§5 | 还原旧 `snapshot` 体与签名 |
| **I-5** | `SnapshotDTO.market: dict = field(default_factory=dict)`（追加末尾） | DESIGN §4.3/§5 | 删除字段 + `field` 导入 |
| **I-6** | REST `/api/snapshot` 增 `market`；`account` 增 §4.5 字段 | DESIGN §4.3/§4.5/§5 | 还原 `_snapshot` 与路由 |
| **I-7** | WS `/ws/orders` 首帧快照注入 `market_hub.latest_ticks()` | DESIGN §4.4/§5 | 删除 `latest_ticks` 计算与 `partial` 参数 |
| **I-8** | 测试：新增 `tests/test_a07_a20_snapshot_equity.py` 10 例 | DESIGN §8 | 删除新文件 |
| **I-9** | 文档：CHANGELOG/PROGRESS/DESIGN_p054 三处 | DESIGN §3 D9 | 回退三处文档改动 |

**回退顺序**：I-6（api）→ I-7（ws_routes）→ I-4/I-3（ws_hub）→ I-5（contracts）→ I-2/I-1（删模块）→ I-8（删测试）→ I-9（文档）。无数据迁移、无持久化格式变化、无依赖变更。

---

## 5. 实施顺序（S0-S6，TDD 红→绿）

| 步骤 | 动作 | 验证 / 读数（Step 9 实测，禁止预填） |
|---|---|---|
| **S0** | 基线确认：`git status --short` 仅 4 份批次文档（RESEARCH/DESIGN/IMPL/CHECKLIST）+ PROGRESS；`pytest --collect-only -q` = 1830；目标测试文件不存在 | **实测通过**：`git status` = ` M docs/PROGRESS.md` + 4 untracked 文档；collect **1830**（34.44s）；HEAD `3263de3`；目标文件不存在 |
| **S1（红）** | 只落 C6 测试文件（生产代码不动）→ `pytest tests/test_a07_a20_snapshot_equity.py -q` | 预期 **8 failed / 2 passed**（T-A20-03/04 防回归锁通过；T-A07-01 `TypeError`、T-A07-02 `KeyError`、T-A07-03/04 首错 `AssertionError`（positions 100≠200 先于键缺失断言）、T-A07-05 `AttributeError`、T-A20-01/02 断言失败、T-A20-05 `ImportError`）→ **实测 8 failed / 2 passed**（1.22s），逐例首错与预期逐条一致（T-A07-01 `TypeError: snapshot() got an unexpected keyword argument 'latest_ticks'`；T-A20-05 `ModuleNotFoundError: No module named 'services.account_snapshot'`） |
| **S2（投影+Hub 绿）** | 落 C1 + C3 → 目标文件 | 预期 **8 passed / 2 failed**（T-A07-03/04 仍红：REST/WS 路由未接线）→ **实测 8 passed / 2 failed**（0.95s；T-A07-04 失败形态 `assert 0.0 == 2400.0`） |
| **S3（REST+路由绿）** | 落 C2 + C4 + C5 → 目标文件 | 预期 **10 passed** → **实测 10 passed**（0.90s） |
| **S4（全量门禁）** | 全量 pytest / mypy / black / lint-imports / `uv lock --check` / 子集 | 预期全量 **1839 passed + 1 skipped**；collect **1840**；mypy **169·0**；black **359**；lint **3 kept**；lock exit 0；子集 25/8/38/11/80；P-015 28+1 → **实测全部达标**（全量 219.67s；black 首检新测试文件 would reformat，格式化 1 次后 359 unchanged；详见 CHECKLIST §5 G1-G12 实测列） |
| **S5（文档）** | C7：CHANGELOG + PROGRESS + DESIGN_p054 | **已落**：CHANGELOG 一条（读数回填）+ PROGRESS §3.151 Step 9 记录 + §1.4.1（Step 10 翻 done）+ DESIGN_p054 L398-400/L423/L427 三处回写 |
| **S6（收尾）** | `git status --short` 核对仅预期文件；记录最终 diff 规模 | **实测通过**：13 项 = 7 modified（CHANGELOG +1、DESIGN_p054 8、PROGRESS 23、api 29、contracts 3、ws_hub 62、ws_routes 3；**+89/−40** 含文档）+ 2 新代码（`account_snapshot.py` 106 行、测试 271 行）+ 4 untracked 文档；代码净 **+63/−34**；无构建残留/临时文件 |

> **TDD 纪律**：S1 红读数必须在生产代码未改前真实采集；S2/S3 逐级记录；不得用全量结果替代目标文件红/绿读数。**本次执行符合**（S1 在生产代码未动时采集）。

---

## 6. 低效排除

| 潜在低效 | 排除措施 |
|---|---|
| 两处重复重建（A-20 根因） | 单一 `build_account_view`；WS/REST 均调用它，不再各写一份循环 |
| 逐持仓二次扫描 entries | 单次遍历同时累加 `cash`/`as_of`/`lots`，O(n) |
| 每标的复制全部 tick | 仅快照时 `latest_ticks()` 复制一次（O(符号数)）；`broadcast_market` 只写单条 |
| `market` 下发全市场符号 | 仅持仓标的（O(持仓数)），全市场走 `/ws/market` |
| 直接在 services 调用 `Ledger.replay` | C3 禁止直接导入；用共享纯函数 + T-A20-05 等价性测试覆盖，避免改 import-linter |
| 新增异常/DI/配置开关 | 复用 `ServiceError`/既有 Hub；无新配置项 |
| 每持仓增加 `last`/`market_value` 字段 | 本批不做（O-A07-1），控制快照体积与测试面 |
| 测试重复搭夹具 | 单文件 1 套 helper（`_store`/`_ledger`/`_fill`/`_buy`/`_corporate`/`_latest`/`_rest_app`/`_ws_app`），10 例复用 |
| 全量与目标测试并发 | 顺序执行（历史 MemoryError 教训） |

---

## 7. 预期门禁（Step 9 目标值）

| 门禁 | 预期 | 实测（Step 9） |
|---|---|---|
| 目标测试文件 | **10 passed** | **10 passed**（1.15s） |
| 全量 pytest（`MPLBACKEND=Agg`） | **1839 passed + 1 skipped** | **1839 passed + 1 skipped**（219.67s） |
| collect | **1840**（1830 + 10） | **1840**（5.08s） |
| mypy（CI 同款目标） | **169 files, 0 errors**（新 services 模块） | **169 files, 0 errors** |
| black | **359 files**（357 + 2 新文件） | **359 unchanged**（新测试文件首检 would reformat，格式化 1 次后复检达标） |
| lint-imports | **3 kept / 0 broken** | **3 kept / 0 broken** |
| `uv lock --check` | exit 0（无依赖变更） | **exit 0**（124 packages） |
| golden / HM / p060b / a05 子集 | **25 / 8 / 38 / 11** 不变 | **25（零 diff）/ 8 / 38 / 11** |
| p053/p054 子集 | 现场基线不回归 | **26 passed**（三文件，1.12s） |
| NUMBA_DISABLE_JIT 子集 | **80 passed** 不变 | **80 passed**（reference+a01a+a01b+a01b3+a01c，4.72s） |
| P-015 复放 | 28 断言 + 1 豁免 不变 | **28 断言 0 失败 + 1 豁免**，exit 0（B4 `5.821e-11`、I5 `-10000.000000` 不变） |

**行为变更声明**：

1. `equity_estimate` 由「等于现金」变为「现金 + 持仓市值」（`equity` 兼容别名）；`cash` 字段不变。
2. WS/REST 快照新增 `market_value`/`equity`/`pricing_degraded`/`missing_prices`；WS 与 REST `/api/snapshot` 新增 `market` 映射。
3. A-20 修复后，拆分/送转/配股后的快照持仓与账本一致（此前少计 `corporate_action.quantity`）。
4. `pause` 语义仍只停行情推送；latest 缓存继续更新（内部行为，不改协议）。
5. 无持仓/无行情时新字段为零值/空值，既有字段逐位不变。

---

## 8. 与 DESIGN 风险对照

| DESIGN 风险 | 本 IMPL 的实施级措施 |
|---|---|
| R-1 `equity_estimate` 语义变更 | CHANGELOG 明示 + DESIGN_p054 L427 回写；`cash` 字段保留 |
| R-2 缺价部分和误读 | `pricing_degraded` + `missing_prices`；T-A07-02 |
| R-3 行情陈旧 | 本批二元降级；`market.ts` 保留；U-A07-2 |
| R-4 symbol 命名不一致 | 精确匹配；`missing_prices` 暴露；U-A07-3 |
| R-5 跨线程竞态 | `latest_ticks()` 复制；快照使用副本；T-A07-04/05 |
| R-6 A-20 再次漂移 | 共享投影 + T-A20-05 与 `Ledger.replay` 等价性 |
| R-7 坏 tick 覆盖好价 | `normalize_tick` 拒绝非法值；`_remember` 保留上一条 |
| R-8 既有形状断言 | 新字段增量；G1 键子集；S4 全量复验 |
| R-9 计数变化 | 预期 mypy 169 / black 359；S4 实测 |
| R-10 reserved_cash 误解 | §4.5 文档 + DESIGN_p054 回写；U-A07-1 |
| R-11 新模块误导入 live.ledger | 人工 review 核验 import 面；无机械防线（D8） |

---

## 9. 未决与派生需求承接

沿用 DESIGN §10 的 U/O 清单（U-A07-1..5 / O-A07-1..3 / O-A20-1..2），本 IMPL 不新增未决项。

**派生需求**：

- **DR-1**：REST `/api/snapshot` 增 `market` 键——DESIGN D5 要求 WS/REST 同 DTO，但 RESEARCH 仅约束 WS 帧；本 IMPL 将 `SnapshotDTO` 增 `market` 字段并回写 DESIGN_p054 L423，属设计内显式派生（Step 8 单独验收）。
- **DR-2**：`normalize_tick` 对非法 `ts` 统一回落 `0.0`、对非法 `last` 保留上一条有效价——DESIGN §4.2 D6/R-7 的边界细化；Step 8/9 以 T-A07-02/05 验收。
- **DR-3**：`latest_ticks()` 复制改为 `list(self._latest.items())` 快照——REST `_snapshot` 为同步端点（FastAPI 线程池），与事件循环线程的 `_remember` 并发时，裸 dict 迭代存在极低概率 `RuntimeError: dictionary changed size during iteration`（P3-4）；`list()` 包装一行消除竞态、语义不变，属 DESIGN R-5 缓解列的实施级细化。

若实施再现偏差，登记于 CHECKLIST §11 并单独验收，不静默吸收。

---

## 10. Step 6 复审记录

**第一轮（2026-12-08，独立 agent，未参与写作，只读复审，反证式核验）**：**PASS-WITH-COMMENTS**——0 P1 / 0 P2 / 4 P3。核验结论：C1-C7 与 DESIGN §4.1-4.4/§3 D9 一一对应；§3.1 与 DESIGN §4.1 的唯一差异（`last` 校验移入 isinstance 分支）判定为等价重构非偏离；落码骨架与现源码逐点吻合（contracts L5/L26-33、ws_hub L3-9/L95-98/L119-121/L155-156、ws_routes L47-57、api L163/L169/L222/L273-283、ledger L55/L185/L209/L262-263、corporate_actions L24-32）；READER 17 字符过 `api_key` 校验；数学复算全部成立（100200/101400/99000/200/150/99050/98895/100100）；S1 8/2、S2 8/2、S3 10、S4 门禁算术自洽（mypy 目标含 services 不含 tests 实证）；零虚构依赖、文档锚点真实、§10 未预填、红线守住。

| 级别 | 发现 | 处置 |
|---|---|---|
| P3-1 | §2.1 black 行引用错位：pyproject L138-140 实为 `[tool.isort]`，`[tool.black] line-length` 在 L104-105 | 已改：引用改为 pyproject L104-105 |
| P3-2 | T-A07-03/04 的 S1 首错机理失实：首个失败断言是 `positions == [...200]`（fill-only 聚合 qty=100），**首错 AssertionError**；KeyError 在其后不可达；计数 8/2 不变 | 已改：§5 S1 行机理更正（03/04 首错 AssertionError）；Step 9 红态按此入档 |
| P3-3 | 基线 collect 1830 本复审环境不可复测（缺 cvxpy，42 收集错误）——核验局限非文档缺陷；1840=1830+10 算术自洽 | 登记：S0/S4 读数以 Step 9 正确环境（uv venv / CI 同款依赖）实测为准 |
| P3-4 | `latest_ticks()` 裸 dict 迭代存在极低概率 `RuntimeError: dictionary changed size during iteration`（REST 同步端点线程池 ↔ 事件循环 `_remember` 并发；GIL 不防迭代期插入） | 已改：实现改 `list(self._latest.items())` 快照（一行、语义不变）；登记 **DR-3**（DESIGN R-5 实施级细化） |

**第二轮（2026-12-08，同一 agent resume 复核）**：**PASS-WITH-COMMENTS**——0 P1 / 0 P2 / 1 P3。第一轮 4 项逐条判定**全部落回**：black 引用 L104-105 实测准确；S1 机理 AssertionError 更正且 8/2 计数未被误改（逐例复推成立）；核验局限如实登记未虚报；`list()` 快照技术正确（单次 C 级调用全程持 GIL，相对其他线程原子，竞态消除、输出逐位相同）且 DR-3 三要素齐备。§10 记录与第一轮报告逐条一致、无夸大；全文重扫零误改，零代码触碰。1 项残留 P3（PROGRESS §3.151 只列 DR-1/DR-2、IMPL §3.7 S5 指令未明示补记 DR-3）已处置：PROGRESS Step 5 bullet 补 DR-3、IMPL §3.7 补「补记 DR-1..3 登记」。

**Step 6 闭环：两轮复审 P1/P2 清零，全部 P3 处置，可进 Step 7（CHECKLIST）。**
