# RESEARCH — A-01b2 V3 账务与成本边界（现金守卫 / 整手 / 成本成分 / limitations 1.2）Step 1 调研

> **批次**：A-01b2（A-01b 的第二个子批；A-01b1 已关闭）
> **日期**：2026-12-05
> **状态**：**Step 1-2 完成**（Step 2 异构复审 PASS-WITH-COMMENTS——独立 agent，0 P1 / 2 P2 / 6 P3，P2/P3 已回写，见 §13）；Step 8 一致性复审回写 C-A01b2-24 行号（L148-160 / L202-213，见 CHECKLIST_a_01b2 §15）。未写代码、未改 fixture、未提交。
> **触发**：用户「开A-01b2 执行step1 调研」。
> **上游**：[DESIGN_a_01b §2 D1/§7 M10](DESIGN_a_01b_v3_execution_semantics.md)（拆批裁决）、[DESIGN_a_01b §13 U-A01b-4/5/6/8/11](DESIGN_a_01b_v3_execution_semantics.md)（未决项移交）、[RESEARCH_a_01b §0/§5/§6/§9](RESEARCH_a_01b_v3_execution_semantics.md)、[CHECKLIST_a_01b §14.5](CHECKLIST_a_01b_v3_execution_semantics.md)（A-01b1 关闭与 A-01b2 遗留登记）、[PROGRESS §3.133](PROGRESS.md)。
> **基线**：代码语义基线 `a798c71`（A-01b1 功能提交）；文档基线 `2cf9ebc`（A-01b1 批次关闭）；工作树 clean。
> **A-01b1 已交付**：`signal_lag=1`（默认）、`mask_policy="reject"`（默认）、`limitations` schema `1.1`（12 键）。本批只研究其**明确切分出去**的三项执行/账务语义：① 现金守卫；② 100 股整手；③ 成本成分。

---

## 0. 结论摘要

A-01b1 修正了“何时买、买不买得到”，但仍未修正“**买不买得起、以什么单位买、交易成本怎么算**”。A-01a/A-01b1 已把这三项写入 `limitations` 作为免责声明，并约定拆到 A-01b2：

| 当前声明（schema 1.1） | 当前值 | 运行时真实语义 | A-01b2 待裁决 |
|---|---|---|---|
| `cash_guard` | `False` | `new_cash` 可为负，无融资成本、无拒单 | 是否加守卫、守卫算法、默认值 |
| `lot_rounding` | `False` | 目标股数为连续 float | 是否加 `lot_size=100`、取整方向、默认值 |
| `cost_model` | `"flat_rate"` | 单一 `cost_rate` 双边对称、无下限、无印花税/过户费/滑点 | 是否加 `components`、字段与默认费率 |

关键结论（置信度见 §3.2）：

