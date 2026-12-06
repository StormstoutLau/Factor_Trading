# DESIGN — A-01c V3 执行价格有效性与价格矩阵契约

> **批次**：A-01c
> **日期**：2026-12-06
> **上游**：[RESEARCH](RESEARCH_a_01c_v3_price_validity.md)（Step 2 PASS）
> **基线**：`39fd02e`；collect 1776；全量 1775 + 1 skipped；golden 24。
> **状态**：Step 3-4 完成（PASS-WITH-COMMENTS → PASS，见 §8）。

---

## 1. 目标与非目标

### 1.1 目标

1. 执行价格（`close` 或 `open`）为 `NaN / ±inf / ≤0` 时，按**逐标的、逐 bar 不可交易**处理：买入不成交、卖出保留持仓，不产生 `NaN`/`inf` 现金或仓位。
2. 所有已提供的价格/因子/掩码矩阵与 `close` **同形、同索引、同列**；价格/因子为数值 dtype。构造、反序列化、引擎 setup 三个入口均 fail-fast。
3. `limitations` 升 **1.4**（16 键，新增 `price_guard`），如实声明执行价防护与 close 值责任边界。
4. 有效数据默认路径**数值零漂移**：golden 零重录、P-015 B1-B5 读数不变、cross-engine 5 例不变。

### 1.2 非目标

- 无效 `close` 值的估值处理（NAV 仍可能 NaN；调用方负责，O-A01c-1）。
- 重复日期/股票代码的唯一性校验（O-A01c-4）。
- 停牌/涨跌停/ST 的交易日历建模；掩码仍由调用方提供。
- 掩码 dtype 强制 bool。
- 成交量/滑点/盘中执行；V2 / CLI / `factory` 改动。
- P-015 版本升级（仍 1.3）。

---

## 2. 决策表（D1-D12）

| ID | 决策 | 被拒绝的替代方案 | 拒绝理由 / 代价 |
|---|---|---|---|
| **D1** | 无效执行价采用**逐标的不可交易**（M-B）：买入剔除、卖出保留、权重留现金 | ① 全局 fail-fast；② 回退 close；③ 前值填充 open；④ 置 0 继续 | ① 单只坏价中止整批，与 Qlib/V2 不一致；② 静默改口径；③ 陈旧价/跨停牌；④ 免费交易失真 |
| **D2** | 有效价格判定 `np.isfinite(p) & (p > 0)`（与 V2 `is_valid_price` 同口径） | 只判 `p > 0`；只判 `not isnan` | `+inf` 会通过 `p>0` 并在 `0×inf` 处产生 NaN；`-inf` 通过 `not isnan` |
| **D3** | 在内核内实现无效价处理（目标/卖出/整手/成本/现金） | 引擎层"临时清零持仓再恢复"包装 | 实测：即使把无效标的持仓置 0，`_trade_cost` 的 `0×NaN` 与 `np.sum(delta×prices)` 的 `0×NaN` 仍会污染成本/现金；包装无法避免 |
| **D4** | 现金净额用 `np.sum(np.where(valid, trade*prices, 0.0))`；成本函数对无效价 `continue` | 逐元素累加替换 `np.sum` | 改变有效数据的浮点归约顺序，可能引入末位漂移；`np.where` 全 True 时与原数组逐位一致 |
| **D5** | 形状契约三层：`_load_from_pandas`（index/columns/dtype）、`load()`（数组 shape/dtype）、`setup()`（手工 loader 复核） | 只在 DataLoader 构造时校验 | 手工 `DataLoaderV3()` + 属性赋值、pickle 两条路径会绕过 |
| **D6** | 只校验形状/索引/列；数值 dtype 仅约束价格/因子；掩码 dtype 不强制 | 强制掩码 bool | 既有调用方可能传 0/1；强制会引入无收益的破坏性变更 |
| **D7** | 无效 `close` 值不在本批；`price_guard.close_value_policy="caller_responsible"` | 严格有限正数校验（原方案） | 超出 A-01c 授权；会拒绝含停牌 NaN 的数据；且与"逐标的"M-B 冲突（RESEARCH Step 2 P1） |
| **D8** | `limitations` 升 **1.4**，恰 16 键，新增 `price_guard`（4 字段） | 保持 1.3、不声明 | 消费者无法从键集判断防护语义；行为变更无声明 |
| **D9** | P-015 不变（1.3）；`CaseSpec` 无新字段；B1-B5 复跑读数不变 | 升 1.4 / 增加防护字段 | P-015 规格只覆盖 close 且价格全有效；未验证语义不得进入对拍 |
| **D10** | `ref_rebalance_kernel` 与内核同步实现无效价语义 | 参考实现不改 | 差分测试会失真；参考实现是内核镜像 |
| **D11** | 新增 `tests/test_a01c_v3_price_validity.py`（17 函数 T-01..T-17）；同步 4 个既有 schema 断言 | 只改既有测试 | 新行为需独立回归面；键集同步是接口变更强制项；17 项含 load() 反例与两种卖侧路径 |
| **D12** | 不新增配置键；无效价防护始终开启 | `price_guard=True/False` 开关 | 无效价防护是正确性底线，不应可关闭；关闭会产生 NaN 结果 |

