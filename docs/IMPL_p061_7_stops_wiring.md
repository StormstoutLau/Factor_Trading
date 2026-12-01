# IMPL — U-P061-7 止损接入回测主链

> **批次**：U-P061-7 | **日期**：2026-12-02 | **状态**：Step 5 IMPL 完成（未写代码）
> **输入**：[DESIGN_p061_7](DESIGN_p061_7_stops_wiring.md)（D1-D18 / I1-I10 / 31 例）

---

## 1. 变更清单（6 文件 + 1 新测试）

| # | 文件 | 变更 |
|---|---|---|
| C1 | `core/config.py` | `BacktestConfig.stops` 字段；`create_from_dict` 前置分支 |
| C2 | `cli.py` | `run` 增 5 个止损 flags → `StopConfig` |
| C3 | `core/pending.py` | `PendingOrder.__init__` 增 `self.reason: str = ""` |
| C4 | `core/trace.py` | `CLOSE_REASONS` 4 → 8 值 |
| C5 | `core/engine_v3_vector.py` | `__init__` 局部 `unsupported` 增 `"stops"` |
| C6 | `core/engine_v2.py` | 状态机、日评估、清仓下单、打标、close_reason、守卫、V3 之外的全部接线 |
| C7 | `tests/test_p061_7_stops_wiring.py` | 31 例（新增） |
| C8 | `core/interfaces.py` | `IPendingOrderQueue.get_pending_orders` 增可选 `stock/side` 参数（与具体类签名对齐，P1 复审项） |

---

## 2. 逐处代码

### C1 `core/config.py`

```python
if TYPE_CHECKING:
    from core.sizing import SizingConfig
    from core.stops import StopConfig      # 新增

# BacktestConfig 内、sizing 附近：
stops: "StopConfig | None" = None          # U-P061-7：opt-in；None=零行为

@classmethod
def create_from_dict(cls, config_dict):
    data = dict(config_dict)
    sentinel = object()
    stops_raw = data.pop("stops", sentinel)
    config = cls()
    if stops_raw is not sentinel:
        if stops_raw is None:
            config.stops = None
        elif isinstance(stops_raw, dict):
            from core.stops import StopConfig
            config.stops = StopConfig(**stops_raw)   # 走 __post_init__
        else:
            config.stops = stops_raw
    update_config(config, data)                 # 通用递归不再见到 stops
    return config
```

### C2 `cli.py`

```python
run_parser.add_argument("--stop-loss", type=float)
run_parser.add_argument("--trailing-stop", type=float)
run_parser.add_argument("--take-profit", type=float)
run_parser.add_argument("--time-stop-days", type=int)
run_parser.add_argument("--trailing-activate", type=float)

# cmd_run：
stop_kwargs = {
    "stop_loss_pct": args.stop_loss,
    "trailing_stop_pct": args.trailing_stop,
    "take_profit_pct": args.take_profit,
    "time_stop_days": args.time_stop_days,
    "trailing_activate_pct": args.trailing_activate,
}
stop_kwargs = {k: v for k, v in stop_kwargs.items() if v is not None}
stops = StopConfig(**stop_kwargs) if stop_kwargs else None
# BacktestConfig(..., stops=stops)
```

### C3 `core/pending.py`

`PendingOrder.__init__` 末尾：`self.reason: str = ""`（`LayerDumper` 的 `getattr(..., "rebalance")` 保持不变）。

### C4 `core/trace.py`

```python
CLOSE_REASONS = frozenset({
    "rebalance", "stop_loss", "trailing_stop", "take_profit", "time_stop",
    "final_liquidation", "delisted", "unknown",
})
```

### C5 `core/engine_v3_vector.py`

`__init__` 的 `unsupported` 列表：
```python
if self.cfg.get("stops"):
    unsupported.append("stops")
```

### C6 `core/engine_v2.py`

**导入**：`from core.stops import StopBar, StopEngine, StopState`；`from core.trace import CLOSE_REASONS, ...`。

**`__init__`**：
```python
self._stop_engine: Optional[StopEngine] = None
self._stop_states: dict[str, StopState] = {}
self._stop_exit_reason: dict[str, str] = {}
```

**`setup()`**（sizing 校验之后、`t0` 之前）：
```python
if self.cfg.stops is not None:
    if self.cfg.allow_negative_stock_positions:
        raise ValueError("stops 不支持 allow_negative_stock_positions=True（V1 仅股票多头）")
    if self.cfg.futures_symbols:
        raise ValueError("stops 不支持期货合约（V1 仅股票多头）")
    if isinstance(self.cfg.stops, dict):          # 防 _scenarios_builder 等直接赋 dict
        from core.stops import StopConfig
        self.cfg.stops = StopConfig(**self.cfg.stops)
    self._stop_engine = StopEngine(self.cfg.stops)
```

