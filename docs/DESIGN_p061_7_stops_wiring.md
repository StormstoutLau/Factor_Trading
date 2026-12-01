# DESIGN — U-P061-7 止损接入回测主链

> **批次**：U-P061-7（P2，行为变更批）
> **日期**：2026-12-02
> **状态**：Step 3 DESIGN 完成；待 Step 4 异构复审
> **输入**：[RESEARCH_p061_7_stops_wiring](RESEARCH_p061_7_stops_wiring.md)（Step 2 PASS-WITH-COMMENTS，0 P1）
> **上游契约**：[DESIGN_p045](DESIGN_p045_timing_stops.md) D6/D7；[DESIGN_p061](DESIGN_p061_observability_traceability.md)；P-050 引擎能力拒绝先例（I-P050-8）

---

## 1. 目标与非目标

### 1.1 目标

1. 显式配置 `cfg.stops` 时，引擎按**每交易日**推进止损状态机，触发后生成清仓订单（次日开盘成交）；
2. `CLOSE_REASONS` 扩展为 8 值，成交日持仓清零时写入 `close_reason`（含 `rebalance`）；
3. 默认 `cfg.stops=None` 时 **零行为**：订单、快照、golden、P-059 场景逐位不变；
4. V3 向量引擎与期货/负持仓研究模式对 `stops` 显式拒绝，不静默忽略。

### 1.2 非目标

- 不修改 `core/stops.py` 的 `StopEngine` / `StopConfig` 公开语义（`apply_stops` 保持矩阵级离线用法）；
- 不接入 `core/risk_manager.StopLossConfig`（诊断型，负号约定）；
- 不做盘中止损（A 股日频回测，触发判定用日 bar，成交在次日开盘）；
- 不覆盖 V3 向量引擎、期货、股票空头。

---

## 2. 日循环与插入点

```text
_process_trading_day(date, i):
    _settle_delisted(date)                 # 不变
    _execute_next_day_orders(date, i)      # 不变（成交回调新增 close_reason 判定）
    _process_pending_orders(date, i)       # 不变（同上）
    _settle_futures(date)                  # 不变
    stop_triggers = _evaluate_stops(date)  # 新增：每日评估（收盘 bar）
    should_rebalance = trigger.should_trigger(...)  # 不变
    if should_rebalance:
        _execute_rebalance(date, i, stop_reasons=stop_triggers)  # 末尾置零 + 订单打标
    _submit_stop_exits(date, i, stop_triggers)  # 新增：兜底清仓（双簿去重）
    tracker.update_market_values(...)      # 不变
    _sync_stop_states()                    # 新增：清零持仓 → 删除状态
    ...trace day_end / risk_manager        # 不变
```

- `_evaluate_stops` 在**当日全部成交之后**运行，确保状态基于真实持仓；
- `_execute_rebalance` 内部的 4 处提前返回不影响止损：`_submit_stop_exits` 在其后无条件执行（以双簿去重避免重复）；
- `_submit_stop_exits` 只在 `stop_triggers` 非空时动作；默认 `stops=None` 时 `stop_triggers` 恒为空。

---

## 3. 设计决策 D1-D18

