# RESEARCH — U-P061-7 止损接入回测主链（Step 1 调研）

> **批次**：U-P061-7（P2，行为变更批）
> **日期**：2026-12-02
> **状态**：Step 1 调研完成；**Step 2 异构复审 PASS-WITH-COMMENTS（2026-12-02，独立 agent）**——C1-C14 全命中、0 P1；8 项 P2/P3 已回写（见 §10）。**未写代码**
> **触发**：用户 2026-12-02 选择「U-P061-7 止损接入主链」作为下一批任务
> **上游**：[RESEARCH_p061 §13.8](RESEARCH_p061_observability_traceability.md) 能力上限 1；[DESIGN_p045](DESIGN_p045_timing_stops.md) D6/D7；[APPENDIX_p045_external_calibration](APPENDIX_p045_external_calibration.md)

---

## 1. 问题陈述

`core/stops.py`（P-045）实现了固定止损 / 移动止损 / 止盈 / 时间止损的完整状态机与矩阵级叠加，但**从未被 `core/engine_v2.py` 引用**。因此：

1. 用户配置的止损参数（若通过 `apply_stops` 在策略侧调用）只会把目标权重置 0，进入引擎后与普通再平衡**完全无差别**；
2. 若用户从未在策略侧调用 `apply_stops`，则止损**完全不生效**；
3. P-061 的 `CLOSE_REASONS` 中 `stop_loss / trailing_stop / take_profit / time_stop` 四个值永远不会出现（当前闭集甚至不含它们），平仓原因不可追溯。

本批目标：把 `StopEngine` 以 **opt-in** 方式接入 V2 回测主链，行为变更仅在显式配置 `stops` 时发生；默认 `None` 时**逐位不变**。

---

## 2. 代码事实（C1-C14）

