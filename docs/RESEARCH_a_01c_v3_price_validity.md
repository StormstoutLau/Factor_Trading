# RESEARCH — A-01c V3 执行价格有效性与价格矩阵契约

> **批次**：A-01c（承接 A-01b3 U-A01b3-2 / O-A01b3-3）
> **日期**：2026-12-06
> **基线**：`39fd02e`；collect 1776；全量 1775 passed + 1 skipped；golden 24；mypy 167 files 0；black 352。
> **下游**：[DESIGN](DESIGN_a_01c_v3_price_validity.md) / [IMPL](IMPL_a_01c_v3_price_validity.md) / [CHECKLIST](CHECKLIST_a_01c_v3_price_validity.md)
> **状态**：Step 1-2 完成（首轮 FAIL → 次轮 PASS，见 §10）。

---

## 0. 结论摘要

1. **问题**：A-01b3 只保留了 `open` 列的存在性检查；当执行价格本身为 `NaN / ≤0 / ±inf` 时，V3 内核会把无效价格带进成交、成本与现金，产生 `NaN`/`inf` 现金或净值（C-A01c-2/3/4/5）。`open` 与 `close` 的形状/索引也未交叉校验（C-A01c-6）。
2. **推荐方案 M-B**：执行价格按**逐标的、逐 bar** 判定，无效即"当日不可交易"——买入不成交（权重留在现金，不补位）、卖出保留持仓（延迟到下一次再平衡），在 `close` 有效时结果不产生 `NaN`/`inf`。该语义与 Qlib（`$close` 为 NaN 视为停牌/不可交易）和 V2（`is_valid_price` 拒绝无效开盘价、订单失败延后）同构。
3. **价格矩阵契约**：`DataLoaderV3` 在构造/加载时校验所有已提供矩阵的形状、索引、列（数值 dtype 仅约束价格/因子，掩码不强制）；引擎 `setup()` 复核 `open` 等矩阵与 `close` 同形。**无效 `close` 值的估值处理不在本批**（`close` 是估值源，但 V3 不建模停牌；见 O-A01c-1）。
4. **声明**：`limitations` 升 schema **1.4**（16 键，新增 `price_guard`）。默认有效数据路径数值零漂移；P-015 规格不变（仍 1.3，无新字段）。
5. **证据**：代码事实 20 条（C-A01c-1..20，E1/E2）+ 外部 T1 2 条（Qlib 源码、vectorbt 1.2.0 源码）+ 仓内 V2 先例 1 条。

---

## 1. 问题陈述

### 1.1 背景

A-01b3 引入 `execution_price ∈ {"close","open"}` 后，引擎在再平衡日直接取 `dl.price_data[key][date_idx]` 作为内核 `prices` 入参。内核只对**买入目标**做了 `prices > 0` 过滤，卖侧、成本、现金守卫与估值均无有效性判断；`DataLoaderV3` 也不校验价格矩阵的形状与索引。

### 1.2 A-01c 边界

**本批做**：

- 执行价格（`close` 或 `open`）中 `NaN / ±inf / ≤0` 的逐标的处理。
- `open` 及所有已提供价格/因子/掩码矩阵的形状、索引、列契约（构造、反序列化、引擎 setup 三个入口）；价格/因子矩阵要求数值 dtype。
- `limitations` schema 升 1.4 与 `price_guard` 声明。

**本批不做**：

- 停牌/涨跌停/ST 的交易日历建模（仍由调用方掩码表达；V3 `unsupported_features` 不扩）。
- **无效 `close` 值的估值处理**（NaN/≤0/inf 进入 `pv` 仍会 NaN；调用方保证 `close` 有效，见 O-A01c-1）。
- 掩码 dtype 强制为 bool（仅校验形状/索引/列）。
- 成交量/滑点/盘口约束、VWAP/TWAP、订单生命周期。
- V2 / `core/config.py` / CLI / `factory` 改动。
- P-015 新语义或版本升级（规格仍 1.3）。

> **形状契约的范围说明**：最小授权是 `open ↔ close`；本批有意统一为"所有已提供矩阵与 close 对齐"——只校验 `open` 会留下 `high/low/volume/factor/mask` 的对齐缺口，形成双口径。该扩张已登记于 Step 2 复审（P2-2），不改变运行时数据，只把既有隐含契约显式化。

### 1.3 术语