| ID | 决策 | 说明 |
|---|---|---|
| **D1 配置面** | `BacktestConfig.stops: "StopConfig \| None" = None`（TYPE_CHECKING 导入）；`create_from_dict` 在通用递归**之前**处理 `stops` dict → `StopConfig(**value)`；CLI `run` 增 `--stop-loss / --trailing-stop / --take-profit / --time-stop-days / --trailing-activate`，任一给值才构造 `StopConfig` | 默认 None；CLI 参数经 `StopConfig.__post_init__` 校验 |
| **D2 状态容器** | 引擎持有 `self._stop_engine: StopEngine \| None`、`self._stop_states: dict[str, StopState]`、`self._stop_exit_reason: dict[str, str]`（首次触发原因，闩锁） | 仅在 `cfg.stops is not None` 时初始化 |
| **D3 入场价** | 新状态由引擎手工构造：`entry=Position.avg_cost`（`<=0` 回退当日收盘）、`peak=max(high, avg_cost)`、`bar_count=1`、`entry_date=date.strftime("%Y-%m-%d")`（`StopState.entry_date` 为 str）；**不得调用 `update(None, bar)`**（其固定 `entry=bar.close`） | `avg_cost` 部分卖出后不变，稳定 |
| **D4 评估范围** | 仅 `AssetType.STOCK` 且 `quantity > 0` 的持仓；期货/空头跳过 | 范围守卫见 D12 |
| **D5 评估顺序** | 已有状态 → `StopEngine.update(state, bar)`；`exit` → 写入闩锁原因；`hold` → 保存新状态。已闩锁的标的**不再更新状态**，每日按闩锁原因尝试清仓 | 防止原因漂移 |
| **D6 bar 口径** | 四键 OHLC 统一走 `self._exec_price(dm, kind)`（与成交价同口径，兼容 `legacy_adjustment`）；任一键缺失/NaN → 当日不判定、状态保留 | 对齐 C15；不用 `ohlc_from_data` |
| **D7 可卖判定** | 非再平衡日：退出用 `universe.sellable.loc[date]`；`sellable=False` → 不下单、状态保留、`bar_count` 照常递增（仅闩锁前）。再平衡日：目标权重由 D8 统一置 0，执行侧由 `sellable` 掩码拒单并进入既有重试（pending queue / 次日订单保留），最终成交时按 D14 写 `close_reason` | 涨停日仍可卖（C16）；再平衡日的延迟由执行掩码承担 |
| **D8 再平衡日置零** | 在行业上限投影**之后**、`build_target_positions` 之前：`target_weights = target_weights.reindex(target_weights.index.union(blocked), fill_value=0.0)`，再对 `blocked` 置 0（**不依赖 `Series.loc` 扩列语义**，显式并集）；订单生成接收 `reason_map` 并给卖出订单打 `order.reason`。当 `cfg.stops is not None` 时，再平衡开始处先把持仓域内**在途止损卖单**从两个订单簿撤销，避免重复卖出（普通订单的撤销范围保持原状） | 禁止同日重建（P-045 D7）；解决域外持仓撤单缺口 |
| **D9 非再平衡日清仓** | 对每个闩锁标的构造 `TargetPosition(stock=code, current_quantity=qty, target_quantity=0, price=price, weight=0.0, is_exit=True)`（**关键字构造**），调用 `_generate_rebalance_orders`（**仅全量清仓**，不依赖 sizing/整手）并传 `reason_map={code: 闩锁原因}`；`execution_policy` 路径不参与止损清仓 | 语义最小、可审计 |
| **D10 双簿去重** | 下单前检查 `pending_queue.get_pending_orders(stock, SELL)` 与 `_next_day_orders`；已有在途卖单 → 跳过（状态保留）。持仓数量判定统一用 `tracker.get_position(stock)`（`get_all_positions()` 过滤 `quantity<=0`，不能用于清零判断） | `add_order` 无去重（C17）；`get_all_positions` 语义见 tracker L425-438 |
| **D11 订单打标** | `PendingOrder.__init__` 新增 `self.reason: str = ""`（避免动态属性触发 mypy；`LayerDumper` 的 `getattr` 默认值不变）；所有退出订单在创建时打标：止损清仓 = 闩锁原因，普通再平衡卖出 = `"rebalance"`；`_force_liquidation` 直接成交路径不变 | `reason` 列自此有信息量（P-061 O2） |
| **D12 范围守卫** | `cfg.stops is not None` 且（`allow_negative_stock_positions=True` 或 `futures_symbols` 非空）→ `setup()` 抛 `ValueError` | 与 P-050 V3 拒绝同型，避免半支持 |
| **D13 V3 拒绝** | `engine_v3_vector.__init__` 的局部 `unsupported` 列表加入 `"stops"`（读取 `cfg.get("stops")`） | 真正生效的是局部列表（C13） |
| **D14 close_reason 写入** | 两条成交回调（`_process_pending_orders` L1379-1384 / `_execute_next_day_orders` L2030-2034）在 `tracker.execute_trade` 后：若订单 `reason ∈ CLOSE_REASONS` 且 `tracker.get_position(stock)` 为空或 `abs(quantity) < 1e-9` → `trace.on_close(date, stock, reason)` | 成交日语义；部分成交不写；`get_position` 是唯一可读到清零持仓的入口 |
| **D15 trace 闭集** | `CLOSE_REASONS` 扩为 8 值：`rebalance / stop_loss / trailing_stop / take_profit / time_stop / final_liquidation / delisted / unknown`；同步修改 `tests/test_p061_trace_collector.py:264` 断言 | 闭集外仍落 `unknown` |
| **D16 非再平衡日目标行** | 触发日补发 `trace.on_targets(date, rows)`：`target_weight=0 / target_qty=0 / current_qty=持仓 / is_exit=True / 三掩码`；`signal` 取当日 `daily_signal`（无则 None） | 保持「目标 → 订单」链路完整 |
| **D17 状态清理** | `_sync_stop_states()` 在日末执行：`tracker.get_position(code)` 为空或 `abs(quantity) < 1e-9` 或标的不再是股票多头 → 删除状态与闩锁 | 触发时不删；撤单/过期后可重试 |
| **D18 日志与可观测** | 首次闩锁记 `logger.info`（code/reason/entry/date）；评估异常按 `day_error_mode` 处理（默认 report） | 与既有诊断策略一致 |