---

## 3. 详细设计

### 3.1 数据契约（DataLoaderV3）

**构造入口** `from_pandas_dataframes` → `_load_from_pandas` 开头校验：

1. `close` 必须是 `pd.DataFrame`、非空（≥1 行、≥1 列）、数值 dtype。
2. 可选 `open/high/low/volume`：必须是 `pd.DataFrame`；`index.equals(close.index)`、`columns.equals(close.columns)`；数值 dtype。
3. `factor_dict`：每个值为 `pd.DataFrame`，同上对齐；数值 dtype。
4. `buyable/sellable`：同上对齐；不校验 dtype。

失败消息格式：`"<field> 与 close 不对齐：<原因>（期望 shape=..., 实际 ...）"`，含字段名与首个差异信息。

**反序列化入口** `load()`：恢复后调用 `validate_arrays()`：

- `"close"` 必须在 `price_data` 中；`dates/stocks` 非空；**尺寸真相源 = `close.shape`**，`n_dates/n_stocks` 只做交叉校验（手工 loader 须显式设置）；
- 所有 `price_data` 数组 shape == `(n_dates, n_stocks)`、数值 dtype；
- `factor_data` 同上；
- `mask_data` 仅 shape；
- 失败 `ValueError`（不静默截断/reshape）。

**引擎入口** `setup()`：调用 `dl.validate_arrays()`（覆盖手工构造），并在 `execution_price="open"` 时保留 `"open" in price_data` 检查。异常先于信号/仓位初始化。

### 3.2 内核无效价语义（`_rebalance_kernel` / `_trade_cost`）

```python
valid_prices = np.isfinite(prices) & (prices > 0.0)

# 目标：仅有效价格且被选中
if selected[i] and valid_prices[i]:
    target[i] = target_value_per_stock / prices[i]

# 持仓且价格无效：保持现状（不交易）
for i in range(n_stocks):
    if positions[i] > 0.0 and not valid_prices[i]:
        target[i] = positions[i]

# sellable=False：仅有效价格才强制清零（既有语义不变）
for i in range(n_stocks):
    if (not sellable_mask[i]) and positions[i] > 0.0 and valid_prices[i]:
        target[i] = 0.0

# 整手：仅对有效价格的目标取整；无效价持仓保持原数量
if lot_rounding:
    for i in range(n_stocks):
        if target[i] > 0.0 and valid_prices[i]:
            target[i] = np.floor(target[i] / lot_size) * lot_size
```

现金与成本：

```python
# _trade_cost：无效价标的跳过（避免 0×NaN / 负数成本）
for i in range(len(trade_positions)):
    if not (np.isfinite(prices[i]) and prices[i] > 0.0):
        continue
    ...

# 现金：np.where 屏蔽无效价，有效数据逐位不变
cash_delta = np.sum(np.where(valid_prices, trade_positions * prices, 0.0))
new_cash = cash - cash_delta - trade_costs
```