**`_process_trading_day`**（L854-867 区域）：
```python
should_rebalance = trigger.should_trigger(...)
stop_triggers = self._evaluate_stops(date, is_rebalance_day=should_rebalance)
if self._trace is not None:
    self._trace.on_trigger(date, trigger, should_rebalance)
if should_rebalance:
    self._execute_rebalance(date, date_index, stop_reasons=stop_triggers)
self._submit_stop_exits(date, date_index, stop_triggers, is_rebalance_day=should_rebalance)
# ... MTM / trace day_end 之前：
self._sync_stop_states()
```

**新增方法**：
```python
def _evaluate_stops(self, date, *, is_rebalance_day: bool) -> dict[str, str]:
    if self._stop_engine is None:
        return {}
    dm, tracker, universe = self.dm, self.tracker, self.universe
    if dm is None or tracker is None or universe is None:
        return {}
    try:
        o = self._exec_price(dm, "open").loc[date]
        h = self._exec_price(dm, "high").loc[date]
        lo = self._exec_price(dm, "low").loc[date]
        c = self._exec_price(dm, "close").loc[date]
        sellable = universe.sellable.loc[date]
    except (KeyError, IndexError, FileNotFoundError):
        return {}
    reasons: dict[str, str] = {}
    for stock, pos in tracker.get_all_positions().items():
        if pos.asset_type != AssetType.STOCK or float(pos.quantity) <= 0:
            continue
        if stock in self._stop_exit_reason:
            reasons[stock] = self._stop_exit_reason[stock]
            continue
        values = (o.get(stock), h.get(stock), lo.get(stock), c.get(stock))
        if any(v is None or pd.isna(v) for v in values):
            continue
        bar = StopBar(date=date, open=float(values[0]), high=float(values[1]),
                      low=float(values[2]), close=float(values[3]))
        state = self._stop_states.get(stock)
        if state is None:
            entry = float(pos.avg_cost) if float(pos.avg_cost) > 0 else bar.close
            self._stop_states[stock] = StopState(
                entry_price=entry, peak_price=max(bar.high, entry),
                bar_count=1, entry_date=date.strftime("%Y-%m-%d"),
            )
            continue
        new_state, decision = self._stop_engine.update(state, bar)
        self._stop_states[stock] = new_state
        if decision.action != "exit":
            continue
        if not is_rebalance_day and not bool(sellable.get(stock, False)):
            continue                      # 非再平衡日：不可卖 → 保留状态
        self._stop_exit_reason[stock] = decision.reason
        reasons[stock] = decision.reason
        logger.info("止损触发: %s %s entry=%.4f close=%.4f", stock, decision.reason,
                    state.entry_price, bar.close)
    return reasons

def _submit_stop_exits(self, date, date_index, triggers, *, is_rebalance_day):
    if not triggers or self.tracker is None or self.dm is None:
        return
    self._trace_stop_targets(date, triggers)
    try:
        prices = self._exec_price(self.dm, "close").loc[date]
    except (KeyError, IndexError):
        return
    targets: dict[str, TargetPosition] = {}
    for stock in triggers:
        pos = self.tracker.get_position(stock)
        if pos is None or abs(float(pos.quantity)) < 1e-9:
            continue
        if self._has_inflight_sell(stock):
            continue
        if not is_rebalance_day and self.universe is not None:
            try:
                if not bool(self.universe.sellable.loc[date].get(stock, False)):
                    continue
            except KeyError:
                continue
        price = prices.get(stock)
        targets[stock] = TargetPosition(
            stock=stock, current_quantity=int(pos.quantity), target_quantity=0,
            price=None if price is None or pd.isna(price) else float(price),
            weight=0.0, is_exit=True,
        )
    if targets:
        self._generate_rebalance_orders(date, targets, date_index, reason_map=triggers)

def _has_inflight_sell(self, stock) -> bool:
    if self.pending_queue is not None:
        if self.pending_queue.get_pending_orders(stock, OrderSide.SELL):
            return True
    for info in getattr(self, "_next_day_orders", None) or []:
        order = info["order"] if isinstance(info, dict) else info
        if order.stock == stock and order.side == OrderSide.SELL:
            return True
    return False

def _sync_stop_states(self) -> None:
    if self._stop_engine is None or self.tracker is None:
        return
    for code in list(self._stop_states):
        pos = self.tracker.get_position(code)
        if pos is None or abs(float(pos.quantity)) < 1e-9 or pos.asset_type != AssetType.STOCK:
            self._stop_states.pop(code, None)
            self._stop_exit_reason.pop(code, None)

def _trace_stop_targets(self, date, triggers) -> None:
    if self._trace is None or not triggers:
        return
    ...  # 9 字段：stock/signal/target_weight=0/target_qty=0/current_qty/is_exit=True/三掩码
    self._trace.on_targets(date, rows)

def _record_close_reason(self, date, order) -> None:
    if self._trace is None or self.tracker is None:
        return
    reason = getattr(order, "reason", "")
    if reason not in CLOSE_REASONS:
        return
    pos = self.tracker.get_position(order.stock)
    if pos is None or abs(float(pos.quantity)) < 1e-9:
        self._trace.on_close(date, order.stock, reason)
```