---

## 4. 不变式 I1-I10

| ID | 不变式 |
|---|---|
| I1 | `cfg.stops is None` → `_evaluate_stops` 立即返回空 dict；不产生任何订单、trace 行或日志 |
| I2 | 默认配置下 `trades.csv` / snapshots / golden 22 / P-059 63 逐位不变；trace **关闭时零 I/O**；trace 开启时 `close_reason` 可能新增 `rebalance`/`stop_*` 值（仅追溯产物，非交易行为，见 D11/D14） |
| I3 | 触发日 T 只产生「目标/订单」，成交最早 T+1 开盘（无前视） |
| I4 | 闩锁原因在持仓清零前不变；同一标的同一时刻**跨双订单簿**最多一条在途卖出（再平衡开始时先撤销在途止损卖单，再统一由 D8 生成） |
| I5 | 再平衡日：闩锁标的最终目标权重为 0（位于所有缩放层之后） |
| I6 | 闩锁前：`sellable=False` 或 bar 缺失 → 不下单，状态与 `bar_count` 保留/递增；闩锁后不再推进 `bar_count`，只重复尝试清仓 |
| I7 | 状态删除仅由持仓清零触发，与订单撤销/过期无关 |
| I8 | `close_reason` 仅在成交后持仓为 0 时写入，且值 ∈ `CLOSE_REASONS` |
| I9 | V3 / 期货 / 负持仓研究模式下配置 `stops` → 构造期失败，不静默 |
| I10 | `StopConfig` 经 CLI / `create_from_dict` 构造时均走 `__post_init__` 校验 |

---

## 5. 测试映射（31 例，`tests/test_p061_7_stops_wiring.py`）

