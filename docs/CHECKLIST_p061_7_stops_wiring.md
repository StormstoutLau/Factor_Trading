# CHECKLIST — U-P061-7 止损接入回测主链

> 批次：U-P061-7 | 日期：2026-12-02 | 状态：Step 9 完成；门禁全绿（31/31 例 + 全量 1624+1）
> 依据：[DESIGN_p061_7](DESIGN_p061_7_stops_wiring.md) / [IMPL_p061_7](IMPL_p061_7_stops_wiring.md)

---

## A 变更面（8）

| ID | 断言 | 实测 |
|---|---|---|
| A1 | `core/config.py`：`BacktestConfig.stops` 默认 None；TYPE_CHECKING 导入 | ✅ `test_a1_default_stops_none` |
| A2 | `create_from_dict` 前置 `pop("stops")`，dict → `StopConfig`，非法阈值抛 `ValueError` | ✅ `test_a2`（dict 构造）/ `test_a3`（0.0 → ValueError） |
| A3 | `cli.py`：5 个止损 flags；任一给值构造 `StopConfig`，全空为 None | ✅ `test_a4_cli_flags_build_stop_config`（含全空 → None） |
| A4 | `core/pending.py`：`PendingOrder.__init__` 有 `self.reason: str = ""` | ✅ 静态核对 L91-93；mypy 0 |
| A5 | `core/trace.py`：`CLOSE_REASONS` 恰 8 值 | ✅ `test_d3_close_reasons_closed_set` |
| A6 | `core/engine_v3_vector.py`：`stops` 非空 → `ValueError` | ✅ `test_a6_v3_rejects_stops` |
| A7 | `core/interfaces.py`：`get_pending_orders` 可选 `stock/side` 参数 | ✅ 静态核对 Protocol 签名；mypy core 0 |
| A8 | `core/engine_v2.py`：`setup()` 期货/负持仓 fail-fast + dict 归一化 | ✅ `test_f1`（期货）/ `test_f2`（负持仓）；dict → `StopConfig` 归一化 L305-309 静态核对 |

## B 行为断言（12）

| ID | 断言 | 实测 |
|---|---|---|
| B1 | `stops=None` → `_evaluate_stops` 首行返回空 dict，零 I/O | ✅ `test_e3`（`_stop_engine is None` + 两 dict 空）+ L1510-1511 静态核对 |
| B2 | 新状态 `entry=avg_cost`、`peak=max(high, avg_cost)`、`bar_count=1`、`entry_date` 为 str | ✅ `test_b1`（entry=10.0 / bar_count=1 / entry_date=`2024-01-03`） |
| B3 | 建仓日不判触发（无 `exit`） | ✅ `test_b8_entry_day_immunity` |
| B4 | 固定止损（盘中 / 跳空）触发 → 次日 SELL | ✅ `test_b2`（盘中 low）/ `test_b3`（跳空 open） |
| B5 | 止盈 / 移动止损 / 时间止损分别触发，原因正确 | ✅ `test_b4`（take_profit）/ `test_b5`（trailing，峰值日不误触发）/ `test_b6`（time_stop） |
| B6 | 同日 SL+TP 优先级 `stop_loss` | ✅ `test_b7_priority_stop_loss_over_take_profit` |
| B7 | 闩锁后原因不变；持仓清零前不删除状态 | ✅ `test_c7`（重触发原因不变）+ `test_c2`（卖出前状态保留，成交后才 sync） |
| B8 | 再平衡日：闩锁标的最终权重 0（行业上限之后），无买入 | ✅ `test_c1`（`_last_targets.weight==0` + SELL 单）/ `test_c6`（sides 仅 BUY,SELL，无同日重建） |
| B9 | 非再平衡日：只生成触发标的全量 SELL | ✅ `test_c2`（N_days：trades=`BUY,SELL`，qty 相等，SELL 于 `2024-01-05`） |
| B10 | 双簿去重：已有在途 SELL → 不重复下单 | ✅ `test_c3`（pending queue 在途卖单，重复调用计数不变） |
| B11 | `sellable=False`：非再平衡日不下单；再平衡日执行侧拒单并重试 | ✅ `test_c5`（跌停 defer → 次日重试）+ `test_b3`（再平衡日跌停开盘仍闩锁，次日路径成交） |
| B12 | `bar` 四键 NaN/缺失 → 不判定、状态保留 | ✅ L1534-1541 静态核对（`None`/`isna` → continue；DESIGN 测试映射未列独立用例） |

