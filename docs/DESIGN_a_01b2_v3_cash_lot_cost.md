# DESIGN — A-01b2 V3 账务与成本边界（cash_guard / lot_size / cost_components / limitations 1.2）

> **批次**：A-01b2（A-01b 的第二个子批；A-01b1 已关闭）
> **日期**：2026-12-05
> **状态**：**Step 3 完成；Step 4 独立复审 PASS-WITH-COMMENTS**（0 P1 / 0 P2 / 7 P3，已回写，见 §16）——**可进 Step 5**。未写代码、未改 fixture、未提交。
> **上游**：[RESEARCH_a_01b2 §0/§4/§5/§6/§13](RESEARCH_a_01b2_v3_cash_lot_cost.md)（Step 2 复审 **PASS-WITH-COMMENTS，0 P1 / 2 P2 / 6 P3 已回写**）；[DESIGN_a_01b §2 D1/D12、§13 U-A01b-4/5/6/8/11](DESIGN_a_01b_v3_execution_semantics.md)；[CHECKLIST_a_01b §14.5](CHECKLIST_a_01b_v3_execution_semantics.md)；[PROGRESS §3.134](PROGRESS.md)。
> **基线**：代码语义基线 `a798c71`；文档基线 `2cf9ebc`；工作树仅 A-01b2 RESEARCH + PROGRESS 两处 docs 变更。
> **范围裁决**：A-01b2 只做**现金守卫 + 100 股整手 + 成本成分**三项；**默认值全部保持现状**；`execution_price="open"` 不纳入（U-A01b-11 继续挂起）。

---

## 0. 结论摘要

A-01b2 的目标不是“让 V3 变成 V2”，而是把三项**已声明但不可配置**的账务语义变成**可选、可声明、可对拍**：

1. **现金守卫**：默认仍关；`cash_guard=True` 时，再平衡按**可用现金**缩放买单，使扣除费用后 `new_cash >= 0`；卖出不缩放（退出不被阻断）。
2. **整手**：默认仍关；`lot_rounding=True` 时，多头目标与买入增量按 `floor(qty/lot_size)*lot_size` 取整；卖出零股不受限（A 股规则）。
3. **成本成分**：默认仍 `flat_rate`；`cost_model="components"` 时按“佣金（含每笔下限）+ 印花税（卖出单边）+ 过户费（双边）+ 滑点（双边）”逐股票计费。
4. **结果声明**：`limitations` 升 **schema `1.2`**（14 键），`cash_guard`/`lot_rounding`/`cost_model` 改为**运行时值**，新增 `lot_size` 与 `cost_components`。

**不变的边界**：

- 默认 `cash_guard=False`、`lot_rounding=False`、`lot_size=100`、`cost_model="flat_rate"`；**默认路径数值与 A-01b1 逐位一致**。
- `_rebalance_kernel` **签名必须扩展**（新增 9 个标量参数）；`_reference_impl.ref_rebalance_kernel` 同步；`_spec._simulate` 默认路径数值不变。
- `metrics_method` 6 键不变；`execution_timing` 仍 `"same_close"`；`signal_lag`/`mask_policy` 语义不变。
- `execution_price="open"`、融资成本/利率曲线、强平、`sellable_mask=False` 清零语义、`value_buffer` 均不纳入。

**预期门禁影响**：

| 门禁 | 预期 |
|---|---|
| golden G4/G5 | **零重录**（默认关闭；flat 成本路径逐位一致） |
| cross-engine 5 例 | **零变化**（常量价/零费用/持仓已 100 倍数） |
| P-015 B1-B5 | 数值**零变化**；`SPEC_VERSION` 升 1.2 后需重导出（读数一致） |
| `test_a01a` / `test_a01b` | 精确键集 1.1→1.2、12→14 键；值断言更新 |
| 新测试 | 1 个新文件（约 16 例） |
| 全量 collect | 1711 → 约 1727 |

---

## 1. 问题与目标

### 1.1 问题

A-01b1 已让 V3 的时点与掩码可配置、可声明；但账务三项仍是静态声明：

- `new_cash` 无下限（C-A01b2-5），首个再平衡日满仓扣费即负（C-A01b2-6），价格下跌补仓二次放大（C-A01b2-7）；
- 目标股数为连续 float（C-A01b2-11），无 100 股整手；
- 成本只有单一 `cost_rate`（C-A01b2-17），无佣金下限/印花税/过户费/滑点；
- `limitations` 三项为模块常量（C-A01b2-23），启用与否都无法声明。

### 1.2 目标（A-01b2）

| 目标 | 可验证出口 |
|---|---|
| 现金守卫可开启且 `new_cash >= 0` | T-A01b2-01/02/03/13 |
| 整手可开启且多头 `floor` 到 `lot_size` | T-A01b2-04/05/06/13 |
| 成本成分可开启且与参考实现一致 | T-A01b2-07/08/09/16 |
| 默认路径数值零变化 | T-A01b2-10/14 + E1 golden/P-015 |
| 结果准确声明运行时账务口径 | T-A01b2-11/12 |
| 非法配置 fail-fast | T-A01b2-06/15 |

### 1.3 非目标（另立或更后）

- `execution_price="open"` / 次日开盘成交（U-A01b-11）；
- 融资成本/利率曲线、保证金账户、强平；
- `value_buffer` 独立配置（守卫已覆盖“留现金”目标）；
- `sellable_mask=False` 的“清零 vs 持有”（O-A01a-1）；
- 组合级订单/部分成交/拒单重试；
- V2 成本默认值校准（O-A01b2-2）；
- `±inf` 输入校验（O-A01a-3）。

---

## 2. 关键决策（D1-D14）