| 组 | 例 | 断言 |
|---|---|---|
| A 配置（6） | A1 默认 None | `cfg.stops is None`；引擎无状态机 |
| | A2 `create_from_dict` | dict → `StopConfig` 实例；阈值正确 |
| | A3 非法阈值 | `create_from_dict` 抛 `ValueError`（走 `__post_init__`） |
| | A4 CLI flags | 解析后 `cfg.stops` 字段齐全 |
| | A5 manifest | `manifest["config"]["stops"]` 为 dict（非 None 时） |
| | A6 V3 拒绝 | `EngineV3({"stops": {...}})` → `ValueError` |
| B 状态机（8） | B1 入场价 | 首日状态 `entry=avg_cost`、`peak>=entry`、`bar_count=1` |
| | B2 固定止损（盘中） | low 跌破 → 次日卖单；reason `stop_loss` |
| | B3 固定止损（跳空） | open 低于阈值 → 触发 |
| | B4 止盈 | high 达阈值 → `take_profit` |
| | B5 移动止损 | 激活后回撤 → `trailing_stop` |
| | B6 时间止损 | `bar_count>=N` → `time_stop` |
| | B7 优先级 | 同日 SL+TP → `stop_loss`（P-045 D6） |
| | B8 建仓日免疫 | 建仓日大跌不触发 |
| C 订单（8） | C1 再平衡日置零 | 行业上限之后权重为 0；无买入 |
| | C2 非再平衡日清仓 | 只生成该标的 SELL，其他持仓不动 |
| | C3 双簿去重 | 已有在途 SELL → 不重复下单 |
| | C4 sellable vs buyable | 涨停日（buyable=False）仍可卖 |
| | C5 跌停延迟 | 非再平衡日 `sellable=False` → 无订单、状态保留；再平衡日则出单后在执行侧拒单并重试 |
| | C6 同日重建禁止 | 再平衡日闩锁标的最终权重 0，信号重新选中也不买入 |
| | C7 撤单/过期重试 | 止损卖单被再平衡撤销或过期 → 次日重新触发 |
| | C8 全量清仓 | 卖出数量 = 当前持仓（不依赖整手/缓冲） |
| D trace（4） | D1 close_reason=stop | 成交日持仓清零 → `trace_day.close_reason` |
| | D2 close_reason=rebalance | 普通再平衡退出同样记录 |
| | D3 闭集 | `CLOSE_REASONS` 恰 8 值；未知值 → `unknown` |
| | D4 非再平衡目标行 | 触发日 `trace_day` 有 `is_exit=True` 行 |
| E 零行为（3） | E1 双跑一致 | `stops=None` 两次运行 trades/snapshots 逐字节一致 |
| | E2 trace 关闭零 I/O | `audit_trace_dir=None` 时无 `trace_*.csv` / 无 close_reason 变化 |
| | E3 事件/风险不动 | `event_log` / `risk_manager` 输出不变 |
| F 范围（2） | F1 期货拒绝 | `futures_symbols` + stops → `ValueError` |
| | F2 负持仓拒绝 | `allow_negative_stock_positions=True` + stops → `ValueError` |

> 31 例为设计目标；Step 7 CHECKLIST 冻结最终编号与 collect 数。

---

## 6. 门禁目标（Step 9 冻结）

| 门禁 | 基线（2026-12-02） | 目标 |
|---|---|---|
| pytest collect | 1594 | **1625**（+31） |
| passed | 1593 + 1 skipped | 1624 + 1 skipped |
| `-k golden` | 22 | **22 零重录** |
| `-k p059` | 63 | **63 不变** |
| mypy（14 目录） | 165 files 0 | **165·0**（无新模块） |
| black | 339 unchanged | **340**（+1 新测试文件） |
| `tests/*.py`（全文件） | 170 | **171** |
| `tests/test_*.py` | 159 | **160** |
| lint-imports | 3 kept | 3 kept |
| `uv lock --check` | exit 0 | exit 0 |

---

## 7. 风险与回退

| 风险 | 缓解 |
|---|---|
| 默认路径意外行为变化 | I1/I2 + E 组；`_evaluate_stops` 首行 `if cfg.stops is None: return {}` |
| 止损与再平衡订单重复 | D10 双簿去重 + C3 |
| 涨跌停/停牌处理错误 | D7 用 `sellable`；C4/C5 |
| `legacy_adjustment` 口径错配 | D6 统一 `_exec_price` |
| trace 闭集扩展破坏既有断言 | D15 明确同步修改 1 处断言；其余测试用 `in` 判断 |
| 配置序列化破坏指纹测试 | C14：测试只断言前缀/相等；A5 锁 manifest 结构 |
| 回退 | 删除/禁用 `cfg.stops` 即回到改造前；代码级无迁移、无落盘格式变化 |

