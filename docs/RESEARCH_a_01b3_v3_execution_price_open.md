# RESEARCH — A-01b3 V3 成交价 `execution_price="open"`（Step 1 调研）

> **批次**：A-01b3（A-01b 的第三个子批；A-01b1/A-01b2 已关闭）
> **日期**：2026-12-05
> **状态**：**Step 1-2 完成**（Step 2 异构复审 PASS-WITH-COMMENTS——独立 agent，首轮 1 P1 / 4 P2 / 8 P3 已回写，次轮复核 P1/P2 闭环，残留 1 项 P2 表述已补；见 §10）。未写代码、未改 fixture、未提交。
> **触发**：用户「执行A-01b3」。
> **上游**：[RESEARCH_a_01b §5 U-A01b-2](RESEARCH_a_01b_v3_execution_semantics.md)（`execution_price` 默认 `"close"`、`"open"` opt-in）、[RESEARCH_a_01b2 §0 范围裁决第 3 条](RESEARCH_a_01b2_v3_cash_lot_cost.md)（本批不纳入，U-A01b2-11 挂起）、[DESIGN_a_01b §2 D1/§7 M10](DESIGN_a_01b_v3_execution_semantics.md)（拆批裁决）、[PROGRESS §3.143](PROGRESS.md)。
> **基线**：代码 `e78e581`（A-01b2 收尾轻批）；工作树 clean；HEAD == origin/master。
> **A-01b1/A-01b2 已交付**：`signal_lag=1`（默认）、`mask_policy="reject"`（默认）、现金守卫 / 整手 / 成本成分（默认关闭）、`limitations` schema `1.2`（14 键）。本批只做**成交价格字段**这一项。

---

## 0. 结论摘要

A-01b1 修正了“何时决策”，A-01b2 修正了“买不买得起、以什么单位买、成本怎么算”，但**成交用哪一列价格**仍被硬编码为 `close`：

| 当前声明（schema 1.2） | 当前值 | 运行时真实语义 | A-01b3 待裁决 |
|---|---|---|---|
| `execution_timing` | `"same_close"`（模块常量） | 再平衡日 `i` 一律用 `close[i]` 成交 | 是否支持 opt-in `open`、`execution_timing` 如何随配置变化 |
| （无 `execution_price` 键） | —— | `DataLoaderV3` 保存 `open`，但引擎全文从不读取 | 是否新增显式字段并升 schema `1.3` |

关键结论（置信度见 §3.2）：