| ID | 决策 | 选择 | 理由 | 拒绝的替代 |
|---|---|---|---|---|
| **D1** | 三项默认值 | **`cash_guard=False`、`lot_rounding=False`、`lot_size=100`、`cost_model="flat_rate"`** | 延续 DESIGN_a_01b D12 / U-A01b-8：翻默认会改 G5/P-015，红→绿不可归因 | 默认全开（爆炸半径过大） |
| **D2** | 现金守卫算法 | **缩买单**：`s ∈ [0,1]` 二分 20 次，只缩放买入增量；卖出不缩 | 保住退出路径；对 flat/components 统一；单调可检索 | 拒单（任意）、融资成本（需利率曲线）、仅加 buffer（不保证 ≥0）、闭式解（components+佣金下限下不精确，RESEARCH U-A01b2-2 原案）、少量定点迭代（RESEARCH U-A01b2-4 原案，不保证 ≥0） |
| **D3** | 守卫与整手顺序 | **先目标整手 → 计算买卖 → 缩买单（每次缩后按 lot 取整）→ 重算费用** | 避免“先缩后整”把买单缩成 0；保证最终增量仍为 lot 倍数 | 先缩后整（可能整成 0）、只缩不整（破坏整手） |
| **D4** | 守卫作用域 | 可用现金 = `cash + 卖出回款 − 卖出费用`；买入费用必须由可用现金覆盖 | 卖出回款本就属于可用资金；只限制买入才不阻断退出 | 只看 `cash`（过低）、看 `last_pv`（与现金脱节） |
| **D5** | 整手语义 | 多头目标 `floor(qty/lot)*lot`；买入增量 `floor(buy/lot)*lot`；**卖出不整手** | 与 V2 多头一致；A 股卖出允许零股（S3/S4） | 四舍五入（可超买）、卖出也 floor（可能卖不掉零股） |
| **D6** | 成本模型 | `cost_model: "flat_rate"|"components"`；`cost_components` 五字段：`commission_rate=0.0003`、`commission_min=5.0`、`stamp_tax_rate=0.0005`（卖出）、`transfer_fee_rate=0.00001`（双边）、`slippage_pct=0.001`（双边） | 结构对齐 V2/现行规则；默认 flat 保持兼容 | 默认 components（G5/P-015 必变）、只加 `cost_rate` 别名（无结构） |
| **D7** | 佣金下限口径 | **逐股票、每交易日一笔**；组合合计只用于现金约束 | 外部规则是“单笔不足 5 元按 5 元”（S6）；V3 无订单概念，以股票×日近似 | 组合级一次（低估下限）、按成交笔数（V3 无此概念） |
| **D8** | 内核签名 | **扩展为 18 个标量参数**（原 9 + `cash_guard`、`lot_size`、`lot_rounding`、`cost_model_code`、`commission_rate`、`commission_min`、`stamp_tax_rate`、`transfer_fee_rate`、`slippage_pct`；`cost_rate` 保留） | 单一内核保持单一真相源；numba 对标量友好；避免双内核漂移 | 新增第二内核（重复选股逻辑）、参数字典/数组（可读性与 typing 风险） |
| **D9** | 成本助手 | 模块级 `@njit _trade_cost(trade_positions, prices, ...)`；flat 分支与旧公式**同序同运算** | 守卫需要反复算成本；flat 路径逐位一致（G5 零重录） | 内核内联两遍（重复）、Python 回调（numba 不支持） |
| **D10** | schema 版本 | **`1.2`**，非空结果恰 **14 键**；新增 `lot_size`、`cost_components`；`cost_components` 为按 mode 的嵌套 dict | 形状变更必须升版；嵌套避免 5 个顶层键污染 | 保持 1.1（消费者无法区分）、把 5 个费率摊平到顶层（18 键） |
| **D11** | P-015 规格 | `SPEC_VERSION="1.2"`；`CaseSpec` 新增 `cash_guard=False`/`lot_rounding=False`/`lot_size=100`/`cost_model="flat_rate"` + 5 费率；`_simulate` 默认路径不变；启用新语义时 `NotImplementedError` | 声明面同步；旧 1.1 meta 明确拒绝；默认读数零变化 | 保持 1.1（规格与 V3 配置面脱节）、静默忽略新字段（假对拍） |
| **D12** | 调用点迁移 | 7 处直接内核调用 + 5 处 ref 调用 + 2 个精确键集测试 + 2 个 schema 值断言 | 签名变更必须全量迁移；测试是契约 | 兼容层 wrapper（隐藏签名变更） |
| **D13** | 默认零变化 | 默认关闭下 golden G4/G5、cross-engine、P-015 **数值零变化** | flat 路径同序；整手/守卫未激活；默认参数等价 | 借机翻默认（不可归因） |
| **D14** | `execution_price` | **不纳入**；仍 `"same_close"` | 与现金/整手/成本耦合；U-A01b-11 挂起 | 顺手做 next-open（范围越界） |

---

## 3. 设计细节

### 3.1 配置面（V3 裸 dict）