- **K1（高）**：V3 的 `new_cash = cash − Σ(trade×price) − costs` 无下限（[engine_v3_vector.py L207](../core/engine_v3_vector.py#L207)）。在“首个再平衡日满仓 + 扣费”（10,000,000 × 0.001 → 约 −10,000）或“价格下跌后按前一日组合价值补仓”两种场景下必然为负。负现金等于**无成本、无保证金的隐性融资**。
- **K2（高）**：V3 目标仓位是连续股数（[L183-191](../core/engine_v3_vector.py#L183-L191)），无 `lot_size`/`floor`；V2 `build_target_positions` 多头为 `floor(raw/lot)*lot`，默认 `lot_size=100`（[target_positions.py L162-169](../core/target_positions.py#L162-L169)）。A 股竞价买入必须为 100 股整数倍（S3/S4）。
- **K3（高）**：V3 成本只有单一 `cost_rate`（默认 0.001），按 `|trade|×price×rate` 双边计（[L201-204](../core/engine_v3_vector.py#L201-L204)）；V2 为“佣金 `max(amount×rate, 5)` + 印花税（卖出单边）+ 滑点”（[execution.py L397-429](../core/execution.py#L397-L429)），且 V2 未建模过户费。现行结构与费率：佣金上限 0.3%、每笔不足 5 元按 5 元（S4/S6）；印花税自 2023-08-28 起减半至卖出单边 0.05%（S5 原文 halved 0.1%，0.05% 系推算）；过户费自 2022-04-29 起为成交金额 0.01‰ 双边（S7）。
- **K4（高）**：`limitations` 的 `cash_guard`/`lot_rounding`/`cost_model` 是模块常量（[L93-95](../core/engine_v3_vector.py#L93-L95)），不随 `cfg` 变化；即使调用方启用新语义，结果仍会声明旧值。任何语义变更必须同批升 schema 并改为运行时值。
- **K5（高）**：**默认值是否翻转**是本批唯一的爆炸半径开关。默认保持现状 → golden G4/G5、cross-engine、P-015 全零重录；默认翻转任一 → G5 必重录（首个再平衡日负现金/非整手/费率结构变化），P-015 规格需同步。拆批的初衷就是“红→绿可归因”，本批应延续。
- **K6（高）**：`_rebalance_kernel` 当前 9 参数（[L104-114](../core/engine_v3_vector.py#L104-L114)），新增守卫/整手/成本需要**改签名或改分发**；A-01b1 冻结的“kernel 零改动”在 A-01b2 不再适用。受影响调用点：引擎 1 处 + 测试 6 处（`test_a01a` 2、`test_numba_jit_performance` 3、`test_reference_diff._run_kernel` 1）+ 参考实现 5 处。
- **K7（高）**：镜像链共四处，必须同提交：`_reference_impl.ref_rebalance_kernel`（[L23-91](../tests/_reference_impl.py#L23-L91)）、`_spec.select_top`/`_simulate`（[L102-177](../scripts/external_benchmark/_spec.py#L102-L177)）、`verify_p015` 断言、`_golden_cases._run_v3`。任一处漏改，差分/规格对拍会红。
- **K8（中/低）**：三项差异的经济影响方向不可先验判定。整手/佣金下限在**小资金、高换手、多标的**下更明显；在 1000 万初始资金、50 只等权、低换手设定下多为二阶效应。本批正当性主要是**口径可执行性与可声明性**，不是“修一个必然高估的大 bug”。

**范围裁决（建议，Step 3 冻结）**：

1. **A-01b2 只做“配置面 + 运行时声明 + opt-in 实现”**：新增 `cash_guard`、`lot_rounding`/`lot_size`、`cost_model`/`cost_components`；**默认值保持 `False`/`False`/`"flat_rate"`**，`limitations` 升 schema `1.2` 并反映运行时真实值。
2. **不翻默认值**（延续 DESIGN D12 / U-A01b-8）：翻默认会造成 G5 重录 + P-015 规格改版 + cross-engine 风险评估，混在一次红→绿里不可归因；若用户要求“默认更真实”，另立 golden 裁决批。
3. **`execution_price="open"` 不纳入本批**（U-A01b-11 仍挂 A-01b2 或更后）；本批只做现金/整手/成本三项，避免与成交价路径耦合。
4. **`value_buffer` 不作为独立配置**：现金守卫已经覆盖“留现金”目标；V2 的 0.985 缓冲只作为对照口径登记（O-A01b2-4）。

---

## 1. 问题陈述

### 1.1 背景

A-01b1 关闭后，V3 的 `limitations` 已能准确声明时点与掩码，但账务三项仍是**静态声明**：

- `cash_guard=False` 声明“现金可为负”，但没有任何配置能打开守卫；
- `lot_rounding=False` 声明“连续股数”，但没有 `lot_size` 可用；
- `cost_model="flat_rate"` 声明“单一费率”，但没有成分成本模型。

A-01a DESIGN §16 与 A-01b DESIGN §1.3 已把这三项列为 A-01b2 的非目标（[DESIGN_a_01b L61-65](DESIGN_a_01b_v3_execution_semantics.md)）。A-01b2 的任务不是“让 V3 变成 V2”，而是让这三项**可选、可声明、可对拍**。

### 1.2 A-01b2 边界

| 纳入（研究/候选） | 不纳入（另立或后续） |
|---|---|
| 现金守卫：算法（缩买单/拒单/融资成本）、作用域、默认值 | 保证金账户、融资利率曲线、强平 |
| 整手：`lot_rounding`/`lot_size`、多头 `floor`、与卖零股的关系 | 组合优化器、风险模型、多资产 |
| 成本成分：`cost_model` 枚举、字段、默认费率、按笔佣金下限 | 滑点模型（冲击/波动率）、税费申报 |
| `limitations` schema `1.2` 与运行时真实值 | 把 V3 改成完整事件驱动引擎 |
| 参考镜像 / P-015 规格 / golden 的重录裁决 | `execution_price="open"`（U-A01b-11） |
| 新增定向红测试与门禁 | `sellable_mask=False` 的“清零 vs 持有”（O-A01a-1） |

### 1.3 为什么是 P2（而非 P1）

A-01b1 已关闭“不可交易/时点”两个 P1。剩余三项的严重度：

1. **负现金**（P1/P2）：在下行行情中放大回撤，结果不可与 V2/实盘对账；但 V3 定位是筛选器，且默认 `rebalance_freq=20`、`top_n=50`，负现金规模通常为费率量级（约 0.1%），不是杠杆量级。
2. **无整手**（P2）：与 A 股买入规则不符，但与 V2 的差异在 1000 万/50 只设定下是零头；小资金时影响放大。
3. **成本成分**（P2）：flat rate 与现行/V2 口径不一致；方向取决于换手与买卖结构，不能先验判定高估/低估。
4. **默认值爆炸半径**（P1，工程风险）：不翻默认是可控的；翻默认会让 G5/P-015 同时变红，失去可归因性。

### 1.4 术语

- **现金守卫（cash guard）**：在再平衡时限制买入名义额，使扣除费用后的现金不为负。
- **可用现金（available cash）**：`cash + 卖出回款 − 卖出费用`；买入费用必须由可用现金覆盖。
- **整手（lot rounding）**：目标股数按 `lot_size` 向下取整；A 股买入必须 100 股整数倍。
- **成本成分（cost components）**：佣金（含每笔下限）、印花税（卖出单边）、过户费（双边）、滑点（双边）。
- **有效费率（effective cost rate）**：守卫估算时把成分成本折算为名义额的保守比例。

---

## 2. 代码事实（C-A01b2-1..34）

> 证据级别：**E3 静态读码**；行号绑定 `a798c71`（代码）/`2cf9ebc`（文档）。本 session 未执行 `pytest`/仓内脚本；最近一次 E1 门禁读数见 §8.2。

### 2.1 现金路径

| ID | 事实 | 证据 |
|---|---|---|
| C-A01b2-1 | `setup()` 把所有日期的 `_cash` 初始化为 `initial_capital`（默认 10,000,000），`_positions` 全零 | [engine_v3_vector.py L350-354](../core/engine_v3_vector.py#L350-L354) |
| C-A01b2-2 | `run()` 首日 `pv[0]=cash[0]` 后 `continue`；之后逐日复制前日 `positions`/`cash`；`i % rebalance_freq == 0 and i > 0` 才调仓 | [L409-425](../core/engine_v3_vector.py#L409-L425) |
| C-A01b2-3 | 调仓日调用 `_rebalance_vectorized(i, top_n)`；传入 `cash[i]`、`last_pv=pv[i-1]`、`cost_rate` | [L496-510](../core/engine_v3_vector.py#L496-L510) |
| C-A01b2-4 | 内核目标名义额 = `last_portfolio_value × (1/n_selected)`，即**前一日组合价值满仓**；不读取现金 | [L183-191](../core/engine_v3_vector.py#L183-L191) |
| C-A01b2-5 | `new_cash = cash − Σ(trade×price) − Σ|trade|×price×cost_rate`；**无下限、无融资成本、无拒单** | [L201-207](../core/engine_v3_vector.py#L201-L207) |
| C-A01b2-6 | 首个再平衡日满仓 + 费用即可为负：10,000,000 × 0.001 → 约 −10,000；G5 正是该场景（`rebalance_freq=1`） | [tests/_golden_cases.py L169-176](../tests/_golden_cases.py#L169-L176)、[G5.json L12-18](../tests/golden/G5.json#L12-L18) |
| C-A01b2-7 | 价格下跌 + 按前一日 PV 补仓会二次放大负现金：前日满仓、今日整体 −10%，目标仍为前日 PV → 需再买约 1,000,000，现金转负 | 推演，见 §2.6 |
| C-A01b2-8 | 负现金会一直保留在 `_cash` 中并计入后续 `pv = cash + Σpos×close`；没有利息/融资费回补 | [L423-425](../core/engine_v3_vector.py#L423-L425) |
| C-A01b2-9 | `limitations.cash_guard` 是模块常量 `False`，不是运行时配置 | [L93-95](../core/engine_v3_vector.py#L93-L95)、[L544](../core/engine_v3_vector.py#L544) |
| C-A01b2-10 | V2 目标仓位用 `value_buffer=0.985`（留 1.5% 现金），默认 `round_lot=True`；V3 无缓冲、无整手 | [target_positions.py L162-169](../core/target_positions.py#L162-L169)、[BACKTEST_CALIBER_MAPPING L32-33](BACKTEST_CALIBER_MAPPING.md#L32-L33) |

### 2.2 整手

| ID | 事实 | 证据 |
|---|---|---|
| C-A01b2-11 | V3 内核目标股数为 `target_value_per_stock / price` 的连续 float，无 `lot_size`/`round`/`floor` | [L183-191](../core/engine_v3_vector.py#L183-L191) |
| C-A01b2-12 | V2 多头目标为 `floor(raw/lot)*lot`；空头（研究模式）为 `ceil`；`lot=1` 当乘数 ≠ 1（期货） | [target_positions.py L162-169](../core/target_positions.py#L162-L169)、[L128-135](../core/target_positions.py#L128-L135) |
| C-A01b2-13 | V2 `OptimizerConfig.round_lot=True`；`lot_size=100` 是 `build_target_positions` 的**函数默认参数**（不是配置字段）→ V3 若加 `lot_size` 需新增独立 cfg 键 | [config.py L350-355](../core/config.py#L350-L355)、[target_positions.py L44-52](../core/target_positions.py#L44-L52) |
| C-A01b2-14 | cross-engine 常量价 10/25、`top_n=2`、零费用，V3 持仓 500,000/200,000，**已是 100 倍数** → 整手默认开启也零变化 | [test_cross_engine_equivalence.py L107-121](../tests/test_cross_engine_equivalence.py#L107-L121) |
| C-A01b2-15 | G4 常量价 10/25、`top_n=2`、10M → 500,000/200,000，**已是 100 倍数** → 整手零变化 | [tests/_golden_cases.py L63-66](../tests/_golden_cases.py#L63-L66)、[G4.json](../tests/golden/G4.json) |
| C-A01b2-16 | G5 波动价、3 股、10M/3 → 目标股数约 330,552/220,883/166,549，**非 100 倍数** → 整手会改变 G5 | [tests/_golden_cases.py L68-73](../tests/_golden_cases.py#L68-L73)、[G5.json](../tests/golden/G5.json) |

### 2.3 成本

| ID | 事实 | 证据 |
|---|---|---|
| C-A01b2-17 | V3 成本 = `Σ|trade|×price×cost_rate`；单一费率、双边对称、无每笔下限、无印花税/过户费/滑点拆分 | [L201-204](../core/engine_v3_vector.py#L201-L204) |
| C-A01b2-18 | `cost_rate` 从 `self.cfg.get("cost_rate", 0.001)` 读取；无校验、无配置类 | [L509](../core/engine_v3_vector.py#L509) |
| C-A01b2-19 | V2 成本 = 佣金 `max(amount×commission_rate, commission_min)` + 交易所费（>0 时）+ 印花税（仅卖出）+ 滑点 | [execution.py L397-429](../core/execution.py#L397-L429) |
| C-A01b2-20 | V2 默认 `commission_rate=0.0003`、`commission_min=5.0`、`stamp_tax_rate=0.001`、`slippage_pct=0.001` | [config.py L195-198](../core/config.py#L195-L198) |
| C-A01b2-21 | V2 **未建模过户费**；印花税默认 0.001 与现行 0.05% 不一致（时点漂移，非 V3 范围） | [execution.py L397-429](../core/execution.py#L397-L429)、[config.py L190](../core/config.py#L190) |
| C-A01b2-22 | V3 调用方普遍传 `cost_rate=0` 或 `0.001`；无成分参数入口 | [tools/benchmark.py L111-116](../tools/benchmark.py#L111-L116)、[export_case.py L46-54](../scripts/external_benchmark/export_case.py#L46-L54)、[tests/_golden_cases.py L169-176](../tests/_golden_cases.py#L169-L176) |

### 2.4 limitations / 镜像 / 约束链

| ID | 事实 | 证据 |
|---|---|---|
| C-A01b2-23 | `limitations` schema 1.1 恰 12 键；`cost_model`/`lot_rounding`/`cash_guard` 为模块常量，不随 cfg | [L86-95](../core/engine_v3_vector.py#L86-L95)、[L531-550](../core/engine_v3_vector.py#L531-L550) |
| C-A01b2-24 | `test_a01a`/`test_a01b` 都有 12 键精确集合与 `schema_version=="1.1"`、`cost_model=="flat_rate"`、`lot_rounding is False`、`cash_guard is False` 断言 | [test_a01a L19-32](../tests/test_a01a_v3_direction_semantics.py#L19-L32)、[L148-160](../tests/test_a01a_v3_direction_semantics.py#L148-L160)；[test_a01b L24-37](../tests/test_a01b_v3_execution_semantics.py#L24-L37)、[L202-213](../tests/test_a01b_v3_execution_semantics.py#L202-L213) |
| C-A01b2-25 | `metrics_method` 6 键精确断言，与本批无关；`_metrics_kernel` 不受账务语义影响 | [test_metrics_single_source.py L110-121](../tests/test_metrics_single_source.py#L110-L121)、[engine_v3_vector.py L212-251](../core/engine_v3_vector.py#L212-L251) |
| C-A01b2-26 | `_rebalance_kernel` 9 参数；直接调用点：引擎 1 处、`test_a01a` 2 处、`test_numba_jit_performance` 3 处、`test_reference_diff._run_kernel` 1 处 | [L104-114](../core/engine_v3_vector.py#L104-L114)、[L500](../core/engine_v3_vector.py#L500)；grep 见 §8.3 |
| C-A01b2-27 | `ref_rebalance_kernel` 9 参数逐字镜像，**禁止 import 被测实现**；调用点 5 处（`test_a01a` 1、`test_reference_diff` 4） | [tests/_reference_impl.py L23-91](../tests/_reference_impl.py#L23-L91) |
| C-A01b2-28 | `_spec._simulate` 声明式镜像 `last_pv` 规模 + flat cost + `signal_lag`；`select_top` 镜像选股；`SPEC_VERSION="1.1"` | [scripts/external_benchmark/_spec.py L102-177](../scripts/external_benchmark/_spec.py#L102-L177)、[L23](../scripts/external_benchmark/_spec.py#L23) |
| C-A01b2-29 | G5 记录 20 日、3 股、`cost_rate=0.001` 的 `final_value=9977911.897505729`；整手/守卫/成分任一默认开启都会改变该值 | [G5.json L12-18](../tests/golden/G5.json#L12-L18) |
| C-A01b2-30 | `export_case` 自检 `cash = pv − Σqty×close`（1e-6）；守卫/整手会改数值，但恒等式仍成立 | [export_case.py L58-67](../scripts/external_benchmark/export_case.py#L58-L67) |
| C-A01b2-31 | `tools/benchmark.py` 只读 4 个指标键，不读 `limitations` | [tools/benchmark.py L87-94](../tools/benchmark.py#L87-L94) |
| C-A01b2-32 | 口径表已披露 V3 无缓冲/无整手/单一费率；A-01b2 若改语义需同批更新 | [BACKTEST_CALIBER_MAPPING L32-36](BACKTEST_CALIBER_MAPPING.md#L32-L36) |
| C-A01b2-33 | `KNOWN_LIMITATIONS` 5 条，含“V2 目标持仓含 0.985 缓冲”“V3 同日收盘”；V3 结果不引用它；`test_validation_declaration` 对 `len==5` 有精确断言（L59） | [validation.py L21-27](../core/validation.py#L21-L27)、[test_validation_declaration.py L59](../tests/test_validation_declaration.py#L59) |
| C-A01b2-34 | V3 配置是裸 dict，无配置类、无系统性 schema 校验（仅 3 项能力检查 `futures_symbols`/`allow_negative_stock_positions`/`stops`，L284-305 抛 ValueError）；`V2`/`config`/`data_v3`/`factory`/`cli` 与本批无必然改动 | [engine_v3_vector.py L261-305](../core/engine_v3_vector.py#L261-L305) |

### 2.5 关键代码摘录（E3）

```python
# 内核：目标满仓 + 单一费率 + 无下限（L183-207）
target_weight = 1.0 / n_selected
target_value_per_stock = last_portfolio_value * target_weight
...
target_positions[i] = target_value_per_stock / prices[i]
...
trade_positions = target_positions - positions
trade_costs = 0.0
for i in range(n_stocks):
    trade_costs += abs(trade_positions[i]) * prices[i] * cost_rate
new_cash = cash - np.sum(trade_positions * prices) - trade_costs
```

### 2.6 手工推演（E3，非 E2）

**G5 首个再平衡日（i=1，3 股，10M/3，flat 0.001）**：

```
price = [10.084147, 15.090930, 20.014112]
raw_qty = 3,333,333.33 / price = [330,551.8, 220,883.2, 166,549.1]
lot_qty = floor(raw/100)*100 = [330,500, 220,800, 166,500]
notional = 9,997,237.55
cost = 9,997.24
new_cash = 10,000,000 − 9,997,237.55 − 9,997.24 ≈ −7,234.79
```

结论：**整手单独不能消除负现金**（只把 −10,000 缩小到 −7,235）；现金守卫必须按“含费用”的可用现金缩放。

**价格下跌 + 按前一日 PV 补仓（3 股等权，Step 2 复审实测）**：

```
day i-1: 满仓 3 股各 3,333,333（现金 0）
day i:   价格整体 −10% → 持仓盯市 9,000,000
target = last_pv = 10,000,000 → 每只补买 333,333、合计 1,000,000
new_cash = 0 − 1,000,000 − 1,000（费用 0.1%）= −1,001,000 < 0
```

**递减式现金守卫（候选，缩买单）**：

```
B = Σ max(trade,0)×price（买入名义额）
S = Σ max(−trade,0)×price（卖出回款）
cost_flat = (B+S)×rate
约束：s×B×(1+rate) ≤ cash + S×(1−rate)
s = min(1, (cash + S×(1−rate)) / (B×(1+rate)))
```

**整手 + 守卫的顺序**：

```
target_shares = floor(raw_value/price/lot)*lot      # 先整手
buy_i = max(target_shares − current_i, 0)
if cash_guard and B > 可用现金:
    s = 收缩系数
    buy_i = floor(buy_i×s/lot)*lot                  # 再缩买单并二次整手
recompute cost / new_cash；若仍为负，再缩一档
```

**成本成分（按笔）**：

```
buy_cost_i  = max(buy_i×price×commission_rate, commission_min)
            + buy_i×price×(transfer_fee_rate + slippage_pct)
sell_cost_i = max(sell_i×price×commission_rate, commission_min)
            + sell_i×price×(transfer_fee_rate + slippage_pct + stamp_tax_rate)
total_cost = Σ buy_cost_i + Σ sell_cost_i
```

> **E2 边界**：以上均为 E3 推演。Step 9 必须把“负现金”“非整手”“flat 成本与成分成本差异”写成会失败的红测试（F5 红读数），再改代码（绿读数）。

---

## 3. 外部证据（S3-S8，2026-12-05 复核）

### 3.1 来源表（F1 / F2 / F4）

> 外部引用 6 条，按规范建表。验证方式均为原文/官方页面读取；本批复核读取日 2026-12-05。

| ID | 引用 | ID / URL | Layer | 发布日 | 版本 / 卷期 | 读取日 | 验证方式 | 状态 |
|---|---|---|---|---|---|---|---|---|
| **S3** | Shanghai Stock Exchange, *Trading Mechanism* | <https://english.sse.com.cn/start/trading/mechanism/> | **T1 一手（交易所官方页面）** | 页面未标注发布日 | 无版本（网页） | 2026-12-05 | WebFetch 全文读取（100 股整数倍、10%/5% 限价） | **已验证** |
| **S4** | 中国证券业协会，*【投资基础知识】交易常识* | <https://www.sac.net.cn/sjb/tzzzj_799/hytjwap/tjcpwap/wzlwap/201512/t20151209_35980.html> | **T2 二手权威（行业协会投教材料）** | 2015-12-09 | 无版本（网页） | 2026-12-05 | WebFetch 全文读取（1 手=100 股、佣金上限 0.3%/起点 5 元、卖出零股规则） | **已验证；费率数值已过时，见 §3.3** |
| **S5** | 中国政府网 / 新华社，*China halves stamp duty on stock trading to invigorate capital market* | <https://english.www.gov.cn/policies/policywatch/202308/28/content_WS64ec5513c6d0868f4e8dee23.html> | **T1 一手（政府/官方通讯社）** | 2023-08-28 | 页面 | 2026-12-05 | WebFetch 全文读取 | **已验证（原文只写 halved the 0.1 percent，未出现 0.05%；0.05% 系推算）** |
| **S6** | 中国证券业协会转载《证券日报》，*1‱、2‱……费率卷到“地板价”* | <https://www.sac.net.cn/sjb/tzzzj_799/zxsdwap/scyw/202606/t20260602_81751.html> | **T2 二手权威（行业协会转载）** | 2026-05-30（文章）/ 2026-06-02（页面） | 页面 | 2026-12-05 | WebFetch 全文读取（佣金上限 0.3%、单笔不足 5 元按 5 元、“免五”不合规、2025 行业净佣金率 1.78‱） | **已验证** |
| **S7** | 新华社，*中国结算：4月29日起股票交易过户费总体下调50%* | <https://www.news.cn/2022-04/28/c_1128605983.htm> | **T1 一手（官方通讯社）** | 2022-04-28 | 页面 | 2026-12-05 | WebFetch 全文读取（0.01‰ 双边，2022-04-29 起） | **已验证** |
| **S8** | vectorbt.pro, *Fees, slippage, and leverage* | <https://vectorbt.pro/features/backtesting/fees-slippage-and-leverage/> | **T1 一手（第三方工具官方文档）** | 页面未标注发布日 | 无版本（网页） | 2026-12-05 | WebFetch 读取（正文含 leverage / 现金约束段） | **已验证；仅作工程语义参考，不作科学结论** |

**内部 T1 来源**（仓内文件，按 F2 用 commit + 行号替代版本号）：

| ID | 文件 | 版本 | 读取日 | 用途 |
|---|---|---|---|---|
| **C-series** | `core/engine_v3_vector.py`、`core/target_positions.py`、`core/execution.py`、`core/config.py`、`tests/_reference_impl.py`、`scripts/external_benchmark/_spec.py`、`tests/_golden_cases.py`、`tests/golden/G5.json`、`scripts/external_benchmark/export_case.py`、`tools/benchmark.py`、`docs/BACKTEST_CALIBER_MAPPING.md`、`core/validation.py` | commit `a798c71` + 本文行号 | 2026-12-05 | 代码事实与约束链 |

### 3.2 关键结论 × 来源映射

| 结论 | 内部 T1 | 外部 T1/T2 | 置信度 | 说明 |
|---|---|---|---|---|
| K1 负现金 = 无成本隐性融资 | C-A01b2-1..9 | **S8**（无 leverage 只能用自有现金） | **高**（代码事实）/ **中**（“主流默认”仅 S8 单源） | S8 是第三方工具官方文档，只支持“无杠杆时现金约束是默认”，不替代学术结论 |
| K2 无 100 股整手 | C-A01b2-10..16 | **S3**（买入 100 股整数倍）、S4（1 手=100 股） | **高** | 规则直接支撑 |
| K3 flat 成本与现行/V2 结构不一致 | C-A01b2-17..22 | **S4**（佣金上限 0.3%/起点 5 元）、**S5**（印花税 halved）、**S6**（2026 佣金上限/下限）、**S7**（过户费 0.01‰ 双边） | **高**（结构）/ **中**（默认费率） | 只声称“V3 未建模这些成分”，不声称“必然低估/高估总成本” |
| K4 limitations 为静态常量 | C-A01b2-23..25 | — | **高** | 纯仓内读码 |
| K5 默认值爆炸半径 | C-A01b2-26..32 | — | **高** | golden/规格/镜像/精确键集四处同时锁定 |
| K6 kernel 签名必须改 | C-A01b2-26..28 | — | **高** | 9 参数 + 镜像链 |
| K7 镜像链四处必须同提交 | C-A01b2-26..29 | — | **高** | 纯仓内约束链（kernel/ref/spec/golden） |
| K8 经济影响方向 | C-A01b2-1..22 | **S8**（现金约束影响杠杆） | **中/低** | 不能先验判定；需 Step 9 定向夹具或真实数据对照 |

> **双源口径**：K1/K2/K3 均为“仓内代码 + 外部 T1/T2”；K4/K5/K6/K7 为“多个仓内独立文件”；K1 的“主流默认”与 K8 仅 S8 单源，已显式标注。

**S3 原文摘录**（2026-12-05）：

> “When buying stocks through auction trading, each order shall be in multiples of 100 shares. When selling stocks, any remaining quantity less than 100 shares shall be sold in a single order. ... The Exchange imposes a 10% daily price limit ... Stocks under risk warnings are subject to a price limit of 5% on each trading day.”

**S4 原文摘录**（2015-12-09）：

> “A股股票 ... 1手=100股，买入股票最低起点为1手即100股，超过1手则必须为1手的整数倍 ... 卖出股票也不受该规定限制 ... 佣金 不超过成交金额的 0.3% ，起点 5 元；过户费 成交面额的 0.1 % ，起点 1 元；印花税 卖出股票的时候收成交金额的 0.1%。”

**S5 原文摘录**（2023-08-28）：

> “China halved the 0.1 percent stamp duty on stock transactions effective Monday ... in September that year, the stamp duty was levied unilaterally on the seller.”

**S6 原文摘录**（2026-05-30）：

> “A股、B股、基金的交易佣金实行最高上限向下浮动制度，券商收取的佣金不得高于证券交易金额的千分之三。”
>
> “单笔佣金不足5元的都按5元收取。”
>
> “中国证券业协会数据显示，证券行业2025年净佣金率（税后，不含席位租赁）为1.78‱。”

**S7 原文摘录**（2022-04-28）：

> “股票交易过户费由现行沪深市场A股按照成交金额0.02‰ ... 统一下调为按照成交金额0.01‰双向收取。”

**S8 原文摘录**（2026-12-05）：

> “Without leverage, the account can only buy with its own cash and the 200% target is capped at 100%.”

### 3.3 外部证据的边界与反证

1. **S4 的费率已过时**：印花税 0.1% 是 2015 年口径，现行（2023-08-28 起）为卖出单边 0.05%（S5 原文 halved the 0.1 percent，0.05% 系推算）；过户费“面额 0.1%、起点 1 元”也是 2015 年口径，现行（2022-04-29 起）为成交金额 0.01‰ 双边（S7）。本文只用 S4 证明“成本结构包含佣金/印花税/过户费/整手”，**不采用其费率数值**。
2. **S6 是行业报道**，不是监管规则原文；它支持“佣金上限 0.3%、单笔不足 5 元按 5 元、行业均值 1.78‱”的事实状态，不替代交易所/证监会规则。
3. **S8 是第三方商业工具的官方文档**，不是学术文献；只用于说明“无 leverage 时现金约束是主流默认”，不作为 V3 必须采用的规范依据。
4. **V2 默认印花税 0.001 与现行 0.05% 不一致**：这是 V2 成本默认值的时点漂移，不属 A-01b2 的 V3 内核范围；登记为 O-A01b2-2，建议另立跨引擎校准小批。
5. **佣金下限的“按笔”口径**：S6 明确“单笔佣金不足 5 元按 5 元”；V3 若按每只股票每交易日一笔计，需在成分模型里逐股票应用，而不是组合合计。这是一条**语义裁决**，不是外部事实。
6. **滑点的定义**：S8 把滑点作为独立可配置项；V2 把滑点作为成本项（`amount×slippage_pct`）。A-01b2 沿用 V2 的“成本项”口径，避免与成交价路径耦合；若未来引入 `execution_price="open"`，再评估价格调整口径。

---

## 4. 缺口清单（G-A01b2-1..9）

| ID | 缺口 | 影响 | 严重度 | 证据 |
|---|---|---|---|---|
| **G-A01b2-1** | 无现金守卫；`new_cash` 可为负，无融资成本 | 隐性免费杠杆；下行放大回撤；不可与 V2/实盘对账 | **P1/P2** | C-A01b2-1..9；S8 |
| **G-A01b2-2** | 无 100 股整手；目标仓为连续股数 | 与 A 股买入规则不符；与 V2 不可直接比较 | **P2** | C-A01b2-10..16；S3/S4 |
| **G-A01b2-3** | 单一 `cost_rate`，无佣金下限/印花税/过户费/滑点细分 | 成本口径与 V2/现行规则不一致；高换手/小资金偏差更大 | **P2** | C-A01b2-17..22；S4/S5/S6/S7 |
| **G-A01b2-4** | `limitations` 三项为模块常量，不随 cfg | 即使启用新语义，结果仍声明旧值 | **P2** | C-A01b2-23..25 |
| **G-A01b2-5** | 无负现金/未整手/成分成本的回归测试 | 缺陷不被捕获；修复后无回归保护 | **P2** | C-A01b2-1..25 |
| **G-A01b2-6** | `_reference_impl` / `_spec` 逐字镜像 flat cost + 连续股数 + 无守卫 | 任何内核语义变更必须同步两处镜像，否则差分/规格对拍红 | **P2** | C-A01b2-26..29 |
| **G-A01b2-7** | 内核 9 参数固定，新增语义需改签名或分发 | 调用点/镜像/测试同时受影响；A-01b1 的“kernel 零改动”约束在 A-01b2 失效 | **P2** | C-A01b2-26..28 |
| **G-A01b2-8** | 默认值未裁决 | 翻默认 → G5/P-015 重录；不翻 → 与 V2 仍不可比 | **P1（工程）** | C-A01b2-6/16/29 |
| **G-A01b2-9** | V2 默认印花税 0.001 与现行 0.05% 不一致；V2 未建模过户费 | 跨引擎成本校准基线过时 | **P3（观察项）** | C-A01b2-19..21；S5/S7 |

---

## 5. 候选方案（M-A..M-F）

| 方案 | 做法 | 优点 | 代价 / 致命问题 | 结论 |
|---|---|---|---|---|
| **M-A 仅声明（零行为变更）** | 只把 `limitations` 改成运行时值，新增配置字段但默认全部关闭 | 零 golden/规格/测试破坏；最小风险 | 不提供任何新语义；与 A-01a 的“只声明”相同，审计缺口未修 | 否决（不满足主目标） |
| **M-B 显式配置 + opt-in 实现（推荐）** | 新增 `cash_guard`/`lot_rounding`/`lot_size`/`cost_model`/`cost_components`；默认保持 `False/False/"flat_rate"`；`limitations` 升 1.2 并反映运行时；新增定向测试 | 满足“可执行/可声明”；golden G4/G5 零重录；P-015 零数值变化；红→绿可归因 | 需改 kernel 签名 + 两处镜像；新增测试与文档；默认仍不真实 | **推荐给 Step 3** |
| **M-C 默认翻转（一次到位）** | `cash_guard=True`、`lot_rounding=True`、`cost_model="components"` 默认 | 口径最接近可执行/V2 | G5 必重录、P-015 规格改版、cross-engine 需重评；红→绿不可归因 | 否决（超出单批可验证范围） |
| **M-D 只做整手 + 成本，不做现金守卫** | 跳过 cash guard，靠整手/缓冲间接缓解负现金 | 改动面较小 | 整手单独不能消除负现金（§2.6 −7,235 反例）；缺口 K1 未修 | 否决（不完整） |
| **M-E 用 `value_buffer` 替代现金守卫** | 新增 `value_buffer=0.985`，目标名义额乘缓冲 | 与 V2 口径一致；实现简单 | 缓冲不是“可用现金”约束：价格下跌补仓仍可负现金；无法精确保证 ≥0 | 否决（替代不了守卫） |
| **M-F 再拆三小批（守卫/整手/成本各一批）** | A-01b2a/b/c | 每批最小 | 台账碎片化；三处共享 kernel 签名/镜像/schema，重复评审成本高 | 否决（本批可承载） |

**推荐组合：M-B**。理由：

1. **默认不变**是 A-01b1 拆批逻辑的延续：A-01b1 用“默认可变但 golden 零重录”的条件通过了 P1；A-01b2 三项都会改 G5 数值，只有默认关闭才能保持“零重录 + 可归因”。
2. **opt-in 实现**让“想用真实账务”的调用方可以显式开启，同时 `limitations` 能诚实声明；这比“只声明”多走一步，又比“默认翻转”风险低。
3. **schema 1.2** 是形状变更（新增键/嵌套），必须升版；但不应在 1.2 里改旧键的类型。
4. **P-015**：默认 flat/no-lot/no-guard 下规格数值不变；若为记录新配置面而升 `SPEC_VERSION=1.2`，只改版本号 + 新增默认字段，不改 `_simulate` 数值路径（或按 Step 3 裁决是否保持 1.1）。

---

## 6. 关键裁决项（U-A01b2-1..11）

| ID | 问题 | 建议 | 依据 |
|---|---|---|---|
| **U-A01b2-1** | `cash_guard` 默认值 | **保持 `False`**；`True` 为 opt-in | C-A01b2-6/16/29；U-A01b-8 |
| **U-A01b2-2** | `cash_guard` 算法 | **缩买单**：`s=min(1,(cash+S×(1−r))/(B×(1+r)))`；卖出不缩；不拒单 | C-A01b2-1..8；S8；§2.6 |
| **U-A01b2-3** | 守卫作用域 | 用“卖出回款 − 卖出费用”扩大可用现金；买入费用由可用现金覆盖；不把融资成本计入（负现金在守卫开启时不应出现） | §2.6；S8 |
| **U-A01b2-4** | 守卫与整手顺序 | **先整手，再缩买单，再二次整手**；二次整手后若仍为负，再缩一档；上限 3 次迭代 | §2.6；C-A01b2-11/12 |
| **U-A01b2-5** | 整手参数与方向 | `lot_rounding` 默认 `False`；`lot_size` 默认 `100`；多头 `floor`；卖出强制清零不受整手影响 | C-A01b2-11..16；S3/S4 |
| **U-A01b2-6** | 成本模型枚举与字段 | `cost_model: "flat_rate"|"components"`；`cost_components` 五字段：`commission_rate=0.0003`、`commission_min=5.0`、`stamp_tax_rate=0.0005`（卖出）、`transfer_fee_rate=0.00001`（双边）、`slippage_pct=0.001` | C-A01b2-17..22；S4/S5/S6/S7 |
| **U-A01b2-7** | 成分成本的“按笔”口径 | 每只股票每交易日一笔；`commission_min` 逐股票应用；组合合计只用于现金约束 | S6“单笔不足 5 元按 5 元”；C-A01b2-19 |
| **U-A01b2-8** | kernel 接口策略 | **扩展 `_rebalance_kernel` 参数**（新增 `lot_size`、`cash_guard`、`cost_model`、五个成本标量），单一内核保持单一真相源；同步 `ref_rebalance_kernel` | C-A01b2-26..28；K6 |
| **U-A01b2-9** | schema 1.2 键集 | 12 键 + `lot_size` + `cost_components` = **14 键**；`cost_components` 恒为 dict（flat 时含 `mode="flat_rate"`、`rate=<cost_rate>`）；`cash_guard`/`lot_rounding` 保持 bool | C-A01b2-23..25；A-01a D5 |
| **U-A01b2-10** | P-015 规格版本 | 默认关闭下 `_simulate` 数值不变；建议 `SPEC_VERSION="1.2"` + `CaseSpec` 新增 `lot_rounding=False`/`cash_guard=False`/`cost_model="flat_rate"` 字段（声明面同步），不改 `_simulate` 数值路径；若 Step 3 认为“声明字段不该进规格”，可保持 1.1 并只改 `limitations` | C-A01b2-28/29 |
| **U-A01b2-11** | `execution_price="open"` 是否纳入 | **不纳入**；仍挂 A-01b2 之后；本批只做现金/整手/成本 | DESIGN U-A01b-11；C-A01b2-3 |

### 6.1 假设区（H-A01b2-1..5）

| ID | 假设 | 状态 | 验证 / 下游处置 |
|---|---|---|---|
| **H-A01b2-1** | 默认 `False/False/"flat_rate"` 下，G4/G5 与 P-015 零变化 | **[待定]** | Step 9 E1 复跑确认；若 kernel 签名改动但默认参数等价，数值应零变化 |
| **H-A01b2-2** | 整手默认开启时 G4 与 cross-engine 零变化，G5 必变 | **[待定]** | C-A01b2-14/15/16；Step 9 用 G5 定向夹具确认 |
| **H-A01b2-3** | 守卫开启后 `new_cash >= 0`（含费用）恒成立 | **[待定]** | Step 9 用“首日扣费”“价格下跌补仓”“佣金下限”三组夹具验证 |
| **H-A01b2-4** | 成分成本在 `commission_min` 绑定的小额交易上可复现 V2 参考实现 | **[待定]** | `ref_calculate_cost`（[_reference_impl.py L147-167](../tests/_reference_impl.py#L147-L167)）差分 |
| **H-A01b2-5** | 无外部用户依赖“`limitations` 恰 12 键/`cost_model` 恒为字符串” | **[待定]** | 无法仓内验证；schema 升 1.2 + CHANGELOG 标注 breaking-ish（形状变更） |

> **Step 3 处置要求**：H-A01b2-1..4 应转 A（可验证断言）或 B（接受风险）；H-A01b2-5 至少转 B 并在 CHANGELOG 标注迁移指引。

---

## 7. 影响面与兼容性

| 面 | 影响 | 保护 / 验证 |
|---|---|---|
| `_rebalance_kernel` | 新增守卫/整手/成分成本参数；默认参数等价时数值不变 | 新增定向红测试 + `test_reference_diff` / `test_numba_jit_performance` 复跑 |
| `_rebalance_vectorized` | 透传新 cfg；守卫开启时改变买入路径 | 新增守卫红测试；默认路径零变化 |
| `limitations` | schema `1.2`；`lot_size`/`cost_components` 新增；三项改为运行时值 | 更新 `test_a01a`/`test_a01b` 精确键集与值断言 |
| `_reference_impl.ref_rebalance_kernel` | 必须同步新参数与语义 | 同提交更新；差分测试复跑 |
| `_spec.py` | `SPEC_VERSION` 可能升 1.2；`CaseSpec` 新增默认关闭字段；`_simulate` 默认路径不变 | `verify_p015` 复跑；B1-B5 零数值变化 |
| golden G4 | 默认关闭 → 零变化；整手默认开 → 持仓已是 100 倍数，仍零变化 | 零重录；Step 9 复跑 |
| golden G5 | 默认关闭 → 零变化；任一默认开 → 必重录 | Step 3 裁决；若重录按 I1 记录 |
| cross-engine 5 例 | 常量价 + 零费用 + 100 倍数持仓 → 默认开整手也零变化；默认开守卫无负现金 → 零变化 | 复跑 |
| P-015 B1-B5 | 默认 flat/no-lot/no-guard → 零变化；规格版本号可能变 | `verify_p015` 复跑 |
| `export_case.py` | 守卫/整手会改数值；现金派生自检恒等式仍成立 | 自检 1e-6；P-015 复跑 |
| `tools/benchmark.py` | 只读 4 指标键；新增 limitations 键不影响 | 现有测试 |
| `test_a01a` / `test_a01b` | 12 键集合 / schema 1.1 / 三项值断言需升 1.2 | 同批更新 |
| `test_reference_diff._run_kernel` / `test_numba_jit_performance` / `test_a01a` 直接内核调用 | 9 参数 → 新签名 | 同批更新 |
| V2 / config / data_v3 / factory / cli | 本批**零改动**（V3 是独立 dict 配置） | `git status` 核对 |
| `KNOWN_LIMITATIONS` | 本批不新增条目（避免 `len==5` 断链）；若新增需同批更新 `test_validation_declaration` | O-A01b2-5 |
| 文档 | `BACKTEST_CALIBER_MAPPING` 整手/费用行；CHANGELOG/PROGRESS/四文档 | 同提交更新 |

---

## 8. 门禁与证据边界

### 8.1 本 session 的证据等级

- 代码事实：**E3**（静态读码，绑定 `a798c71`）；调用点计数：**E4**（全仓 grep）。
- 外部来源：**T1/T2**（S3-S8；S4/S6 为 T2，S8 为工具官方文档）。
- 运行时复现：**未执行**（本 session 未运行 `pytest`/仓内脚本）；**E2 留到 Step 9**。
- 本文不把任何“手工推演”写成 E2 或 E1。

### 8.2 最近一次已记录门禁基线（非本 session 复跑）

来自 [CHECKLIST_a_01b §13.1](CHECKLIST_a_01b_v3_execution_semantics.md)（A-01b1 Step 9，2026-12-04，E1）：

| 门禁 | 读数 |
|---|---|
| pytest collect | **1711** |
| 全量 | **1710 passed + 1 skipped**（176.51s，`MPLBACKEND=Agg`） |
| `-k a01b` | **13**（12 新增 + 1 既有名称碰撞） |
| `-k a01a` | **11**（9 + 1 既有 + 1 新 T08 名称碰撞） |
| golden | **22 零重录** |
| `-k p059` | **63** |
| mypy（CI 同口径） | **167 files, 0 errors** |
| black | **350 unchanged** |
| lint-imports | **3 kept / 0 broken** |
| `uv lock --check` | **exit 0** |
| verify_p015 | **28 断言 + 1 豁免** 全 PASS |
| `NUMBA_DISABLE_JIT=1` reference-diff | **30 passed** |

> 本 session 只新增本文档（以及后续 PROGRESS 登记），**未改代码**；上表只作 Step 9 的对照基线，不作 Step 1 的 E1 结论。

### 8.3 检索与计数降级链（F3）

| 目标通道 | 失败读数 | 实际通道 | 读到的事实 / 未取证 |
|---|---|---|---|
| SSE 交易机制（S3） | 无失败 | `WebFetch` 官方页面 | 100 股整数倍、卖出零股一次卖出、10%/5% 限价 |
| 中国政府网印花税（S5） | 无失败 | `WebFetch` 官方页面 | 2023-08-28 起 halved 0.1%，卖方单边；0.05% 系推算 |
| 新华社过户费（S7） | 无失败 | `WebFetch` 官方页面 | 2022-04-29 起 0.01‰ 双边 |
| SAC 交易常识（S4） | 无失败 | `WebFetch` 全文 | 1 手=100 股、佣金上限 0.3%/起点 5 元；费率数值过时 |
| SAC 转载佣金报道（S6） | 无失败 | `WebFetch` 全文 | 2026 佣金上限 0.3%、单笔不足 5 元按 5 元、“免五”不合规、2025 行业均值 1.78‱ |
| vectorbt.pro 费用/杠杆（S8） | 无失败 | `WebFetch` 全文 | 无 leverage 只能用自有现金，目标 200% 被截到 100% |
| 内核/镜像调用点计数 | 无失败 | 全仓 `Grep` | 直接内核 7 处、参考实现 5 处（口径见 C-A01b2-26/27） |

### 8.4 F5 先失败记录

Step 1 无代码/fixture 改动，F5 = **N/A**。Step 9 必须补两读数：

- **红**：未改代码时，新增测试失败——
  - 首个再平衡日 `cash < 0`（应被守卫截到 ≥0）；
  - 目标股数非 100 整数倍（应整手）；
  - `cost_model="components"` 时佣金下限/印花税/过户费/滑点未生效（应与参考实现一致）。
- **绿**：改代码后同一测试通过；现有 V3 测试、golden、cross-engine、P-015 全绿（默认关闭下零重录）。

---

## 9. 观测项（不纳入 A-01b2）

| ID | 观察 | 为什么不纳入 | 建议 |
|---|---|---|---|
| **O-A01b2-1** | `execution_price="open"` 仍挂起（U-A01b-11） | 与现金/整手/成本耦合；改成交价会改估值/目标规模全路径 | 另立 A-01b3 或更后 |
| **O-A01b2-2** | V2 默认印花税 0.001 与现行 0.05% 不一致；V2 未建模过户费（上游 O-A01b-5） | 属 V2 成本默认值，不是 V3 内核 | 另立跨引擎成本校准小批 |
| **O-A01b2-3** | `sellable_mask=False` 的旧持仓强制清零（A-01a O-A01a-1） | 与整手/守卫交互，但属掩码语义重定义 | 维持 A-24 / 独立批 |
| **O-A01b2-4** | V2 `value_buffer=0.985` 与 V3 无缓冲 | 守卫已覆盖“留现金”；缓冲是另一套近似 | 只在口径表对照，不加配置 |
| **O-A01b2-5** | `KNOWN_LIMITATIONS` 5 条与 V3 独立 `limitations` 双轨 | 接口统一问题，不是账务语义 | 后续接口统一批 |
| **O-A01b2-6** | 组合级佣金下限 vs 逐股票每笔下限 | 外部规则是“单笔”，V3 无订单概念 | Step 3 在 U-A01b2-7 钉死为“逐股票每交易日一笔” |
| **O-A01b2-7** | `±inf` 信号未显式校验（A-01a O-A01a-3） | 输入边界，不是账务主路径 | 输入校验批 |

---

## 10. Step 2 复审输入

Step 2 由**独立 agent**执行，不复用本文结论；建议逐条核对：

1. **C-A01b2-1..34**：行号是否与 `a798c71` 一致；C-A01b2-5 的 `new_cash` 是否确无下限；C-A01b2-6/16 的 G5 负现金/非整手推演是否成立；C-A01b2-26/27 的调用点计数是否与全仓 grep 一致。
2. **S3-S8**：逐条重新解析 URL；S3 是否确写 100 股整数倍；S5 是否仍只写“halved the 0.1 percent”（0.05% 系推算）；S6 是否确写“单笔不足 5 元按 5 元”与 0.3% 上限；S7 是否确写 0.01‰ 双边；S8 是否确写“无 leverage 只能用自有现金”。
3. **K1-K8**：是否把 E3 推论误写成文献直接结论；K1 是否把 S8 单源写成“主流共识”；K3 是否把“未建模”误写成“必然低估”；K8 是否过度声称经济影响。
4. **G/M/U**：M-B 的“默认不变 + opt-in”是否与 DESIGN D12/U-A01b-8 一致；U-A01b2-2 的缩买单公式在“卖出回款 + 佣金下限”下是否仍成立；U-A01b2-8 的扩展签名是否会让 `test_reference_diff` 的 9 参数 helper 大面积重写。
5. **范围**：是否把 O-A01b2-1/3 误纳入；是否遗漏 `_reference_impl`/`_spec` 之外的第三处镜像；是否遗漏 `test_validation_declaration` 的 `len==5`。
6. **规范**：F1-F4 是否齐备；是否有未验证却标“已验证”的行；降级链是否如实。

**Step 2 门禁（进入 Step 3 前）**：

- [x] FALSIFIED 断言已改写并记入修订记录（复审 **0 项 FALSIFIED**；P2/P3 均为引用/编号/措辞级勘误，已回写 §2/§3.2/§9/§10）
- [x] CONFLICT / STEP_GAP_OPEN 已仲裁（**无 CONFLICT / STEP_GAP_OPEN**：D12/U-A01b-4/5/6/8/11 与本批建议一致；K 编号不一致属文档内部修订，P2-1）
- [x] 阻断性断言双源满足（K1-K3 各 ≥2 源且含 ≥1 T1/T2；K4-K7 仓内多源；K1“主流默认”与 K8 单源已降级标注；复审确认）
- [x] 假设区条目以 `[待定]` 显式携带进 DESIGN（H-A01b2-1..5 全部 `[待定]`，随 §6.1 进入 Step 3 裁决）
- [x] 所有外部 ID 可解析；无未验证却标“已验证”的行（S3-S8 经复审独立重取逐字命中）

---

## 11. 下一步

1. **Step 2**：独立 agent 复审本文（C/S/K/G/M/U/H/O + F1-F4），产出 PASS / PASS-WITH-COMMENTS / FAIL。
2. **Step 3**：基于复审结论冻结范围——重点裁决 U-A01b2-1（默认值）、U-A01b2-2/3/4（守卫算法与顺序）、U-A01b2-8（kernel 接口）、U-A01b2-9（schema 1.2 键集）、U-A01b2-10（P-015 版本）；产出 DESIGN（含拒绝方案 + 代价）。
3. **Step 9**：先红后绿（F5 两读数）；默认关闭下 golden G4/G5 与 P-015 零重录；两处镜像同提交更新。

---

## 12. 变更记录

| 日期 | 版本 | 变更 |
|---|---|---|
| 2026-12-05 | v1.0 | Step 1 初稿：C-A01b2-1..34、S3-S8（复核）、K1-K8、G-A01b2-1..9、M-A..M-F、U-A01b2-1..11、H-A01b2-1..5、O-A01b2-1..7；未写代码、未改 fixture、未提交 |
| 2026-12-05 | v1.1 | Step 2 异构复审回写（P2-1/P2-2 + 6 P3）：§3.2/§10.3 K 编号统一为 §0 口径（K7=镜像链、K8=经济影响）；§2.6 补“价格下跌 + 前日 PV 补仓”推演块（复审实测 −1,001,000）；raw_qty 勘误（§2.6/C16）；行号勘误（C14/C20/C22/C31/C34）；C34 措辞加限定；O-A01b2-2 补上游 ID；§10 门禁勾选；新增 §13 |
| 2026-12-05 | v1.2 | Step 8 一致性复审回写：C-A01b2-24 断言块行号 L149-160/L203-213 → L148-160/L202-213（独立复审 grep 实测；DESIGN §3.8/IMPL §4.6 已是正确值，RESEARCH 未同步） |

---

## 13. Step 2 异构复审记录（2026-12-05，独立 agent）

> **复审人**：独立 agent（未参与 Step 1；与主审分离，输出只作标记）
> **结论**：**PASS-WITH-COMMENTS** —— **0 P1 / 2 P2 / 6 P3**；C-series 34/34 确认成立（0 证伪）、S3-S8 独立重取逐字命中、§2.6 三组推演独立重算全中、K/G/M/U/H/O 与 F1-F4 成立；P2/P3 已回写。

### 13.1 复审方法（agent 自报边界）

- git 取证：`git log`（HEAD=`2cf9ebc`）、`git status --porcelain`（恰 2 个 docs 变更——PROGRESS §3.134 + 本文档，行号绑定成立）。
- C-A01b2-1..34 逐条读码（engine_v3_vector.py、target_positions.py、execution.py、config.py、_reference_impl.py、_spec.py、_golden_cases.py、G4/G5.json、export_case.py、benchmark.py、BACKTEST_CALIBER_MAPPING、validation.py、test_validation_declaration.py、test_metrics_single_source.py、test_cross_engine_equivalence.py）+ 全仓 grep 复现调用点计数。
- §2.6 三组推演用独立 Python 脚本（系统 TEMP，已删除）重算；**附加 G5 全程 20 日逐日复算**（signal_lag=1、top_n=3、freq=1、顺序累加）→ final_value=9,977,911.897505729，与 G5.json **逐位一致（diff=0.0）**。
- S3-S8 六条 URL 全部 WebFetch 独立重取并逐字比对（含 S5 全文检索确无 "0.05%" 字样）。
- 上游交叉核对：DESIGN_a_01a §16/D9、DESIGN_a_01b §1.3/D12/§13、RESEARCH_a_01a/01b、CHECKLIST_a_01b §13.1/§14.5、PROGRESS §3.133/§3.134。
- 未做：未跑 pytest/mypy/black/verify_p015/lint-imports（E2 留 Step 9）；§8.2 基线表仅核对其与 CHECKLIST_a_01b §13.1 原文一致；G5 复算是对内核语义的独立再现，不等价于 E1 门禁复跑。

### 13.2 判定汇总

| 组 | 判定 | 要点 |
|---|---|---|
| 基线 | 确认 | `2cf9ebc`；工作树 2 docs 变更符合预期 |
| C-A01b2-1..34 | **34/34 确认成立，0 证伪**；勘误 8 条（引用/编号级） | 含 C5（new_cash 无下限 L207）、C6/C16（G5 负现金/非整手）、C12（ceil 在负权重研究模式分支）、C13（lot_size=100 为函数默认参数非配置字段）、C26/27（内核 7 处 / ref 5 处调用计数复现）、C33（`len==5` 断言 L59） |
| §2.6 推演 | 3/3 命中 + 1 附加 | 缩买单退化 s=cash/(B(1+r))：s×B×(1+r)=10,000,000 精确等于 cash |
| S3-S8 | 6/6 已验证 | 摘录逐字命中；S5“0.05% 系推算”披露与原文一致（原文确无该数字） |
| K1-K8 | 8/8 通过（编号统一后） | 无过度声称；单源项已降级标注 |
| G/M/U/H/O | 通过 | G1-G9 与 C-series 对应完整；M-B 与 D12/U-A01b-8 一致；U-A01b2-1..11 完整承接 DESIGN §13 移交清单（U-A01b-12 已在 A-01b1 关闭）；H1-H5 全 [待定]；O 衔接成立 |
| F1-F4 | 合规 | 日期/版本/降级链齐；§8.3“无失败”经复审复现可信；无「未验证却标已验证」 |
| 范围 | 无越界 | `execution_price="open"` 正确排除；镜像链四处无遗漏（grep 证实 last_pv 语义仅三处实现）；LIMITATION_KEYS 消费者仅 a01a/a01b 两文件 |

### 13.3 发现与处置

| 级别 | 发现 | 处置 |
|---|---|---|
| **P2-1** | K 系列编号 §0 与 §3.2/§10.3 不一致（§0 K7=镜像链/K8=经济影响；§3.2 只到 K7 且 K7=经济影响） | **已回写**：§3.2 补 K7 镜像链行、原 K7 行改 K8；双源口径改 K4-K7 仓内多源、K8 单源；§10.3 改 K1-K8 |
| **P2-2** | C-A01b2-7 引“见 §2.6”但 §2.6 无“价格下跌补仓”推演块（悬空引用；断言本身经复审算术验证成立：−10% 后每只补买 333,333，cash=−1,001,000） | **已回写**：§2.6 补推演块（含复审实测数值） |
| P3-1 | §2.6/C16 raw_qty 显示值小误差（实测 [330,551.8, 220,883.2, 166,549.1]） | **已回写**：两处改为实测值；下游关键数（lot/notional/cost/new_cash）原本即正确 |
| P3-2 | C-A01b2-14 行号偏移（V3 持仓断言在 L121） | **已回写**：改 L107-121 |
| P3-3 | C-A01b2-22 行号偏移（cost_rate 在 L115） | **已回写**：改 L111-116 |
| P3-4 | C-A01b2-34“无校验”过强（`__init__` 有 3 项能力检查） | **已回写**：措辞加限定 + 行号 L284-305 |
| P3-5 | O-A01b2-2 未标上游 ID（内容与 RESEARCH_a_01b O-A01b-5 逐字衔接） | **已回写**：补“（上游 O-A01b-5）” |
| P3-6 | C-A01b2-20/C31 行号小偏移（config 字段默认值 L195-198；benchmark final_value L93） | **已回写**：改 L195-198 / L87-94 |

### 13.4 复审边界（诚实声明）

- 本次复审为 E3 静态取证 + 标识符重解析 + 独立算术复算，**未执行任何仓内测试/门禁**；G5 全程复算逐位一致是对内核语义的独立再现，不替代 Step 9 的 E1 复跑。
- §8.2 引用的 black 350 / mypy 167 / `-k a01b` 13 等次要读数未逐一回原文核对（低风险复制项）。
- S3-S8 复审 WebFetch 全部直连成功，无降级。