| ID | 事实 | 证据 |
|---|---|---|
| C1 | `core/stops.py` 为纯函数模块：`StopConfig`（5 字段正数阈值 + `__post_init__` 校验）、`StopBar`、`StopState`（JSON 往返）、`StopDecision`、`StopTrigger`、`StopResult`、`StopEngine.update`（SL → trailing → TP → time，建仓日免疫）、`apply_stops`（矩阵级、`tradable` 延迟退出、退出日禁止同日重建）、`ohlc_from_data`（四键 `raw`） | [stops.py L20-262](file:///f:/Coding/Factor_Trading_v3.0/core/stops.py#L20-L262) |
| C2 | **生产代码零引用**：全仓 `apply_stops` / `StopEngine` 仅出现在 `tests/test_p045_timing_stops.py`、`tests/test_p051b_end_to_end.py`、`tests/test_p059_scenarios.py`、`scripts/external_benchmark/verify_p045.py` | grep 结果（2026-12-02） |
| C3 | 另有独立的**诊断型**止损：`core/risk_manager.StopLossConfig`（**负号**约定，`-0.10`）；引擎每日只 `logger.warning` 风险动作，**不执行** | [risk_manager.py L83-113](file:///f:/Coding/Factor_Trading_v3.0/core/risk_manager.py#L83-L113)；[engine_v2.py L904-909](file:///f:/Coding/Factor_Trading_v3.0/core/engine_v2.py#L904-L909) |
| C4 | 日循环顺序：退市结算 → 次日开盘订单 → 待执行队列 → 期货结算 → 再平衡触发判定 → `_execute_rebalance` → 收盘盯市 → trace 日末 → 诊断型风控 | [engine_v2.py L828-907](file:///f:/Coding/Factor_Trading_v3.0/core/engine_v2.py#L828-L907) |
| C5 | 再平衡管道：信号 → 优化器（或 weights 直出）→ sizing → overlay → 股票负权重截断 → 行业上限投影 → `build_target_positions` → trace `on_targets` → 订单生成 | [engine_v2.py L1466-1783](file:///f:/Coding/Factor_Trading_v3.0/core/engine_v2.py#L1466-L1783) |
| C6 | `build_target_positions`：目标权重为 0 且有持仓 → `target_quantity=0 / is_exit=True`；退出项不要求价格有效 | [target_positions.py L43-180](file:///f:/Coding/Factor_Trading_v3.0/core/target_positions.py#L43-L180) |
| C7 | 订单生成 `_generate_rebalance_orders`（先卖后买）；两条执行路径：`pending_queue.add_order` 或 `_execute_order_next_open`（次日开盘）；订单在**次日开盘**成交 | [engine_v2.py L1862-1909](file:///f:/Coding/Factor_Trading_v3.0/core/engine_v2.py#L1862-L1909) |
| C8 | 再平衡开始时会撤销未执行订单（`pending_queue.cancel_orders` / `_cancel_next_day_orders`）；后者**只豁免** `_kind ∈ {"liquidation","roll"}`，普通卖单会被撤销；过期机制同样只豁免这两类 | [engine_v2.py L1481-1487](file:///f:/Coding/Factor_Trading_v3.0/core/engine_v2.py#L1481-L1487)、[L1185-1251](file:///f:/Coding/Factor_Trading_v3.0/core/engine_v2.py#L1185-L1251) |
| C9 | `CLOSE_REASONS = {"rebalance","final_liquidation","delisted","unknown"}`（**仅 4 值**，不含四个 stop 值）；闭集外由 `on_close` 映射为 `unknown` 并累计 `_unknown_reasons`；**`on_close` 唯一调用点**是 `_force_liquidation`（末日强平 / 退市结算） | [trace.py L97](file:///f:/Coding/Factor_Trading_v3.0/core/trace.py#L97)、[L347-356](file:///f:/Coding/Factor_Trading_v3.0/core/trace.py#L347-L356)；[engine_v2.py L1060-1067](file:///f:/Coding/Factor_Trading_v3.0/core/engine_v2.py#L1060-L1067) |
| C10 | `trace.on_targets` 仅在 `_execute_rebalance` 内调用；非再平衡日产生的订单在 `trace_day` 中没有对应目标行（只有 `trace_order` 行） | [engine_v2.py L1724-1768](file:///f:/Coding/Factor_Trading_v3.0/core/engine_v2.py#L1724-L1768) |
| C11 | `Position.avg_cost` 为金额加权建仓均价（不含费用），持仓清零时置 0 | [tracker.py L34-53](file:///f:/Coding/Factor_Trading_v3.0/core/tracker.py#L34-L53)、[L148-204](file:///f:/Coding/Factor_Trading_v3.0/core/tracker.py#L148-L204) |
| C12 | `BacktestConfig` **无** `stops` 字段；`create_from_dict` 为通用递归，属性为 `None` 时无法用 dict 构造嵌套 dataclass（会把 dict 直接赋给字段）；CLI `run` **无 `--config`**，也无任何止损参数 | [config.py L445-560](file:///f:/Coding/Factor_Trading_v3.0/core/config.py#L445-L560)、[L572-591](file:///f:/Coding/Factor_Trading_v3.0/core/config.py#L572-L591)；[cli.py L290-327](file:///f:/Coding/Factor_Trading_v3.0/cli.py#L290-L327) |
| C13 | V3 向量引擎在构造函数中显式拒绝不支持的能力（现有 `futures_symbols` / `allow_negative_stock_positions` 两项） | [engine_v3_vector.py L222-241](file:///f:/Coding/Factor_Trading_v3.0/core/engine_v3_vector.py#L222-L241) |
| C14 | manifest 通过 `_jsonable` 递归序列化 config（dataclass 字段自动展开）；`input_fingerprint` 包含 config，但测试只断言前缀与两次运行相等，不硬编码值 | [manifest.py L33-48](file:///f:/Coding/Factor_Trading_v3.0/core/manifest.py#L33-L48)、[L157-164](file:///f:/Coding/Factor_Trading_v3.0/core/manifest.py#L157-L164)；`tests/test_manifest.py` |
| C15 | `_exec_price` 在 `legacy_adjustment=True` 时返回复权价，否则 `raw`；成交与 `avg_cost` 走该口径 | [engine_v2.py L811-815](file:///f:/Coding/Factor_Trading_v3.0/core/engine_v2.py#L811-L815) |
| C16 | `universe.tradable = buyable & sellable`；涨停日 `buyable=False` 但仍可卖 → 退出判定必须用 `sellable` 而非 `tradable` | [universe_filter_clean.py L490-491](file:///f:/Coding/Factor_Trading_v3.0/filter/universe_filter_clean.py#L490-L491) |
| C17 | 两个订单簿并存：`pending_queue` 仅在注入或 `enable_pending_orders=True` 时存在（L377-385）；`add_order` **无去重**（pending.py L295-314）；成交回调位于 `_process_pending_orders` L1379-1384 与 `_execute_next_day_orders` L2030-2034 | [engine_v2.py L377-385](file:///f:/Coding/Factor_Trading_v3.0/core/engine_v2.py#L377-L385)；[pending.py L295-314](file:///f:/Coding/Factor_Trading_v3.0/core/pending.py#L295-L314)；[engine_v2.py L1379-1384](file:///f:/Coding/Factor_Trading_v3.0/core/engine_v2.py#L1379-L1384)、[L2030-2034](file:///f:/Coding/Factor_Trading_v3.0/core/engine_v2.py#L2030-L2034) |

---

## 3. 缺口清单（G-U7-1..10）

| ID | 缺口 | 影响 | 严重度 |
|---|---|---|---|
| **G-U7-1** | 引擎零接线 → 止损配置静默失效 | 用户以为有止损保护，回测/实盘都没有 | **P1（本批主目标）** |
| G-U7-2 | 无「非再平衡日」止损检查路径：当前 `_execute_rebalance` 只在 `should_trigger` 为真时调用 | 月频策略在两次调仓之间无止损保护 | P1 |
| G-U7-3 | `CLOSE_REASONS` 缺四个 stop 值；且普通再平衡退出从不调用 `on_close` | 即使接入，原因也会落为 `unknown`；`rebalance` 原因同样缺失 | P2 |
| G-U7-4 | 止损状态生命周期未定义：入场价来源、持仓清零后状态删除、状态与 `target_weights` 的边界 | 状态泄漏 / 错误入场价导致止损失真 | P2 |
| G-U7-5 | 订单去重与再触发：同一标的已有在途卖单时不得重复下单；卖单被再平衡撤销或过期后应继续受止损保护 | 重复卖出（依赖 clamp 兜底）或撤单后失去保护 | P1 |
| G-U7-6 | 不可交易延迟：停牌/跌停时 `tradable=False` 应保留状态并顺延（对齐 P-045 D7），而非删除状态 | 跌停日触发即「忘记」止损 | P2 |
| G-U7-7 | 配置面缺失：`BacktestConfig.stops` / `create_from_dict` 分支 / CLI flags | 无法从既有入口启用 | P2 |
| G-U7-8 | V3 向量引擎无止损实现，且未显式拒绝 `stops` | 静默忽略配置 | P2 |
| G-U7-9 | 再平衡日同日重建：optimizer 可能再次选中刚触发止损的标的，必须在所有权重层**之后**归零 | 卖出次日即买回，止损形同虚设 | P2 |
| G-U7-10 | 范围：期货 / 股票空头 / `allow_negative_stock_positions` 的止损语义未定义 | 错误地把多头状态机套到空头 | P2（建议 V1 显式排除） |
| G-U7-11 | 价格口径错配：`ohlc_from_data` 固定 `raw`，而 `legacy_adjustment=True` 时成交价与 `avg_cost` 为复权价 | 止损阈值与成交价错配 → 误触发/漏触发 | P2 |
| G-U7-12 | 退出判定误用 `tradable`：涨停日 `buyable=False` 但 `sellable=True`，用 `tradable` 会错失可卖窗口 | 该卖不卖 | P2 |
| G-U7-13 | `_execute_rebalance` 有 4 处提前返回（无可交易股票 / 优化失败 / 缺收盘价 / 行业上限不可行）；若止损状态在触发时即删除，当日无法生成清仓单 | 触发后状态丢失，止损失效 | P2 |
| G-U7-14 | `execution_policy` 路径与旧路径共用订单簿，但 `add_order` 无去重；止损需跨 `pending_queue` 与 `_next_day_orders` 双簿去重 | 重复卖出 / 订单簿语义冲突 | P2 |

---

## 4. 方案选项

| 方案 | 做法 | 优点 | 致命问题 | 结论 |
|---|---|---|---|---|
| **M-A 引擎内流式状态机（推荐）** | 引擎持有 `StopEngine` + `states`；每个交易日收盘后（再平衡前）评估当日 OHLC；触发 → 当日目标权重归零（再平衡日）或直接生成最小清仓订单（非再平衡日）；沿用次日开盘成交 | 覆盖 daily/weekly/monthly 全部频率；无前视（T 日收盘判定 → T+1 开盘成交）；复用既有订单执行路径 | 需定义订单标记、去重、延迟、状态同步 | **推荐** |
| M-B 矩阵预叠加 | 运行前对 `_composite_signal` 调 `apply_stops` | 复用 P-045 现成函数 | **仅 weights 模式可行**，且 signal 矩阵常含 NaN 会被 `apply_stops` 严格校验拒绝；scores 模式下目标权重由优化器/sizing/overlay/行业上限动态产生，无法预计算；会绕过 sizing/overlay | 否决 |
| M-C 保持现状（策略侧自行调用） | 文档声明「请在策略内调用 `apply_stops`」 | 零改动 | 引擎无法保证；trace 仍无原因；用户已配置却无效的缺陷不关闭 | 否决（本批即为关闭该缺口） |

---

## 5. 关键裁决项（U-U7-1..12，建议值待 Step 3 定案）

| ID | 问题 | 建议 |
|---|---|---|
| U-U7-1 | 评估频率 | **每交易日收盘后**（在再平衡触发判定之前），与是否调仓无关 |
| U-U7-2 | 入场价来源 | `Position.avg_cost`（实际建仓均价，费用不计；部分卖出后不变，tracker L170-180）优先。**不得走 `update(None, bar)`**——它固定 `entry=bar.close`；应由引擎手工构造 `StopState(entry=avg_cost, peak=max(high, avg_cost), bar_count=1, entry_date=首个观测日)` |
| U-U7-3 | 建仓日是否判触发 | 不判（新状态当日只登记，不调 `update`），与 P-045 D6 建仓免疫一致 |
| U-U7-4 | 触发日 vs 成交日的 `close_reason` | 在**实际持仓清零的成交日**写 `on_close`（与 `_force_liquidation` 同日语义一致）；插入点 = `_process_pending_orders` 成交回调（L1379-1384）与 `_execute_next_day_orders` 成交回调（L2030-2034），在 clamp/部分成交后以 `tracker` 持仓数量 `== 0` 判定。触发日通过订单 `reason` 属性体现 |
| U-U7-5 | 订单标记方式 | 订单对象动态属性 `order.reason = "stop_loss"` 等（`LayerDumper` 已 `getattr(order, "reason", "rebalance")`，P-061 O2）；或在 `_next_day_orders` 条目加 `_reason`。**不改 `PendingOrder` 构造签名**优先 |
| U-U7-6 | 去重 | 同一标的已有在途 `SELL`（**同时检查** `pending_queue.get_pending_orders(stock, SELL)` 与 `_next_day_orders`）→ 跳过下单，保留状态 |
| U-U7-7 | 撤销/过期后的行为 | 状态在持仓清零前**不删除**；被再平衡撤销或过期后下一交易日重新判定（time_stop 必然重触发；SL/trailing 视当日 bar 而定） |
| U-U7-8 | 不可交易延迟 | 退出判定用 **`sellable`**（`tradable = buyable & sellable`，涨停日仍可卖）；`sellable=False` 或 bar 缺失 → 不下单、保留状态、`bar_count` 照常递增（P-045 F-S4-P045-4） |
| U-U7-9 | 市值/置零边界 | 再平衡日：在行业上限投影**之后**、`build_target_positions` 之前把触发标的权重置 0（禁止同日重建）；非再平衡日：仅对触发标的构造 `TargetPosition(current, 0, price, 0.0, True)` 调 `_generate_rebalance_orders`（仅限全量清仓，不依赖 sizing/整手） |
| U-U7-10 | 范围 | V1 仅**股票多头**；`AssetType != STOCK`、`quantity <= 0`、`allow_negative_stock_positions=True` 时不评估。V3 显式拒绝 `stops`：加入 `__init__` 内真正生效的局部 `unsupported` 列表（L231-241），不是仅文档性的 `unsupported_features` |
| U-U7-11 | 配置面 | `BacktestConfig.stops: StopConfig \| None = None`（TYPE_CHECKING 导入）；`create_from_dict` 中 `stops` 分支必须**先于**通用递归（通用递归遇 `None` 会把 dict 直接 setattr，绕过 `__post_init__`）；CLI 增 `--stop-loss / --trailing-stop / --take-profit / --time-stop-days / --trailing-activate`（全部可选，任一给值才构造 `StopConfig`） |
| U-U7-12 | trace 增强 | `CLOSE_REASONS` 扩为 8 值（+4 stop）；同步更新 `tests/test_p061_trace_collector.py` 的闭集断言；非再平衡日可选补发一条 `trace_day` 目标行（`target_weight=0 / target_qty=0 / is_exit=True`）以保持「目标 → 订单」链路完整 |
| U-U7-13 | 与再平衡提前返回解耦 | 止损评估与清仓**独立于** `_execute_rebalance` 的 4 处提前返回；状态只在日末同步（持仓数量 `== 0`）时删除，触发本身不删状态 |
| U-U7-14 | OHLC 口径 | 止损 bar 四键统一走 `self._exec_price(dm, kind)`（legacy 开关与成交价一致），**不用** `ohlc_from_data`（固定 raw）；若 `legacy_adjustment=True` 且实现成本高，可 fail-fast 声明不支持组合 |
| U-U7-15 | 配置测试 | `create_from_dict({"stops": {...}})` 单测锁定 `StopConfig` 实例 + 非法阈值触发 `__post_init__` `ValueError` |

---

## 6. 影响面与兼容性

| 面 | 影响 | 保护 |
|---|---|---|
| 默认行为 | `stops=None` → 零代码路径（仅多一次 `if`），`trades.csv` / snapshots / golden 22 / P-059 63 例**逐位不变** | I2 硬约束 |
| manifest | config 增加 `stops: null` 键 → `input_fingerprint` **值改变**（不是行为变化）；测试只断言前缀/两次相等 | 无需重录；RESEARCH 声明 |
| trace | 闭集 4 → 8 值；既有 `test_p061_trace_collector.py:264` 断言需同步 | 显式列出 |
| V3 | `stops` 配置存在时 `ValueError`（与 P-050 同型） | I-P050-8 先例 |
| CLI | 新增可选 flags，不改变现有 `run` 语义 | 零默认影响 |
| 期货/空头 | 不评估；`allow_negative_stock_positions` 下如配置 stops → 启动 fail-fast 或 warning（DESIGN 定） | U-U7-10 |

---

## 7. 门禁基线（2026-12-02，HEAD `ee37aea`）

| 门禁 | 当前读数 |
|---|---|
| pytest collect | **1594**（本地 `--collect-only`） |
| mypy（CI 同口径 14 目录） | **165 files, 0 errors** |
| golden | 22（待复跑确认零重录） |
| `-k p059` | 63 |
| black | **339**（实测 `--check .`，含 web 新增文件 |

---

## 8. 下一步

1. ~~Step 2 调研文档异构复审~~ **已完成（PASS-WITH-COMMENTS，见 §10）**；
2. Step 3：DESIGN —— 关闭 U-U7-1..15，冻结插入点、状态同步、订单标记、trace 闭集扩展与测试映射；
3. 未写代码、未提交。

---

## 9. 观测项（非本批范围，登记备查）

| # | 观察 | 来源 |
|---|---|---|
| O-U7-1 | `engine_v2` 调 `should_trigger` 从不传 `volatility` → `ConditionalTrigger` 波动率分支永不命中 | P-061 RESEARCH §13.9 O1 |
| O-U7-2 | `PendingOrder` 无 `reason` 字段，`LayerDumper` 的 `reason` 列恒为默认值 | P-061 RESEARCH §13.9 O2 |
| O-U7-3 | `core/risk_manager.StopLossConfig`（负号、诊断型）与 `core/stops.StopConfig`（正数、执行型）并存，命名易混淆 | 本批 C3 |
| O-U7-4 | `web/streamlit_app/pages/02_Backtest_Runner.py` 生成的命令含不存在的 `--config`（U-UI-1 引入，**本批已修**：改为 `--data-dir` + 实际参数，2026-12-02） | 本批核对 C12 时发现 |

---

## 10. Step 2 异构复审记录（2026-12-02）

- **方式**：独立 agent（未参与 Step 1 撰写），逐条核对 C1-C14 / G / M / U。
- **结论**：**PASS-WITH-COMMENTS**，0 P1；8 项（5 P2 + 3 P3）全数回写：
  1. P2 `update(None, bar)` 固定 `entry=close` 与 avg_cost 方案矛盾 → U-U7-2/3 改为引擎手工构造 `StopState`（`peak=max(high, avg_cost)`）。
  2. P2 `legacy_adjustment` 口径错配 → 新增 C15 / G-U7-11 / U-U7-14（止损 bar 走 `_exec_price`）。
  3. P2 `_execute_rebalance` 4 处提前返回 → 新增 G-U7-13 / U-U7-13（状态仅日末清零，止损独立）。
  4. P2 涨停日 `tradable=False` 但可卖 → 新增 C16 / G-U7-12 / U-U7-8 改用 `sellable`。
  5. P2 `execution_policy` / `enable_pending_orders` / 双订单簿无去重 → 新增 C17 / G-U7-14 / U-U7-6。
  6. P3 `on_close` 插入点未指明 → U-U7-4 明确 L1379-1384 / L2030-2034 与 `quantity==0` 判定。
  7. P3 `create_from_dict` 分支顺序 → U-U7-11 / U-U7-15（前置分支 + 单测）。
  8. P3 V3 拒绝列表位置 → U-U7-10 指向 `__init__` 局部 `unsupported` 列表。
- **补充确认**：`Position.avg_cost` 部分卖出后不变（tracker L170-180）→ 可作稳定锚点；再平衡日置零后 `on_targets` 会如实记录 0/exit，与 U-U7-9/12 自洽；C8 的两条撤单路径在「限定标的」过滤上不对称，Step 3 需写明。
- **下一步**：Step 3 DESIGN 关闭 U-U7-1..15。