## C trace 与订单（5）

| ID | 断言 | 实测 |
|---|---|---|
| C1 | 成交日持仓清零 → `close_reason ∈ {stop_*, rebalance}` | ✅ `test_d1`（stop_loss 恰 1 行 @ `2024-01-05`）/ `test_d2`（rebalance 恰 1 行） |
| C2 | `CLOSE_REASONS` 闭集外 → `unknown`（既有语义不变） | ✅ `tests/test_p061_trace_collector.py`（既有闭集外用例，本批同步 8 值断言）+ `test_d3` |
| C3 | 非再平衡日触发 → `trace_day` 有 `is_exit=True` 目标行 | ✅ `test_d4`（day2 行 `is_exit=True` / `target_weight=0.0`） |
| C4 | `order.reason`：stops 启用时止损单=闩锁原因、普通卖出=`rebalance`；未启用时为空 | ✅ `test_d1/d2` 经 `_record_close_reason` 间接锁死 + L1500-1506 静态核对 |
| C5 | `_force_liquidation` / 退市路径零改动 | ✅ `git diff core/engine_v2.py` 未触碰该函数/路径；golden 22 零重录（含 G7） |

## D 测试（31 例）

| ID | 断言 | 实测 |
|---|---|---|
| D1 | A1-A6 配置组 6 例 | ✅ 6/6 passed |
| D2 | B1-B8 状态机组 8 例 | ✅ 8/8 passed |
| D3 | C1-C8 订单组 8 例 | ✅ 8/8 passed |
| D4 | D1-D4 trace 组 4 例 | ✅ 4/4 passed |
| D5 | E1-E3 零行为组 3 例 | ✅ 3/3 passed |
| D6 | F1-F2 范围组 2 例 | ✅ 2/2 passed |

合计：`tests/test_p061_7_stops_wiring.py` **31 passed**（9.25s）。

## E 门禁（7）

| ID | 断言 | 实测 |
|---|---|---|
| E1 | collect **1625**（1594 + 31） | ✅ 1625 |
| E2 | 全量 passed **1624 + 1 skipped** | ✅ 1624 passed + 1 skipped（`MPLBACKEND=Agg`；缺 Tk 环境需该变量，与 P-004/P-011 历史口径一致） |
| E3 | `-k golden` **22 零重录** | ✅ 22 passed（1603 deselected），`tests/golden/` 零 diff |
| E4 | `-k p059` **63** | ✅ 63 passed（1562 deselected） |
| E5 | mypy 14 目录 **165 files 0** | ✅ 165 files 0 |
| E6 | black **340** | ✅ 340 unchanged |
| E7 | lint-imports 3 kept / `uv lock --check` exit 0 | ✅ 3 kept, 0 broken / Resolved 139 packages |

## F 零行为与回退（3）

| ID | 断言 | 实测 |
|---|---|---|
| F1 | `stops=None` 两次运行 trades/snapshots 逐字节一致 | ✅ `test_e1_default_none_deterministic`（`assert_frame_equal` ×2） |
| F2 | trace 关闭时无 `trace_*.csv` 新产物 | ✅ `test_e2_trace_disabled_zero_io`（`rglob == []`） |
| F3 | 文档登记：默认零行为、回退方式、余留（risk_manager 诊断型止损不执行） | ✅ Step 10 本批收口（PROGRESS §1.4 / §3.117、CHANGELOG） |

## G Step 10 验收记录（2026-12-02）

| 项 | 结果 |
|---|---|
| 变更面 | 实现 7 文件（`core/config.py` / `core/engine_v2.py` / `core/engine_v3_vector.py` / `core/interfaces.py` / `core/pending.py` / `core/trace.py` / `cli.py`）+ 测试 2 文件（新增 31 例 / 既有闭集断言同步）+ 文档 4 份 + CHANGELOG/PROGRESS |
| 测试 | 新增 **31/31**；全量 **1624 passed + 1 skipped**（collect 1625）；golden **22 零重录**；p059 **63** |
| 类型 / 格式 | mypy 14 目录 **165 files 0**；black **340 unchanged** |
| 边界 / 锁文件 | lint-imports **3 kept / 0 broken**；`uv lock --check` exit 0 |
| 台账 | PROGRESS §1.4（U-P061-7 → done）+ §3.117；CHANGELOG Unreleased/Added |
| 判定 | **PASS**（默认零行为已验证；行为变更仅在显式配置 `stops` 时发生）；待用户授权提交 |