**cash_guard 三处现金净额**（L327 trial / L350 mid / L362-376 最终结算）全部替换为：

```python
cash_delta = np.sum(np.where(valid_prices, trade_positions * prices, 0.0))
new_cash = cash - cash_delta - trade_costs
```

非 guard 分支（L381-393）同式。**任一处遗漏**都会让无效价的 `0×NaN` 进入现金；T-06 专门覆盖守卫开启下的无效价。

**有效数据零漂移论证**：所有新增分支以 `valid_prices` 为条件；有效数据下 `valid_prices` 全 True，算术表达式、顺序与归约方式均与旧实现逐字一致。golden + reference-diff 双门验证。

### 3.3 语义表

| 场景 | 无效价标的 | 有效价标的 |
|---|---|---|
| 未持仓、被选中 | 目标 0，不买入；权重留现金 | 正常买入 |
| 未持仓、未选中 | 0 | 0 |
| 持仓、被选中 | 保持持仓，不交易 | 正常调仓 |
| 持仓、未选中 | 保持持仓，不交易（延迟到下次再平衡）；**不释放现金** | 正常卖出 |
| 持仓、`sellable=False` | 保持持仓（无有效价可执行） | 目标 0（既有语义） |
| 成本/佣金下限 | 不计费（无成交） | 正常 |
| 整手 | 不取整（保持原数量） | 正常取整 |

### 3.4 `limitations` schema 1.4

键集（恰 16，顺序固定）：

```
schema_version, purpose, unsupported_features, selection_rule, tie_break,
execution_timing, execution_price, signal_timing, signal_lag,
cost_model, cost_components, lot_rounding, lot_size, cash_guard,
masks_applied, price_guard
```

```python
"price_guard": {
    "validity_rule": "finite_positive",
    "invalid_policy": "untradable_per_stock",
    "shape_validation": "strict",
    "close_value_policy": "caller_responsible",
}
```

- `schema_version` = `"1.4"`；模块常量 `V3_LIMITATION_SCHEMA_VERSION`。
- `close_value_policy` 明示无效 close 仍可能 NaN，不构成防护承诺。

### 3.5 P-015 / 参考实现 / 调用点

- P-015：`_spec.py` 无改动；B1-B5 价格全有效，读数不变；`verify_p015` 28+1。
- `ref_rebalance_kernel`：镜像 §3.2（目标/卖出/整手/成本/现金），新增无效价对拍用例。
- 内核签名不变（18 参数），所有既有调用点零迁移。
- 引擎 `_rebalance_vectorized` 不改价格选择逻辑，只依赖内核新语义（加一行注释）。

---

## 4. 数学与边界

- **稀释恒等式**：设有效选中数 `k_valid ≤ n_selected`，则投入股票的总目标市值 ≤ `last_pv × k_valid/n_selected`，差额留在现金；不补位。
- **卖侧延迟**：持仓市值按 `close` 盯市不变；现金不变；下一次再平衡若价格恢复有效则正常卖出。
- **`+inf`**：`valid=False`，不交易；不会出现 `0×inf`。
- **`-inf` / 负数 / 0**：`valid=False`；不产生负回款。
- **`close` 无效**：不在防护范围；NAV 可能 NaN（声明）。
- **持仓符号**：V3 为 long-only（期货/负持仓**配置**已在 `__init__` 拒绝；运行时持仓从 0 起由内核维护为非负）；卖侧保护只处理 `positions > 0`。

---

## 5. 兼容性与风险