---

## 8. U-U7 裁决关闭表

| ID | 结论 |
|---|---|
| U-U7-1 | 每交易日收盘后评估（D2/D5） |
| U-U7-2 | `avg_cost` 手工构造状态（D3） |
| U-U7-3 | 建仓日不判触发（D3） |
| U-U7-4 | 成交日 `quantity==0` 写 `close_reason`（D14） |
| U-U7-5 | 动态属性 `order.reason`（D11） |
| U-U7-6 | 双订单簿去重（D10） |
| U-U7-7 | 状态随持仓清零删除，撤单/过期可重试（D17） |
| U-U7-8 | 退出用 `sellable`；bar 缺失保留状态（D7/D6） |
| U-U7-9 | 再平衡日所有层之后置零；非再平衡日最小清仓（D8/D9） |
| U-U7-10 | V1 仅股票多头；期货/负持仓 fail-fast（D4/D12） |
| U-U7-11 | 配置面 + `create_from_dict` 前置分支 + CLI flags（D1） |
| U-U7-12 | 闭集 8 值 + 非再平衡日目标行（D15/D16） |
| U-U7-13 | 止损独立于再平衡提前返回；日末清理（D17/§2） |
| U-U7-14 | bar 走 `_exec_price`（D6） |
| U-U7-15 | `create_from_dict` 单测（A2/A3） |

---

## 9. 余留（不在本批）

- 普通再平衡退出的 `close_reason` 本次由 D11/D14 一并覆盖；`delisted` / `final_liquidation` 路径零改动；
- `risk_manager` 诊断型止损仍只告警，不执行（O-U7-3）；
- 盘中止损、分钟级 bar、V3 支持均为未立项能力。

---

## 10. Step 4 设计复审记录（2026-12-02）

- **结论**：首轮 **FAIL**（1 P1 + 5 P2 + 1 P3）；逐条核验后：P1 **未复现**（探针：pandas `Series.loc['新标签']=0` 为扩列赋值，`{'a':0.5,'b':0.5,'c':0.0}`，无 KeyError），但采纳其意图改用显式 `reindex(union)`；其余 6 项 P2 + 1 项 P3 **全部采纳回写**。
- **逐项处置**：
  1. P1（置零 KeyError）→ **未复现**；D8 改为显式并集 reindex（不依赖扩列语义），退出单由 `holdings ∪ weights` 生成。
  2. P2（`TargetPosition` 字段错位/缺 stock）→ D9 改关键字构造并补 `reason_map`。
  3. P2（`get_all_positions` 过滤清零持仓）→ D10/D14/D17 统一 `get_position` + `abs(qty)<1e-9`。
  4. P2（frozen `StopConfig` 被递归 setattr）→ D1 明确 `pop("stops")` 前置处理；`tests/_scenarios_builder._apply_overrides` 的 dict→dataclass 缺口登记为 §7 风险，本批测试直接构造 cfg。
  5. P2（再平衡撤单不含域外持仓）→ D8 增补：`stops` 启用时先撤销持仓域内在途止损卖单。
  6. P2（I1/I2/I6 与 D 矛盾）→ I2 明确 trace 作用域（关闭零 I/O）；I6 限定「闩锁前」；D7 明确再平衡日延迟由执行掩码+重试承担。
  7. P2（`order.reason` 动态属性触发 mypy / `entry_date` 类型）→ D11 增 `PendingOrder.reason` 字段；D3 改 `strftime`。
  8. P3（测试重复/命名/计数）→ E2 改为「trace 关闭零 I/O」；C5/C6 措辞重写；门禁基线按实测修正（tests 170/159、black 339）。
- **新增风险登记**：`tests/_scenarios_builder._apply_overrides` 不支持 dict→`StopConfig`（若后续用场景库覆盖 stops，需补分支）。
- **复核结论**：设计层 0 未决 P1；待 Step 5 IMPL。
