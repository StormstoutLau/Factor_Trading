# RESEARCH — A-01a V3 筛选语义修正（方向选股 + 结果限制标记）Step 1 调研

> **批次**：A-01a（A-01 子项；P1，条件性）
> **日期**：2026-12-04
> **状态**：Step 1 调研完成；**Step 2 异构复审 PASS-WITH-COMMENTS**（§13）；**Step 3 DESIGN + Step 4 复审 PASS-WITH-COMMENTS**（[DESIGN_a_01a](DESIGN_a_01a_v3_screening_semantics.md) §20）；**Step 5 IMPL + Step 6 复审 PASS-WITH-COMMENTS**（[IMPL_a_01a](IMPL_a_01a_v3_screening_semantics.md) §16）；**Step 7 CHECKLIST 已落盘**（[CHECKLIST_a_01a](CHECKLIST_a_01a_v3_screening_semantics.md)）；**Step 8 一致性 PASS-WITH-COMMENTS**（主审自查 RULE-4，0 P1/0 P2/3 P3，见 [CHECKLIST_a_01a §15](CHECKLIST_a_01a_v3_screening_semantics.md)）；**Step 9 TDD 已完成**（先红后绿，门禁全绿）；**Step 10 验收通过**（88/88，CI run 47321054216 四 job 全绿，见 [CHECKLIST_a_01a §14](CHECKLIST_a_01a_v3_screening_semantics.md)）
> **触发**：用户「启动 A-01a 遵守 spec workflow 规范 先执行 step1 调研」
> **上游**：[REVIEW_framework_audit_final §3.1](REVIEW_framework_audit_final_2026-12-04.md)；[PROGRESS §1.4.1 A-01](PROGRESS.md)；[BACKTEST_CALIBER_MAPPING §2.1](BACKTEST_CALIBER_MAPPING.md)
> **基线**：代码事实绑定审计基线 `916825a`；文档基线 `8868aa9`（仅新增三份评审文档与 PROGRESS 立项，未改代码）。本 session 工作区未受信任，**未执行仓内脚本**；E2 复现留到 Step 9 红测试。

---

## 0. 结论摘要

A-01a 的目标不是把 V3 改成完整回测引擎，而是收敛两件事：

1. **方向语义**：V3 是 long-only 筛选器，但 `_rebalance_kernel` 在 `n_stocks > top_n` 时按 `abs(signal)` 选股，会把**负信号**股票等权买入；`n_stocks <= top_n` 分支却用 `signal > 0`。同一引擎两条分支方向语义不一致。
2. **结果可解释性**：`_generate_results` 只返回收益/指标，不携带 `purpose`、`unsupported_features` 与五项限制标记；调用方只看结果字典时，无法知道“同日收盘成交 / 无整手 / 单一费率 / 现金可穿负 / 掩码可能全 True”。

关键结论（置信度见 §3.2）：

- **K1（高）**：`abs` 分支会选中负信号并给正仓位；这是代码直证，不依赖运行。
- **K2（高）**：V3 用同一索引日的 `signal[i]` 与 `close[i]` 成交；默认动量信号本身又由 `close[i]` 计算，属于 decision-time 不一致。外部 T1 预印本 S1 明确把 `EXEC_CLOSE`（收盘信号 + 同日收盘成交）列为协议违规；但其实证显示该违规在多数设定下**膨胀较弱**，因此 A-01a 应把它定位为“不可执行/不可解释的口径”，而不是“必然高估收益”。
- **K3（高）**：结果层没有能力/限制免责声明（只有 `metrics_method` 指标口径）；`core/validation.py` 的 `KNOWN_LIMITATIONS` 已写了 V3 限制，但 V3 结果不引用它。
- **K4（高）**：`abs_signal >= threshold` 在并列时**超选**，可能持有超过 `top_n` 只股票；现有随机测试没有确定性并列用例。
- **K5（高）**：`DataLoaderV3` 不传掩码时 `mask_data` 为空，`_rebalance_vectorized` 缺省全 True；停牌/涨跌停/ST 不会被过滤。
- **K6（中/低）**：方向错误对收益的**经济方向**不可先验判定；它使结果“不可解释”，不保证高估或低估。具体偏差需 Step 9 的定向夹具与（可选）回测对照。

**范围裁决（建议，Step 3 冻结）**：

- 纳入 A-01a：`abs` 分支改为 long-only 方向选股；先补“负信号不得买入”红测试；结果增加 `limitations` 块（5 项限制标记 + `purpose` + `unsupported_features` + `schema_version`，另加 `signal_timing` / `selection_rule` 便于审计）；同步更新 `BACKTEST_CALIBER_MAPPING`。
- 拆出 A-01b：同日收盘是否自动 lag、掩码缺失是否拒绝运行、`new_cash` 负值/现金守卫、目标仓位语义、整手/成本模型。
- 登记待裁决：并列超选是否在 A-01a 同批修正（建议同批，因同一代码块且可加确定性测试）。

---

## 1. 问题陈述

### 1.1 背景

[core/engine_v3_vector.py](../core/engine_v3_vector.py) 的 `VectorBacktestEngine` 在模块文档中定位为“快速因子预筛选工具 (Fast Factor Screening)”，并在 `purpose` / `unsupported_features` 中声明不具备 `execution_policy`、`pending_orders`、`risk_manager`、`universe_filter`、`signal_translator`、`multi_asset` 能力（L211-220）。`core/factory.py` 的 `create_default_engine` 返回 `BacktestEngineV2`，V3 不是默认引擎（L275-290）。

因此 A-01 的 P1 是**条件性**的：当 V3 结果被当作“可执行的绩效结论”使用时，语义缺陷才构成阻断；当它只被当作“因子方向粗筛”时，影响较小。但当前结果层没有把这一条件写进产物，调用方无法区分两种使用方式。