| 风险 | 等级 | 缓解 |
|---|---|---|
| 内核改动引入有效数据末位漂移 | P1 | 有效分支逐字不变 + `np.where` 全 True 同数组；golden 零重录 + reference-diff |
| 既有调用方传不对齐的矩阵 | P2 | 新契约显式 fail-fast；预期转红即修复调用方；本仓现有构造点已抽查为对齐夹具（T-07..T-10 留证） |
| 手工 loader 绕过 DataLoader 校验 | P2 | 引擎 `setup()` 复核 |
| 受阻卖出不释放现金：同日新买入可能透支（V3 既有负现金语义，有限值） | P2 | 文档声明；T-04/T-05 在 `cash_guard=True` 下断言非负；默认不改 |
| 无效价（含 0）且 `sellable=False` 的持仓由"强制清零卖出"变为"保留" | P3 | 属无效数据行为修正；golden/跨引擎复跑确认有效数据零漂移 |
| 无效 close 仍 NaN | P2（已知） | `price_guard.close_value_policy` 声明；O-A01c-1 |
| `sellable=False` 与无效价交互 | P3 | 语义表 + T-05/T-14 |
| 掩码 0/1 int 被误用 | P3 | 不强制 dtype（D6）；形状契约仍生效 |

---

## 6. 测试设计（T-01..T-17）

| ID | 断言 |
|---|---|
| T-01 | `open[1]` NaN、有效标的正常买入：无效标的不建仓、现金不 NaN、净值有限；数值断言 `pos_valid×open[1] == capital×(k_valid/n_selected)`（成本 0） |
| T-02 | `open[1]` 0 / 负数 / `-inf`：同上 |
| T-03 | `open[1]` `+inf`：不建仓、现金不为 inf/NaN |
| T-04 | 持仓 + 未选中 + `open` 无效（`cash_guard=True`）：持仓保留、现金非负（受阻卖出不释放现金） |
| T-05 | 持仓 + `sellable=False` + `open` 无效（`cash_guard=True`）：持仓保留（不按无效价强平） |
| T-06 | 无效价 + `cash_guard=True` / `lot_rounding=True` / `cost_model="components"`：结果有限、无幽灵佣金；覆盖 guard 三处现金净额 |
| T-07 | DataLoader 构造：`open` shape 与 close 不一致 → `ValueError` |
| T-08 | DataLoader 构造：index / columns 不一致 → `ValueError` |
| T-09 | factor / mask shape 不一致、价格 object dtype → `ValueError` |
| T-10 | 手工 `DataLoaderV3()` 矩阵 shape 不一致 → `setup()` `ValueError` |
| T-11 | `limitations` schema 1.4 恰 16 键；`price_guard` 4 字段 |
| T-12 | golden G5 默认复跑容差内不变；`tests/golden/` 零 diff |
| T-13 | 内核 ↔ `ref_rebalance_kernel` 无效价差分：逐位一致、结果有限 |
| T-14 | 持仓 + 被选中 + `open` 无效：持仓保留、不补仓（与 T-04 未选中路径区分） |
| T-15 | 有效数据下 `execution_price="open"` 与 A-01b3 行为一致（回归） |
| T-16 | 4 个既有测试文件的键集/schema 断言同步（a01a/a01b/a01b2/a01b3） |
| T-17 | `DataLoaderV3.load()` 反例：pickle 中矩阵 shape/dtype 不一致或缺 close → `ValueError` |

---

## 7. ADR-0010 三问

1. **放哪层？** Layer-1（运行时正确性 + 数据契约 + 声明）；无新服务/依赖。
2. **激活条件？** 始终开启；仅当数据含无效执行价或矩阵不对齐时可见。
3. **未激活副作用 = 0？** 有效数据数值 0 漂移；声明副作用 = `limitations` 升 1.4（版本化、CHANGELOG 记录）。

---

## 8. Step 4 复审记录

**第一轮（2026-12-06，独立 agent，未参与写作）**：**PASS-WITH-COMMENTS**——0 P1 / 4 P2 / 3 P3。P1 为 cash_guard 三处现金净额漏列（已修：L327/L350/L362-376 + T-06）；P2 为唯一性校验越界、`load()` 反例缺失、`-inf`/持仓被选中缺测、稀释无数值断言；P3 为 close 必在、构造点数字无证据、lot 伪代码缺 for。全部回写。

**第二轮（同日，同一审查 agent 复核）**：**PASS**——P1/P2 清零；仅 P3 措辞（负持仓配置拒绝 vs 运行时非负）已修，无新增 P1/P2。