**`_execute_rebalance(date, date_index, stop_reasons=None)`**：
- 撤单范围（`stops` 启用时）：**两个分支统一** `stocks = set(signal_df.columns) | set(self.tracker.get_all_positions())`；`pending_queue.cancel_orders` 与 `_cancel_next_day_orders` 都传该集合（P2 复审项）；未启用 stops 时保持原范围。
- 行业上限之后、`build_target_positions` 之前：
```python
if stop_reasons:
    target_weights = target_weights.reindex(
        target_weights.index.union(list(stop_reasons)), fill_value=0.0
    )
    target_weights.loc[list(stop_reasons)] = 0.0
```
- 订单生成传 `reason_map=stop_reasons`（两处调用点：`_generate_orders_via_policy` 与 `_generate_rebalance_orders`）。

**`_generate_rebalance_orders(..., reason_map=None)`**：订单创建后：
```python
if self._stop_engine is not None and order.side in (OrderSide.SELL, OrderSide.BUY_TO_COVER):
    order.reason = (reason_map or {}).get(order.stock, "rebalance")
```

**`_generate_orders_via_policy(..., reason_map=None)`**：`policy.create_orders` 返回后同样打标（同一 `_stop_engine is not None` 门控）。

> 门控理由：未启用 stops 时 `order.reason` 保持 `""`，trace 输出（含 `close_reason`）**逐位不变**，满足 I1/I2。

**成交回调**（L1379-1384 / L2030-2034）：
```python
if self._trace is not None:
    self._trace.on_fill(trade, order)
    self._record_close_reason(date, order)
```

---

## 3. 测试映射

`tests/test_p061_7_stops_wiring.py`：A1-A6 / B1-B8 / C1-C8 / D1-D4 / E1-E3 / F1-F2 = **31 例**（断言见 DESIGN §5）。夹具复用 `tests/_synth_fixture.write_price_fixture`（独立 OHLC）+ `write_factor`；`UniverseConfig` 关闭过滤以便构造涨跌停/停牌场景；`enable_pending_orders` 与注入 `PendingOrderQueue` 分别覆盖双订单簿。

---

## 4. 门禁命令

```powershell
.venv\Scripts\python.exe -m pytest tests/ -q
.venv\Scripts\python.exe -m pytest tests/ -k "golden" -q
.venv\Scripts\python.exe -m pytest tests/ -k "p059" -q
.venv\Scripts\python.exe -m mypy --explicit-package-bases --check-untyped-defs core agents filter scripts batch_backtest strategy_evaluation strategies cli.py order_strategy web factor_library tools examples live services
.venv\Scripts\python.exe -m black --check .
.venv\Scripts\python.exe -m lint-imports
uv lock --check
```

目标：collect **1625** / passed **1624 + 1 skipped** / golden **22 零重录** / p059 **63** / mypy **165·0** / black **340** / tests 文件 **171·160** / lint 3 kept。

---

## 5. 实施顺序

1. C3/C4/C5（无依赖小改）→ 2. C1/C2（配置面）→ 3. C6（引擎）→ 4. C7（测试，先红后绿）→ 5. 门禁 → 6. CHECKLIST 回填。

## 6. 回退

删除 `cfg.stops` 或置 None 即回到改造前；无落盘格式迁移；`CLOSE_REASONS` 扩展对既有 CSV 只增不减（`unknown` 仍兜底）。

---

## 7. Step 6 IMPL 复审记录（2026-12-02）

- **结论**：PASS-WITH-COMMENTS（1 P1 + 2 P2 + 2 P3 + 3 观察），全部回写：
  1. **P1** `IPendingOrderQueue.get_pending_orders` 零参签名与具体类 `(stock, side)` 不兼容 → 新增 C8，Protocol 扩为可选参数（`Any`，不引 OrderSide）。
  2. P2 `_scenarios_builder._apply_overrides` 会把 `stops` 写成 dict → `setup()` 增加 dict→`StopConfig` 归一化。
  3. P2 无队列分支的撤单集合未扩展 → 两个分支统一 `signal ∪ 持仓`。
  4. P3 `_execute_rebalance` 订单生成调用点未显式传 `reason_map` → 已写明两处。
  5. P3 全量打标会改变默认 trace → 改为 `self._stop_engine is not None` 门控，默认逐位不变。
  6. 观察：`_evaluate_stops` 补捕 `FileNotFoundError`；删除未使用的 `STOP_REASONS`；`_trace_stop_targets` 与再平衡目标行重复时由 `on_targets` 同键覆盖（幂等）。
- **下一步**：Step 7 CHECKLIST。