- **K1（高）**：V3 **引擎**只读 `close`：`_rebalance_vectorized` 取 `dl.price_data["close"][date_idx]` 作为成交价（[engine_v3_vector.py L704-705](../core/engine_v3_vector.py#L704-L705)），估值也用 `close`（[L634-636](../core/engine_v3_vector.py#L634-L636)）。`DataLoaderV3` 会在传入时保存 `open`（[data_v3.py L101-103](../core/data_v3.py#L101-L103)），但引擎没有任何读取路径（仅 loader 兼容性测试读取 `price_data["open"]`）。
- **K2（高）**：V2 的 A 股默认执行时点为 `NEXT_OPEN`（T+1 次日开盘，[execution_policy.py L44-47](../core/execution_policy.py#L44-L47)、[L204-207](../core/execution_policy.py#L204-L207)），订单在收盘后生成、次日开盘成交（[engine_v2.py L2081-2089](../core/engine_v2.py#L2081-L2089)、[L2114-2117](../core/engine_v2.py#L2114-L2117)）；V2 结果 `execution_timing="next_open"`（[L2373-2377](../core/engine_v2.py#L2373-L2377)）。V3 无法表达这一口径 → 与 V2/外部基准的时点差异**只能事后解释，不能同口径重放**。
- **K3（高）**：Backtrader 官方文档的默认语义与 V2 同侧：非 cheat 模式下“订单在前一日收盘后发出，并与下一个到达的价格（即 `open`）撮合”；`cheat_on_open` 默认 `False`，是**显式 opt-in**（S1）。arXiv:2605.23959v1 把 `t+1` 开盘作为“干净参照”，并指出同日收盘成交在多数设定下是弱违规（S2，ID 已于 2026-12-05 复验）。Qlib 只用于“成交价是显式配置项”的状态事实（其示例默认 `close`，**不与 V2 同侧**）。**因此 `open` 成交必须与 `signal_lag>=1` 配对；`signal_lag=0 + open` 等于用当日收盘信号在当日开盘成交，是明确的前视，应拒绝。**
- **K4（高）**：实现面**不需要改内核**。`_rebalance_kernel` 的 `prices` 是入参（[L150-176](../core/engine_v3_vector.py#L150-L176)），参考实现 `ref_rebalance_kernel` 同样以 `prices` 为入参（[_reference_impl.py L54-73](../tests/_reference_impl.py#L54-L73)）。A-01b3 只在 `_rebalance_vectorized` 处选择 `close` 或 `open` 数组 → **既有内核/参考实现调用点全部零迁移**（这是与 A-01b2 的 18 参数扩签的关键差异）。
- **K5（高）**：默认保持 `close` → golden G4/G5、cross-engine 5 例、P-015 B1-B5 全部**零数值漂移**（golden 断言为容差级 `rtol=1e-9` / `money_atol=1e-6`，不是逐位 `==`）；`open` 为 opt-in，爆炸半径限于新增分支。
- **K6（高）**：`limitations` 的 `execution_timing` 是模块常量 `"same_close"`（[L98](../core/engine_v3_vector.py#L98)），不随配置变化（[L757](../core/engine_v3_vector.py#L757)），且与 V2 的 `next_open` 参考系不一致。A-01b3 必须把它改为**相对信号 bar 的二维派生值**，并新增显式 `execution_price` 字段 → schema 升 `1.3`（15 键）：

  | `execution_price` | `signal_lag` | `execution_timing` |
  |---|---|---|
  | `close` | 0 | `same_close` |
  | `close` | 1 | `next_close`（默认；从当前 `same_close` 更正） |
  | `close` | ≥2 | `lagged_close` |
  | `open` | 1 | `next_open`（与 V2 同词） |
  | `open` | ≥2 | `lagged_open` |
  | `open` | 0 | **拒绝**（前视） |

  这与 A-01b1 RESEARCH U-A01b-7 原始规划一致（“新增 `signal_lag`/`execution_price`/`mask_policy`”）。默认配置的字符串会由 `same_close` 改为 `next_close`，**数值零变化**，属声明口径更正。

- **K7（中）**：掩码与成交价存在一致性收益：若调用方的 `buyable`/`sellable` 按开盘涨跌停构造（P-012 `limit_check_price='open'` 口径），则 `open` 成交与掩码判定同价，减少“掩码用开盘、成交用收盘”的口径错位。该收益是**口径一致性**，不是数值修正。
- **K8（中/低）**：`open` 价格本身的有效性（NaN / ≤0 / 非有限）不在本批处理。与 `close` 当前行为同构：内核用 `prices > 0` 过滤目标，卖侧不额外校验。此缺口归 A-01c（无效价格稀释 + `±inf`）统一处理，见 U-A01b3-2。

**范围裁决（建议，Step 3 冻结）**：

1. **只做“配置面 + 运行时声明 + opt-in 实现”**：新增 `execution_price`，**只接受 str ∈ {"close","open"}**（拒绝 bool/int/大小写变体），默认 `"close"`；`__init__` 拒绝 `signal_lag=0 + open`（前视）；`setup()` 在拿到 `DataLoaderV3` 后校验 `open` 存在，缺失即 `ValueError`；`limitations` 升 schema `1.3`（15 键，新增 `execution_price`，`execution_timing` 按 K6 二维表派生）。
2. **不翻默认值**：默认 `close`，A-01b3 的关闭不改变任何既有数值；翻默认另立 golden/P-015 裁决批。**唯一的声明变化**：默认 `execution_timing` 由 `same_close` 更正为 `next_close`（数值零变化）。
3. **P-015 规格同提交升 `1.3`**：`CaseSpec` 新增 `execution_price="close"`；`_simulate` 对 `"open"` fail-fast；`write_meta`/`load_meta` 读写该键；`export_case` 透传并对非 `close` fail-fast（其 loader 固定 `open=close_df`，导出 open 规格会误导）；B1-B5 重导出后 `verify_p015` 断言读数不变（28+1）。
4. **不改内核签名、不改参考实现**：成交价选择是 `_rebalance_vectorized` 的单点分支，既有内核/参考实现调用点全部零迁移。

---

## 1. 问题陈述

### 1.1 背景

V3 的定位是“快速因子筛选”，A-01a/A-01b1/A-01b2 已把选股方向、时点、掩码、账务与成本逐步改为可配置且可声明。唯一未落地的是 **A-01b RESEARCH U-A01b-2** 提出的 `execution_price`：默认 `"close"`（保持筛选定位），`"open"` 为 opt-in（与 V2 / 主流框架对齐）。

当前 `open` 数据被 `DataLoaderV3` 接收但不使用，形成“**数据已给、语义不可达**”的悬空能力（RESEARCH_a_01b G-A01b-7，P3）。

### 1.2 A-01b3 边界

| 纳入（研究/候选） | 不纳入（另立或后续） |
|---|---|
| `execution_price` 枚举与默认值、非法值拒绝 | 翻转默认值为 `open`（需 golden/P-015 重录裁决） |
| `open` 缺数据 fail-fast；`signal_lag=0 + open` 前视拒绝 | 无效/缺失 `open` 值的逐标的稀释与停牌处理（A-01c） |
| 成交价选择（买/卖/成本/守卫/整手统一使用同一价格数组） | 滑点/冲击/盘口模型（A-01b2 已声明为边界外） |
| `limitations` schema `1.3`（+`execution_price`，`execution_timing` 派生） | `value_buffer`、融资成本/强平、V2/config/CLI 改动 |
| P-015 `SPEC_VERSION="1.3"` 与 meta 透传 | 外部 open 基准对拍（本批规格只声明，不模拟 open） |
| 定向测试（默认零变化 / open 生效 / 校验 / 镜像） | 日内（intraday）执行与高频撮合 |

### 1.3 为什么是 P3（而非 P1/P2）

- **默认口径不变**：绝大多数调用方不传 `execution_price`，数值不漂移（golden 为容差级断言，非逐位 `==`）。
- **能力缺口可解释**：V3 的 `limitations.execution_timing` 已声明“非 next-open”；A-01b3 进一步把默认值从 `same_close` 更正为 `next_close`，使声明与“信号取自 i-1、close[i] 成交”的事实一致。
- **对齐收益是口径级**：让 V3 能同口径重放 V2 的 T+1 开盘，消除“只能事后解释差异”的审计成本；这是可执行性/可解释性收益，不是修正一个必然高估的数值 bug（同 A-01b K7 的边界声明）。

### 1.4 术语

- **成交价（execution price）**：再平衡日用于买卖撮合与成本计算的价格列；本批只允许 `close` / `open`。
- **执行时点（execution timing）**：**相对信号 bar** 的位置，按 K6 二维表派生：`close` + lag=0 → `same_close`；`close` + lag=1 → `next_close`；`close` + lag≥2 → `lagged_close`；`open` + lag=1 → `next_open`；`open` + lag≥2 → `lagged_open`；`open` + lag=0 拒绝。
- **前视（look-ahead）**：用成交 bar 收盘才能获得的信息在该 bar 开盘成交；`signal_lag=0 + open` 即此类。
- **逐位不变（bitwise unchanged）**：数组元素 `==` 相等，而非 `allclose`。

---

## 2. 代码事实（C-A01b3-1..27）

> 证据级别：**E3 静态读码**，行号绑定 `e78e581`。本 Step 未执行 `pytest`/仓内脚本；E1 门禁读数见 §8。

### 2.1 当前价格路径

| ID | 事实 | 证据 |
|---|---|---|
| C-A01b3-1 | `DataLoaderV3.price_data["close"]` 必填；`open`/`high`/`low`/`volume` 仅在传入时写入 | [data_v3.py L101-109](../core/data_v3.py#L101-L109) |
| C-A01b3-2 | `run()` 逐日循环；首日 `pv[0]=cash[0]`；调仓日 `i % rebalance_freq == 0 and i > 0` 调 `_rebalance_vectorized(i, top_n)` | [engine_v3_vector.py L619-632](../core/engine_v3_vector.py#L619-L632) |
| C-A01b3-3 | 每日估值固定用 `close[i]`：`position_value = Σ positions[i] × close[i]` | [L634-636](../core/engine_v3_vector.py#L634-L636) |
| C-A01b3-4 | `_rebalance_vectorized` 的成交价固定取 `dl.price_data["close"][date_idx]` | [L704-705](../core/engine_v3_vector.py#L704-L705) |
| C-A01b3-5 | 同一 `prices` 数组同时用于目标股数、现金净额、成本与守卫试算，内核无第二个价格入参 | [L711-730](../core/engine_v3_vector.py#L711-L730)、[L150-365](../core/engine_v3_vector.py#L150-L365) |
| C-A01b3-6 | 引擎全文无 `price_data["open"]` 读取 | Grep `price_data\["open"\]` 零命中；`open` 仅出现在 docstring 示例 |
| C-A01b3-7 | `_golden_cases._run_v3` 传入 `open` 与 `high/low`，但引擎不使用；golden 数值由 `close` 决定 | [_golden_cases.py L160-178](../tests/_golden_cases.py#L160-L178) |

### 2.2 V2 对照

| ID | 事实 | 证据 |
|---|---|---|
| C-A01b3-8 | `ExecutionTiming.NEXT_OPEN = "next_open"`（T+1 次日开盘执行，标注“当前A股默认”） | [execution_policy.py L44-47](../core/execution_policy.py#L44-L47) |
| C-A01b3-9 | `T1StockPolicy.timing` 返回 `NEXT_OPEN` | [L204-207](../core/execution_policy.py#L204-L207) |
| C-A01b3-10 | V2 在调仓日先取收盘价生成订单，再进入 `_execute_order_next_open`（无待执行队列时），即“收盘后生成、次日开盘成交” | [engine_v2.py L2081-2089](../core/engine_v2.py#L2081-L2089)、[L2114-2117](../core/engine_v2.py#L2114-L2117)、[L2163-2166](../core/engine_v2.py#L2163-L2166) |
| C-A01b3-11 | V2 结果声明 `execution_timing = policy.timing.value`，无 policy 时 fallback `"next_open"` | [L2373-2377](../core/engine_v2.py#L2373-L2377) |
| C-A01b3-12 | cross-engine 夹具 `open == close == high == low`，因此现有 5 例对成交价选择不敏感 | [test_cross_engine_equivalence.py L33-38](../tests/test_cross_engine_equivalence.py#L33-L38)、[L75-96](../tests/test_cross_engine_equivalence.py#L75-L96) |

### 2.3 配置 / limitations / 镜像链

| ID | Fact | 证据 |
|---|---|---|
| C-A01b3-13 | `__init__` 已有 `signal_lag`（非负整数）与 `mask_policy` 校验；账务配置校验在 L480-535 | [L462-478](../core/engine_v3_vector.py#L462-L478)、[L480-535](../core/engine_v3_vector.py#L480-L535) |
| C-A01b3-14 | `V3_EXECUTION_TIMING: str = "same_close"` 为模块常量；`limitations.execution_timing` 直接引用 | [L98](../core/engine_v3_vector.py#L98)、[L757](../core/engine_v3_vector.py#L757) |
| C-A01b3-15 | `limitations` schema `1.2` 恰 14 键，无 `execution_price` | [L94-105](../core/engine_v3_vector.py#L94-L105)、[L751-776](../core/engine_v3_vector.py#L751-L776) |
| C-A01b3-16 | 三个测试文件各自维护 `LIMITATION_KEYS` 精确键集，并断言 `schema_version == "1.2"` | [test_a01a L19-43](../tests/test_a01a_v3_direction_semantics.py#L19-L43)（断言 L156/L162）；[test_a01b L24-39](../tests/test_a01b_v3_execution_semantics.py#L24-L39)（断言 L205/L210）；[test_a01b2 L34-49](../tests/test_a01b2_v3_cash_lot_cost.py#L34-L49)（断言 L295） |
| C-A01b3-17 | `_spec.CaseSpec` 已有 `signal_lag` + 9 个 A-01b2 字段；`SPEC_VERSION="1.2"` | [_spec.py L31-50](../scripts/external_benchmark/_spec.py#L31-L50)（`CaseSpec`；`SPEC_VERSION` L23） |
| C-A01b3-18 | `_simulate` 对非默认账务语义抛 `NotImplementedError`；模拟全程用 `close` | [L141-187](../scripts/external_benchmark/_spec.py#L141-L187) |
| C-A01b3-19 | `write_meta`/`load_meta` 逐键读写并校验 `spec_version` | [L235-293](../scripts/external_benchmark/_spec.py#L235-L293) |
| C-A01b3-20 | `export_case` 逐项透传 `signal_lag` 与 5 个账务配置 + `cost_components`；`open=close_df` | [export_case.py L37-67](../scripts/external_benchmark/export_case.py#L37-L67) |
| C-A01b3-21 | `.tmp_p015_cases/B1..B5` 已存在五件套 + `vbt_results.csv`；`.venv-vbt` 存在 → Step 9/10 可原地重导出并复跑 `verify_p015` | 本 session `Test-Path`（E1，2026-12-05） |
| C-A01b3-22 | `_reference_impl.ref_rebalance_kernel` 以 `prices` 为入参，不关心价格列来源；引擎层换数组即可对拍 | [_reference_impl.py L54-73](../tests/_reference_impl.py#L54-L73) |
| C-A01b3-23 | `test_reference_diff._run_kernel`（L111）与 `test_numba_jit_performance`（L85/L139/L156）均按 18 参数调用内核，不读取引擎的成交价选择 | [test_reference_diff.py L111-140](../tests/test_reference_diff.py#L111-L140)、[test_numba_jit_performance.py L85-166](../tests/test_numba_jit_performance.py#L85-L166) |
| C-A01b3-24 | `DataLoaderV3` 的 `open` 与 `close` 形状由调用方保证；引擎无交叉校验（若 shape 不一致，索引时才会暴露） | [data_v3.py L101-113](../core/data_v3.py#L101-L113) |
| C-A01b3-25 | 信号索引 `signal_idx = date_idx - signal_lag`；`signal_idx < 0` 直接返回（不调仓） | [engine_v3_vector.py L668-672](../core/engine_v3_vector.py#L668-L672) |
| C-A01b3-26 | `buyable`/`sellable` 按**执行日** `date_idx` 取行；成交价若改为 `open`，掩码与价格同属执行日 | [L693-702](../core/engine_v3_vector.py#L693-L702) |
| C-A01b3-27 | 无因子时默认信号 = `close[i]/close[i-1]-1`（`factor[0]=0`），即 `factor[i]` 在 `close[i]` 后才能获得；`lag=0 + open` 会泄漏 | [L586-590](../core/engine_v3_vector.py#L586-L590) |

---

## 3. 外部证据与关键结论映射

### 3.1 来源清单

| ID | 层 | 来源 | 日期/版本 | 本次用途 |
|---|---|---|---|---|
| S1 | T1 | Backtrader 官方文档《Cheat-On-Open》 | 页面 release `1.9.44.116`；读取 2026-12-05 | 非 cheat 模式：前一日收盘后发单、次日 `open` 撮合；`cheat_on_open` 默认 `False`（Cerebro 文档） |
| S2 | T1 | arXiv:2605.23959v1《When Alpha Disappears: A One-Switch Benchmark for Decision-Time Leakage in Financial Backtests》 | v1；读取 2026-12-05（摘要 + abs 页） | `t+1` 开盘为 clean reference；同日收盘成交为 decision-time leakage 的一种 |
| S3 | T1 | Qlib 官方文档（Portfolio Strategy，latest） | latest；WebFetch 正文 2026-12-05 | 状态事实：`deal_price` 是显式配置项（示例值 `close`）；**不与 V2 同侧**，不作方法学依据 |
| S4 | T1 | 本仓 V2 源码 | `e78e581` | `NEXT_OPEN` 默认、收盘后发单/次日开盘成交（C-A01b3-8..11） |

> **降级链**：S1/S2 目标通道均为官方/原文页面，首次 `WebFetch`/`WebSearch` 即命中，未走降级；S3 正文已抓取，但 `deal_price` 默认值只在下载版 PDF 的搜索摘要中出现，故该默认值标“部分验证”，不用于方法学结论。

### 3.2 关键结论 × 来源映射

| 结论 | 内部 T1 | 外部 T1/T2 | 置信度 | 说明 |
|---|---|---|---|---|
| K1 V3 只读 close，open 数据悬空 | C-A01b3-1..7 | —— | **高** | 纯代码事实 |
| K2 V2 默认 T+1 开盘，V3 无法同口径重放 | C-A01b3-8..11 | S1（正常模式=次日开盘）、S2（clean t+1-open） | **高** | 三方同侧 |
| K3 `open` 必须与 `signal_lag>=1` 配对 | C-A01b3-2/4 | S1（cheat 是显式 opt-in）、S2（leakage 定义） | **高** | `signal_lag=0 + open` 属前视 |
| K4 内核无需改签名 | C-A01b3-5/22/23 | —— | **高** | `prices` 已是入参 |
| K5 默认 close → 零数值漂移 | C-A01b3-3/7/12 | —— | **高** | golden/P-015/cross-engine 全部走默认；golden 为容差级断言 |
| K6 limitations 必须升 1.3 | C-A01b3-14..16 | —— | **高** | 运行时声明真实性要求 |
| K7 掩码与成交价同价的口径收益 | C-A01b3-4 | —— | **中** | 取决于调用方如何构造掩码；非数值修正 |
| K8 无效 open 值不在本批 | C-A01b3-6/24 | —— | **中/低** | 与 close 当前行为同构；A-01c 统一处理 |

> **双源口径**：K2/K3 为“仓内 V2 源码 + 外部 T1（S1/S2）”；K1/K4/K5/K6 为纯仓内代码事实（单源，但为可重放读码）。

---

## 4. 方案候选与推荐

| 方案 | 做法 | 优点 | 代价 / 致命问题 | 结论 |
|---|---|---|---|---|
| **M-A 仅声明（零行为变更）** | limitations 加 `execution_price="close"` 常量，不实现 open | 零风险 | 悬空能力不解决；与 G-A01b-7 同等 | 否决（不满足主目标） |
| **M-B opt-in 单点分支（推荐）** | 新增 `execution_price` 配置；`_rebalance_vectorized` 按配置选价格数组；默认 close；校验非法值 / 缺 open / `lag=0+open`；schema 1.3 | 内核零改动、默认零变化、镜像链最小 | 需同步 3 个测试键集 + P-015 1.3 | **推荐** |
| **M-C 默认翻转为 open** | 默认 next-open，close 降为 opt-in | 一步对齐 V2/主流 | G5 重录、P-015 五例全部重写、cross-engine 重评；红→绿不可归因 | 否决（超出单批可验证范围） |
| **M-D 扩展内核接受双价格** | 内核同时接收 signal_price 与 execution_price，内部做溢价/滑点 | 可表达开盘跳空滑点 | 18→20 参数、既有调用点全量迁移、参考实现重写；本批无收益 | 否决（过度设计） |

**推荐 M-B**。理由：成交价选择是引擎层“传哪个数组”的问题，内核与参考实现均已价格无关；单点分支能让默认路径数值不漂移，同时把 open 路径纳入同一套现金/整手/成本/守卫语义，不需要重复实现。

---

## 5. 未决项（U-A01b3-1..7）

| ID | 事项 | 当前倾向 | 证据 / 依据 |
|---|---|---|---|
| U-A01b3-1 | 默认值是否翻转为 `open` | **本批不翻**；默认 `close` | K5；golden/P-015 重录成本 |
| U-A01b3-2 | `open` 为 NaN / ≤0 / 非有限时的逐标的处理 | **本批不处理**，与当前 `close` 行为同构；归 A-01c | K8 |
| U-A01b3-3 | `signal_lag=0 + execution_price="open"` | **拒绝**（`__init__` 抛 `ValueError`），不提供前视逃生口。注：`lag=0 + close` 是 A-01a 既有 legacy 模式（同日 close 信号→同日 close 成交），同属泄漏但不在本批回改范围，仅在 limitations 中声明 | K3；S1/S2；C-A01b3-27 |
| U-A01b3-4 | `execution_price="open"` 与 `cash_guard` / `lot_rounding` / `components` 组合 | **允许**，由同一 `prices` 数组统一驱动；T-05 参数化 flat/components，T-06 guard，T-07 lot | 内核已是价格无关；定向测试覆盖 |
| U-A01b3-5 | P-015 是否模拟 open 语义 | **不模拟**；`_simulate` 与 `load_meta` fail-fast，规格只声明 | 外部对拍仍为默认口径；避免未验证语义 |
| U-A01b3-6 | 跨引擎严格相等 | **不追求持仓逐股相等**：V2 的 0.985 缓冲 + 整手使其与 V3 恒有可解释残差；常价零费下 NAV 可逐元素相等（现有 5 例）。open 口径只承诺“时点语义对齐”，具体由 T-15 引擎↔参考实现差分承接（取代“首日数量恒等式”的早期设想） | 现有 cross-engine 设计（差异=声明常量） |
| U-A01b3-7 | `execution_timing` 词表 | 按 K6 二维表：close/0→`same_close`；close/1→`next_close`；close/≥2→`lagged_close`；open/1→`next_open`；open/≥2→`lagged_open`；open/0 拒绝 | C-A01b3-11/14；与 V2 同词 |

---

## 6. 影响面

| 面 | 影响 | 保护 / 验证 |
|---|---|---|
| `engine_v3_vector.py` | 新增配置校验、价格数组选择、limitations 派生 | 默认分支数值不漂移（golden 容差级 + G5 复跑）+ 新增 open 定向测试 |
| `_rebalance_kernel` | **零改动** | 既有调用点零迁移；`test_reference_diff`/`test_numba_jit_performance` 直接复跑 |
| `_reference_impl.py` | **零改动** | 以 open 数组作为 `prices` 入参与引擎 open 路径对拍 |
| `limitations` | schema `1.3`，15 键；`execution_timing` 按二维表派生 | 三个既有测试键集同步（a01a/a01b/a01b2），并同步 `schema_version` 与 `execution_timing` 的**值断言**（a01a L156/L162、a01b L205/L210 须由 `1.2`/`same_close` 改为 `1.3`/`next_close`）；新增精确键集断言 |
| `_spec.py` / `export_case.py` | `SPEC_VERSION="1.3"`；`CaseSpec` +1 字段；meta 读写 +1 键；`_simulate` 与 `export_case` 对非 close fail-fast | B1-B5 重导出 + `verify_p015` 28+1 读数不变；`test_a01b2` L354 的 `SPEC_VERSION == "1.2"` 同步改 1.3 |
| golden G4/G5 | **零重录**（默认 close） | `tests/golden/` 零 diff；G5 复跑在容差内零漂移（非逐位 `==`） |
| cross-engine 5 例 | **零变化**（夹具 open==close） | 既有 5 例复跑 |
| 文档 / docstring | RESEARCH/DESIGN/IMPL/CHECKLIST + 口径表 + APPENDIX + CHANGELOG + PROGRESS；引擎 docstring L43-58 与测试头注释的 schema 文字 | Step 8 一致性复审 |

---

## 7. 观测项（O-A01b3-1..5，不纳入本批）

| ID | 观察 | 处置 |
|---|---|---|
| O-A01b3-1 | `open` 与 `close` 之间的隔夜跳空风险未被建模（成交价是 bar 的 open，不是可成交量的 VWAP/TWAP） | 声明边界；滑点模型属 A-01b2 已声明的边界外 |
| O-A01b3-2 | `signal_lag=1 + open` 与 Backtrader 的“非 cheat 模式”同构；`cheat_on_open=True` 的“开盘前下单、用上一周期指标”在本引擎中无法表达（无订单生命周期） | 记录，不实现 |
| O-A01b3-3 | 若调用方传入的 `open` 与 `close` 索引/列不对齐，引擎不会主动校验 | 与当前 `close` 契约同构；调用方负责 |
| O-A01b3-4 | P-015 外部对拍仍只覆盖 close；open 口径没有第三方对拍 | 在 APPENDIX 注明覆盖边界 |
| O-A01b3-5 | `(execution_price, signal_lag)` 的合法组合共 5 种（close/0、close/1、close/≥2、open/1、open/≥2），非法组合 1 种（open/0） | 测试覆盖合法与非法两端 |

---

## 8. 证据与门禁基线

- **代码基线**：`e78e581`；工作树 clean；HEAD == origin/master。
- **最近一次全量读数（A-01b2 收尾轻批，2026-12-05）**：collect **1748** / 全量 **1747 passed + 1 skipped** / `-k a01a` 11 / `-k a01b` 50 / `-k a01b2` 37 / mypy **167 files 0** / black **351 unchanged** / lint-imports 3 kept / `uv lock --check` exit 0 / golden 22 用例（7 夹具）零重录 / `NUMBA_DISABLE_JIT=1` 30 passed。
- **本 Step 证据等级**：E3 静态读码（绑定 `e78e581`）+ E1 文件系统检查（`.tmp_p015_cases` / `.venv-vbt` 存在）+ 外部 T1（S1/S2/S3）。
- **未执行项**：`pytest` / `mypy` / `black` / `verify_p015` 留 Step 9/10（F5 红→绿两读数）。

---

## 9. 文献验证表（Step 2 用）

| 引用 | ID / URL | 验证方式 | 状态 |
|---|---|---|---|
| Backtrader《Cheat-On-Open》 | https://backtrader.com/docu/cerebro/cheat-on-open/cheat-on-open/ | WebFetch 原文（2026-12-05） | 已验证（T1 命中；原文含“matched with the next incoming price which is the open price”） |
| Backtrader Cerebro `cheat_on_open` | https://backtrader.com/docu/cerebro/ | WebSearch 摘要（2026-12-05） | 已验证（T1 命中；`default: False`） |
| arXiv:2605.23959v1 | https://arxiv.org/abs/2605.23959v1 | WebSearch 命中 abs 页（2026-12-05） | 已验证（标题/摘要一致；`clean t+1-open reference`） |
| Qlib Portfolio Strategy（latest） | https://qlib.readthedocs.io/en/latest/component/strategy.html | WebFetch 正文（2026-12-05） | 已验证（T1 命中；正文含 `deal_price` 语境） |
| Qlib `deal_price` 默认值 | https://qlib.readthedocs.io/_/downloads/en/v0.8.1/pdf/ | WebSearch 摘要（2026-12-05） | 部分验证（仅摘要级；只用于“成交价是配置项”的状态事实） |

---

## 10. Step 2 异构复审记录

**第一轮（2026-12-05，独立 agent，未参与写作）**：结论 **FAIL**——1 P1 / 4 P2 / 8 P3，全部已回写：

| 级别 | 发现 | 回写位置 / 处置 |
|---|---|---|
| P1 | `execution_timing` 参考系未定义：默认 `lag=1 + close` 仍声明 `same_close`；`open + lag>=2` 也叫 `next_open`，与 V2 词义冲突 | K6 改为 `(execution_price, signal_lag)` 二维派生表；§1.4/U-A01b3-7/O-A01b3-5 同步；默认值由 `same_close` 更正为 `next_close`（数值不变） |
| P2-1 | “26 处内核调用点”无依据 | 删除该数字，改为“既有调用点零迁移”；M-D §6 同步 |
| P2-2 | G5 “逐位断言”不实（golden 为容差级） | K5/§6 改为“容差内零漂移”；不再用 golden 冒充逐位证据 |
| P2-3 | 漏列 `test_a01b2` L354 `SPEC_VERSION=="1.2"` | §6 影响面补入；同时纳入引擎/测试 docstring 的 schema 文字 |
| P2-4 | “外部主流框架默认与 V2 同侧”过度概括（Qlib 示例为 close） | K3 限定为 Backtrader；Qlib 只保留“成交价可配置”的状态事实 |
| P3-1..8 | 行号错位、证据链缺行、跨引擎表述、S3 等级不一致、export_case 防护、校验细节、docstring 同步、K1 过宽 | 分别回写至 §2 C-A01b3-10/16/17/25-27、§3.1、§5 U-A01b3-3/6、§6、§9 |

**第二轮（2026-12-05，同一独立 agent 定向复核）**：P1 与 4 项 P2 全部闭环（二维表四处一致；数字删除；golden 容差级；SPEC_VERSION/docstring；K3 限定）。残留 1 项 P2——§6 未列 a01a/a01b 的 `execution_timing` 值断言，已补入“L156/L162、L205/L210 改为 1.3/next_close”。P3 提示（header 状态、C-A01b3-17 锚点）已修。

**结论：PASS-WITH-COMMENTS —— 可进入 Step 3。**