`VectorBacktestEngine.__init__`（[engine_v3_vector.py L284-324](../core/engine_v3_vector.py#L284-L324)；`signal_lag`/`mask_policy` 校验在 L309-323）在现有校验之后新增：

| 键 | 类型 | 默认 | 合法值 | 校验 |
|---|---|---|---|---|
| `cash_guard` | `bool` | **`False`** | `True`/`False` | 严格 bool（拒 `0/1`）；否则 `ValueError` |
| `lot_rounding` | `bool` | **`False`** | `True`/`False` | 严格 bool；否则 `ValueError` |
| `lot_size` | `int` | **`100`** | `>= 1` | 非 bool、整数（`np.integer` 归一为 `int`）；否则 `ValueError` |
| `cost_model` | `str` | **`"flat_rate"`** | `"flat_rate"`/`"components"` | 其他值 `ValueError` |
| `cost_components` | `dict` | 见 D6 | 五个已知键，值有限非负 | 未知键/负值/非数值 → `ValueError`；缺省键补默认 |
| `cost_rate` | `float` | 0.001（沿用） | 任意（本批不加校验） | 保持现状，避免破坏既有调用；`__init__` 存 `self._cost_rate` 供内核与 limitations 同源读取 |

伪代码：

```python
# __init__：在 signal_lag/mask_policy 校验之后
cash_guard = self.cfg.get("cash_guard", False)
if not isinstance(cash_guard, bool):
    raise ValueError(f"cash_guard 必须为 bool，当前为 {cash_guard!r}")
self._cash_guard = cash_guard

lot_rounding = self.cfg.get("lot_rounding", False)
if not isinstance(lot_rounding, bool):
    raise ValueError(f"lot_rounding 必须为 bool，当前为 {lot_rounding!r}")
self._lot_rounding = lot_rounding

lot_size = self.cfg.get("lot_size", 100)
if isinstance(lot_size, bool) or not isinstance(lot_size, (int, np.integer)) or int(lot_size) < 1:
    raise ValueError(f"lot_size 必须为正整数，当前为 {lot_size!r}")
self._lot_size = int(lot_size)

cost_model = self.cfg.get("cost_model", "flat_rate")
if cost_model not in {"flat_rate", "components"}:
    raise ValueError("cost_model 必须为 'flat_rate' 或 'components'，"
                     f"当前为 {cost_model!r}")
self._cost_model = cost_model

DEFAULT_COMPONENTS = {
    "commission_rate": 0.0003,
    "commission_min": 5.0,
    "stamp_tax_rate": 0.0005,
    "transfer_fee_rate": 0.00001,
    "slippage_pct": 0.001,
}
raw_components = self.cfg.get("cost_components")
if raw_components is None:
    raw_components = {}
if not isinstance(raw_components, dict):
    raise ValueError(f"cost_components 必须为 dict，当前为 {type(raw_components).__name__}")
unknown = set(raw_components) - set(DEFAULT_COMPONENTS)
if unknown:
    raise ValueError(f"cost_components 含未知键: {sorted(unknown)}")
components = {**DEFAULT_COMPONENTS}
for key, value in raw_components.items():
    if isinstance(value, bool) or not isinstance(
        value, (int, float, np.integer, np.floating)
    ):
        raise ValueError(f"cost_components[{key!r}] 必须为数值，当前为 {value!r}")
    if not np.isfinite(value) or value < 0:
        raise ValueError(f"cost_components[{key!r}] 必须为有限非负数，当前为 {value!r}")
    components[key] = float(value)
self._cost_components = components
self._cost_model_code = 0 if cost_model == "flat_rate" else 1
self._cost_rate = float(self.cfg.get("cost_rate", 0.001))   # 单一来源
```

> `cost_rate` 仍从 `self.cfg.get("cost_rate", 0.001)` 在 `__init__` 读取并存为 `self._cost_rate`；flat 模式只用它，components 模式忽略它（`limitations.cost_components.mode` 说明）。内核与 `limitations` 共用该字段，避免两处读取漂移。

### 3.2 内核签名与成本助手

**新签名（18 参数，顺序固定）**：

```python
@njit
def _rebalance_kernel(
    positions, cash, last_portfolio_value, signal, prices,
    buyable_mask, sellable_mask, top_n,
    cost_rate,
    cash_guard, lot_size, lot_rounding,
    cost_model_code,
    commission_rate, commission_min, stamp_tax_rate,
    transfer_fee_rate, slippage_pct,
):
```

> 前 9 个参数保持原顺序（`cost_rate` 仍在第 9 位）；新增 9 个全部显式传入，**不使用 Python 默认参数**（避免 numba 默认参数 typing 风险）。

**成本助手**：

```python
@njit
def _trade_cost(trade_positions, prices, cost_model_code, cost_rate,
                commission_rate, commission_min, stamp_tax_rate,
                transfer_fee_rate, slippage_pct):
    total = 0.0
    for i in range(len(trade_positions)):
        amount = abs(trade_positions[i]) * prices[i]
        if amount == 0.0:
            continue
        if cost_model_code == 0:           # flat_rate
            total += amount * cost_rate    # 与旧公式同序：abs(delta)*price*rate
        else:                              # components
            commission = amount * commission_rate
            if commission < commission_min:
                commission = commission_min
            total += commission
            total += amount * transfer_fee_rate
            total += amount * slippage_pct
            if trade_positions[i] < 0.0:   # 卖出单边印花税
                total += amount * stamp_tax_rate
    return total
```

> `_trade_cost` 在 `_rebalance_kernel` 内被调用两次（无守卫时一次；守卫时二分内多次）。numba 会内联；`NUMBA_DISABLE_JIT=1` 回退为纯 Python，语义一致。

### 3.3 整手语义

在内核中，目标仓位计算完成后（原 L183-191），插入：

```python
# 目标整手（仅多头；卖出零股不受限）
if lot_rounding:
    for i in range(n_stocks):
        if target_positions[i] > 0.0:
            target_positions[i] = (
                np.floor(target_positions[i] / lot_size) * lot_size
            )
```

- 目标 < 1 手 → 0（清仓）；这是“不能买零股”的自然结果，与 V2 `floor` 一致。
- `sellable_mask=False` 的强制清零在整手之前/之后都设为 0，不受整手影响。
- 卖出侧不取整：`target_positions[i] < positions[i]` 时，减仓可以出现零股（A 股允许卖出零股）。

### 3.4 现金守卫算法

**位置**：整手之后、最终成本计算之前。

```python
# 拆分买入增量与卖出减量
buy = np.zeros(n_stocks, dtype=np.float64)
sell = np.zeros(n_stocks, dtype=np.float64)
for i in range(n_stocks):
    delta = target_positions[i] - positions[i]
    if delta > 0.0:
        buy[i] = delta
    elif delta < 0.0:
        sell[i] = -delta

def _apply(scale):                     # 伪代码；实施时展开为独立 @njit helper 或内核内循环
    t = positions.copy()               # （numba 不支持在 @njit 内定义嵌套 def）
    for i in range(n_stocks):
        b = buy[i] * scale
        if lot_rounding:
            b = np.floor(b / lot_size) * lot_size
        t[i] = positions[i] + b - sell[i]
    cost = _trade_cost(t - positions, prices, ...)
    new_cash = cash - np.sum((t - positions) * prices) - cost
    return new_cash, t

if cash_guard:
    new_cash, t = _apply(1.0)
    if new_cash < 0.0:
        lo, hi = 0.0, 1.0
        for _ in range(20):            # 二分 20 次，精度 ~1e-6
            mid = 0.5 * (lo + hi)
            c, _t = _apply(mid)
            if c < 0.0:
                hi = mid
            else:
                lo = mid
        new_cash, t = _apply(lo)
        target_positions = t
else:
    cost = _trade_cost(target_positions - positions, prices, ...)
    new_cash = cash - np.sum((target_positions - positions) * prices) - cost
```

**性质**：

- 卖出量 `sell[i]` 不随 `scale` 变化 → 退出不被阻断。
- `scale` 只缩买入增量；在 `lot_rounding=True` 时每次缩后再次 `floor` 到 lot，保证买入增量仍为整手。
- 二分单调：`scale` 增大 → 买入不减 → 成本不减 → `new_cash` 不增。
- **边界**：若 `_apply(0.0)` 仍为负（卖出固定费用 > `cash + 卖出回款`，仅极端小金额/低价股可能出现），守卫无法通过缩买入修复；此时接受该残差，并在 §5 登记。常规价格/整手场景不触发。

> **与“满仓”的关系**：守卫不改变 `last_pv` 规模基准，只在现金不足时缩买单；默认关闭时路径与 A-01b1 完全一致。
> **浮点重构注记（Step 4 F-6）**：`cash_guard=True` 路径的持仓为 `positions + floor(buy×s/lot)×lot − sell` 重构值；scale=1.0 未缩时与 guard=False 的 target 数组可能有末位浮点差。**不承诺 guard 开/关逐位一致**；I1/I2/T02 均按语义断言（`cash >= 0`、卖出量相同、增量 lot 倍数）。

### 3.5 成本成分

| 字段 | 默认 | 方向 | 公式 |
|---|---|---|---|
| `commission_rate` | 0.0003 | 双边 | `max(amount×rate, commission_min)` |
| `commission_min` | 5.0 | 每股票每日 | 佣金下限 |
| `stamp_tax_rate` | 0.0005 | **卖出单边** | `amount×rate`（`trade < 0`） |
| `transfer_fee_rate` | 0.00001 | 双边 | `amount×rate` |
| `slippage_pct` | 0.001 | 双边 | `amount×rate` |

- `amount = |trade| × price`；每只股票独立计算，再求和。
- `flat_rate` 模式忽略五字段，只用 `cost_rate`；`limitations.cost_components.mode` 区分。
- 费率默认值来源：佣金上限 0.3%/下限 5 元（S4/S6）、印花税 0.05% 推算（S5）、过户费 0.01‰ 双边（S7）、滑点沿用 V2 0.001（C-A01b2-20）。**不声称这些默认值是“最优”**，只作为可复核的 opt-in 口径。
- **与 V2 的结构差异（显式声明）**：① 不含 V2 的 `exchange_fee`（期货专用，股票场景恒 0，见 [execution.py L412-414](../core/execution.py#L412-L414)）；② **新增 V2 未建模的过户费**（按 S7 现行规则 0.01‰ 双边）；③ 印花税默认 0.0005 与 V2 的 0.001 有意不同（现行规则 halved）。

### 3.6 `limitations` schema 1.2

**14 键（顺序固定）**：

```python
limitations = {
    "schema_version": "1.2",
    "purpose": self.purpose,
    "unsupported_features": list(self.unsupported_features),
    "selection_rule": V3_SELECTION_RULE,
    "tie_break": V3_TIE_BREAK,
    "execution_timing": V3_EXECUTION_TIMING,                 # "same_close"
    "signal_timing": V3_SIGNAL_TIMING if self._signal_lag == 0 else V3_SIGNAL_TIMING_LAGGED,
    "signal_lag": self._signal_lag,
    "cost_model": self._cost_model,                          # 运行时值
    "cost_components": (
        {"mode": "flat_rate", "rate": self._cost_rate}
        if self._cost_model == "flat_rate"
        else {"mode": "components", **self._cost_components}
    ),
    "lot_rounding": self._lot_rounding,                      # 运行时值
    "lot_size": self._lot_size,                              # 新增，恒在
    "cash_guard": self._cash_guard,                          # 运行时值
    "masks_applied": {
        "buyable": "buyable" in dl.mask_data,
        "sellable": "sellable" in dl.mask_data,
        "policy": self._mask_policy,
    },
}
```

**兼容性**：

- 12 → 14 键（新增 `lot_size`、`cost_components`）；`cash_guard`/`lot_rounding` 从常量变运行时 bool；`cost_model` 从常量变运行时 str。形状变更 → schema 必须升 1.2。
- `cost_components` 的嵌套形状随 mode 变（flat 2 键 / components 6 键），消费者必须先读 `mode`；schema 版本覆盖该变化。
- 空结果仍返回 `{}`，不含 `limitations`（沿用）。
- `metrics_method` 6 键不变。

### 3.7 P-015 规格 1.2

**变更**：

```python
SPEC_VERSION = "1.2"

@dataclass(frozen=True)
class CaseSpec:
    ...
    cash_guard: bool = False
    lot_rounding: bool = False
    lot_size: int = 100
    cost_model: str = "flat_rate"
    commission_rate: float = 0.0003
    commission_min: float = 5.0
    stamp_tax_rate: float = 0.0005
    transfer_fee_rate: float = 0.00001
    slippage_pct: float = 0.001
```

`_simulate`：

```python
if spec.cash_guard or spec.lot_rounding or spec.cost_model != "flat_rate":
    raise NotImplementedError(
        "P-015 规格仅覆盖默认账务口径（flat/no-lot/no-guard）；"
        "启用新语义需扩展 _simulate 与 verify_p015 断言"
    )
```

- 默认路径（B1-B5）数值不变；`export_case` 把新字段写入 engine config（默认关闭）。
- `write_meta` 写 `spec_version=1.2` + 新字段；`load_meta` 要求 `"1.2"`，旧 1.1/1.0 meta 明确拒绝。
- `verify_p015.py` 断言逻辑不变；重导出 B1-B5 后 28 断言 + 1 豁免读数应与 1.1 完全一致（默认关闭）。

> **替代**：保持 1.1、不加字段。拒绝理由：规格与 V3 配置面脱节，未来启用新语义时无声明面；代价是一次重导出（读数不变）。

### 3.8 调用点迁移

**内核直接调用（7 处）**：

| 文件 | 位置 | 处理 |
|---|---|---|
| `core/engine_v3_vector.py` | `_rebalance_vectorized` L500 | 传 18 参数（从 `self._*` 读） |
| `tests/test_a01a_v3_direction_semantics.py` | L56、L214 | 补默认参数（flat/no-lot/no-guard） |
| `tests/test_numba_jit_performance.py` | L82、L135、L143 | 补默认参数 |
| `tests/test_reference_diff.py` | `_run_kernel` helper L112 | helper 补默认参数并透传 |

**参考实现调用（5 处）**：`test_a01a` L73；`test_reference_diff` L128/L149/L167/L188（通过 helper）。`ref_rebalance_kernel` 同步 18 参数。

**精确键集/值断言（2 文件）**：`test_a01a` L19-32/L148-160；`test_a01b` L24-37/L202-213 → 升 1.2 / 14 键 / 运行时值。

**其余调用方**：`_golden_cases`、`cross_engine`、`engine_v3`、`v3_engine_integration`、`metrics_single_source`、`p2_v3_alignment`、`tools/benchmark`、`export_case` 只构造引擎/loader，**默认关闭 → 零改动**（除非新增测试显式开启）。

---

## 4. 数据流与控制流

```text
setup(dl)
  └─ _precompute_signals（不变）

run()（不变）
  └─ _rebalance_vectorized(i, top_n)
       ├─ signal_idx = i - signal_lag（不变）
       ├─ masks（不变）
       ├─ prices = close[i]
       └─ _rebalance_kernel(
              positions[i], cash[i], last_pv, signal, prices,
              buyable, sellable, top_n,
              cost_rate,
              cash_guard, lot_size, lot_rounding,
              cost_model_code,
              commission_rate, commission_min, stamp_tax_rate,
              transfer_fee_rate, slippage_pct,
          )
            ├─ 选股 + buyable 过滤（不变）
            ├─ 目标名义额 = last_pv / n_sel（不变）
            ├─ sellable 强制清零（不变）
            ├─ if lot_rounding: 目标 floor 到 lot
            ├─ if cash_guard: 拆 buy/sell → 二分缩 buy → 每次缩后 floor
            ├─ _trade_cost(...) → cost
            └─ new_cash = cash − Σ(delta×price) − cost
  pv[i] = cash[i] + Σ positions[i]×close[i]

_generate_results()
  └─ limitations(schema 1.2: cost_model / cost_components / lot_size / cash_guard / lot_rounding)
```

无新增状态机、无新增 I/O；新增实例字段：`_cash_guard`、`_lot_rounding`、`_lot_size`、`_cost_model`、`_cost_model_code`、`_cost_components`。

---

## 5. 错误处理与边界

| 场景 | 处理 | 用户可见 |
|---|---|---|
| `cash_guard` 非 bool | `__init__` `ValueError` | 启动即失败，消息含当前值 |
| `lot_rounding` 非 bool | `__init__` `ValueError` | 同上 |
| `lot_size` 非正整数/bool/浮点 | `__init__` `ValueError` | 消息含合法范围；`np.int64` 接受并归一 |
| `cost_model` 非合法值 | `__init__` `ValueError` | 消息含合法值 |
| `cost_components` 未知键 | `__init__` `ValueError` | 列出未知键，避免拼写静默 |
| `cost_components` 非 dict | `__init__` `ValueError` | 指出期望类型 |
| `cost_components` 负值/NaN/inf/非数值 | `__init__` `ValueError` | 指出键与当前值 |
| `cash_guard=True` 且买入超现金 | 二分缩买单；`new_cash >= 0`（常规场景） | 结果 reflected `cash_guard=True` |
| `cash_guard=True` 且 `_apply(0)` 仍负 | 接受残差（卖出固定费用 > 现金+回款） | `new_cash` 可能略负；§11 登记为边界 |
| `lot_rounding=True` 且目标 < 1 手 | 目标清 0（不买） | 持仓为 0；不补位 |
| `lot_rounding=True` 且卖出 | 卖出不取整（可零股） | 与 A 股规则一致 |
| `top_n<=0` / `n_selected==0` | 沿用内核早退（守卫/整手不触发） | 不变 |
| 空结果 | `limitations` 不出现；返回 `{}` | 沿用 |
| 默认配置 | flat/no-lot/no-guard | 数值与 A-01b1 逐位一致 |

---

## 6. 不变式（I1-I14）

| ID | 不变式 | 验证 |
|---|---|---|
| I1 | `cash_guard=True` ⇒ 常规场景 `new_cash >= 0`（含费用） | T-A01b2-01/03/13 |
| I2 | `cash_guard` 只缩买入，卖出量与 guard=False 一致 | T-A01b2-02 |
| I3 | `cash_guard=True` 时买入增量（lot 开启）仍为 `lot_size` 倍数 | T-A01b2-13 |
| I4 | `lot_rounding=True` ⇒ 多头目标为 `lot_size` 倍数（floor） | T-A01b2-04 |
| I5 | `lot_rounding=False`（默认）⇒ 连续股数行为不变 | T-A01b2-05/10 |
| I6 | `cost_model="components"` ⇒ 佣金含下限、印花税仅卖出、过户费/滑点双边 | T-A01b2-07/08/09 |
| I7 | `cost_model="flat_rate"` ⇒ 成本与 A-01b1 逐位一致 | T-A01b2-10 |
| I8 | 非空结果 `schema_version=="1.2"`，`limitations` 恰 14 键 | T-A01b2-11 |
| I9 | `limitations` 三项反映运行时配置（非模块常量） | T-A01b2-12 |
| I10 | 默认配置下 golden G4/G5 零重录、cross-engine 零变化 | E1（Step 9） |
| I11 | 默认配置下 P-015 B1-B5 数值零变化；spec 1.2 可重导出 | T-A01b2-14 + `verify_p015` |
| I12 | 内核与 `ref_rebalance_kernel` 在 4 种配置下逐值一致 | T-A01b2-16 |
| I13 | `metrics_method` 6 键不变 | 既有 `test_metrics_single_source` |
| I14 | 非法配置 fail-fast；默认配置不触发任何新异常 | T-A01b2-06/15 |

---

## 7. 替代方案（拒绝记录）

| 方案 | 描述 | 拒绝理由 | 代价 |
|---|---|---|---|
| **M1 只声明不实现** | 只把 limitations 改运行时值，不加语义 | 缺口未修；与 A-01a“只声明”相同 | 零风险但无价值 |
| **M2 默认全开** | `cash_guard=True`、`lot_rounding=True`、`components` | G5 必重录、P-015 改版、cross-engine 重评；红→绿不可归因 | 单批风险过大 |
| **M3 融资成本代替守卫** | 允许负现金 + 按日计息 | 需利率曲线/保证金/强平；V3 无状态机 | 范围爆炸 |
| **M4 拒单代替缩买单** | 现金不足则跳过整次再平衡 | 任意、不可解释；可能长期空仓 | 结果不可控 |
| **M5 只加 `value_buffer`** | 目标名义额乘 0.985 | 缓冲不保证 ≥0（价格下跌补仓仍负）；与可用现金脱节 | 不满足 I1 |
| **M6 先缩后整** | 先按现金缩目标，再 floor | 可能整成 0，买入消失；或整手后仍超现金 | 需二次迭代，逻辑更绕 |
| **M7 整手也作用于卖出** | 卖出 floor 到 lot | A 股允许卖零股；会留下无法卖出的零股 | 与规则不符 |
| **M8 组合级佣金下限** | 全组合合计只收一次 5 元 | 外部规则是“单笔”；会低估小单成本 | 与 S6 不符 |
| **M9 拆成多个内核** | flat/lot/guard/components 各一个 @njit | 选股逻辑重复，漂移风险高 | 维护成本 |
| **M10 参数打包成数组/字典** | 内核只收 `params` 数组 | 可读性差、typing 风险、ref 镜像难核 | 调试成本 |
| **M11 保持 schema 1.1** | 只加字段不升版 | 形状变更（12→14 键）消费者无法区分 | 声明失真 |
| **M12 保持 P-015 1.1** | 不升规格版本 | 规格与 V3 配置面脱节；新语义无声明面 | 未来对拍缺口 |

---

## 8. 测试映射

### 8.1 新增 `tests/test_a01b2_v3_cash_lot_cost.py`（16 例）

| ID | 用例 | 输入 / 断言 | 预期红/绿 |
|---|---|---|---|
| **T-A01b2-01** | `test_cash_guard_prevents_negative_cash_first_rebalance` | 2 股常量价 10/25、10M、`top_n=2`、`rebalance_freq=1`、`cost_rate=0.001`、`cash_guard=True` → 所有 `cash >= 0`；`cash_guard=False` 同日 `cash < 0` | **红**（守卫未实现，cash≈−10k）→ 绿 |
| **T-A01b2-02** | `test_cash_guard_scales_buys_not_sells` | 3 股两日：日 1 选 A/B，日 2 信号切 B/C；`cash_guard=True` → A 的卖出量与 guard=False 相同（全清），B/C 买入被缩 | **红** → 绿 |
| **T-A01b2-03** | `test_cash_guard_price_drop_repurchase` | 日 1 满仓，日 2 价格整体 −10%，`last_pv` 目标仍 10M → 守卫缩补仓，`cash >= 0` | **红**（cash≈−1.001M）→ 绿 |
| **T-A01b2-04** | `test_lot_rounding_floors_long_target` | 1 股、价 12.34、1,000,000、`top_n=1`、`lot_rounding=True` → 持仓 `== 81,000`（floor），`qty % 100 == 0` | **红**（现 81,037.28）→ 绿 |
| **T-A01b2-05** | `test_lot_rounding_off_by_default` | 同数据默认 → 持仓非 100 倍数；`limitations.lot_rounding is False` | 绿（守卫） |
| **T-A01b2-06** | `test_lot_size_validation` | `lot_size=0/-1/True/1.5` → `ValueError`；`np.int64(100)` 接受 | **红**（现无校验）→ 绿 |
| **T-A01b2-07** | `test_components_commission_min` | 单笔金额 1,000、`cost_model="components"` → 佣金 `max(0.3,5)=5`；总成本含下限 | **红**（现 flat 1.0）→ 绿 |
| **T-A01b2-08** | `test_components_stamp_tax_sell_only` | 同金额买/卖 → 卖成本比买多 `amount×0.0005` | **红** → 绿 |
| **T-A01b2-09** | `test_components_transfer_and_slippage` | 买/卖均含 `amount×0.00001` 与 `amount×0.001` | **红** → 绿 |
| **T-A01b2-10** | `test_flat_rate_bitwise_unchanged` | 默认配置、G5 同数据 → 成本与 `abs(delta)×price×0.001` 逐值一致；`final_value` 与 G5.json 一致 | 绿（守卫）→ 确认零重录 |
| **T-A01b2-11** | `test_limitations_schema_1_2` | 默认配置 → `set(limitations)` 恰 14 键；`schema_version=="1.2"`；`cost_components=={"mode":"flat_rate","rate":0.001}`；`lot_size==100`；`lot_rounding is False`；`cash_guard is False` | **红**（现 1.1/12 键）→ 绿 |
| **T-A01b2-12** | `test_limitations_reflect_runtime_config` | `cash_guard=True`、`lot_rounding=True`、`lot_size=50`、`cost_model="components"` → 四字段反映配置；`cost_components.mode=="components"` 且含 5 费率 | **红**（常量）→ 绿 |
| **T-A01b2-13** | `test_cash_guard_with_lot_rounding` | 守卫 + 整手同开 → `cash >= 0`；买入增量 `% lot_size == 0` | **红** → 绿 |
| **T-A01b2-14** | `test_spec_defaults_and_version` | `SPEC_VERSION=="1.2"`；B1-B5 `simulate_v3_spec` 与 V3 engine 默认配置逐值一致；spec 开启 `lot_rounding=True` → `NotImplementedError` | **红**（spec 1.1/无字段）→ 绿 |
| **T-A01b2-15** | `test_invalid_cost_config_rejected` | `cost_model="flat"`、`cost_components={"foo":1}`、负值/NaN → `ValueError` | **红** → 绿 |
| **T-A01b2-16** | `test_kernel_matches_reference_with_new_params` | 参数化 4 配置（flat / guard / lot / components）→ 内核与 `ref_rebalance_kernel` 逐值一致 | **红**（ref 仍 9 参数）→ 绿 |

### 8.2 既有测试（回归）

| 测试 | 期望 | 说明 |
|---|---|---|
| `tests/test_reference_diff.py` | 绿 | `_run_kernel` helper 补 18 参数；ref 同步 |
| `tests/test_numba_jit_performance.py` | 绿 | 3 处直接调用补默认参数；性能不变 |
| `tests/test_a01a_v3_direction_semantics.py` | 绿（改 1.2） | 2 处内核调用 + 5 处 ref 调用；键集/值断言升 1.2 |
| `tests/test_a01b_v3_execution_semantics.py` | 绿（改 1.2） | 键集/值断言升 1.2 |
| `tests/test_engine_v3.py` / `test_v3_engine_integration.py` | 绿 | 默认配置零改动 |
| `tests/test_metrics_single_source.py` | 绿 | `metrics_method` 不变 |
| `tests/test_p2_v3_alignment.py` | 绿 | 结果键子集 |
| `tests/_golden_cases.py` G4/G5 | 绿 | **零重录**（默认关闭 + flat 同序） |
| `tests/test_cross_engine_equivalence.py` | 绿 | 零变化 |
| `scripts/external_benchmark/verify_p015.py` | 绿（手动） | spec 1.2；B1-B5 零数值变化 |
| `tests/test_validation_declaration.py` | 绿 | `KNOWN_LIMITATIONS` 不动（`len==5` 不变） |

### 8.3 TDD 顺序（先红后绿）

1. 写 T-A01b2-01..16：01/02/03/04/06/07/08/09/11/12/13/14/15/16 红；05/10 守卫绿。
2. 改 `engine_v3_vector.py`：配置校验 + `_trade_cost` + 18 参数内核 + 整手 + 守卫 + limitations 1.2 → 01..13/15 绿。
3. 改 `_reference_impl.ref_rebalance_kernel`（18 参数镜像）→ T16 绿。
4. 改 `_spec.py` 1.2 + `export_case.py` 字段 → T14 绿。
5. 迁移 7 处内核调用 + 5 处 ref 调用 + 2 个键集测试 → 既有测试绿。
6. 默认配置复跑 golden/cross-engine/P-015 → 零变化。
7. 文档/口径表/CHANGELOG/PROGRESS → Step 8 前完成。

---

## 9. 兼容性与影响面

### 9.1 行为影响

| 面 | 影响 | 保护 |
|---|---|---|
| 默认 V3 结果 | **零变化**（三项默认关闭） | flat 同序 + 未激活分支；E1 复跑 |
| `limitations` | schema 1.2；14 键；三项变运行时值 | 精确键集测试；a01a/a01b 同步 |
| 内核签名 | 9 → 18 参数 | 7 处直接调用 + 5 处 ref 同步 |
| golden G4/G5 | 零重录 | T10 + E1 |
| cross-engine | 零变化 | E1 |
| P-015 | spec 1.2；B1-B5 零数值变化；旧 1.1 meta 拒绝 | `verify_p015` + 重导出 |
| 性能 | 默认路径多一次 `_trade_cost` 调用/再平衡；守卫关闭无二分 | numba 内联；`<10ms` 复跑 |
| `metrics_method` | 不变 | 既有断言 |

### 9.2 下游消费者核对

| 消费者 | 读取内容 | 影响 |
|---|---|---|
| `tools/benchmark.py` | 4 个指标键 | 无 |
| `export_case.py` | positions/cash/pv + 自检 | 透传新字段（默认关闭）；自检等式不变 |
| `test_metrics_single_source` | `metrics_method` 6 键 | 无 |
| `test_a01a` / `test_a01b` | `limitations` 12 键/值 | 改 1.2 / 14 键 |
| `validation.py::KNOWN_LIMITATIONS` | 5 条 | 不动 |
| 文档/报告 | `limitations`/P-015 数值 | 同提交更新 |

### 9.3 文档同一提交

- `docs/BACKTEST_CALIBER_MAPPING.md` §2.1：整手、费用两行改为“可配置，默认关闭/ flat”；新增 A-01b2 变更注。
- `docs/APPENDIX_p015_external_calibration.md`：`spec_version=1.2` 重录注（读数不变）。
- `CHANGELOG.md` Unreleased：Added（`cash_guard`/`lot_rounding`/`lot_size`/`cost_model`/`cost_components`、schema 1.2）。
- `docs/PROGRESS.md`：§3.135 登记 Step 3；Step 9-10 更新。
- `core/engine_v3_vector.py` 模块 docstring：新增“账务与成本 (A-01b2)”段。

---

## 10. ADR-0010 三问（自包含口径与迁移最小集）

> 三问：① 是否真被用到（激活条件）？② 放哪层？③ 未激活时副作用是否为 0？

| 新增面 | ① 激活条件 | ② 层级 | ③ 未激活副作用 |
|---|---|---|---|
| `cash_guard` 配置 | 每次构造引擎；默认 False | Layer-1 代码 | 0：默认路径不进入二分；无 I/O |
| `lot_rounding`/`lot_size` 配置 | 每次构造引擎；默认 False/100 | Layer-1 代码 | 0：默认不取整；无 I/O |
| `cost_model`/`cost_components` 配置 | 每次构造引擎；默认 flat | Layer-1 代码 | 0：flat 只用 `cost_rate`，逐位同旧 |
| `_rebalance_kernel` 9 个新参数 | 每次调仓 | Layer-1 代码 | 0：默认参数等价；numba 标量 |
| `_trade_cost` 助手 | 每次调仓 | Layer-1 代码 | 0：flat 分支与旧循环同序；无 I/O |
| `limitations.lot_size`/`cost_components` | 每次非空结果 | Layer-1 代码 | 0：不读该键的调用方不变；无 I/O |
| P-015 `SPEC_VERSION=1.2` + 字段 | 手动校准脚本 | Layer-1 脚本 | 0：不被生产 import；默认数值不变 |
| 新增测试文件 | `pytest` 收集 | Layer-1 测试资产 | 0：不被生产 import |
| 文档/口径表/CHANGELOG | 人工阅读 | Layer-0 文档 | 0：无运行时 |

**无新增**：CLI 参数、模块文件、第三方依赖、后台任务、V2 配置类、I/O。

---

## 11. 风险与缓解

| 风险 | 缓解 |
|---|---|
| 内核签名变更遗漏调用点 | Step 5 用 `rg "_rebalance_kernel\("` / `ref_rebalance_kernel\(` 全量核对；T16 + `test_reference_diff` 兜底 |
| 默认路径非逐位一致 | `_trade_cost` flat 分支保持 `abs(delta)*price*rate` 同序；T10 + G5 复跑 |
| 守卫二分在 components 下非单调 | 成本随买入额单调；每次缩后 floor 只会减少买入；T13/T16 覆盖 |
| 守卫残差负现金（卖出固定费用） | §5 登记边界；常规价格/整手场景不触发；测试用 10 元级价格 |
| 佣金下限口径争议 | D7 明确“逐股票每交易日一笔”；S6 支撑“单笔”；文档写明 |
| schema 1.2 破坏严格消费者 | 全仓 grep 精确键集仅 a01a/a01b；同批更新；CHANGELOG 标注形状变更 |
| P-015 1.1→1.2 重导出 | 默认关闭 → 读数不变；旧 meta 拒绝；APPENDIX 注记 |
| `cost_components` 嵌套形状随 mode 变 | 消费者先读 `mode`；schema 1.2 覆盖；T11/T12 |
| numba 18 参数/助手 typing | `NUMBA_DISABLE_JIT=1` 与 JIT 双跑；T16 |
| 外部用户依赖模块常量声明 | CHANGELOG 明示“改为运行时值”；无默认行为变化 |
| 性能回归 | 守卫关闭无二分；成本助手 numba 内联；5000 股 `<10ms` 复跑 |

---

## 12. 对 Step 5（实施）的输入

| 阶段 | 任务 | 文件 |
|---|---|---|
| **B1 配置与校验** | 新增 5 个 cfg 键 + 严格校验；存实例字段 | `core/engine_v3_vector.py` |
| **B2 成本助手与内核** | `_trade_cost`；`_rebalance_kernel` 18 参数；整手；守卫二分 | `core/engine_v3_vector.py` |
| **B3 结果声明** | `limitations` 14 键 schema 1.2；运行时值；`cost_components` 嵌套 | `core/engine_v3_vector.py` |
| **B4 镜像** | `ref_rebalance_kernel` 18 参数；`_spec` 1.2 + 字段 + fail-fast；`export_case` 透传 | `tests/_reference_impl.py`、`scripts/external_benchmark/_spec.py`、`export_case.py` |
| **B5 测试** | 新增 T-A01b2-01..16；迁移 7+5 调用点；a01a/a01b 升 1.2 | `tests/` |
| **B6 文档** | 口径表、APPENDIX P-015、CHANGELOG、PROGRESS、engine docstring | §9.3 |
| **B7 门禁** | collect / 全量 / golden / p059 / mypy / black / lint-imports / uv lock / `verify_p015` / `NUMBA_DISABLE_JIT` | §8.2 |

**回退点**：

- B1 回退 = 删除 5 个 cfg 键 + 校验；默认行为本就不变。
- B2 回退 = 恢复 9 参数内核 + 删除 `_trade_cost`；新测试回红。
- B3 回退 = 恢复 schema 1.1/12 键；a01a/a01b 回旧断言。
- B4 回退 = ref 9 参数；`SPEC_VERSION="1.1"`；旧 case dir 可用。
- B5 纯测试回退；B6 纯文档回退。

**实施约束**：

1. 先写红测试，再改生产代码；不得先改引擎再补测。
2. 不得在默认关闭路径引入数值差异；T10 + G5 必绿。
3. 不得让 `_reference_impl`/`_spec` import 被测实现。
4. 不得改 `metrics_method` 键集；不得改 `signal_lag`/`mask_policy` 语义。
5. 不得顺手实现 `execution_price="open"`、融资成本、强平、`value_buffer`。
6. `SPEC_VERSION` 1.2 与 `meta.json` 迁移必须同提交；旧 1.1/1.0 case dir 明确拒绝。
7. 口径表/APPENDIX/CHANGELOG/PROGRESS 与代码**同一提交**。

---

## 13. 未决项登记（四元块）

| ID | 判据 | 触发条件 | 当前倾向 | 证据等级 |
|---|---|---|---|---|
| **U-A01b2-1** 默认值 | golden G5/P-015 是否重录 | Step 3 已裁决：**保持默认关闭** | 不翻默认；未来另立裁决批 | E3 |
| **U-A01b2-2** 守卫算法 | `new_cash>=0` 且卖出不被阻断 | Step 3 已裁决：缩买单 + 二分 | 20 次二分；残差边界登记 | E3 |
| **U-A01b2-3** 守卫作用域 | 可用现金含卖出回款/费用 | Step 3 已裁决：`cash+S−sell_cost` | — | E3 |
| **U-A01b2-4** 守卫与整手顺序 | 买入增量仍为 lot 倍数 | Step 3 已裁决：先整手→缩→再整手 | — | E3 |
| **U-A01b2-5** 整手语义 | 多头 floor、卖出不整手 | Step 3 已裁决 | `lot_size=100` 默认 | E3 |
| **U-A01b2-6** 成本字段/默认 | 五字段与费率 | Step 3 已裁决 | 见 D6 | E3 |
| **U-A01b2-7** 佣金下限口径 | 逐股票每交易日一笔 | Step 3 已裁决 | S6“单笔” | E3 |
| **U-A01b2-8** 内核接口 | 单一内核 18 参数 | Step 3 已裁决 | 拒绝双内核/数组打包 | E3 |
| **U-A01b2-9** schema 1.2 键集 | 14 键、嵌套 `cost_components` | Step 3 已裁决 | 见 §3.6 | E3 |
| **U-A01b2-10** P-015 版本 | 1.2 + 字段 + fail-fast | Step 3 已裁决 | 重导出读数不变 | E3 |
| **U-A01b2-11** `execution_price` | 是否纳入 | 仍挂起 | **不纳入**；另立 A-01b3 或更后 | E3 |

> **关闭**：U-A01b2-1..10（本设计）；**继续挂起**：U-A01b2-11、O-A01b2-1..5/7（O-A01b2-6 佣金下限口径已由 D7/U-A01b2-7 处置关闭）。
> **假设转档**：H-A01b2-1/2/3/4 → A（T01/T03/T04/T10/T13/T14/T16 + E1）；H-A01b2-5 → B（CHANGELOG 标注形状变更）。

---

## 14. Step 4 复审输入

Step 4 由**独立 reviewer**执行（RULE-5），逐条核对：

1. **依据**：D1-D14 是否可追溯到 RESEARCH K/G/U/H；默认关闭是否有足够依据（K5/U-A01b-8）；是否过度声称经济影响。
2. **范围**：是否误吞 `execution_price="open"`、融资成本、`value_buffer`、`sellable` 清零语义；三项是否只做“opt-in + 声明”。
3. **守卫语义**：二分是否单调；卖出是否真的不缩；`_apply(0)` 残差边界是否诚实；与 `last_pv` 满仓基准是否冲突。
4. **整手语义**：目标 floor + 买入增量 floor 是否过度；卖出不整手是否符合 A 股规则；`lot_size` 校验是否严格。
5. **成本语义**：五字段默认值是否与 S4/S5/S6/S7 一致；佣金下限“逐股票每交易日一笔”是否可辩护；flat 路径是否逐位一致。
6. **内核/镜像**：18 参数是否可实现；7+5 调用点是否完整；ref 是否禁止 import 被测实现；`_spec` fail-fast 是否合理。
7. **schema/兼容**：1.2/14 键是否可机器校验；`cost_components` 嵌套形状是否可接受；a01a/a01b 断链是否覆盖；`KNOWN_LIMITATIONS` 是否不动。
8. **门禁**：默认零变化是否可信；P-015 1.2 重导出是否必要；性能是否可控。

> 本文**不预勾选** Step 4 checkbox；复审结论由独立 pass 单独落档。

---

## 15. 变更记录

| 日期 | 版本 | 变更 |
|---|---|---|
| 2026-12-05 | v1.0 | Step 3 DESIGN 初稿：A-01b2 范围（现金守卫+整手+成本成分）；D1-D14、I1-I14、M1-M12、T-A01b2-01..16、ADR-0010 三问、未决项 U-A01b2-1..11；未写代码 |
| 2026-12-05 | v1.1 | Step 4 独立复审回写（F-1..F-6 P3）：§13 挂起清单修正（O-A01b2-6 已由 D7 处置）；§3.1 锚点行号 L284-324；§3.8 键集断言行号 L148-160/L202-213；D2 拒绝清单补闭式解/定点迭代；§3.5 补 V2 结构差异声明（exchange_fee/过户费/印花税）；§3.1 伪代码 None 显式放行；§3.4 补浮点重构注记；新增 §16 |

---

## 16. Step 4 独立复审记录（2026-12-05，独立 agent）

> **复审人**：独立 reviewer（未参与 Step 1-3；RULE-5 异构；输出只作标记）
> **结论**：**PASS-WITH-COMMENTS** —— **0 P1 / 0 P2 / 7 P3**；核心裁决（默认不翻 + opt-in + schema 1.2）、守卫单调性、flat 逐位一致性、调用点清单、红绿标注全部实测成立。**可进 Step 5**。

### 16.1 复审方法（agent 自报边界）

- git 取证：HEAD=`2cf9ebc`；工作树恰 3 项 docs 变更。
- D1-D14 依据追溯（实测 DESIGN_a_01b D12@L88、U-A01b-8@L538、U-A01b-11@L539）；五费率与 S4/S5/S6/S7 逐项比对。
- 守卫单调性数学论证：`floor(buy×scale/lot)×lot` 非降 → 成本非降 → `new_cash` 非增；可行集为区间，`lo` 仅在验证可行时更新 → 二分收敛成立。
- 残差场景数值验证：cash=0、3 股@1 元全卖 → cost=5.00453 → new_cash=−2.00453（触发条件：卖出金额 <≈5.008 元，仅 components 有固定费用；flat 下恒 ≥0）。
- flat 逐位一致验证：现内核 L204 `(abs×price)×rate` 与 `_trade_cost` 左结合同序；`amount==0 continue` 等价加 0.0。
- 调用点全量实测：直接 7 处（engine L500 + a01a L56/L214 + numba L82/L135/L143 + ref_diff helper L112）、ref 5 处（a01a L73 + ref_diff L128/L149/L167/L188）与 §3.8 逐行号一致。
- 14 键逐键数；与 12 键差集恰 `{lot_size, cost_components}`；全仓 grep 精确键集仅 a01a/a01b 两文件。
- **红绿标注逐例复核**（16 例全部验证，含修正一处任务前提：A-01b1 已加 `lot_rounding`/`cash_guard` 键（L543-544，值恒 False），T05/T10 标“绿（守卫）”正确）。
- 未做：未运行 pytest/mypy/black/verify_p015；未实际编译 numba 内核（可行性为语义层评估）；未独立重取外部 URL（依赖 Step 2 双重复核记录）；G5 全程复算依赖 Step 2 记录，本次独立验证 flat 同序前提。

### 16.2 判定汇总（8 组）

| 组 | 判定 | 要点 |
|---|---|---|
| 1 基线 | ✅ | `2cf9ebc` + 3 docs 变更 |
| 2 依据追溯 D1-D14 | ✅ | 全部可溯；无过度声称；D2 为 RESEARCH 建议的泛化（P3-4 已补记拒绝理由） |
| 3 范围越界 | ✅ | open/融资/强平/buffer/sellable 清零/翻默认全部正确排除；P3-1 台账修正 |
| 4 守卫可实现性 | ✅ | 单调性成立；残差实测可发生且 DESIGN 表述准确；作用域逐符号自洽；numba 语义层可行 |
| 5 整手语义 | ✅ | 双处 floor 互补（持仓 150/目标 200 → delta=50→floor 0 合理）；清零×整手顺序无歧义；lot_size 校验风格一致 |
| 6 成本语义 | ✅ | flat 同序逐位一致成立；佣金下限口径可辩护；V2 结构差异声明补记（P3-5） |
| 7 内核/镜像/调用点 | ✅ | 18 参数逐参核对；12 调用点逐行号命中；spec fail-fast 合理 |
| 8 schema/兼容/门禁 | ✅ | 14 键恰数；差集精确；红绿 16 例逐例复核（T05/T10 绿正确）；G5 零重录前提验证 |

### 16.3 发现与处置（7 P3，全部已回写）

| 级别 | 发现 | 处置 |
|---|---|---|
| P3-1 | §13 挂起清单误列 O-A01b2-6（已被 D7 处置） | 已改“O-A01b2-1..5/7；O-A01b2-6 已由 D7 处置” |
| P3-2 | §3.1 锚点行号偏（校验实际 L309-323） | 已改 L284-324 |
| P3-3 | §3.8 键集断言行号各偏 1 行 | 已改 L148-160 / L202-213 |
| P3-4 | D2/D3 偏离 RESEARCH 建议（闭式解/3 次迭代）未在拒绝清单明示 | D2 拒绝清单已补两案及理由 |
| P3-5 | §3.5 未声明与 V2 结构差异（exchange_fee/过户费/印花税默认） | 已补三条显式声明 |
| P3-6 | 伪代码 `or {}` 吞 falsy 非 dict 值，与 §5 错误表不一致 | 已改 None 显式放行 + isinstance 先判 |
| P3-7 | guard=True 持仓为重构值，与 guard=False 不承诺逐位一致 | §3.4 已补浮点重构注记（实施红线：I1/I2 按语义断言） |