### 1.2 A-01a 边界

| 纳入 | 不纳入（拆 A-01b 或另立） |
|---|---|
| `abs` 选股分支改为 long-only 方向选股 | 信号自动 lag / T+1 开盘成交 |
| “负信号不得买入”方向断言（先红后绿） | 掩码缺失拒绝运行（会破坏现有大量无掩码调用） |
| 结果 `limitations` 块 + 5 项限制标记 | 整手约束、佣金下限/印花税/滑点模型 |
| `purpose` / `unsupported_features` 进入结果 | `new_cash` 负值/现金守卫/融资成本 |
| 同步更新口径表与模块文档 | 并列超选的最终语义（建议同批，待 Step 3 裁决） |
| 方向修正的回归测试 | 卖出无持仓校验（A-23，独立） |

### 1.3 为什么仍是 P1（条件性）

1. V3 的 `abs` 分支不是“少选”或“排序偏差”，而是**把反向腿买成正向腿**；对 long-only 因子筛选，结果符号可能反转。
2. V3 的结果字典是下游 `tools/benchmark.py`、`scripts/external_benchmark/export_case.py`、测试与报告的直接输入；没有免责声明时，筛选结果容易被当成可执行绩效。
3. 现有测试执行了 `abs` 分支，却没有任何方向断言；修复前没有回归保护，若只改代码不补测试，修复后仍没有。这使缺陷更隐蔽，而不是更轻。

### 1.4 术语

- **方向选股**：只买 `signal > 0` 的标的；负信号表示不买/低配，而不是“绝对值大就买”。
- **同日收盘成交**：在索引日 `i` 用 `signal[i]` 决策并以 `close[i]` 成交；若 `signal[i]` 本身由 `close[i]` 计算，则决策信息在成交时点尚不可得。
- **限制标记**：写入结果字典的机器可读字段，声明本次运行的成交时点、费用模型、整手、现金守卫、掩码状态。

---

## 2. 代码事实（C1-C20）

> 证据级别：E3 静态读码；行号绑定 `916825a`。`8868aa9` 仅新增 docs/PROGRESS，核心代码未改。

