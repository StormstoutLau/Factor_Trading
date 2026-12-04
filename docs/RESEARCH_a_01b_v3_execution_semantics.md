# RESEARCH — A-01b V3 执行语义与账务边界（决策滞后 / 掩码拒绝 / 现金守卫 / 整手与成本）Step 1 调研

> **批次**：A-01b（A-01 子项；P1，条件性）
> **日期**：2026-12-04
> **状态**：**Step 1 调研完成；Step 2 异构复审 PASS-WITH-COMMENTS**（独立 agent，0 P1 / 2 P2 / 5 P3，P2 均已回写，见 §13）。未写代码、未改 fixture、未提交。
> **触发**：用户「执行 A-01b step1 调研」。
> **上游**：[REVIEW_framework_audit_final §3.1](REVIEW_framework_audit_final_2026-12-04.md)；[PROGRESS §1.4.1 A-01](PROGRESS.md)；[RESEARCH_a_01a](RESEARCH_a_01a_v3_screening_semantics.md) §1.2 / §4 / §6；[DESIGN_a_01a](DESIGN_a_01a_v3_screening_semantics.md) §1.1 / §16。
> **基线**：代码事实绑定 `16e3d1a`（A-01a 批次关闭提交，工作树 clean）。A-01a 已交付 long-only 选股 + `limitations` schema `1.0`（11 键）；本批只研究其**明确切分出去**的四项：① 决策滞后/信号与执行时点；② 掩码缺失拒绝运行；③ 现金守卫；④ 整手与成本模型。

---

## 0. 结论摘要

A-01a 修正了“买什么”（long-only 方向选股），但**没有修正“何时买、买多少、买不买得起、以什么单位买”**。这四项在 A-01a 中被显式写入 `limitations` 作为免责声明，并约定拆到 A-01b：

| A-01a 已声明 | 当前值 | A-01b 待裁决 |
|---|---|---|
| `signal_timing` / `execution_timing` | `same_close` / `same_close` | 是否默认 lag 1 日、是否改次日开盘成交 |
| `masks_applied.buyable/sellable` | 缺省 `False`（全 True 运行） | 缺失掩码是否拒绝运行、逃生口如何设计 |
| `cash_guard` | `False` | 现金能否为负、是否加守卫/融资成本 |
| `lot_rounding` / `cost_model` | `False` / `flat_rate` | 是否加 100 股整手、是否拆佣金下限/印花税/过户费/滑点 |

关键结论（置信度见 §3.2）：

- **K1（高）**：V3 在同一索引日 `i` 用 `signal[i]` 决策并以 `close[i]` 成交；默认动量信号本身由 `close[i]` 计算。这是 **同一 bar 内“决策—成交”**，不是 T+1 执行。`DataLoaderV3` 虽接收 `open`，但 V3 内核从不读取 `open`。外部 T1 预印本 S1 把 clean reference 定义为 **t+1 开盘**，并把同日收盘成交列为协议违规；但其摘要明确该违规在多数设定下**膨胀较弱**，故本批只声称“不可执行/不可解释”，不声称“必然高估收益”。
- **K2（高）**：`buyable` / `sellable` 缺失时 V3 默认全 True；而上交所规则 T1 明确 A 股买入为 100 股整数倍、设 10% 涨跌幅（ST 5%），停牌/涨跌停会使“可交易性”逐日变化。默认全 True 等于**假设任何标的任何一天都可买可卖**，与实盘不符。
- **K3（高）**：`new_cash = cash − Σ(trade×price) − costs` 无下限；在“价格下跌 + 按前一日组合价值满仓再平衡”或“首个再平衡日扣费”时会得到**负现金**，等于无成本、无保证金的隐性融资。vectorbt.pro 官方文档（S8）明确“无 leverage 时账户只能用自有现金买入”，V3 的负现金语义与主流回测器不一致。
- **K4（高）**：V3 目标仓位是连续股数，无 100 股整手 `floor`；V2 `build_target_positions(round_lot=True, lot_size=100)` 有整手。A 股竞价买入必须为 100 股整数倍（S3/S4）。
- **K5（高）**：V3 费用是单一 `cost_rate`（默认 0.001，双边对称、无下限、无印花税/过户费细分、无滑点拆分）；V2 是“佣金（万 3，下限 5 元）+ 印花税（卖出单边）+ 滑点”。现行法定/行业费率与 V2 默认值也已漂移：印花税自 2023-08-28 起减半至卖出单边 **0.05%**（S5 原文为 halved the 0.1 percent，0.05% 系推算），过户费自 2022-04-29 起为成交金额 **0.01‰ 双边**（S7），佣金上限 0.3%、起点 5 元（S4/S6）。V3 的 flat rate 既不是 V2 口径，也不是现行法定口径。
- **K6（高）**：任何**默认值**变更都会同时触碰五处约束：`limitations` 精确键集测试、golden G5、P-015 规格镜像 `_spec.py`、P-011 参考镜像 `_reference_impl.py`、以及 20 处 `DataLoaderV3.from_pandas_dataframes` 调用点。A-01b 必须先冻结“默认值是否变”再谈实现。
- **K7（中/低）**：这些差异对“因子方向粗筛”的经济影响不可先验判定。同日收盘（S1 摘要）多数设定膨胀较弱；整手/现金约束在**小资金、高换手、高波动**下更明显，在 1000 万初始资金、50 只等权的基准设定下通常是二阶效应。A-01b 的正当性主要是**口径可执行性与可解释性**，不是“修一个必然高估的大 bug”。

**范围裁决（建议，Step 3 冻结）**：

1. **A-01b1（语义时点 + 掩码）**：新增 `signal_lag`、`execution_price`、`mask_policy` 配置；`mask_policy` 默认 **`reject`**（缺失即抛错），提供 `allow_missing_masks=True` 逃生口；`signal_lag` 默认值由 Step 3 裁决（建议 `1`，当前 golden 夹具下零重录），`execution_price` 默认保持 `close`（`open` 为 opt-in）。同步 20 处无掩码调用为全 True 掩码（数值不变）。
2. **A-01b2（账务 + 成本）**：新增 `cash_guard`、`round_lot`/`lot_size`、`cost_model="flat_rate"|"components"` 配置；**默认值保持现状**（`cash_guard=False`、`round_lot=False`、`cost_model="flat_rate"`），仅把 `limitations` 改为**运行时真实值**；是否翻默认值、是否重录 G5，留 Step 3 以 I1 golden 裁决。`components` 为 opt-in，避免一次性破坏 P-015 规格与 G5。
3. **不建议**在本批一步到位改默认 lag + 次日开盘 + 现金守卫 + 整手 + 成分成本；那会让 golden G4/G5、P-015 五例、cross-engine 与大量测试同时变红，失去“可归因”的红→绿证据。

---

## 1. 问题陈述

### 1.1 背景