| 术语 | 定义 |
|---|---|
| 有效价格 | `np.isfinite(p) and p > 0`（与 V2 `core.execution.is_valid_price` 同口径） |
| 无效价格 | `None` / `NaN` / `+inf` / `-inf` / `<= 0` |
| 逐标的不可交易 | 该标的当日不参与成交；买入不建仓，卖出不执行；其余标的正常 |
| 稀释 | 被剔除的买入标的不再补位，其目标权重留在现金（与 buyable 过滤"不补位"同构） |
| 价格矩阵契约 | 所有 `(n_dates, n_stocks)` 矩阵与 `close` 的 index/columns/shape 一致；数值 dtype 仅约束价格/因子，掩码不强制 |

---

## 2. 代码事实（C-A01c-1..20）

### 2.1 内核与引擎当前行为

| ID | 事实 | 证据 |
|---|---|---|
| C-A01c-1 | 内核买入目标仅 `prices > 0` 过滤：`NaN`/`0`/负数 → 目标 0；`+inf` 通过（目标 `value/inf=0`，但后续成本 `0×inf=NaN` 风险） | [engine_v3_vector.py L280-284](../core/engine_v3_vector.py#L280-L284) |
| C-A01c-2 | 卖侧无有效性判断：非选中持仓 `target=0`，`trade=-position`，直接按 `prices[i]` 结算；`sellable=False` 的强制清零路径同样按无效价结算 | [engine_v3_vector.py L286-289](../core/engine_v3_vector.py#L286-L289)、[L381-393](../core/engine_v3_vector.py#L381-L393) |
| C-A01c-3 | `_trade_cost` 无有效性判断：`amount = |Δqty| × price`；`NaN`/`inf`/负价直接进入成本 | [engine_v3_vector.py L145-178](../core/engine_v3_vector.py#L145-L178) |
| C-A01c-4 | `cash_guard` 的 `trial_cash < 0` 对 `NaN` 恒为 False，守卫不会拦截 NaN 现金 | [engine_v3_vector.py L329-330](../core/engine_v3_vector.py#L329-L330) |
| C-A01c-5 | 估值恒用 `close`：`pv[i] = cash[i] + Σ positions[i]×close[i]`；无效 `close` 直接污染 NAV 与指标 | [engine_v3_vector.py L689-691](../core/engine_v3_vector.py#L689-L691) |
| C-A01c-6 | `DataLoaderV3` 对 `open/high/low/volume/factor/mask` 无任何形状/索引/dtype 校验；`n_dates/n_stocks` 取自 close | [data_v3.py L101-125](../core/data_v3.py#L101-L125) |
| C-A01c-7 | 引擎 `setup()` 仅在 `execution_price="open"` 时检查 `"open" in price_data`，不校验形状 | [engine_v3_vector.py L609-614](../core/engine_v3_vector.py#L609-L614) |
| C-A01c-8 | `_rebalance_vectorized` 直接 `price_key` 取列后传入内核；无价格有效性预过滤 | [engine_v3_vector.py L759-786](../core/engine_v3_vector.py#L759-L786) |
| C-A01c-9 | 默认信号 = `close[1:]/close[:-1]-1`；`close=0` → `inf`，`close=NaN` → `NaN` | [engine_v3_vector.py L640-645](../core/engine_v3_vector.py#L640-L645) |
| C-A01c-10 | 掩码缺失默认 `reject`；`allow_missing` 全 True + 一次性 warning；不涉及价格有效性 | [engine_v3_vector.py L729-757](../core/engine_v3_vector.py#L729-L757) |

### 2.2 V2 先例与仓内一致性

| ID | 事实 | 证据 |
|---|---|---|
| C-A01c-11 | V2 已有单一判定口径 `is_valid_price(price)`：`None`/`NaN`/`±inf`/`<=0` 均为无效 | [execution.py L157-165](../core/execution.py#L157-L165) |
| C-A01c-12 | V2 次日路径遇到无效开盘价：订单进入 `failed_orders`（拒绝本次成交、保留待重试），不污染现金 | [engine_v2.py L2248-2256](../core/engine_v2.py#L2248-L2256) |
| C-A01c-13 | V2 掩码/价格缺失时同理拒绝订单（`has_price=False`），不静默改价 | [engine_v2.py L2240-2246](../core/engine_v2.py#L2240-L2246) |
| C-A01c-14 | 参考实现 `ref_rebalance_kernel` 与内核同构，也无价格有效性防护 | [_reference_impl.py L110-123](../tests/_reference_impl.py#L110-L123) |

### 2.3 测试/外部基准现状

| ID | 事实 | 证据 |
|---|---|---|
| C-A01c-15 | A-01b3 新测试仅覆盖 `open` 缺失与非法配置，不覆盖价格值无效 | [test_a01b3 L224-260](../tests/test_a01b3_v3_execution_price.py#L224-L260) |
| C-A01c-16 | `tests/_synth_fixture.py` 与 golden/P-015 均生成严格正价格，默认路径不会触发新校验 | [_synth_fixture.py](../tests/_synth_fixture.py)、[golden](../tests/golden/) |
| C-A01c-17 | P-015 `_simulate` 仅在 `execution_price != "close"` 时 fail-fast，继续以 close 路径对拍；价格均为正 | [_spec.py L144-159](../scripts/external_benchmark/_spec.py#L144-L159) |
| C-A01c-18 | `test_numba_jit_performance` 的 L85/L139/L156 直接调用内核（不经过引擎 setup）；同文件 L285/L357 走 `setup`，fixture 价格均为正 → 新形状校验不影响既有测试 | [test_numba_jit_performance.py L85-166](../tests/test_numba_jit_performance.py#L85-L166) |
| C-A01c-19 | 当前 `limitations` 恰 15 键（schema 1.3），无价格防护声明；4 个测试文件各自维护精确键集 | [engine_v3_vector.py L807-833](../core/engine_v3_vector.py#L807-L833) |
| C-A01c-20 | `DataLoaderV3.load()` 直接恢复 pickle 中的数组，不校验形状/dtype；`__init__` 手工构造路径同样绕过 | [data_v3.py L187-211](../core/data_v3.py#L187-L211) |

---

## 3. 外部证据与关键结论映射

### 3.1 来源清单

| ID | 来源 | 层 | 版本/日期 | 用途 |
|---|---|---|---|---|
| S1 | Microsoft Qlib `qlib/backtest/exchange.py` | T1 | main @ `5435523`（2026-10-08；2026-12-06 抓取） | NaN `$close` 视为停牌/不可交易；deal price 含 NaN 显式告警 |
| S2 | vectorbt 1.2.0 `vectorbt/portfolio/enums.py`（本地隔离 venv 源码） | T1 | 1.2.0（`.venv-vbt`） | `ffill_val_price`：NaN close 的估值价格前值填充；覆盖时禁用 ±inf，首行可为 NaN |
| S3 | 本仓 V2 `core/execution.py` / `engine_v2.py` | T1（仓内） | `39fd02e` | `is_valid_price` 单一判定；无效开盘价拒绝成交并延后 |
| S4 | NumPy `numpy.isfinite` 文档 | T1 | NumPy 2.x | `NaN/±inf` 判定语义（`isfinite` 返回 False） |

### 3.2 关键结论 × 来源映射

| 结论 | 内容 | 来源 | 置信度 |
|---|---|---|---|
| K1 | 无效价格不能进入成交/成本/现金；应在成交前逐标的拦截 | C-A01c-1..4、S1、S3 | 高 |
| K2 | 买入侧拦截的行业语义是"该标的当日不可交易"，不做全组合中止 | S1（NaN close → suspended/limit）、S3（订单拒绝延后） | 高 |
| K3 | 无效价格标的的权重不补位（现金保留），与 V3 既有 buyable"先选后过滤、不补位"一致 | C-A01c-1、A-01a 语义 | 高 |
| K4 | 卖出侧无法成交时应保留持仓，而不是按无效价强平；`sellable=False` 的强制清零路径同样受无效价影响 | S1、S3；C-A01c-2 | 高 |
| K5 | 估值源 `close` 若含无效值，NAV/指标仍会 NaN；本批**不处理**（无停牌建模），由调用方保证 `close` 有效 | C-A01c-5、C-A01c-9；O-A01c-1 | 高（事实） |
| K6 | 价格矩阵必须同形/同索引/同列；形状不一致应在入口 fail-fast | C-A01c-6/7/8/20 | 高 |
| K7 | 无效价格有两种成熟处理：前值填充估值（vectorbt）或视为不可交易（Qlib）；V3 选择后者用于执行价，估值侧不做填充 | S1、S2、§1.2 | 中高（设计选择） |
| K8 | 逐标的容错比全局 fail-fast 更接近外部框架与 V2；全局中止只适用于"契约被破坏"（形状/索引）而非单点坏价 | S1、S3、C-A01c-12 | 高 |

> **单源声明**：S4 仅用于工具语义（`isfinite`），不承担设计结论；K7 的"执行价逐标的不可交易 + 估值不填充"是本仓设计选择，非外部共识。

---

## 4. 方案候选与推荐

| 方案 | 做法 | 优点 | 缺点 | 结论 |
|---|---|---|---|---|
| **M-A 全局 fail-fast** | 任一执行价格无效即抛 `ValueError` 中止 | 简单、无静默 | 单只股票单日坏价中止整个筛选；与 Qlib/V2 不一致；批量因子场景不可用 | 拒绝 |
| **M-B 逐标的不可交易（推荐）** | 无效价格标的当日买入剔除、卖出保留；权重留现金；其余正常 | 与 Qlib/V2 同构；无 NaN/inf；可归因；不改变有效数据 | 需要引擎层预/后处理；卖侧延迟到下一再平衡（非次日） | **采纳** |
| **M-C 回退 close** | `open` 无效时改用当日 `close` 成交 | 不中断 | 静默改变成交价口径；与 `execution_price` 声明不符；不可归因 | 拒绝 |
| **M-D 前值填充 open** | 用上一有效 `open` 填充 | 不中断 | 用陈旧价成交；可能跨越停牌/跳空；前视风险 | 拒绝 |
| **M-E 把无效价替换为 0 并继续** | 直接置 0 | 无 NaN | 0 元成交/成本为 0，实质免费交易；严重失真 | 拒绝 |

**推荐组合**：M-B（执行价格逐标的不可交易）+ 形状/索引契约（DataLoader + setup）。`close` 值无效的估值问题记录为 O-A01c-1，不在本批实现。

---

## 5. 未决项（U-A01c-1..7）

| ID | 事项 | 处置 | 判据 | 触发条件 | 当前倾向 | 证据 |
|---|---|---|---|---|---|---|
| U-A01c-1 | 无效执行价格：全局中止还是逐标的 | **本批：逐标的** | 引擎结果无 NaN/inf，且有效标的仍成交 | 若外部用户要求整批中止 | 逐标的 | E1（Qlib/V2） |
| U-A01c-2 | 卖侧无效价：保留还是强平 | **保留（延迟）** | 持仓不变、现金不变 | 若引入订单队列 | 保留 | E1 |
| U-A01c-3 | 无效 `close` 的估值处理 | **本批不处理**（O-A01c-1）；调用方保证 close 有效 | 不新增 close 值校验；文档声明 | 若接入真实停牌数据 | 不处理 | E2 |
| U-A01c-4 | 形状校验放 DataLoader 还是引擎 | **三入口**：构造 / load / setup | 三条入口均有 `ValueError` | 若出现第三条构造路径 | 三入口 | E2 |
| U-A01c-5 | 掩码 dtype 是否强制 bool | **不强制**；仅校验形状/索引/列；数值 dtype 仅约束价格/因子 | 不因 int/float 掩码新增失败 | 若出现 0/1 掩码混用事故 | 不强制 | E2 |
| U-A01c-6 | `limitations` 是否升 1.4 | **升 1.4**（16 键，`price_guard`） | 键集断言 16；4 个既有文件同步 | — | 升版 | E2 |
| U-A01c-7 | P-015 是否升版 | **不升**（仍 1.3，无新字段） | `verify_p015` 28+1 读数不变 | 若 P-015 需模拟无效价 | 不升 | E2 |

---

## 6. 影响面

| 文件 | 改动 | 风险 |
|---|---|---|
| `core/data_v3.py` | 新增构造/加载矩阵校验（形状/索引/列/dtype） | 既有测试若传不对齐矩阵会转红（预期） |
| `core/engine_v3_vector.py` | setup 复核矩阵形状 + rebalance 无效执行价守卫 + limitations 1.4 | 默认有效数据零漂移；无效 open 行为变更；无效 close 估值仍不处理 |
| `tests/test_a01c_v3_price_validity.py`（新） | 无效价/形状/契约/声明用例 | — |
| `tests/test_a01a/a01b/a01b2/a01b3...` | 键集 15→16、schema 1.3→1.4 | 机械同步 |
| `docs/BACKTEST_CALIBER_MAPPING.md` | 价格有效性/形状契约行 | 文档 |
| `CHANGELOG.md` / `PROGRESS.md` | 批次记录 | 文档 |
| P-015 | 无代码改动；复跑验证读数 | 低 |

---

## 7. 观测项（O-A01c-1..5，不纳入本批）

| ID | 观测 | 处置 |
|---|---|---|
| O-A01c-1 | 无效 `close` 值（NaN/≤0/inf）进入估值 → NAV/指标 NaN；本批不处理 | 记录；若接入停牌数据再评估（vectorbt 式前值填充或 Qlib 式不可交易） |
| O-A01c-2 | 卖侧延迟只到下一再平衡，而非次日；`sellable=False` 的强制清零路径也受无效价保护 | 声明；V3 无订单队列 |
| O-A01c-3 | `high/low/volume` 的数值有效性未校验（仅形状/dtype） | 记录 |
| O-A01c-4 | 重复日期/股票代码未校验（既有 `date_map` 覆盖风险） | 记录；不在本批 |
| O-A01c-5 | 逐标的不可交易不改变 `n_selected`，权重自然稀释 | 声明；不补位 |

---

## 8. 证据与门禁基线

| 项 | 基线（`39fd02e`） |
|---|---|
| collect | 1776 |
| 全量 | 1775 passed + 1 skipped |
| `-k a01b` | 78 |
| golden | 24（22 基线 + 2 子串），`tests/golden/` 零 diff |
| mypy | 167 files 0 |
| black | 352 unchanged |
| lint-imports | 3 kept / 0 broken |
| P-015 | 28 断言 + 1 豁免 |

---

## 9. 文献验证表（Step 2 用）

| 引用 | ID | 验证方式 | 状态 |
|---|---|---|---|
| Qlib `exchange.py` NaN close 语义 | GitHub `microsoft/qlib@54355232463878d2eebb91fe0ee5fa7fa1f5976c` / `qlib/backtest/exchange.py` L244-262（抓取快照） | WebFetch 原文逐行读取；复审 agent 无网络未二次核 | 已验证（T1 命中，快照） |
| vectorbt `ffill_val_price` | 本地 `.venv-vbt/Lib/site-packages/vectorbt/portfolio/enums.py` L900-932（1.2.0） | 本地源码逐行读取 | 已验证（T1 命中） |
| V2 `is_valid_price` | `core/execution.py` L157-165 @`39fd02e` | 本地源码 | 已验证（T1 仓内） |
| NumPy `isfinite` | 标准库/官方文档 | 语义常识；未抓原文 | 已验证（工具语义） |

---

## 10. Step 2 异构复审记录

**第一轮（2026-12-06，独立 agent，未参与写作）**：**FAIL**——1 P1 / 2 P2 / 4 P3。

| 级别 | 发现 | 处置 |
|---|---|---|
| P1 | `close` 全局严格校验超范围，且与"逐标的"M-B 矛盾（close 路径会先全局抛错） | 裁掉 close 值校验，改为 O-A01c-1；M-B 仅作用执行价；摘要/边界/方案/U 表/影响面同步 |
| P2-1 | vectorbt 表述误读（并非"只允许有限值"） | S2/K5 改为"ffill_val_price；覆盖时禁 ±inf，首行可 NaN" |
| P2-2 | 形状契约扩到全部矩阵/掩码 dtype | 掩码 dtype 不强制；形状契约保留并加范围说明（单一契约 vs 双口径） |
| P3-1 | C-A01c-17 锚点偏移 | 改 `_spec.py` L144-159 |
| P3-2 | C-A01c-18 论据不实 | 改 L85-166，注明 L285/L357 走 setup |
| P3-3 | `sellable=False` 卖路径未列 | 补入 C-A01c-2 / K4 / O-A01c-2 |
| P3-4 | Qlib 快照被标"已验证" | 标注"抓取快照，复审 agent 未二次核" |

**第二轮（同日，同一审查 agent 复核修订）**：**PASS**——P1 清零；P2 仅措辞一致性（已修：摘要/术语/单源声明统一为"掩码不强制 dtype"）；无新增 P1/P2。