| ID | 事实 | 证据 |
|---|---|---|
| C1 | V3 自述定位为快速因子预筛选；`purpose` 与 6 项 `unsupported_features` 是类属性，不是结果字段 | [engine_v3_vector.py L196-220](../core/engine_v3_vector.py#L196-L220) |
| C2 | `_rebalance_kernel` 两条分支方向语义不一致：`n_stocks <= top_n` 用 `signal_clean > 0`；否则用 `abs_signal >= threshold` | [engine_v3_vector.py L108-121](../core/engine_v3_vector.py#L108-L121) |
| C3 | 目标仓位只写正值（`target_value_per_stock / prices[i]`），V3 又在 `__init__` 明确拒绝 `allow_negative_stock_positions`；因此 `abs` 分支选中的负信号会被当作正仓位买入 | [engine_v3_vector.py L127-135](../core/engine_v3_vector.py#L127-L135)、[L230-244](../core/engine_v3_vector.py#L230-L244) |
| C4 | `_rebalance_vectorized` 取同一 `date_idx` 的 `signal` 与 `close`；`_rebalance_kernel` 用该 `prices` 成交 | [engine_v3_vector.py L377-407](../core/engine_v3_vector.py#L377-L407) |
| C5 | 无因子时默认信号是 `close[i]/close[i-1]-1`（`factor[0]=0`）；该信号使用 `close[i]`，而成交也用 `close[i]` | [engine_v3_vector.py L282-302](../core/engine_v3_vector.py#L282-L302) |
| C6 | 目标仓位是连续股数，无 100 股整手 `floor` | [engine_v3_vector.py L127-135](../core/engine_v3_vector.py#L127-L135) |
| C7 | 费用为单一 `cost_rate` 对称计费；`new_cash = cash - Σ(trade×price) - costs`，无现金下限/融资成本 | [engine_v3_vector.py L142-151](../core/engine_v3_vector.py#L142-L151) |
| C8 | `buyable` / `sellable` 掩码缺省全 True；`DataLoaderV3` 只在显式传入时写入 `mask_data` | [engine_v3_vector.py L380-388](../core/engine_v3_vector.py#L380-L388)、[data_v3.py L117-120](../core/data_v3.py#L117-L120) |
| C9 | `_generate_results` 只返回 `portfolio_value` / `returns` / 6 项指标 / `metrics_method` / `final_value` / `initial_value`；**不含** `purpose`、`unsupported_features` 或任何限制标记 | [engine_v3_vector.py L412-440](../core/engine_v3_vector.py#L412-L440) |
| C10 | `core/validation.py` 已有 `KNOWN_LIMITATIONS`，其中明确写“V3 为筛选器定位：同日收盘成交、无风控/待执行队列”；但当前仅 `engine_v2.py` 调用 `build_validation_declaration` 写入 `additional_info`，V3 结果不引用 | [validation.py L21-27](../core/validation.py#L21-L27)、[L66-69](../core/validation.py#L66-L69) |
| C11 | `create_default_engine` 返回 `BacktestEngineV2`；V3 非默认引擎 | [factory.py L275-290](../core/factory.py#L275-L290) |
| C12 | `tests/test_engine_v3.py` 用 100 股 / `top_n=10`（L24-58）与 500 股 / `top_n=50`（L169-208）执行 `abs` 分支；断言只覆盖结果键、`portfolio_value > 0`、`positions >= 0`、性能，**无方向断言** | [test_engine_v3.py L69-127](../tests/test_engine_v3.py#L69-L127)、[L169-208](../tests/test_engine_v3.py#L169-L208) |
| C13 | `tests/test_numba_jit_performance.py` 直接调用 `_rebalance_kernel`，`signal = np.random.randn(n_stocks)` 含负值；断言只有形状、不可买过滤、不可卖清零、`sum(new_positions > 0) <= top_n`，**无“负信号不得买入”断言** | [test_numba_jit_performance.py L72-109](../tests/test_numba_jit_performance.py#L72-L109)、[L127](../tests/test_numba_jit_performance.py#L127) |
| C14 | golden G4/G5 的 `_run_v3` 使用 `top_n=n_codes`，只触发 `n_stocks <= top_n` 的 `signal > 0` 分支；`abs` 分支无 golden 覆盖 | [_golden_cases.py L152-195](../tests/_golden_cases.py#L152-L195)、[L286-294](../tests/_golden_cases.py#L286-L294) |
| C15 | 内部口径表已披露 V3：同日收盘、无 0.985 缓冲、无整手、并列 `>=` 超选、单一费率、掩码缺省全 True、输出仅 6 项指标 | [BACKTEST_CALIBER_MAPPING L28-40](BACKTEST_CALIBER_MAPPING.md) |
| C16 | `test_metrics_single_source.py` 对 `metrics_method` 做**精确键集**断言；新增结果字段不能改动该键集 | [test_metrics_single_source.py L97-119](../tests/test_metrics_single_source.py#L97-L119) |
| C17 | `test_cross_engine_equivalence.py` 用 2 只股票 / `top_n=2`，走 `n_stocks <= top_n` 分支；方向修正不影响该等价测试 | [test_cross_engine_equivalence.py L75-94](../tests/test_cross_engine_equivalence.py#L75-L94)、[L114-129](../tests/test_cross_engine_equivalence.py#L114-L129) |
| C18 | `test_v3_engine_integration.py` 用随机因子断言 `n_held <= top_n`；无确定性并列用例，无法捕获 `>=` 超选 | [test_v3_engine_integration.py L124-129](../tests/test_v3_engine_integration.py#L124-L129) |
| C19 | 口径表的代码行号锚点已漂移：表中写 `engine_v3_vector.py:315-317` / `:366`，当前对应 `L378-391` / `L397-407`；A-01a 同提交必须更新，否则口径表与代码再次脱节 | [BACKTEST_CALIBER_MAPPING L31-37](BACKTEST_CALIBER_MAPPING.md)、[engine_v3_vector.py L378-407](../core/engine_v3_vector.py#L378-L407) |
| C20 | 现有定位测试只检查 `purpose` / `unsupported_features` **属性存在**，不检查结果字典是否携带这些声明 | [test_p2_v3_alignment.py L41-74](../tests/test_p2_v3_alignment.py#L41-L74)、[L125-141](../tests/test_p2_v3_alignment.py#L125-L141) |

### 2.1 手工推演（E3，非 E2）

**负信号被买入**：

```
n_stocks=4, top_n=2
signal      = [ 2.0, -3.0, 1.0, 0.5]
abs_signal  = [ 2.0,  3.0, 1.0, 0.5]
threshold   = 2.0（第 2 大绝对值）
selected    = abs_signal >= 2.0 -> [True, True, False, False]
```

索引 1 的信号为 `-3.0`，仍被选中；`target_positions[1] = last_pv/2 / price[1] > 0`。这就是“负信号被等权买入”的最小反例。

**并列超选**：

```
n_stocks=4, top_n=2
signal     = [1.0, 1.0, 1.0, 1.0]
threshold  = 1.0
selected   = abs_signal >= 1.0 -> [True, True, True, True]
n_selected = 4 > top_n=2
```

该反例当前不会被 `test_numba_jit_performance.py` 的随机连续信号命中；需要确定性夹具。

> **E2 边界**：上述推演是 E3，不是运行时证据。A-01a 的 Step 9 必须先把这两个反例写成会失败的红测试（F5 红读数），再改代码（绿读数）。本 session 因工作区未受信任，未执行 `pytest`。

---

## 3. 外部证据（S1-S5）

### 3.1 来源表（F1 / F2 / F4）

> 外部引用 5 条，按规范建表。验证方式均为标识符解析通道（Crossref / arXiv API / 原文 HTML），不以模型记忆替代。

| ID | 引用 | ID / URL | Layer | 发布日 | 版本 / 卷期 | 读取日 | 验证方式 | 状态 |
|---|---|---|---|---|---|---|---|---|
| **S1** | Zhang, Li, Peng, Chen, *When Alpha Disappears: A One-Switch Benchmark for Decision-Time Leakage in Financial Backtests* | arXiv:2605.23959v1；<https://arxiv.org/abs/2605.23959v1> | **T1 一手（预印本，未同行评审）** | 2026-05-12 | v1 | 2026-12-04 | arXiv API 命中 + HTML 原文核对（§1 贡献、§3.2 决策时点参考） | **已验证** |
| **S2** | Arnott, Harvey, Markowitz, *A Backtesting Protocol in the Era of Machine Learning* | SSRN DOI:10.2139/ssrn.3275654；期刊版 DOI:10.3905/jfds.2019.1.064 | **T1 一手（工作论文 + 期刊版）** | 2018-01-01（SSRN）/ 2019-01-23（期刊版） | SSRN working paper；*Journal of Financial Data Science* 1(1):64-74 | 2026-12-04 | Crossref DOI 直查命中（SSRN 版标题/作者/年份一致）；期刊版经 Crossref 标题检索命中（**Step 2 复审补核**） | **两版元数据均已验证；本文只引 SSRN 版，期刊版正文未比对** |
| **S3** | Jegadeesh, Titman, *Returns to Buying Winners and Selling Losers: Implications for Stock Market Efficiency* | DOI:10.1111/j.1540-6261.1993.tb04702.x | **T1 一手（期刊）** | 1993-03-01 | *Journal of Finance* 48(1):65-91 | 2026-12-04 | Crossref DOI 直查命中（标题/作者/年份/卷期一致） | **已验证** |
| **S4** | Asness, Moskowitz, Pedersen, *Value and Momentum Everywhere* | DOI:10.1111/jofi.12021 | **T1 一手（期刊）** | 2013-05-20 | *Journal of Finance* 68(3):929-985 | 2026-12-04 | Crossref DOI 直查命中（标题/作者/年份/卷期一致） | **已验证** |
| **S5** | Bailey, Borwein, López de Prado, Zhu, *Pseudo-Mathematics and Financial Charlatanism: The Effects of Backtest Overfitting on Out-of-Sample Performance* | DOI:10.1090/noti1105 | **T1 一手（期刊）** | 2014-05-01 | *Notices of the AMS* 61(5):458 | 2026-12-04 | Crossref DOI 直查命中（Step 1）；Step 2 复审直查返回空、标题检索命中（元数据一致）——双通道读数均已记录 | **已验证** |

**内部 T1 来源**（仓内文件，按 F2 用 commit + 行号替代版本号）：

| ID | 文件 | 版本 | 读取日 | 用途 |
|---|---|---|---|---|
| **C-series** | `core/engine_v3_vector.py`、`core/data_v3.py`、`core/factory.py`、`core/validation.py`、`tests/*`、`docs/BACKTEST_CALIBER_MAPPING.md` | commit `916825a` + 本文行号 | 2026-12-04 | 代码事实与测试覆盖 |

### 3.2 关键结论 × 来源映射

| 结论 | 内部 T1 | 外部 T1 | 置信度 | 说明 |
|---|---|---|---|---|
| K1 负信号被买入 | C2/C3 + 手工推演 | S3（方向组合：买赢家/卖输家）；S4（价值/动量多空组合） | **高** | 外部文献证明“信号符号有经济含义”；“long-only 不得买负信号”是主审由 V3 能力边界（C3）推导的 E3 结论，不是文献直接引文 |
| K2 同日收盘是 decision-time 不一致 | C4/C5 + C15 | **S1**（EXEC_CLOSE；clean reference 为 t+1 open） | **高** | S1 直接支持“收盘信号 + 同日收盘成交 = 协议违规”；S1 同时发现该违规在多数设定下膨胀较弱，故只声称“不可执行/不可解释”，不声称“必然高估” |
| K3 结果缺少免责声明 | C9/C10/C20 | S2（回测协议/透明性）；S5（回测过拟合需谨慎解释） | **高** | S2 具体条款未逐字回原文，仅作方法学背景；核心证据是 C9/C10 的代码事实 |
| K4 并列超选 | C2/C18 + 手工推演 | — | **高** | 纯内部不变量；`n_held <= top_n` 的现有测试在连续随机信号下无法捕获 |
| K5 掩码缺省全 True | C8/C15 | — | **高** | 纯内部代码事实；与 `unsupported_features` 声明的 `universe_filter` 缺失一致 |
| K6 经济偏差方向 | C2/C3/C7 | S1（膨胀 selective，同日收盘弱） | **中/低** | 不能先验判定高估/低估；需 Step 9 夹具或真实数据对照 |

> **双源口径**：K1/K2 为“仓内代码 + 外部 T1”；K3 为“三个仓内独立文件 + 外部方法学背景”；K4/K5 为“代码 + 测试/口径表”两个仓内独立来源；K6 为“代码 + 外部 T1 的反证边界”。外部背景不计入阻断性双源。

**S1 原文摘录**（2026-05-12，v1）：

> §3.2：“At the end of day t, features may use only information available by the close of day t. ... the portfolio is entered at the open of day t+1 ...”
>
> §1：“signals constructed using day-t information can be paired with infeasible same-day execution assumptions.”
>
> Abstract：“... same-day-close execution are weak in most settings.”

### 3.3 外部证据的边界与反证

1. **S1 是预印本**（2026-05-12，v1），未同行评审；其“同日收盘膨胀较弱”的实证结论应按 T1 预印本使用，不能当成定论。A-01a 只借它的**定义与协议分类**，不借它的效应量。
2. **S1 的 clean reference 是 t+1 开盘**，比 V3 的同日收盘更严格；这支持把 V3 定位为“筛选近似”，而不是“可执行回测”。
3. **S3/S4 不是“负信号不得买入”的直接引文**。它们证明横截面因子组合通常按信号方向构造多空腿；V3 是 long-only，因此不能把空腿买成多腿。这个映射是主审推论，已在 K1 标为 E3。
4. **S2 的期刊版（Step 2 复审修正）**。Step 1 的标题检索返回空读数在 Step 2 复审中不可复现：同一通道命中期刊版 DOI `10.3905/jfds.2019.1.064`（*Journal of Financial Data Science* 1(1):64-74, 2019-01-23）。两版元数据均已验证；本文维持**只引 SSRN 版**的决策，但检索事实已如实更正，期刊版与 SSRN 版的正文差异未比对。
5. **S5 讨论的是回测过拟合**，不是同日成交；它只支持“结果需要谨慎解释/披露”，不直接支持 A-01a 的成交语义。
6. **T3 线索**：`WebSearch` 命中的两篇解释页（`agenticks.ca`、`alphastrategicgrowth.com`）也把“收盘信号 + 同日收盘成交”列为 look-ahead；仅作发现线索，**未计入 T1 双源**。

---

## 4. 缺口清单（G-A01a-1..9）

| ID | 缺口 | 影响 | 严重度 | 证据 |
|---|---|---|---|---|
| **G-A01a-1** | `abs` 选股分支把负信号买成正仓位 | 因子方向被反转/混合，结果符号不可解释 | **P1（本批主目标）** | C2/C3 + §2.1 |
| **G-A01a-2** | 无“负信号不得买入”方向断言；`abs` 分支有单测执行但无方向断言，golden 未覆盖 | 缺陷不被任何测试捕获；修复后无回归保护 | **P1（先红后绿）** | C12/C13/C14 |
| **G-A01a-3** | 结果不携带 `purpose` / `unsupported_features` / 同日收盘声明 | 调用方可能把筛选结果当可执行绩效 | **P1/P2** | C1/C9/C10/C20 |
| **G-A01a-4** | 无整手、单一费率、现金可穿负、掩码状态的机器可读标记 | 下游无法自动识别能力边界 | **P2** | C6/C7/C8/C9 |
| **G-A01a-5** | 掩码缺省全 True，无“缺失掩码”策略 | 停牌/涨跌停/ST 可能被买入；结果不可交易 | **P2（拆 A-01b 裁决）** | C8/C15 |
| **G-A01a-6** | `abs_signal >= threshold` 并列超选，可能超过 `top_n` | 违反 `top_n` 上限；仓位权重被稀释 | **P2（建议同批）** | C2/C18 + §2.1 |
| **G-A01a-7** | `new_cash` 可为负，无现金守卫/融资成本 | 隐含杠杆，收益可能被高估 | **P2（拆 A-01b）** | C7 |
| **G-A01a-8** | 无信号 lag / T+1 执行策略；信号与成交同索引日 | 不可执行的成交假设；与 V2 不可直接比较 | **P2（拆 A-01b）** | C4/C5/C15 |
| **G-A01a-9** | 口径表行号锚点漂移；结果 schema 未版本化 | 文档与代码脱节；下游严格键集消费者可能受新增字段影响 | **P3** | C15/C19/C16 |

---

## 5. 候选方案（M-A..M-D）

| 方案 | 做法 | 优点 | 代价 / 致命问题 | 结论 |
|---|---|---|---|---|
| **M-A 方向修正 + 结果限制块（推荐）** | 两条分支统一为 `signal > 0`；`n_stocks > top_n` 时在正信号中按信号降序取 `top_n`（确定性 tie-break）；结果增加 `limitations` 块；同步口径表与测试 | 最小语义修正；保留 long-only；不触碰 `metrics_method`；golden G4/G5 不重录；可直接加红测试 | 使用旧 `abs` 行为的调用方结果会变；需 release note；不修复同日收盘/杠杆/掩码 | **推荐给 Step 3** |
| **M-A2 可配置 `selection_mode`** | 默认 `long_only`，显式 `absolute` 保留旧行为并写限制标记 | 向后兼容 | 新增配置面；`absolute` 仍会买负信号，容易被误用；需要额外文档与测试 | 否决（A-01a 不需要） |
| **M-B 只加限制标记，不改选股** | 结果写 5 项标记，`abs` 保持 | 零行为变化 | 方向缺陷仍在；与 A-01 的“选股按方向”验收不符 | 否决（不满足主目标） |
| **M-C 完整语义重写** | T+1 开盘、整手、佣金/印花税/滑点、现金守卫、掩码必填 | 一步到位 | 高风险；需 golden/等价测试重录；会改变 V3 与 V2 的口径映射；超出 A-01a | 否决（拆 A-01b/后续批） |
| **M-D 增加 long-short 模式** | 允许负仓位，按信号方向做多空 | 保留 `abs` 的经济含义 | V3 明确拒绝负持仓；无保证金/风控/期货会计；大范围新面 | 否决（超出筛选器定位） |

**推荐理由**：A-01a 是 P1 修复，但修复面应尽可能小。M-A 只改“选股方向”这一条语义和结果声明，不动成交时点、费用、整手、掩码策略；这些都能用限制标记诚实披露，留给 A-01b 逐项裁决。

---

## 6. 关键裁决项（U-A01a-1..8）

| ID | 问题 | 建议 | 依据 |
|---|---|---|---|
| **U-A01a-1** | `abs` 分支替换语义 | 统一为 `signal_clean > 0`；`n_stocks > top_n` 时在正信号中取 `top_n`；不再用 `abs` 选股 | C2/C3；S3/S4 |
| **U-A01a-2** | 并列处理 | 取**恰好** `top_n`（或正信号不足时取全部正信号）；用 `(signal desc, stock index asc)` 确定性 tie-break；加并列夹具 | C2/C18 + §2.1 |
| **U-A01a-3** | 结果限制块 schema | 嵌套 `limitations`：`schema_version="1.0"`、`purpose`、`unsupported_features`、`execution_timing="same_close"`、`signal_timing="same_close"`、`cost_model="flat_rate"`、`lot_rounding=False`、`cash_guard=False`、`masks_applied=False`、`selection_rule="long_only_top_n"`（**Step 8 注**：最终冻结值以 [DESIGN_a_01a §5 D5](DESIGN_a_01a_v3_screening_semantics.md) 为准——`selection_rule="long_only_signal_desc_top_n"`、新增 `tie_break`、`masks_applied` 为 dict） | C1/C9；审计 A-01 的 5 项标记 |
| **U-A01a-4** | 掩码缺失策略 | A-01a 只写 `masks_applied` 标记；**不**强制拒绝运行；“缺失拒绝运行”拆 A-01b，因会破坏现有无掩码测试/调用 | C8/C12/C13/C17 |
| **U-A01a-5** | 是否自动 lag 信号 | A-01a 不自动 lag；只写 `signal_timing="same_close"`；自动 lag/T+1 拆 A-01b | C4/C5；S1 |
| **U-A01a-6** | `buyable` 过滤后是否补位 | 保持现状：先选 `top_n`，再 `& buyable`；不补位；`n_selected < top_n` 时如实持有更少 | C2；避免引入新排序语义 |
| **U-A01a-7** | 兼容性与 golden | 新增结果键为 additive；不改 `metrics_method` 键集；golden G4/G5 不重录；cross-engine 5 例不变；同提交更新 `BACKTEST_CALIBER_MAPPING` | C14/C16/C17/C19 |
| **U-A01a-8** | 红测试设计 | 先在 `_rebalance_kernel` 层写 `signal=[2,-3,1,0.5], top_n=2` → 断言索引 1 仓位为 0（当前会失败）；再在引擎层写 4 股 / `top_n=2` / `rebalance_freq=1` → 断言负信号列全 0；并列夹具 `[1,1,1,1], top_n=2` → 断言恰好 2 只 | C2/C12/C13/C18；F5 红→绿 |

### 6.1 假设区（H-A01a-1..4）

| ID | 假设 | 状态 | 验证 / 下游处置 |
|---|---|---|---|
| **H-A01a-1** | V3 的 long-only 语义是 `signal > 0`，不是“绝对信号强度” | **[待定]**（需 Step 3 裁决） | C2/C3；若原意是 abs 筛选，则 M-A 不成立，需在 Step 3 重新裁决（M-D 或 M-A2） |
| **H-A01a-2** | `top_n` 是持仓上限，`buyable` 过滤后不补位 | **[待定]** | C2；U-A01a-6；若要求补位，需新增排序语义与测试 |
| **H-A01a-3** | 仓内结果消费者允许 additive 键 | **[待定]** | C16/C17；Step 3 逐一检查 `tools/` / `scripts/` / `tests/` 的严格键集断言 |
| **H-A01a-4** | 无外部用户依赖旧 `abs` 行为 | **[待定]** | 无法仓内验证；发布说明需标注行为变更 |

> **Step 3 处置**（2026-12-04）：H-A01a-1/2/3 已由 [DESIGN_a_01a §2.3](DESIGN_a_01a_v3_screening_semantics.md) 转 A（D1/D3/§13.2 消费者核对）；H-A01a-4 转 B（接受风险，CHANGELOG 标注行为变更）。

---

## 7. 影响面与兼容性

| 面 | 影响 | 保护 / 验证 |
|---|---|---|
| `_rebalance_kernel` 行为 | 仅在 `n_stocks > top_n` 且存在负信号时改变选股；非 `abs` 分支不变 | 方向红测试 + 现有 `test_numba_jit_performance.py` 复跑 |
| 引擎结果 | `limitations` 为新增键；原有指标键不变 | `test_metrics_single_source.py` 精确键集不受影响（C16） |
| golden | G4/G5 用 `top_n=n_codes`，不触发 `abs` 分支；**零重录** | `_golden_cases.py`（C14） |
| 跨引擎等价 | 2 股 / `top_n=2` 走非 `abs` 分支；5 例不变 | `test_cross_engine_equivalence.py`（C17） |
| `tools/benchmark.py` | 只读 `total_return` / `sharpe_ratio` / `max_drawdown` / `final_value`；新增键不影响 | [tools/benchmark.py L86-91](../tools/benchmark.py#L86-L91) |
| `scripts/external_benchmark/export_case.py` | 读取 `positions` / `_cash` / `portfolio_value`；新增键不影响 | [export_case.py L52-68](../scripts/external_benchmark/export_case.py#L52-L68) |
| 文档 | `BACKTEST_CALIBER_MAPPING` 的选股/成交/费用/掩码行需同提交更新；行号锚点修正 | C15/C19 |
| 依赖 | 零新增依赖；仅 numpy/numba | C1/C6 |

---

## 8. 门禁与证据边界

### 8.1 本 session 的证据等级

- 代码事实：**E3**（静态读码，绑定 `916825a`）。
- 外部来源：**T1**（S1-S5；S1 为预印本，S2 仅 SSRN 版）。
- 运行时复现：**未执行**（工作区未受信任，禁止执行仓内脚本）；**E2 留到 Step 9**。
- 本文不把任何“手工推演”写成 E2 或 E1。

### 8.2 最近一次已记录门禁基线（非本 session 复跑）

来自 [PROGRESS §3.119](PROGRESS.md)（P-060b，2026-12-02）：

| 门禁 | 读数 |
|---|---|
| pytest collect | 1690 |
| 全量 | 1689 passed + 1 skipped（`MPLBACKEND=Agg`） |
| `-k p060b` | 38 |
| golden | 22 |
| `-k p059` | 63 |
| mypy（CI 同口径） | 167 files, 0 errors |
| black | 348 |
| lint-imports | 3 kept / 0 broken |
| `uv lock --check` | exit 0（139 packages） |

> 此后仅新增 docs（三份评审 + PROGRESS 立项，`8868aa9`），未改代码；但**本 session 未复跑**，上表只作 Step 9 的对照基线，不作 Step 1 的 E1 结论。

### 8.3 检索降级链（F3）

| 目标通道 | 失败读数 | 实际通道 | 读到的事实 / 未取证 |
|---|---|---|---|
| `mcp_paper-search_search_semantic` | 返回 `[]` | `mcp_paper-search_search_crossref` | Jegadeesh 1993 / Asness 2013 / Bailey 2014 / Arnott SSRN 版元数据命中 |
| `mcp_english-search_search_web` | HTTP 522 | `WebSearch` | 取得“同日收盘信号 + 同日收盘成交”检索线索；随后回 arXiv 原文核对 |
| `mcp_paper-search_search_arxiv`（关键词 “look-ahead bias backtesting trading strategy”） | 返回无关的 Venus 论文（元数据错配） | `mcp_paper-search_search_arxiv`（精确标题）+ `WebFetch` arXiv HTML | S1 元数据与 §1/§3.2 原文命中 |
| `mcp_paper-search_search_crossref`（“A Backtesting Protocol in the Era of Machine Learning”） | Step 1 读数返回 `[]`；**Step 2 复审同通道命中（含期刊版），Step 1 读数不可复现** | `mcp_paper-search_get_crossref_paper_by_doi`（10.2139/ssrn.3275654）+ Crossref 标题检索 | SSRN 版命中；期刊版 10.3905/jfds.2019.1.064 **已解析**（Step 2 补核） |

### 8.4 F5 先失败记录

Step 1 无代码/fixture 改动，F5 = **N/A**。Step 9 必须补两读数：

- **红**：新增方向测试在未改代码时失败（负信号索引 1 仓位 > 0；并列夹具持有 4 > 2）。
- **绿**：改代码后同一测试通过；现有 V3 测试、golden、cross-engine 全绿。

---

## 9. 观测项（不纳入 A-01a）

| ID | 观察 | 为什么不纳入 | 建议 |
|---|---|---|---|
| **O-A01a-1** | `sellable_mask=False` 的旧持仓被强制清零；命名是“可卖出”，行为却像“必须卖出” | 修复会改变掩码语义与现有测试（`test_numba_jit_performance.py` L103-105 锁定该行为），超出 A-01a | 登记新审计项（建议 A-24）单独裁决 |
| **O-A01a-2** | `n_selected` 计入价格无效（`prices <= 0`）或随后被 `sellable` 清零的标的，目标权重被按 `n_selected` 分摊，可能留下现金/低配 | 与 O-A01a-1 同源；修它需要重定义目标仓位语义 | 与 O-A01a-1 合批 |
| **O-A01a-3** | `np.nan_to_num(signal, nan=0.0)` 未显式处理 `±inf`；NumPy 默认把 inf 替换为极大有限值，可能被 `abs` 选中并产生极端交易成本 | 属输入边界，不是 A-01a 主路径 | 在 A-01b 或数据校验批处理 |
| **O-A01a-4** | `abs` 选股可能是原作者有意的“极端信号筛选”，但与 long-only/负持仓拒绝冲突 | 需要作者意图与用户裁决；A-01a 只能按现有能力边界修正 | Step 2/3 明确记录“拒绝保留 abs”的理由 |

---

## 10. Step 2 复审输入

Step 2 由**独立 agent**执行，不复用本文结论；建议逐条核对：

1. **C1-C20**：行号是否与 `916825a` 一致；C2/C3/C4/C5 是否足以支持 K1/K2；C12-C14 是否确实“执行分支但无方向断言”。
2. **S1-S5**：逐条重新解析 DOI/arXiv ID；S1 是否确为 v1 且 §3.2 确写 t+1 open；S2 是否只有 SSRN 版；S3/S4/S5 的卷期是否一致。
3. **K1-K6**：是否把 E3 推论误写成文献直接结论；K2 是否过度声称“高估”；K6 是否被写成确定方向。
4. **G/M/U**：A-01a 与 A-01b 的切分是否合理；U-A01a-2（并列）是否应留在 A-01a；U-A01a-4（掩码拒绝）是否应提前。
5. **范围**：是否把 O-A01a-1（sellable 语义）误纳入 A-01a；是否遗漏结果 schema 的下游严格消费者。
6. **规范**：F1-F4 是否齐备；是否有未验证却标“已验证”的行；降级链是否如实。

**Step 2 门禁（进入 Step 3 前）**——以下 5 项已于 2026-12-04 独立复审后勾选（证据见 §13）：

- [x] FALSIFIED 断言已改写并记入修订记录（复审 **0 项 FALSIFIED**；P2-1 为检索读数修正而非断言证伪，已回写 §3.1/§3.3/§8.3 并记入 §13.3）
- [x] CONFLICT / STEP_GAP_OPEN 已仲裁（**无 CONFLICT / STEP_GAP_OPEN**；P2-1 属「Step 1 历史读数不可复现」的事实修正）
- [x] 阻断性断言双源满足（K1/K2/K3 各 ≥2 源且含 ≥1 T1；复审确认双源口径注释成立）
- [x] 假设区条目已转 A/B 或以 `[待定]` 显式携带进 DESIGN（H-A01a-1..4 全部 `[待定]`，随 §6.1 进入 Step 3 裁决）
- [x] 所有外部 ID 可解析；不可解析项标“未验证”，无未验证却标“已验证/通过”的行（S1-S5 五个 ID 全部可解析；S2 期刊版经 Step 2 补核）

---

## 11. 下一步

1. ~~Step 2~~：**已完成**（2026-12-04，独立 agent，PASS-WITH-COMMENTS，见 §13）。
2. ~~Step 3~~：**DESIGN 已落盘**（[DESIGN_a_01a](DESIGN_a_01a_v3_screening_semantics.md)）；D1-D9、M1-M11、I1-I12、T-A01a-01..09。
3. ~~Step 4~~：**已完成**（2026-12-04，独立 agent，PASS-WITH-COMMENTS——0 P1 / 1 P2 / 2 P3 已回写，见 DESIGN §20；可进 Step 5）。
4. ~~Step 5~~ 已落盘（[IMPL_a_01a](IMPL_a_01a_v3_screening_semantics.md)）+ ~~Step 6~~ **已通过**（PASS-WITH-COMMENTS——0 P1 / 2 P2 / 3 P3 已回写，见 IMPL §16）。
5. ~~Step 7~~ **已完成**（[CHECKLIST_a_01a](CHECKLIST_a_01a_v3_screening_semantics.md) 88 项 DoR/DoD）+ ~~Step 8~~ **已完成**（主审自查 PASS-WITH-COMMENTS——0 P1 / 0 P2 / 3 P3 已回写，见 CHECKLIST §15；PROGRESS §3.125）。
6. **Step 9**：先红后绿（T08 附期望 mask，步骤 1 即红；S3 时 T08 仍红，S5 才转绿——Step 6 P2-1 修正）；`np.bool_` 编译首跑验证（Step 6 P2-2）；golden G4/G5 零重录；同提交更新口径表、两处镜像与历史注记。

---

## 12. 变更记录

| 日期 | 版本 | 变更 |
|---|---|---|
| 2026-12-04 | v1.0 | Step 1 初稿：C1-C20、S1-S5、G-A01a-1..9、M-A..M-D、U-A01a-1..8、O-A01a-1..4；未写代码 |
| 2026-12-04 | v1.1 | Step 2 异构复审回写（P2-1/P3-1）：S2 期刊版 DOI `10.3905/jfds.2019.1.064` 补核并更正 §3.3/§8.3 读数；S5 补双通道读数；§10 门禁勾选；新增 §13 复审记录 |
| 2026-12-04 | v1.2 | Step 8 一致性复审（主审自查 RULE-4）：I1-I7 全过，0 P1/0 P2/3 P3；U-A01a-3 加「以 DESIGN D5 为准」注记；头部状态/§11 更新；详见 CHECKLIST §15 |
| 2026-12-04 | v1.3 | Step 9-10：TDD 先红后绿门禁全绿；验收有条件通过（87/88，X8 CI 待提交） |

---

## 13. Step 2 异构复审记录（2026-12-04，独立 agent）

> **复审人**：独立 agent（未参与 Step 1；与主审分离，输出只作标记）
> **结论**：**PASS-WITH-COMMENTS** —— **0 P1 / 1 P2 / 3 P3**；C1-C20 全确认、§2.1 推演成立、K1-K6 无 E3 误标、A-01a/A-01b 切分与上游审计一致。

### 13.1 复审方法（agent 自报边界）

- git 只读取证：`git log --oneline -5`、`git diff --stat 916825a HEAD`（HEAD=`8868aa9`，父提交 `916825a`，仅 4 个 docs 文件 +795 行，核心代码零改动 → 行号绑定成立）。
- C1-C20 逐条读码（engine_v3_vector.py 全文、data_v3.py、factory.py、validation.py、5 个测试文件、口径表、2 个下游消费者）+ `build_validation_declaration` 全仓调用方 grep。
- §2.1 两例基于 `np.argpartition` 语义的逻辑推演复核（**未执行仓内 Python**，E3 静态验证）。
- S1-S5 经 arXiv abs 页 + HTML 全文（S1 两段摘录逐字核对）与 Crossref（DOI 直查 + 标题检索）重新解析。
- 未做：未逐字核对 S1 §3.3 EXEC_CLOSE 全节与 §4 实验数字；S2-S5 未访问原文正文；§8.3 前三行历史读数无法独立复现（仅核实「读到的事实」与最终引用一致）；门禁基线未复跑。

### 13.2 判定汇总

| 组 | 判定 | 要点 |
|---|---|---|
| 基线 | 确认 | `916825a`→`8868aa9` 仅 docs 变更，核心代码零改动 |
| C1-C20 | **20/20 确认** | 含 C9（结果键集无免责字段）、C12-C14（分支被执行但无方向断言；golden 只覆盖 `signal>0`）、C16（`metrics_method` 精确键集）、C19（口径表锚点漂移，另 L30/L32/L35/L37/L40 同样漂移）、C20（仅 `hasattr` 属性检查） |
| §2.1 推演 | 2/2 确认 | 负信号入选、并列超选均成立 |
| S1-S5 | 4 确认 + 1 修正 | S1（arXiv v1 + 摘录逐字一致）/ S3 / S4 / S5 确认；**S2 修正**（期刊版可解析，见 P2-1） |
| K1-K6 | 6/6 确认 | 无 E3 误标；K2 未过度声称；K6 置信度恰当；双源口径成立 |
| G/M/U/H/O | 无遗漏 | A-01a/A-01b 切分与上游 `REVIEW_framework_audit_final §3.1` 一致；O-A01a-1（sellable 强制清零，L137-140）读码属实；U-A01a-8 红测试输入与推演一致（当前代码下索引 1 仓位必然 >0，红测试可行） |
| F1-F4 | 合规 | 5 条来源日期/版本齐；降级链如实；≥3 外部引用已建表；全文无「未验证却标已验证」 |

### 13.3 发现与处置

| 级别 | 发现 | 处置 |
|---|---|---|
| **P2-1** | S2 降级链读数与复核不符：文档两处称「标题检索返回空、期刊版未解析」；复审同通道命中期刊版 DOI `10.3905/jfds.2019.1.064`（*JFDS* 1(1):64-74, 2019-01-23）。主结论不受影响（文档只引 SSRN 版、未声称期刊卷期） | **已回写**：§3.1 S2 行补记期刊版元数据；§3.3-4 更正为「Step 1 读数不可复现」；§8.3 第 4 行同步更正。维持只引 SSRN 版的决策 |
| P3-1 | S5 验证方式建议补第二通道（复审直查返回空、标题检索命中），避免单人复现误判 | **已回写**：§3.1 S5 行补双通道读数 |
| P3-2 | §2.1 第一例隐含「abs_signal 无并列」前提；文档已用第二例单列并列情形，自洽 | 无需修改，登记备查 |
| P3-3 | 复审抽查 5 个结果消费者均为子集取值或 `assertIn`，未发现**顶层**严格键集断言；C16 精确键集仅限 `metrics_method` 内部；复审未穷尽全部消费者 | H-A01a-3 保持 `[待定]`，随 §6.1 进入 Step 3 逐一检查。**Step 3 已核对 §13.2 消费面（含两处镜像），转 A** |

### 13.4 复审边界（诚实声明）

- 本次复审为 E3 静态取证 + 标识符解析，**未执行任何仓内代码**；§2.1 的运行时确认（红测试）留待 Step 9 F5。
- S1 的 EXEC_CLOSE 全节与实验数字、S2-S5 原文正文未逐字核对；期刊版与 SSRN 版正文差异未比对——若 Step 3/DESIGN 需要引用 S2 正文条款，须先回原文。