A-01a 把 V3 的选股方向修正为 long-only，并在结果里加入 `limitations` 块（[engine_v3_vector.py L460-508](../core/engine_v3_vector.py#L460-L508)）。但 `limitations` 只是**声明**，不是**执行**：它告诉调用方“我是同日收盘、无整手、无现金守卫、单一费率、掩码可能全 True”，却没有提供改变这些语义的配置面，也没有在缺失掩码时拒绝运行。

A-01a 的 RESEARCH §1.2 与 DESIGN §1.1 已把这四项显式切出（[RESEARCH_a_01a §1.2](RESEARCH_a_01a_v3_screening_semantics.md)、[DESIGN_a_01a §16](DESIGN_a_01a_v3_screening_semantics.md)）：

- 信号自动 lag / T+1 开盘成交；
- 掩码缺失拒绝运行；
- `new_cash` 负值 / 现金守卫 / 融资成本；
- 整手 / 佣金下限 / 印花税 / 滑点。

A-01 上游审计的措辞是“**选股按方向 / 整手与成本标记 / 掩码缺失拒绝运行**”（[PROGRESS §1.4.1](PROGRESS.md)）。其中“掩码缺失拒绝运行”是明确的行为要求；“整手与成本标记”更接近**标记**而非默认改写；“lag/现金”来自 A-01a 的研究切分，是否改默认值需要 Step 3 冻结。这构成本批的**范围歧义**，也是本调研要解决的第一件事。

### 1.2 A-01b 边界

| 纳入（研究/候选） | 不纳入（另立或后续） |
|---|---|
| 信号 lag / 次日开盘成交的配置与默认值裁决 | V2 的 `pending_orders` / 涨跌停失败重试 / 部分成交模拟 |
| 掩码缺失拒绝运行 + 逃生口 + 现有调用迁移 | 用 V3 内部自动合成停牌/涨跌停掩码（V3 无 universe filter） |
| 现金守卫算法（缩目标 / 拒单 / 融资成本） | 保证金账户、融资利率曲线、强平 |
| 整手 `lot_size=100` 与目标仓位取整 | 组合优化器、风险模型、多资产 |
| 成本模型 flat vs components（佣金下限/印花税/过户费/滑点） | 把 V3 改成完整事件驱动引擎（应使用 V2） |
| `limitations` schema `1.1` 与运行时真实值 | `sellable_mask=False` 的“清零 vs 持有”语义（O-A01a-1/A-24） |
| 规格/参考镜像同步策略 | `±inf` 输入校验、无效价格权重稀释（O-A01a-2/3） |

### 1.3 为什么仍是 P1（条件性）

1. **掩码缺失**：V3 的定位是“快速因子预筛选”，但结果常被下游当作绩效输入（`tools/benchmark.py`、`scripts/external_benchmark/export_case.py`、报告）。默认全 True 会把“停牌/涨停买不进”的标的算成可买，属于**可交易性错误**，不是风格差异。
2. **负现金**：V3 允许现金为负且不收融资成本，等于给策略免费加杠杆；在下行行情中会放大回撤，且结果不可与 V2/实盘对账。
3. **口径不可执行**：同日收盘 + 默认动量信号使用 `close[i]`，是最典型的 decision-time 不一致；即使 S1 说多数设定膨胀较弱，它仍使“筛选结果”无法直接映射为可执行策略。
4. **默认值变更的爆炸半径**：A-01a 的 `limitations` 精确键集测试、golden G5、P-015 规格都锁定了当前默认值；若 A-01b 直接翻默认值而不做迁移，会造成大面积红测，无法区分“预期行为变更”与“实现错误”。

### 1.4 术语

- **决策时点（signal timing）**：信号在哪个交易日的信息集上计算。
- **执行时点（execution timing）**：信号在哪个交易日、以什么价格成交。V3 当前 `same_close`；V2 为 `next_open`。
- **决策滞后（decision lag）**：信号与成交之间至少隔 1 个交易日；`lag=1` 表示用 `signal[i-1]` 在 `i` 日成交。
- **掩码（mask）**：`buyable` / `sellable` 逐日逐标的布尔矩阵；缺失时 V3 当前全 True。
- **现金守卫（cash guard）**：限制目标买入名义额不超过可用现金（含费用），避免 `cash < 0`。
- **整手（lot rounding）**：目标股数按 `lot_size=100` 向下取整（A 股买入必须 100 股整数倍）。
- **成本模型（cost model）**：`flat_rate` = 单一费率双边；`components` = 佣金（含下限）+ 印花税（卖出单边）+ 过户费 + 滑点。

---

## 2. 代码事实（C-A01b-1..29）

> 证据级别：**E3 静态读码**；行号绑定 `16e3d1a`。本 session 未执行 `pytest`/仓内脚本；A-01a 关闭时的 E1 门禁读数见 §8.2。

### 2.1 时点与信号

| ID | 事实 | 证据 |
|---|---|---|
| C-A01b-1 | `run()` 逐日循环；`i % rebalance_freq == 0 and i > 0` 时调用 `_rebalance_vectorized(i)`；当日市值用 `close[i]` 盯市 | [engine_v3_vector.py L352-401](../core/engine_v3_vector.py#L352-L401) |
| C-A01b-2 | `_rebalance_vectorized` 取 `signal_matrix[date_idx]` 与 `close[date_idx]`，把二者传给同一内核；信号与成交**同索引日** | [engine_v3_vector.py L403-458](../core/engine_v3_vector.py#L403-L458) |
| C-A01b-3 | 无因子时默认信号 = `close[i]/close[i-1]-1`（`factor[0]=0`）；该信号使用 `close[i]`，成交也用 `close[i]` | [engine_v3_vector.py L330-350](../core/engine_v3_vector.py#L330-L350) |
| C-A01b-4 | `DataLoaderV3` 会保存 `open`（若传入），但 V3 引擎全文**从不读取** `price_data["open"]`；`_rebalance_vectorized` 只用 `close` | [data_v3.py L101-109](../core/data_v3.py#L101-L109)、[engine_v3_vector.py L439](../core/engine_v3_vector.py#L439) |
| C-A01b-5 | V2 的 A 股执行策略为 `T1StockPolicy`，`timing=NEXT_OPEN`（当日信号→次日开盘）；`_process_pending_orders` 用当日 `open` 价成交 | [execution_policy.py L195-207](../core/execution_policy.py#L195-L207)、[engine_v2.py L1282-1300](../core/engine_v2.py#L1282-L1300)、[L1364](../core/engine_v2.py#L1364) |
| C-A01b-6 | V2 结果 `execution_timing` 写 `"next_open"`（有 policy 用 `policy.timing.value`，无 policy fallback 亦为 `next_open`；core/ 无 same_close 分支——Step 2 P2-1 勘误） | [engine_v2.py L2373-2381](../core/engine_v2.py#L2373-L2381) |

### 2.2 掩码

| ID | 事实 | 证据 |
|---|---|---|
| C-A01b-7 | `DataLoaderV3.from_pandas_dataframes` 仅在显式传入 `buyable`/`sellable` 时写入 `mask_data`；否则 `mask_data` 为空 | [data_v3.py L56-126](../core/data_v3.py#L56-L126)、[L117-120](../core/data_v3.py#L117-L120) |
| C-A01b-8 | `_rebalance_vectorized` 在 `mask_data` 缺键时用 `np.ones(n_stocks, dtype=bool)`；**不警告、不拒绝** | [engine_v3_vector.py L429-436](../core/engine_v3_vector.py#L429-L436) |
| C-A01b-9 | `limitations.masks_applied` 只记录“是否传入”，不记录“缺失时如何处理” | [engine_v3_vector.py L476-491](../core/engine_v3_vector.py#L476-L491)、[test_a01a L162-188](../tests/test_a01a_v3_direction_semantics.py#L162-L188) |
| C-A01b-10 | 全仓 `from_pandas_dataframes` 调用点 20 处 / 11 文件（grep 命中 22 次，含 data_v3 定义与 docstring 示例——Step 2 P3-1 勘误）；golden、benchmark、export_case、多数 V3 测试均**不传掩码** | E4 grep：`core/data_v3.py`、`tools/benchmark.py L69-77`、`scripts/external_benchmark/export_case.py L37-51`、`tests/_golden_cases.py L160-166`、`tests/test_engine_v3.py`、`tests/test_v3_engine_integration.py` 等 |

### 2.3 现金

| ID | 事实 | 证据 |
|---|---|---|
| C-A01b-11 | 目标规模 = `last_portfolio_value × (1/n_selected) / price`；总目标名义额恰为**前一日组合价值**（满仓） | [engine_v3_vector.py L176-183](../core/engine_v3_vector.py#L176-L183) |
| C-A01b-12 | `new_cash = cash − Σ(trade×price) − Σ|trade|×price×cost_rate`；**无下限、无融资成本、无拒单** | [engine_v3_vector.py L193-199](../core/engine_v3_vector.py#L193-L199) |
| C-A01b-13 | 首个再平衡日扣费即可为负：10,000,000 初始、`cost_rate=0.001`、满仓买入 → `new_cash ≈ −10,000`；golden G5 正是该场景 | [G5.json L12-26](../tests/golden/G5.json#L12-L26)、[tests/_golden_cases.py L63-73](../tests/_golden_cases.py#L63-L73) |
| C-A01b-14 | `limitations.cash_guard` 是模块常量 `False`，不是运行时配置 | [engine_v3_vector.py L80-87](../core/engine_v3_vector.py#L80-L87)、[L485-486](../core/engine_v3_vector.py#L485-L486) |

### 2.4 整手与成本

| ID | 事实 | 证据 |
|---|---|---|
| C-A01b-15 | V3 目标仓位是连续 float 股数，无 `lot_size` / `round_lot` / `floor` | [engine_v3_vector.py L176-190](../core/engine_v3_vector.py#L176-L190) |
| C-A01b-16 | V2 `build_target_positions` 默认 `round_lot=True, lot_size=100`；多头 `floor(raw/lot)*lot`，空头 `ceil` | [target_positions.py L43-54](../core/target_positions.py#L43-L54)、[L162-169](../core/target_positions.py#L162-L169)、[L130-135](../core/target_positions.py#L130-L135) |
| C-A01b-17 | V2 成本 = 佣金 `max(amount×rate, commission_min)` + 交易所费 + 印花税（仅卖出）+ 滑点 | [execution.py L397-429](../core/execution.py#L397-L429) |
| C-A01b-18 | V2 默认 `commission_rate=0.0003`、`commission_min=5.0`、`stamp_tax_rate=0.001`、`slippage_pct=0.001`；`OptimizerConfig.round_lot=True` | [config.py L183-199](../core/config.py#L183-L199)、[L340-355](../core/config.py#L340-L355)、[config_v2.py L40-42](../core/config_v2.py#L40-L42) |
| C-A01b-19 | V3 的 `cost_rate` 是裸 dict 键（默认 0.001），无配置类、无校验；调用方 `tools/benchmark.py`、`export_case.py`、各测试各自传 | [engine_v3_vector.py L454](../core/engine_v3_vector.py#L454)、[tools/benchmark.py L109-114](../tools/benchmark.py#L109-L114) |
| C-A01b-20 | `limitations.lot_rounding` / `cost_model` 是模块常量 `False` / `"flat_rate"`，不随 `cfg` 变化 | [engine_v3_vector.py L80-87](../core/engine_v3_vector.py#L80-L87)、[L484-485](../core/engine_v3_vector.py#L484-L485) |

### 2.5 约束链（镜像、golden、消费者）

| ID | 事实 | 证据 |
|---|---|---|
| C-A01b-21 | P-011 差分 oracle `ref_rebalance_kernel` 逐字镜像 V3 内核（含 `new_cash` 与 flat cost），**禁止 import 被测实现**；V3 内核语义变更必须同步 | [tests/_reference_impl.py L25-100](../tests/_reference_impl.py#L25-L100)、[tests/test_reference_diff.py](../tests/test_reference_diff.py) |
| C-A01b-22 | P-015 规格 `_spec.select_top` / `_simulate` 声明式镜像 V3 选股、`last_pv` 规模与 flat cost；`verify_p015.py` 断言 V3↔spec 恒等。V3 若改 lag/现金/整手/成本，规格必须同步，否则对拍断言全数会红（28 为 verify_p015.py 运行时计数，静态不可核，Step 9 复跑确认——Step 2 P3） | [scripts/external_benchmark/_spec.py L99-184](../scripts/external_benchmark/_spec.py#L99-L184)、[scripts/external_benchmark/verify_p015.py](../scripts/external_benchmark/verify_p015.py) |
| C-A01b-23 | golden G4/G5 的 `_run_v3` 用 `top_n=n_codes`、不传掩码、`cost_rate` 0/0.001；G4 常量价 `[10,25]`、G5 波动价；因子矩阵**逐日恒定** | [tests/_golden_cases.py L152-195](../tests/_golden_cases.py#L152-L195)、[L63-78](../tests/_golden_cases.py#L63-L78)、[G4.json](../tests/golden/G4.json)、[G5.json](../tests/golden/G5.json) |
| C-A01b-24 | cross-engine 等价测试用 2 股 / `top_n=2` / 常量价 `[10,25]` / 零费用；V2 持仓 492,500 / 197,000，V3 持仓 500,000 / 200,000（均为 100 的整数倍） | [test_cross_engine_equivalence.py L105-119](../tests/test_cross_engine_equivalence.py#L105-L119) |
| C-A01b-25 | `limitations` 有精确键集断言（11 键）且值硬编码；`metrics_method` 另有 6 键精确断言 | [test_a01a_v3_direction_semantics.py L19-40](../tests/test_a01a_v3_direction_semantics.py#L19-L40)、[L142-159](../tests/test_a01a_v3_direction_semantics.py#L142-L159)、[test_metrics_single_source.py L97-119](../tests/test_metrics_single_source.py#L97-L119) |
| C-A01b-26 | 口径表已披露 V3 的同日收盘、无 0.985 缓冲、无整手、单一费率、掩码缺省全 True；行号锚点已在 A-01a 回填 | [BACKTEST_CALIBER_MAPPING §2.1 L28-43](BACKTEST_CALIBER_MAPPING.md) |
| C-A01b-27 | `KNOWN_LIMITATIONS` 已写“V2 目标持仓为整数股且含 0.985 现金缓冲”“V3 为筛选器定位：同日收盘成交、无风控/待执行队列”，但 V3 结果不引用它 | [validation.py L21-27](../core/validation.py#L21-L27)、[L66-69](../core/validation.py#L66-L69) |
| C-A01b-28 | `tools/benchmark.py` 只读 `total_return` / `sharpe_ratio` / `max_drawdown` / `final_value`；新增/变更 `limitations` 键不影响它 | [tools/benchmark.py L85-92](../tools/benchmark.py#L85-L92) |
| C-A01b-29 | `export_case.py` 读取 `positions` / `_cash` / `portfolio_value`，并自检 `cash = pv − Σqty×close`（1e-6）；现金守卫/整手会改变该路径的数值，但不改变自检等式 | [export_case.py L55-64](../scripts/external_benchmark/export_case.py#L55-L64) |

### 2.6 手工推演（E3，非 E2）

**负现金（首个再平衡日扣费）**：

```
initial_capital = 10,000,000
target = 满仓买入 10,000,000
cost_rate = 0.001
new_cash = 10,000,000 − 10,000,000 − 10,000 = −10,000
```

**负现金（价格下跌 + 按前一日 PV 满仓）**：

```
day i-1: cash = 0, positions value = 10,000,000
day i:   价格整体 −10% → 持仓盯市 9,000,000
target = last_pv = 10,000,000 → 需再买 1,000,000
new_cash = 0 − 1,000,000 − cost < 0
```

**递减式现金守卫（候选）**：

```
investable = cash + current_position_value_at_execution_price
scale = min(1, (investable − expected_cost) / target_notional)
target *= scale
```

> **E2 边界**：以上均为 E3 推演，不是运行时证据。A-01b 的 Step 9 必须把“负现金”“缺失掩码默认全 True”“未整手”写成会失败的红测试（F5 红读数），再改代码（绿读数）。

---

## 3. 外部证据（S1-S9）

### 3.1 来源表（F1 / F2 / F4）

> 外部引用 9 条，按规范建表。验证方式均为原文/官方页面读取或 Crossref 标识符解析，不以模型记忆替代。

| ID | 引用 | ID / URL | Layer | 发布日 | 版本 / 卷期 | 读取日 | 验证方式 | 状态 |
|---|---|---|---|---|---|---|---|---|
| **S1** | Zhang, Li, Peng, Chen, *When Alpha Disappears: A One-Switch Benchmark for Decision-Time Leakage in Financial Backtests* | arXiv:2605.23959v1；<https://arxiv.org/abs/2605.23959v1> | **T1 一手（预印本，未同行评审）** | 2026-05-12 | v1 | 2026-12-04 | arXiv abs 页全文核对（标题/作者/提交日/摘要） | **已验证** |
| **S2** | Arnott, Harvey, Markowitz, *A Backtesting Protocol in the Era of Machine Learning* | SSRN DOI:10.2139/ssrn.3275654；期刊版 DOI:10.3905/jfds.2019.1.064 | **T1 一手（工作论文 + 期刊版）** | 2018-01-01（SSRN）/ 2019-01-23（期刊版） | SSRN working paper；*Journal of Financial Data Science* 1(1):64-74 | 2026-12-04 | Crossref DOI 直查命中（标题/作者/年份一致） | **已验证（SSRN 版）；期刊版元数据沿用 A-01a Step 2 读数** |
| **S3** | Shanghai Stock Exchange, *Trading Mechanism（Stock Trading Mechanism）* | <https://english.sse.com.cn/start/trading/mechanism/> | **T1 一手（交易所官方页面）** | 页面未标注发布日 | 无版本（网页） | 2026-12-04 | WebFetch 全文读取 | **已验证** |
| **S4** | 中国证券业协会，*【投资基础知识】交易常识* | <https://www.sac.net.cn/sjb/tzzzj_799/hytjwap/tjcpwap/wzlwap/201512/t20151209_35980.html> | **T2 二手权威（行业协会投教材料）** | 2015-12-09 | 无版本（网页） | 2026-12-04 | WebFetch 全文读取 | **已验证；费率部分已过时，见 §3.3** |
| **S5** | 中国政府网 / 新华社，*China halves stamp duty on stock trading to invigorate capital market* | <https://english.www.gov.cn/policies/policywatch/202308/28/content_WS64ec5513c6d0868f4e8dee23.html> | **T1 一手（政府/官方通讯社）** | 2023-08-28 | 页面 | 2026-12-04 | WebFetch 全文读取 | **已验证（原文只写 halved the 0.1 percent，未出现 0.05% 数字；0.05% 系推算——Step 2 P2-2）** |
| **S6** | 中国证券业协会转载《证券日报》，*1‱、2‱……费率卷到“地板价”* | <https://www.sac.net.cn/sjb/tzzzj_799/zxsdwap/scyw/202606/t20260602_81751.html> | **T2 二手权威（行业协会转载）** | 2026-05-30（文章）/ 2026-06-02（页面） | 页面 | 2026-12-04 | WebFetch 读取（正文预览） | **已验证（佣金上限 0.3% 与行业均值读数）** |
| **S7** | 新华社，*中国结算：4月29日起股票交易过户费总体下调50%* | <https://www.news.cn/2022-04/28/c_1128605983.htm> | **T1 一手（官方通讯社）** | 2022-04-28 | 页面 | 2026-12-04 | WebFetch 全文读取 | **已验证** |
| **S8** | vectorbt.pro, *Fees, slippage, and leverage* | <https://vectorbt.pro/features/backtesting/fees-slippage-and-leverage/> | **T1 一手（第三方工具官方文档）** | 页面未标注发布日 | 无版本（网页） | 2026-12-04 | WebFetch 读取（正文预览） | **已验证；仅作工程语义参考，不作科学结论** |
| **S9** | 上海证券交易所，*Trading Rules of Shanghai Stock Exchange (2026 Revision)* | <https://english.sse.com.cn/start/sserules/stocks/trading/c/10825757/files/d263e3a87f37436ca2f8e5bcfc4ff001.pdf> | **T1 一手（交易所正式规则）** | **未标注（标题含 2026 修订版）** | 2026 Revision | 2026-12-04 | 搜索结果摘要命中 + PDF 链接；**未逐页读取** | **未验证（仅搜索摘要命中，PDF 未逐页读取）** |

**内部 T1 来源**（仓内文件，按 F2 用 commit + 行号替代版本号）：

| ID | 文件 | 版本 | 读取日 | 用途 |
|---|---|---|---|---|
| **C-series** | `core/engine_v3_vector.py`、`core/data_v3.py`、`core/target_positions.py`、`core/execution.py`、`core/config.py`、`core/config_v2.py`、`core/engine_v2.py`、`core/execution_policy.py`、`tests/*`、`scripts/external_benchmark/*`、`tools/benchmark.py`、`docs/BACKTEST_CALIBER_MAPPING.md` | commit `16e3d1a` + 本文行号 | 2026-12-04 | 代码事实与约束链 |

### 3.2 关键结论 × 来源映射

| 结论 | 内部 T1 | 外部 T1/T2 | 置信度 | 说明 |
|---|---|---|---|---|
| K1 同日收盘是同一 bar 决策—成交 | C-A01b-1..6 | **S1**（clean reference = t+1 open；同日收盘为协议违规）、S2（回测协议/滞后） | **高** | S1 摘要同时说明该违规“多数设定膨胀较弱”，故只声称不可执行/不可解释，不声称必然高估 |
| K2 掩码缺失默认全 True 与实盘不符 | C-A01b-7..10 | **S3**（100 股整数倍、10%/5% 涨跌幅）、S4（ST 5%、100 股一手）、S9（2026 规则摘要） | **高** | 外部规则证明“可交易性逐日变化”；“缺失应拒绝”是主审由 V3 能力边界推导的工程结论 |
| K3 负现金 = 无成本隐性融资 | C-A01b-11..14 | **S8**（无 leverage 只能用自有现金）、S1（同日收盘协议） | **高** | S8 是第三方工具官方文档，只支持“主流回测器默认不允许负现金”，不替代学术结论 |
| K4 无 100 股整手 | C-A01b-15..16 | **S3**（买入 100 股整数倍）、S4（1 手=100 股） | **高** | 规则直接支撑 |
| K5 flat rate 与现行成本结构不一致 | C-A01b-17..20 | **S4**（佣金≤0.3%、起点 5 元、印花税/过户费结构）、**S5**（halved 0.1%→0.05% 系推算）、**S6**（佣金上限 0.3%）、**S7**（过户费 0.01‰ 双边） | **高** | 只声称“V3 未建模这些成分”，不声称“V3 必然低估/高估总成本”；方向取决于换手与费率组合 |
| K6 默认变更的爆炸半径 | C-A01b-21..29 | — | **高** | 纯仓内约束链；golden/规格/镜像/精确键集四处同时锁定 |
| K7 经济影响方向 | C-A01b-1..20 | **S1**（同日收盘弱）、S8（现金约束影响杠杆） | **中/低** | 不能先验判定高估/低估；需 Step 9 定向夹具或真实数据对照 |

> **双源口径**：K1/K2/K3/K4/K5 均为“仓内代码 + 外部 T1/T2”；K6 为“多个仓内独立文件”；K7 为“代码 + 外部 T1 的反证边界”。外部背景不计入阻断性双源。

**S1 原文摘录**（2026-05-12，v1，arXiv abs）：

> Abstract：“... around a clean $t{+}1$-open reference, while holding the data panel, walk-forward split, model family, horizon, portfolio rule, and cost convention fixed. ... whereas global normalization, future-informed graph structure, and **same-day-close execution are weak in most settings**.”

**S3 原文摘录**（读取日 2026-12-04）：

> “When buying stocks through auction trading, each order shall be in multiples of 100 shares. When selling stocks, any remaining quantity less than 100 shares shall be sold in a single order. ... The Exchange imposes a 10% daily price limit ... Stocks under risk warnings are subject to a price limit of 5% on each trading day.”

**S4 原文摘录**（2015-12-09）：

> “A股股票 ... 1手=100股，买入股票最低起点为1手即100股，超过1手则必须为1手的整数倍 ... 卖出股票也不受该规定限制 ... 佣金 不超过成交金额的 0.3% ，起点 5 元；过户费 成交面额的 0.1 % ，起点 1 元；印花税 卖出股票的时候收成交金额的 0.1%。”

**S5 原文摘录**（2023-08-28）：

> “China halved the 0.1 percent stamp duty on stock transactions effective Monday ... in September that year, the stamp duty was levied unilaterally on the seller.”

**S7 原文摘录**（2022-04-28）：

> “股票交易过户费由现行沪深市场A股按照成交金额0.02‰ ... 统一下调为按照成交金额0.01‰双向收取。”

### 3.3 外部证据的边界与反证

1. **S1 是预印本**（2026-05-12，v1），未同行评审；其“同日收盘膨胀较弱”的实证结论应按 T1 预印本使用，不能当成定论。A-01b 只借它的**定义与协议分类**，不借它的效应量。
2. **S1 的 clean reference 是 t+1 开盘**，比 V3 的“signal lag 1 + 同日收盘”更严格；这支持把 V3 定位为“筛选近似”，而不是“可执行回测”。
3. **S4 的费率已过时**：其印花税 0.1% 是 2015 年口径，现行（2023-08-28 起）为卖出单边 0.05%（S5 原文 halved the 0.1 percent，0.05% 系推算）；其过户费“面额 0.1%、起点 1 元”是 2015 年口径，现行（2022-04-29 起）为成交金额 0.01‰ 双边（S7）。本文只用 S4 证明“成本结构包含佣金/印花税/过户费/整手”，**不采用其费率数值**。
4. **S6 是行业报道**，不是监管规则原文；它支持“佣金上限 0.3%、行业均值约 1.78‱”的事实状态，不替代交易所/证监会规则。
5. **S8 是第三方商业工具的官方文档**，不是学术文献；它只用于说明“无 leverage 时现金约束是主流默认”，不作为 V3 必须采用的规范依据。
6. **S9 未逐页读取**，只作为 S3 的正式规则旁证；涉及具体条款的判断以 S3 全文为准。
7. **V2 默认印花税 0.001（0.1%）与现行 0.05% 不一致**：这是 V2 成本默认值的时点漂移，不属 A-01b 的 V3 内核范围；登记为 O-A01b-5，建议另立小批或跨引擎校准批处理。

---

## 4. 缺口清单（G-A01b-1..10）

| ID | 缺口 | 影响 | 严重度 | 证据 |
|---|---|---|---|---|
| **G-A01b-1** | 无信号 lag / T+1 执行；`signal[i]` 与 `close[i]` 同 bar；默认动量信号使用 `close[i]` | 不可执行的成交假设；结果不可解释 | **P1（本批主目标之一）** | C-A01b-1..6；S1/S2 |
| **G-A01b-2** | 掩码缺失默认全 True，不警告、不拒绝 | 停牌/涨跌停/ST 可能被买入；结果不可交易 | **P1（本批主目标之一）** | C-A01b-7..10；S3/S4 |
| **G-A01b-3** | `new_cash` 可为负，无现金守卫/融资成本 | 隐性免费杠杆；下行放大回撤；不可与 V2/实盘对账 | **P1/P2** | C-A01b-11..14；S8 |
| **G-A01b-4** | 无 100 股整手；目标仓位为连续股数 | 与 A 股买入规则不符；与 V2 不可直接比较 | **P2** | C-A01b-15..16；S3/S4 |
| **G-A01b-5** | 单一 `cost_rate`，无佣金下限/印花税/过户费/滑点细分 | 成本口径与 V2/现行规则不一致；高换手时偏差更大 | **P2** | C-A01b-17..20；S4/S5/S6/S7 |
| **G-A01b-6** | `limitations` 的五个字段是模块常量，不随 `cfg` 变化 | 即使调用方启用了 lag/守卫/整手，结果仍声明旧值 | **P2** | C-A01b-14/20；C-A01b-25 |
| **G-A01b-7** | `open` 数据被加载但从不使用；无 next-open 路径 | 无法做 T+1 开盘成交；与 V2 时点不可比 | **P3** | C-A01b-4 |
| **G-A01b-8** | `_reference_impl` / `_spec` 逐字镜像 flat cost + 无 lag/无整手/无现金守卫 | 任何内核语义变更必须同步两处镜像，否则差分/规格对拍红 | **P2** | C-A01b-21/22 |
| **G-A01b-9** | 无负现金/缺失掩码/未整手/lag 的回归测试 | 缺陷不被捕获；修复后无回归保护 | **P2** | C-A01b-7..20；C-A01b-25 |
| **G-A01b-10** | V2 默认印花税 0.001 与现行 0.05% 不一致；V2 未建模过户费 | 跨引擎成本校准基线过时 | **P3（观察项）** | C-A01b-18；S5/S7 |

---

## 5. 候选方案（M-A..M-E）

| 方案 | 做法 | 优点 | 代价 / 致命问题 | 结论 |
|---|---|---|---|---|
| **M-A 仅声明（零行为变更）** | 只把 `limitations` 改成运行时值，新增 `signal_lag`/`mask_policy`/`cash_guard`/`round_lot`/`cost_model` 字段；默认全部保持现状 | 零 golden/规格/测试破坏；最小风险 | 不满足审计“掩码缺失拒绝运行”；四项语义仍未修 | 否决（不满足主目标） |
| **M-B 显式配置 + 最小默认修正（推荐）** | 新增配置面；**掩码默认 `reject`**（带 `allow_missing_masks` 逃生口）；`signal_lag` 默认值 Step 3 裁决（建议 1）；`cash_guard`/`round_lot`/`cost_model` 默认保持，`components` 为 opt-in；`limitations` 反映运行时；schema `1.1` | 满足审计“掩码拒绝”；默认变更可控；golden JSON 零重录（夹具需补 True 掩码）；P-015 flat 规格不动 | 需迁移 20 处无掩码调用（机械、数值不变）；lag 若默认 1 会改变外部用户结果；cash/lot 仍需后续批翻默认 | **推荐给 Step 3** |
| **M-C 安全默认（一次性）** | 默认 `signal_lag=1`、`execution_price="open"`、`mask_policy="reject"`、`cash_guard=True`、`round_lot=True`、`cost_model="components"` | 一步到位，口径最接近可执行/V2 | 爆炸半径最大：G5 重录、P-015 五例重写、cross-engine 可能变、22+ 调用点迁移；红→绿不可归因 | 否决（超出单批可验证范围） |
| **M-D 拆两批（推荐落地方式）** | A-01b1：时点 + 掩码（M-B 的默认修正部分）；A-01b2：现金守卫 + 整手 + 成本成分（默认保持或再裁决） | 每批红→绿可归因；golden/规格影响分开评估；可先关闭 P1 的掩码/时点 | 台账多一个子项；用户需接受“分两次关闭 A-01” | **推荐（与 M-B 组合）** |
| **M-E 用 V2 替代 V3** | 废弃 V3，统一走 V2 | 语义最完整 | 失去 V3 的向量化筛选性能与定位；等于删功能 | 否决（超出 A-01b） |

**推荐组合：M-B + M-D**。理由：

1. **掩码缺失拒绝**是审计的明确要求，且迁移成本主要是“给现有无掩码调用补全 True 掩码”，**数值不变**，风险最低，应在本批完成。
2. **signal lag** 是时点语义的核心；在当前 golden 夹具下，因子矩阵逐日恒定，`lag=1` 不改变 G4/G5 的选股与 sizing，**可零重录**；但会改变外部用户结果，需在 Step 3 明确默认值与 release note。
3. **现金守卫/整手/成本成分**会改变 G5 与 P-015 的数值路径；把它们放在 A-01b2，先做“配置面 + 运行时声明”，再以 I1 golden 裁决是否翻默认，避免把“预期行为变更”和“实现错误”混在一次红灯里。
4. **`cost_model` 默认保持 `flat_rate`**，是 P-015 规格与 V3 快速筛选定位的共同约束；`components` 作为 opt-in，先保证可用与可声明，不强行改默认。

---

## 6. 关键裁决项（U-A01b-1..10）

| ID | 问题 | 建议 | 依据 |
|---|---|---|---|
| **U-A01b-1** | `signal_lag` 默认值 | **建议 1**（`signal[i-1]` + `close[i]`）；理由：去掉同 bar 信息，且当前 G4/G5 因子逐日恒定 → 零重录；若 Step 3 选择保守，可默认 0 并写入 limitations | C-A01b-1..3/23；S1/S2 |
| **U-A01b-2** | 执行价 `execution_price` | 默认 `"close"`（保持 V3 筛选定位）；`"open"` 为 opt-in；`open` 缺失时 fail-fast 或回退 close 并写 limitations | C-A01b-4/5；S1（clean reference 为 open） |
| **U-A01b-3** | 掩码策略 | 默认 `"reject"`；`allow_missing_masks=True` 逃生；`limitations.masks_applied` 改为 `{"buyable": bool, "sellable": bool, "policy": "reject"|"allow_missing"}`；现有 20 处调用补全 True 掩码 | C-A01b-7..10；S3/S4 |
| **U-A01b-4** | 现金守卫算法 | 推荐“按可用现金缩放目标名义额”：`scale = min(1, (cash + current_value − expected_cost) / target_notional)`；不足时保留部分现金，不拒单；`cash_guard=False` 时保持现状 | C-A01b-11..13；S8 |
| **U-A01b-5** | 整手取整方向 | 多头目标 `floor(raw/lot)*lot`（与 V2 多头一致）；卖出零股按 A 股规则可一次卖出，不需 ceil；`lot_size` 默认 100 | C-A01b-15/16；S3/S4 |
| **U-A01b-6** | 成本模型 | 默认 `flat_rate`（保持）；`components` 字段建议：`commission_rate`/`commission_min`/`stamp_tax_rate`（卖出单边）/`transfer_fee_rate`（双边）/`slippage_pct`；费率默认值需在 Step 3 按现行规则钉死（印花税 0.0005〔0.05% 系由 S5 halved 推算〕、过户费 0.00001、佣金上限 0.003/起点 5） | C-A01b-17..20；S4/S5/S6/S7 |
| **U-A01b-7** | schema 版本与键集 | 升 `1.1`；新增 `signal_lag`、`execution_price`、`mask_policy`、`cost_components`（或 `cost_model_detail`）；保留旧键；更新 `test_a01a` 精确键集与值断言为 1.1 | C-A01b-25；A-01a DESIGN D5 |
| **U-A01b-8** | 是否翻默认值（cash/lot/cost） | **本批不翻**；A-01b2 只加配置 + 运行时声明；翻默认值需单独 golden 裁决 + P-015 规格同步 + release note | C-A01b-21..24 |
| **U-A01b-9** | 镜像/规格同步 | 任何内核变更必须同提交更新 `_reference_impl.ref_rebalance_kernel`、`_spec.select_top`/`_simulate`、`test_reference_diff` 用例、`verify_p015` 断言；两侧禁止 import 被测实现 | C-A01b-21/22 |
| **U-A01b-10** | 批次切分 | 推荐 A-01b1（时点+掩码，本批可关闭 P1 的掩码/时点）+ A-01b2（现金/整手/成本，配置面 + 声明，默认值另裁） | 本批 §0/§5 |

### 6.1 假设区（H-A01b-1..4）

| ID | 假设 | 状态 | 验证 / 下游处置 |
|---|---|---|---|
| **H-A01b-1** | `signal_lag=1` 在当前 golden 夹具下零重录 | **[待定]** | C-A01b-23：因子矩阵逐日恒定；Step 3 用 G4/G5 静态推演确认；Step 9 用 E1 复跑确认 |
| **H-A01b-2** | 20 处无掩码调用补全 True 掩码后数值不变 | **[待定]** | C-A01b-8：全 True 掩码与缺省全 True 等价；Step 9 全量复跑确认 |
| **H-A01b-3** | `cash_guard`/`round_lot` 默认保持时，G4/G5 与 P-015 零变化 | **[待定]** | C-A01b-21..23；Step 9 复跑确认；若 opt-in 被测试启用，需新增定向夹具 |
| **H-A01b-4** | 无外部用户依赖“缺失掩码默认全 True” | **[待定]** | 无法仓内验证；若默认 `reject`，release note 必须标注 breaking change 与逃生口 |

> **Step 3 处置要求**：H-A01b-1..3 应转 A（可验证断言）或 B（接受风险）；H-A01b-4 若无法验证，至少转 B 并在 CHANGELOG 标注行为变更 + 迁移指引。

---

## 7. 影响面与兼容性

| 面 | 影响 | 保护 / 验证 |
|---|---|---|
| `_rebalance_kernel` | lag 改变输入索引；现金守卫改变目标规模；整手改变目标股数；成本成分改变 `new_cash` | 新增定向红测试 + 现有 `test_numba_jit_performance.py` / `test_reference_diff.py` 复跑 |
| `_rebalance_vectorized` | 掩码缺失从“默认 True”改为“reject”（默认）；`execution_price="open"` 时改用 `price_data["open"]` | 新增缺失掩码红测试；20 处调用补全 True 掩码 |
| `DataLoaderV3` 调用点（20 处 / 11 文件） | 掩码默认 `reject` 后，`_golden_cases.py`、`tools/benchmark.py`、`export_case.py`、多数 V3 测试必须显式传全 True 掩码；**数值等价**，但属代码/夹具改动 | 逐处补全 True 掩码；Step 9 用全量 + golden + P-015 复跑确认零数值变化 |
| `_generate_results` / `limitations` | schema `1.1`；五个字段改为运行时值；新增 `signal_lag`/`execution_price`/`mask_policy` | 更新 `test_a01a` 精确键集；新增 A-01b 断言 |
| golden G4 | `signal_lag=1` 零变化（因子恒定）；`lot` 零变化（500,000/200,000 已是 100 倍数）；掩码补全全 True 后零变化 | **golden JSON 零重录**；`_golden_cases._run_v3` 需补全 True 掩码（夹具改动、数值不变）；Step 9 复跑确认 |
| golden G5 | `signal_lag=1` 零变化（因子恒定）；`cash_guard`/`round_lot` 若默认启用会改变路径 → **需重录**；`cost_model` 默认 flat 不变 | Step 3 裁决；若重录，按 I1 记录裁决理由；同样需补全 True 掩码（数值不变） |
| cross-engine 5 例 | 常量价 + 零费用 + 持仓 500,000/200,000（100 倍数）→ lag/整手/掩码默认修正**零变化**；现金守卫无负现金 → 零变化 | `test_cross_engine_equivalence.py` 复跑 |
| P-015 B1-B5 | 默认 flat + 无 lag/无整手/无现金守卫时**零变化**；若 A-01b2 启用整手/现金守卫，`_spec.py` 必须同步，否则 28 条断言红 | `verify_p015.py` 复跑；规格镜像同提交更新 |
| `tools/benchmark.py` | 只读 4 个指标键；新增 limitations 键不影响 | 现有测试 + 手工复跑 |
| `export_case.py` | 读取 positions/cash/pv；lag/整手/现金守卫会改变数值，但现金派生自检等式仍成立 | 自检 1e-6；P-015 复跑 |
| V2 / config / data_v3 / factory / cli | 本批**零改动**（V3 是独立 dict 配置；factory 仍返回 V2） | `git status` 核对 |
| 文档 | `BACKTEST_CALIBER_MAPPING §2.1` 的时点/整手/费用/掩码行需按最终默认值更新；`KNOWN_LIMITATIONS` 可选同步 | 同提交更新；`tests/test_validation_declaration.py L59` 对 `known_limitations` 有 `len == 5` 精确断言，增删条目须同批更新（Step 2 P3 补充，关联 O-A01b-7） |

---

## 8. 门禁与证据边界

### 8.1 本 session 的证据等级

- 代码事实：**E3**（静态读码，绑定 `16e3d1a`）。
- 外部来源：**T1/T2**（S1-S9；S1 为预印本，S4/S6 为二手权威，S8 为工具官方文档，S9 未逐页读取）。
- 运行时复现：**未执行**（本 session 未运行 `pytest`/仓内脚本）；**E2 留到 Step 9**。
- 本文不把任何“手工推演”写成 E2 或 E1。

### 8.2 最近一次已记录门禁基线（非本 session 复跑）

来自 [PROGRESS §3.126-3.127](PROGRESS.md)（A-01a Step 9-10，2026-12-04，E1）：

| 门禁 | 读数 |
|---|---|
| pytest collect | **1699** |
| 全量 | **1698 passed + 1 skipped**（207.03s，`MPLBACKEND=Agg`） |
| `-k a01a` | **10**（9 新增 + 1 既有名称碰撞 D-S9-1） |
| golden | **22 零重录** |
| `-k p059` | **63** |
| mypy（CI 同口径） | **167 files, 0 errors** |
| black | **349 unchanged** |
| lint-imports | **3 kept / 0 broken** |
| `uv lock --check` | **exit 0**（139 packages） |
| `NUMBA_DISABLE_JIT=1` reference-diff | **9 passed** |

> 本 session 只新增本文档（以及后续 PROGRESS 登记），**未改代码**；上表只作 Step 9 的对照基线，不作 Step 1 的 E1 结论。

### 8.3 检索降级链（F3）

| 目标通道 | 失败读数 | 实际通道 | 读到的事实 / 未取证 |
|---|---|---|---|
| `mcp_english-search_search_web`（3 次：SSE round lot / stamp duty / cash constraint） | **HTTP 522**（三次均失败） | `WebSearch` → `WebFetch` | 命中 SSE Trading Mechanism、SSE 2026 规则 PDF、gov.cn 印花税、SAC 交易常识、SAC 佣金报道、新华社过户费、vectorbt.pro 费用/杠杆文档；随后 WebFetch 读取原文/官方页面 |
| `mcp_paper-search_get_crossref_paper_by_doi`（S2 SSRN） | 无失败 | 同通道直查 | S2 标题/作者/年份/DOI 命中 |
| arXiv S1 | 无失败 | `WebFetch` arXiv abs | S1 标题/作者/提交日/摘要命中 |
| SSE 2026 规则 PDF（S9） | 未逐页读取 | `WebSearch` 摘要 + 官方链接 | 读到“买入 100 股整数倍、卖出零股一次卖出”的摘要；**未逐页核对**，故只作旁证 |

### 8.4 F5 先失败记录

Step 1 无代码/fixture 改动，F5 = **N/A**。Step 9 必须补两读数：

- **红**：未改代码时，新增测试失败——
  - 缺失掩码默认全 True（应 reject）；
  - `signal[i]` 与 `close[i]` 同 bar（应使用 `signal[i-1]`）；
  - `cash` 在首个再平衡日扣费/价格下跌再平衡后为负（应有守卫）；
  - 目标股数非 100 整数倍（应整手）。
- **绿**：改代码后同一测试通过；现有 V3 测试、golden、cross-engine、P-015 全绿（或按 I1 记录 golden 重录裁决）。

---

## 9. 观测项（不纳入 A-01b）

| ID | 观察 | 为什么不纳入 | 建议 |
|---|---|---|---|
| **O-A01b-1** | `open` 被加载但从不使用；若启用 `execution_price="open"`，需校验 open 与 close 同索引、同标的、非负 | 属 next-open 实现细节，先由 U-A01b-2 裁决是否启用 | 在 A-01b1 或 A-01b2 实现时加校验 |
| **O-A01b-2** | `sellable_mask=False` 的旧持仓被强制清零（A-01a O-A01a-1） | 与 A-01b 四项不同源；会改变掩码语义与现有测试 | 维持 A-24 / 独立批 |
| **O-A01b-3** | `n_selected` 计入价格无效或随后被 `sellable` 清零的标的，导致权重稀释（A-01a O-A01a-2） | 与整手/现金守卫交互，但属目标仓位语义重定义 | 与 A-24 或目标仓位批次合批 |
| **O-A01b-4** | `np.nan_to_num(signal, nan=0.0)` 未显式处理 `±inf`（A-01a O-A01a-3） | 输入边界，不是 A-01b 主路径 | 输入校验批 |
| **O-A01b-5** | V2 默认印花税 0.001（0.1%）与现行 0.05% 不一致；V2 未建模过户费 | 属 V2 成本默认值，不是 V3 内核 | 另立跨引擎成本校准小批 |
| **O-A01b-6** | V3 `cost_rate=0.001` 与 V2 默认“买 0.0013 / 卖 0.0023”不等价；flat rate 可能低估卖出成本 | 是否“低估”取决于换手与费率组合，不能先验判定 | Step 3 在 `components` 默认值中钉死；不在本批声称方向 |
| **O-A01b-7** | V3 结果不引用 `core/validation.py::KNOWN_LIMITATIONS` | A-01a 已用独立 `limitations` 块；合并属文档/接口统一 | 后续接口统一批 |

---

## 10. Step 2 复审输入

Step 2 由**独立 agent**执行，不复用本文结论；建议逐条核对：

1. **C-A01b-1..29**：行号是否与 `16e3d1a` 一致；C-A01b-1..6 是否足以支持 K1；C-A01b-7..10 是否确实“缺省全 True 且无警告”；C-A01b-11..13 的负现金推演是否成立；C-A01b-21..24 的镜像/golden 约束是否完整。
2. **S1-S9**：逐条重新解析 DOI/arXiv/URL；S1 是否确为 v1 且摘要确写“same-day-close execution are weak”；S3 是否确写 100 股整数倍与 10%/5% 限价；S5/S7 的生效日与费率是否一致；S4 的费率是否已过时；S9 是否确实未逐页读取。
3. **K1-K7**：是否把 E3 推论误写成文献直接结论；K1 是否过度声称“高估”；K3 是否把 S8 的工具语义当成学术结论；K5 是否把“未建模”误写成“必然低估”。
4. **G/M/U**：A-01b1/A-01b2 切分是否合理；U-A01b-1（lag 默认）与 U-A01b-3（掩码默认 reject）是否应在同一批；U-A01b-8（不翻 cash/lot 默认）是否会让 A-01 长期 partial。
5. **范围**：是否把 O-A01b-2/3（sellable/权重稀释）误纳入；是否遗漏结果 schema 的下游严格消费者；是否遗漏 `_spec.py`/`_reference_impl.py` 之外的镜像。
6. **规范**：F1-F4 是否齐备；是否有未验证却标“已验证”的行；降级链是否如实；S9 的“未逐页读取”是否被正确标注。

**Step 2 门禁（进入 Step 3 前）**：

- [x] FALSIFIED 断言已改写并记入修订记录（复审 **0 项 FALSIFIED**；P2-1/P2-2 为读数勘误而非断言证伪，已回写 §2.1/§3.1/§3.2/§3.3/§6）
- [x] CONFLICT / STEP_GAP_OPEN 已仲裁（**无 CONFLICT / STEP_GAP_OPEN**）
- [x] 阻断性断言双源满足（K1-K5 各 ≥2 源且含 ≥1 T1/T2；K6 为仓内多源；复审确认）
- [x] 假设区条目以 `[待定]` 显式携带进 DESIGN（H-A01b-1..4 全部 `[待定]`，随 §6.1 进入 Step 3 裁决）
- [x] 所有外部 ID 可解析；S9 如实标“未验证”，无未验证却标“已验证”的行（S1-S8 经独立重解析通过）

---

## 11. 下一步

1. ~~Step 2~~：**已完成**（2026-12-04，独立 agent，PASS-WITH-COMMENTS——0 P1 / 2 P2 / 5 P3 已回写，见 §13）。
2. **Step 3**：基于复审结论冻结范围——重点裁决 U-A01b-1（lag 默认）、U-A01b-3（掩码默认 reject）、U-A01b-8（cash/lot/cost 是否翻默认）、U-A01b-10（拆批）；产出 DESIGN（含拒绝方案 + 代价）。
3. **Step 9**：先红后绿（F5 两读数）；golden G4/G5 与 P-015 的预期变化必须逐项记录；两处镜像同提交更新。

---

## 12. 变更记录

| 日期 | 版本 | 变更 |
|---|---|---|
| 2026-12-04 | v1.0 | Step 1 初稿：C-A01b-1..29、S1-S9、K1-K7、G-A01b-1..10、M-A..M-E、U-A01b-1..10、O-A01b-1..7；未写代码、未改 fixture、未提交 |
| 2026-12-04 | v1.1 | Step 2 异构复审回写（P2-1/P2-2 + 5 P3）：C-A01b-6 勘误（core/ 无 same_close 兼容分支）；0.05% 标注系推算（§0 K5/§3.1 S5/§3.2/§3.3/U-A01b-6）；调用点 22→20 处 / 11 文件；“首日扣费”→“首个再平衡日扣费”；§2 标题 1..29；§7 补 test_validation_declaration 精确断言；C-A01b-22 加运行时计数注；§10 门禁勾选；新增 §13 |

---

## 13. Step 2 异构复审记录（2026-12-04，独立 agent）

> **复审人**：独立 agent（未参与 Step 1；与主审分离，输出只作标记）
> **结论**：**PASS-WITH-COMMENTS** —— **0 P1 / 2 P2 / 5 P3**；C-series 28/29 确认 + 1 勘误、S1-S8 独立重解析通过、S9 自标诚实、K1-K7 无误标、G/M/U/H/O 与 F1-F4 成立；P2 两项已回写。

### 13.1 复审方法（agent 自报边界）

- git 只读取证：`git log --oneline -3`、`git status --porcelain`（HEAD=`16e3d1a`；工作树恰 2 个 docs 变更——PROGRESS §3.128 + 本文档，行号绑定成立）。
- C-A01b-1..29 逐条读码（engine_v3_vector.py、data_v3.py、target_positions.py、execution.py、config.py、config_v2.py、engine_v2.py、execution_policy.py、`_reference_impl.py`、`_spec.py`、golden G5、cross-engine、test_a01a、benchmark、export_case）+ `from_pandas_dataframes` 全仓独立计数。
- S1-S9 逐条标识符重解析（arXiv abs、Crossref DOI、WebFetch 官方页面）；S9 仅核自标诚实性，未逐页读 PDF。
- 未做：未复跑 pytest/golden/P-015（E2 留 Step 9）；verify_p015「28 断言」为运行时计数，静态不可核；未审计 C21/C22 之外的潜在第三处语义镜像。

### 13.2 判定汇总

| 组 | 判定 | 要点 |
|---|---|---|
| 基线 | 确认 | `16e3d1a`；工作树 2 docs 变更符合预期 |
| C-A01b-1..29 | **28/29 确认 + 1 勘误** | C6 勘误（P2-1）；其余行号/事实通过，含 C4（V3 从不读 open）、C8（缺键 np.ones 无警告）、C12（new_cash 无下限）、C21（oracle 不 import core）、C24（持仓 492500/197000 vs 500000/200000）、C25（11 键 + 6 键精确断言） |
| S1-S8 | 8/8 已验证（S5 有读数瑕疵） | S1 摘要逐字含 "same-day-close execution are weak in most settings"；S5 原文只写 halved the 0.1 percent，0.05% 系推算（P2-2） |
| S9 | 未验证（自标诚实） | 文档如实标注“未逐页读取”，符合规范 |
| K1-K7 | 7/7 通过 | K1 未过度声称、K3 未把 S8 当学术结论、K5 未写“必然低估”、K7 置信度恰当 |
| G/M/U/H/O | 通过 | G1-G10 与 C-series 对应完整；M-A/M-C/M-E 拒绝含代价；A-01b1/b2 切分与 PROGRESS §1.4.1 一致；H1-H4 均 [待定] 带验证路径；O-2/3 明确不纳入 |
| F1-F4 | 合规 | 日期/读取日/版本齐；§8.3 降级链自洽；S9 标注诚实；无「未验证却标已验证」 |

### 13.3 发现与处置

| 级别 | 发现 | 处置 |
|---|---|---|
| **P2-1** | C-A01b-6 括注“无 pending 时写 same_close 的兼容分支”无代码依据：core/ 全目录 grep `same_close` 仅命中 V3 常量；engine_v2 fallback 亦为 `"next_open"` | **已回写**：C-A01b-6 改为“有 policy 用 policy.timing.value，无 policy fallback 亦为 next_open；core/ 无 same_close 分支” |
| **P2-2** | 0.05% 被写作 S5 直接读数，实际原文只写 "halved the 0.1 percent stamp duty"，0.05% 系推算 | **已回写**：§0 K5、§3.1 S5 行、§3.2 K5、§3.3-3、U-A01b-6 均加“系推算”标注 |
| P3-1 | C-A01b-10 “22 处调用点”实为 22 次 grep 命中（含 data_v3 定义与 docstring 示例），实际调用 20 处 / 11 文件 | **已回写**：C-A01b-10 与全文“22 处”改“20 处”，补命中口径 |
| P3-2 | C-A01b-13/§2.6“首日扣费”实为首个再平衡日（rebalance_freq=1 时 i=1；i=0 在 run() 中 continue 不调仓）；−10,000 推演本身成立 | **已回写**：全局改“首个再平衡日扣费” |
| P3-3 | §2 标题“C-A01b-1..22”与实际 29 条不符 | **已回写**：标题改 1..29 |
| P3-4 | 影响面遗漏 `tests/test_validation_declaration.py L59` 的 `len(known_limitations) == 5` 精确断言——A-01b 若同步 KNOWN_LIMITATIONS 会红 | **已回写**：§7 文档行补列该断言（关联 O-A01b-7） |
| P3-5 | C-A01b-22 “28 条断言”为 verify_p015.py 运行时动态计数，静态不可核 | **已回写**：C-A01b-22 加注“运行时计数，Step 9 复跑确认” |

### 13.4 复审边界（诚实声明）

- 本次复审为 E3 静态取证 + 标识符解析，**未执行任何仓内测试**；G5 数值一致性、H-A01b-1..3、“28 断言”读数留待 Step 9 F5/E1。
- S1-S8 留存独立读数；S9 未逐页读取（按任务范围仅核标注诚实性）。
- §8.3 中 Step 1 session 的 english-search HTTP 522 历史读数无法事后复核，仅确认自洽且不影响结论（复审 WebFetch 全部直连成功）。
