# IMPL — A-01b2 V3 账务与成本边界（cash_guard / lot_size / cost_components / limitations 1.2）

> **批次**：A-01b2（A-01b 第二个子批；A-01b1 已关闭）
> **日期**：2026-12-05
> **状态**：**Step 5-6-8-9-10 完成**（Step 10 验收 109/111 通过 + 2 挂起待 CI，见 CHECKLIST §14）；未提交，待用户确认 commit。
> **依据**：[DESIGN_a_01b2](DESIGN_a_01b2_v3_cash_lot_cost.md)（D1-D14 / I1-I14 / M1-M12 / T-A01b2-01..16 / §12 B1-B7 / §16 Step 4 复审）
> **上游**：[RESEARCH_a_01b2](RESEARCH_a_01b2_v3_cash_lot_cost.md)（§13 Step 2 复审）；[DESIGN_a_01b §2 D12、§13 U-A01b-8](DESIGN_a_01b_v3_execution_semantics.md)；[CHECKLIST_a_01b §14.5](CHECKLIST_a_01b_v3_execution_semantics.md)
> **基线**：代码 `a798c71`（工作树仅 A-01b2 三份 docs）；本文行号均为基线，Step 9 落码后回填实际行号
> **档位**：T1（Layer-1 运行时行为 + 结果契约 + P-015 规格镜像）

---

## 1. 实施概述

A-01b2 只改 V3 的**账务三项**，并同步镜像；默认值全部保持现状：

1. **配置面**（`core/engine_v3_vector.py::__init__`）：新增 `cash_guard`（默认 False）、`lot_rounding`（False）、`lot_size`（100）、`cost_model`（`"flat_rate"`）、`cost_components`（五字段）；严格校验。
2. **成本助手**（同文件）：新增模块级 `@njit _trade_cost`；flat 分支与旧公式同序。
3. **内核**（同文件）：`_rebalance_kernel` 9 → 18 参数；新增目标整手、买入缩放的现金守卫、成分成本。
4. **结果**（`_generate_results`）：`limitations` 升 schema `1.2`（14 键）；三项改运行时值，新增 `lot_size`/`cost_components`。
5. **镜像**（`tests/_reference_impl.py`）：`ref_rebalance_kernel` 同步 18 参数与整手/守卫/成分语义。
6. **规格**（`scripts/external_benchmark/_spec.py` + `export_case.py`）：`SPEC_VERSION="1.2"`；`CaseSpec` 新增 9 字段；启用新语义时 `NotImplementedError`；默认路径数值不变。
7. **调用点**：7 处直接内核调用 + 5 处 ref 调用补参数；2 个测试文件升 1.2；新增 16 例。
8. **文档**：口径表、APPENDIX P-015、CHANGELOG、PROGRESS、engine docstring。

**不做**：`execution_price="open"`、融资成本/强平、`value_buffer`、`sellable_mask=False` 清零语义、V2/config/CLI 改动、golden 重录、默认值翻转。

---

## 2. 变更清单（C1-C8）

| ID | 文件 | 类型 | 内容 |
|---|---|---|---|
| **C1** | `core/engine_v3_vector.py` | 修改 | docstring 增“账务与成本 (A-01b2)”；常量 schema 1.2 + components 常量；`__init__` 5 键校验；新增 `_trade_cost`；内核 18 参数 + 整手 + 守卫；`_rebalance_vectorized` 透传；`_generate_results` 14 键 |
| **C2** | `tests/_reference_impl.py` | 修改 | `_ref_trade_cost`；`ref_rebalance_kernel` 18 参数 + 整手 + 守卫 + 成分 |
| **C3** | `scripts/external_benchmark/_spec.py` | 修改 | `SPEC_VERSION="1.2"`；`CaseSpec` 9 字段；`_simulate` fail-fast；`write_meta`/`load_meta` |
| **C4** | `scripts/external_benchmark/export_case.py` | 修改 | 透传 5 个新配置；`cost_components` 五字段 |
| **C5** | `tests/test_a01b2_v3_cash_lot_cost.py` | 新增 | 16 例（T-A01b2-01..16） |
| **C6** | 现有测试/工具 | 修改 | `test_a01a`/`test_a01b` 升 1.2；`test_reference_diff` helper、`test_numba_jit_performance` 3 处、`test_a01a` 2 处补参数 |
| **C7** | 文档 5 份 | 修改 | `BACKTEST_CALIBER_MAPPING`、`APPENDIX_p015_external_calibration`、`CHANGELOG`、`PROGRESS`、engine docstring |
| **C8** | 不修改 | — | `core/engine_v2.py`、`core/config.py`、`core/config_v2.py`、`core/data_v3.py`、`core/factory.py`、`cli.py`、`tests/golden/*.json`、`tests/test_validation_declaration.py`、`core/validation.py`、`scripts/external_benchmark/verify_p015.py`、`pyproject.toml` |

---

## 3. 技术栈与版本

| 组件 | 版本 / 约束 | 验证状态 |
|---|---|---|
| Python | `requires-python = ">=3.11"`；CI 3.11 / 3.12 | 沿用 |
| numpy | `>=1.23.0` | 新增 `np.integer`/`np.floating` 判断、`np.floor`/`np.isfinite`；均为现有依赖 |
| numba | 可选；`@njit` + fallback | **签名变更**：`_trade_cost` 必须先于 `_rebalance_kernel` 定义；18 标量参数 |
| pandas | `>=2.0.0` | 仅测试夹具 |
| pytest | `>=7.4.0` | 新增 16 个收集用例 |
| black / mypy | `black~=26.0` / `mypy~=2.4.1` | 新测试文件纳入 black；mypy 不含 `tests/` |

> **无新增依赖**：Step 6 只需核验“未引入新库/新版本”。

---

## 4. 文件级实施细节

### 4.1 C1 `core/engine_v3_vector.py`

#### 4.1.1 模块 docstring（“时点与掩码 (A-01b1)”之后追加）

```text
账务与成本 (A-01b2):
    - cash_guard 默认 False：True 时只缩买入，使扣费后现金 >= 0；卖出不缩。
    - lot_rounding 默认 False；True 时多头目标与买入增量按 lot_size 向下取整。
    - cost_model 默认 "flat_rate"；"components" 时按佣金（含每笔下限）+
      印花税（卖出单边）+ 过户费（双边）+ 滑点（双边）逐股票计费。
    - limitations schema 1.2 携带 cash_guard / lot_rounding / lot_size /
      cost_model / cost_components（运行时值，非模块常量）。
```

#### 4.1.2 模块常量（L86-95）

```python
# A-01a/A-01b1/A-01b2 结果限制块：模块级常量（单一真相源）
V3_LIMITATION_SCHEMA_VERSION: str = "1.2"      # 1.1 → 1.2
V3_SELECTION_RULE: str = "long_only_signal_desc_top_n"
V3_TIE_BREAK: str = "signal_desc_index_asc"
V3_EXECUTION_TIMING: str = "same_close"
V3_SIGNAL_TIMING: str = "same_close"
V3_SIGNAL_TIMING_LAGGED: str = "lagged_close"
V3_COST_MODEL: str = "flat_rate"               # 默认值
V3_COST_MODEL_COMPONENTS: str = "components"   # 新增
V3_LOT_ROUNDING: bool = False                  # 默认值
V3_CASH_GUARD: bool = False                    # 默认值
V3_DEFAULT_LOT_SIZE: int = 100                 # 新增
```

#### 4.1.3 `__init__`（L284-337；插入位在 `_mask_warning_emitted` L324 之后、`self.dl` L326 之前）

```python
        # A-01b2：账务与成本配置（默认全部关闭）
        cash_guard = self.cfg.get("cash_guard", V3_CASH_GUARD)
        if not isinstance(cash_guard, bool):
            raise ValueError(f"cash_guard 必须为 bool，当前为 {cash_guard!r}")
        self._cash_guard = cash_guard

        lot_rounding = self.cfg.get("lot_rounding", V3_LOT_ROUNDING)
        if not isinstance(lot_rounding, bool):
            raise ValueError(f"lot_rounding 必须为 bool，当前为 {lot_rounding!r}")
        self._lot_rounding = lot_rounding

        lot_size = self.cfg.get("lot_size", V3_DEFAULT_LOT_SIZE)
        if (
            isinstance(lot_size, bool)
            or not isinstance(lot_size, (int, np.integer))
            or int(lot_size) < 1
        ):
            raise ValueError(f"lot_size 必须为正整数，当前为 {lot_size!r}")
        self._lot_size = int(lot_size)

        cost_model = self.cfg.get("cost_model", V3_COST_MODEL)
        if cost_model not in {V3_COST_MODEL, V3_COST_MODEL_COMPONENTS}:
            raise ValueError(
                "cost_model 必须为 'flat_rate' 或 'components'，"
                f"当前为 {cost_model!r}"
            )
        self._cost_model = cost_model
        self._cost_model_code = 0 if cost_model == V3_COST_MODEL else 1

        default_components = {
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
            raise ValueError(
                "cost_components 必须为 dict，当前为 "
                f"{type(raw_components).__name__}"
            )
        unknown = set(raw_components) - set(default_components)
        if unknown:
            raise ValueError(f"cost_components 含未知键: {sorted(unknown)}")
        components = {**default_components}
        for key, value in raw_components.items():
            if isinstance(value, bool) or not isinstance(
                value, (int, float, np.integer, np.floating)
            ):
                raise ValueError(
                    f"cost_components[{key!r}] 必须为数值，当前为 {value!r}"
                )
            if not np.isfinite(value) or value < 0:
                raise ValueError(
                    f"cost_components[{key!r}] 必须为有限非负数，当前为 {value!r}"
                )
            components[key] = float(value)
        self._cost_components = components
        self._cost_rate = float(self.cfg.get("cost_rate", 0.001))

        self.dl: Optional[DataLoaderV3] = None
```

> **D-IMPL-1**：`lot_size` 接受 `np.integer` 并 `int()` 归一，与 `signal_lag` 校验风格一致（L309-316）。
> **D-IMPL-2**：`cost_components` 用 `None` 判定，不用 `or {}`，避免 falsy 非 dict 被静默吞掉（Step 4 P3-6）。
> **D-IMPL-3**：`self._cost_rate` 为唯一读取点；内核与 limitations 共用，避免两处 `cfg.get` 漂移。

#### 4.1.4 新增 `_trade_cost`（插入 L103，**必须在 `_rebalance_kernel` 之前**）

```python
@njit
def _trade_cost(
    trade_positions: np.ndarray,
    prices: np.ndarray,
    cost_model_code: int,
    cost_rate: float,
    commission_rate: float,
    commission_min: float,
    stamp_tax_rate: float,
    transfer_fee_rate: float,
    slippage_pct: float,
) -> float:
    """逐股票交易成本。

    cost_model_code=0：flat_rate，``Σ |Δqty| × price × cost_rate``（与 A-01b1 同序）。
    cost_model_code=1：components，佣金（含每笔下限）+ 过户费 + 滑点 + 卖出印花税。
    """
    total = 0.0
    for i in range(len(trade_positions)):
        amount = abs(trade_positions[i]) * prices[i]
        if amount == 0.0:
            continue
        if cost_model_code == 0:
            total += amount * cost_rate
        else:
            commission = amount * commission_rate
            if commission < commission_min:
                commission = commission_min
            total += commission
            total += amount * transfer_fee_rate
            total += amount * slippage_pct
            if trade_positions[i] < 0.0:
                total += amount * stamp_tax_rate
    return total
```

> **D-IMPL-4**：flat 分支 `amount = abs(delta)*price; total += amount*rate` 与旧内核 L204 `abs(delta)*price*rate` 左结合同序；`amount==0 continue` 等价加 0.0。这是 G5 零重录的唯一依赖点（Step 4 已验证）。

#### 4.1.5 `_rebalance_kernel` 签名（L104-114）

```python
@njit
def _rebalance_kernel(
    positions: np.ndarray,
    cash: float,
    last_portfolio_value: float,
    signal: np.ndarray,
    prices: np.ndarray,
    buyable_mask: np.ndarray,
    sellable_mask: np.ndarray,
    top_n: int,
    cost_rate: float,
    cash_guard: bool,
    lot_size: int,
    lot_rounding: bool,
    cost_model_code: int,
    commission_rate: float,
    commission_min: float,
    stamp_tax_rate: float,
    transfer_fee_rate: float,
    slippage_pct: float,
):
```

> 前 9 参数保持原序（`cost_rate` 仍第 9 位）；新增 9 个全部显式传入，不使用默认参数（规避 numba typing 风险）。

#### 4.1.6 内核新增逻辑

**（a）整手**：在 `sellable_mask` 强制清零块（L193-197）之后、`trade_positions` 计算（L199）之前插入：

```python
    # A-01b2：目标整手（仅多头；卖出零股不受限）
    if lot_rounding:
        for i in range(n_stocks):
            if target_positions[i] > 0.0:
                target_positions[i] = (
                    np.floor(target_positions[i] / lot_size) * lot_size
                )
```

**（b）替换 L199-207（交易/成本/现金块）**：

```python
    # A-01b2：现金守卫（只缩买入；卖出不缩）
    if cash_guard:
        buy = np.zeros(n_stocks, dtype=np.float64)
        sell = np.zeros(n_stocks, dtype=np.float64)
        for i in range(n_stocks):
            delta = target_positions[i] - positions[i]
            if delta > 0.0:
                buy[i] = delta
            elif delta < 0.0:
                sell[i] = -delta

        trial = np.empty(n_stocks, dtype=np.float64)

        # scale=1 试算
        for i in range(n_stocks):
            b = buy[i]
            if lot_rounding:
                b = np.floor(b / lot_size) * lot_size
            trial[i] = positions[i] + b - sell[i]
        trial_cost = _trade_cost(
            trial - positions,
            prices,
            cost_model_code,
            cost_rate,
            commission_rate,
            commission_min,
            stamp_tax_rate,
            transfer_fee_rate,
            slippage_pct,
        )
        trial_cash = cash - np.sum((trial - positions) * prices) - trial_cost

        if trial_cash < 0.0:
            lo = 0.0
            hi = 1.0
            for _ in range(20):
                mid = 0.5 * (lo + hi)
                for i in range(n_stocks):
                    b = buy[i] * mid
                    if lot_rounding:
                        b = np.floor(b / lot_size) * lot_size
                    trial[i] = positions[i] + b - sell[i]
                mid_cost = _trade_cost(
                    trial - positions,
                    prices,
                    cost_model_code,
                    cost_rate,
                    commission_rate,
                    commission_min,
                    stamp_tax_rate,
                    transfer_fee_rate,
                    slippage_pct,
                )
                mid_cash = cash - np.sum((trial - positions) * prices) - mid_cost
                if mid_cash < 0.0:
                    hi = mid
                else:
                    lo = mid

            for i in range(n_stocks):
                b = buy[i] * lo
                if lot_rounding:
                    b = np.floor(b / lot_size) * lot_size
                trial[i] = positions[i] + b - sell[i]
            target_positions = trial
            new_cash = cash - np.sum((trial - positions) * prices) - _trade_cost(
                trial - positions,
                prices,
                cost_model_code,
                cost_rate,
                commission_rate,
                commission_min,
                stamp_tax_rate,
                transfer_fee_rate,
                slippage_pct,
            )
        else:
            target_positions = trial
            new_cash = trial_cash
    else:
        trade_positions = target_positions - positions
        trade_costs = _trade_cost(
            trade_positions,
            prices,
            cost_model_code,
            cost_rate,
            commission_rate,
            commission_min,
            stamp_tax_rate,
            transfer_fee_rate,
            slippage_pct,
        )
        new_cash = cash - np.sum(trade_positions * prices) - trade_costs

    return target_positions, new_cash
```

> **D-IMPL-5**：守卫路径持仓为 `positions + floor(buy×s/lot)×lot − sell` 重构值；与 `cash_guard=False` 不承诺逐位一致（DESIGN §3.4 注记）。
> **D-IMPL-6**：`_apply(0)` 仍负为已知边界（卖出固定费用 > 现金+回款）；不特殊处理，`lo=0` 结果原样返回。

#### 4.1.7 `_rebalance_vectorized` kernel 调用（L500-510）

```python
        new_positions, new_cash = _rebalance_kernel(
            positions[date_idx].astype(np.float64),
            float(cash[date_idx]),
            float(last_pv),
            signal,
            prices,
            buyable_mask,
            sellable_mask,
            top_n,
            float(self._cost_rate),
            self._cash_guard,
            self._lot_size,
            self._lot_rounding,
            self._cost_model_code,
            self._cost_components["commission_rate"],
            self._cost_components["commission_min"],
            self._cost_components["stamp_tax_rate"],
            self._cost_components["transfer_fee_rate"],
            self._cost_components["slippage_pct"],
        )
```

#### 4.1.8 `_generate_results` limitations（L531-550 → 14 键）

```python
        limitations = {
            "schema_version": V3_LIMITATION_SCHEMA_VERSION,   # "1.2"
            "purpose": self.purpose,
            "unsupported_features": list(self.unsupported_features),
            "selection_rule": V3_SELECTION_RULE,
            "tie_break": V3_TIE_BREAK,
            "execution_timing": V3_EXECUTION_TIMING,
            "signal_timing": (
                V3_SIGNAL_TIMING if self._signal_lag == 0 else V3_SIGNAL_TIMING_LAGGED
            ),
            "signal_lag": self._signal_lag,
            "cost_model": self._cost_model,
            "cost_components": (
                {"mode": V3_COST_MODEL, "rate": self._cost_rate}
                if self._cost_model == V3_COST_MODEL
                else {"mode": V3_COST_MODEL_COMPONENTS, **self._cost_components}
            ),
            "lot_rounding": self._lot_rounding,
            "lot_size": self._lot_size,
            "cash_guard": self._cash_guard,
            "masks_applied": {
                "buyable": "buyable" in dl.mask_data,
                "sellable": "sellable" in dl.mask_data,
                "policy": self._mask_policy,
            },
        }
```

> **键数**：14。`cost_components` 在 flat 下 2 键、components 下 6 键；消费者先读 `mode`。

### 4.2 C2 `tests/_reference_impl.py`

#### 4.2.1 新增 `_ref_trade_cost`（插入 `ref_rebalance_kernel` 之前）

```python
def _ref_trade_cost(
    trade_positions, prices, cost_model_code, cost_rate,
    commission_rate, commission_min, stamp_tax_rate,
    transfer_fee_rate, slippage_pct,
) -> float:
    total = 0.0
    for i in range(len(trade_positions)):
        amount = abs(trade_positions[i]) * prices[i]
        if amount == 0.0:
            continue
        if cost_model_code == 0:
            total += amount * cost_rate
        else:
            commission = amount * commission_rate
            if commission < commission_min:
                commission = commission_min
            total += commission
            total += amount * transfer_fee_rate
            total += amount * slippage_pct
            if trade_positions[i] < 0.0:
                total += amount * stamp_tax_rate
    return total
```

#### 4.2.2 `ref_rebalance_kernel`（L23-91）

- 签名追加 9 参数（与内核同序）。
- 在 sellable 清零（L81-83）之后插入整手块（逐字镜像 §4.1.6a）。
- 将 L85-90 替换为与 §4.1.6b 同构的 Python 版（`np.sum` → `_seq_sum` 以保持归约顺序）：

```python
    if cash_guard:
        buy = np.zeros(n_stocks, dtype=np.float64)
        sell = np.zeros(n_stocks, dtype=np.float64)
        for i in range(n_stocks):
            delta = target[i] - positions[i]
            if delta > 0.0:
                buy[i] = delta
            elif delta < 0.0:
                sell[i] = -delta

        def _apply(scale):
            trial = np.empty(n_stocks, dtype=np.float64)
            for i in range(n_stocks):
                b = buy[i] * scale
                if lot_rounding:
                    b = np.floor(b / lot_size) * lot_size
                trial[i] = positions[i] + b - sell[i]
            cost = _ref_trade_cost(
                trial - positions, prices, cost_model_code, cost_rate,
                commission_rate, commission_min, stamp_tax_rate,
                transfer_fee_rate, slippage_pct,
            )
            return _seq_sum((trial - positions) * prices), cost, trial

        delta_sum, cost, trial = _apply(1.0)
        new_cash = cash - delta_sum - cost
        if new_cash < 0.0:
            lo, hi = 0.0, 1.0
            for _ in range(20):
                mid = 0.5 * (lo + hi)
                d, c, t = _apply(mid)
                if cash - d - c < 0.0:
                    hi = mid
                else:
                    lo = mid
            delta_sum, cost, trial = _apply(lo)
            new_cash = cash - delta_sum - cost
        target = trial
    else:
        trade_positions = target - positions
        trade_costs = _ref_trade_cost(
            trade_positions, prices, cost_model_code, cost_rate,
            commission_rate, commission_min, stamp_tax_rate,
            transfer_fee_rate, slippage_pct,
        )
        new_cash = cash - _seq_sum(trade_positions * prices) - trade_costs

    return target, float(new_cash)
```

> 参考实现允许嵌套 `def`（纯 Python）；T16 要求与内核逐值一致。`_seq_sum` 已存在（`tests/_reference_impl.py` L15-20）。

### 4.3 C3 `scripts/external_benchmark/_spec.py`

#### 4.3.1 版本与 `CaseSpec`（L23、L31-40）

```python
SPEC_VERSION = "1.2"   # 1.1 → 1.2
```

```python
@dataclass(frozen=True)
class CaseSpec:
    case: str
    layer: str
    entry_mode: str
    cost_rate: float
    fees_perturb: float = 0.0
    reb_freq: int = 1
    top_n: int = 2
    signal_lag: int = 1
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

#### 4.3.2 `_simulate`（L131-172）

在函数 docstring 之后、`t, n = close.shape`（L137）之前插入 fail-fast：

```python
    if spec.cash_guard or spec.lot_rounding or spec.cost_model != "flat_rate":
        raise NotImplementedError(
            "P-015 规格仅覆盖默认账务口径（flat/no-lot/no-guard）；"
            "启用新语义需扩展 _simulate 与 verify_p015 断言"
        )
```

其余逐字不变（`cost_rate`/`signal_lag` 路径保持）。

#### 4.3.3 `write_meta`（L220-243）/ `load_meta`（L246-260）

`write_meta` 的 `meta` dict 增加：

```python
        "cash_guard": spec.cash_guard,
        "lot_rounding": spec.lot_rounding,
        "lot_size": spec.lot_size,
        "cost_model": spec.cost_model,
        "commission_rate": spec.commission_rate,
        "commission_min": spec.commission_min,
        "stamp_tax_rate": spec.stamp_tax_rate,
        "transfer_fee_rate": spec.transfer_fee_rate,
        "slippage_pct": spec.slippage_pct,
```

`load_meta` 的 `CaseSpec(...)` 增加：

```python
        cash_guard=raw.get("cash_guard", False),
        lot_rounding=raw.get("lot_rounding", False),
        lot_size=raw.get("lot_size", 100),
        cost_model=raw.get("cost_model", "flat_rate"),
        commission_rate=raw.get("commission_rate", 0.0003),
        commission_min=raw.get("commission_min", 5.0),
        stamp_tax_rate=raw.get("stamp_tax_rate", 0.0005),
        transfer_fee_rate=raw.get("transfer_fee_rate", 0.00001),
        slippage_pct=raw.get("slippage_pct", 0.001),
```

> `spec_version` 强校验（L248-249）不变：**1.1/1.0 旧 case dir 被拒绝**，需重新 `export_case`。

### 4.4 C4 `scripts/external_benchmark/export_case.py`

engine 配置（L46-54 附近）增加：

```python
            "cash_guard": spec.cash_guard,
            "lot_rounding": spec.lot_rounding,
            "lot_size": spec.lot_size,
            "cost_model": spec.cost_model,
            "cost_components": {
                "commission_rate": spec.commission_rate,
                "commission_min": spec.commission_min,
                "stamp_tax_rate": spec.stamp_tax_rate,
                "transfer_fee_rate": spec.transfer_fee_rate,
                "slippage_pct": spec.slippage_pct,
            },
```

loader 不变（A-01b1 已补 True 掩码）。

### 4.5 C5 新增 `tests/test_a01b2_v3_cash_lot_cost.py`（16 例）

按 DESIGN §8.1 落 16 个测试；要点：

- helper `_frames(n_dates, n_stocks, base=10.0)`、`_make_loader(close, factor, ...)`（显式 True 掩码）、`_run(close, factor, cfg)`。
- T01/T03/T13：引擎级现金断言；T01 同时断言 `cash_guard=False` 为负。
- T02：两日信号切换；断言卖出量与 guard=False 相同。
- T04/T05：单股票价格 12.34；断言 `81_000` / 非整手。
- T06/T15：`pytest.raises(ValueError)`；T06 补 `np.int64(100)` 接受。
- T07/T08/T09：优先内核直调（构造 positions/target），便于精确断言成本；与 `_ref_trade_cost` 对照。
- T10：G5 同数据，断言 `final_value` 与 `tests/golden/G5.json` 一致；成本按 `abs(delta)*price*0.001`。
- T11/T12：`set(limitations)` / 值断言。
- T14：`SPEC_VERSION=="1.2"`；B1-B5 spec vs engine 默认逐值；`lot_rounding=True` 触发 `NotImplementedError`。
- T16：`pytest.mark.parametrize` 四配置，内核与 ref 逐值。

> 完整用例表见 DESIGN §8.1；本文不重复断言细节，避免两处漂移。

### 4.6 C6 现有测试/工具迁移

| 文件 | 处理 |
|---|---|
| `tests/test_reference_diff.py` `_run_kernel`（L111-122） | 追加 9 个默认参数：`False, 100, False, 0, 0.0003, 5.0, 0.0005, 0.00001, 0.001` |
| `tests/test_numba_jit_performance.py`（L82、L135、L143） | 同上追加 9 个默认参数 |
| `tests/test_a01a_v3_direction_semantics.py`（L56、L214 内核调用；L73 `_ref_positions` 内 ref 调用） | 内核 2 处 + ref 1 处均补 9 参数；`LIMITATION_KEYS` 12→14；T04/T05/T07 升 1.2 + 新值 |
| `tests/test_a01b_v3_execution_semantics.py`（L24-37、L202-213） | `LIMITATION_KEYS` 14 键；T07/T08 升 1.2；断言 `lot_size==100`、`cost_components` flat 形状 |
| `tests/_golden_cases.py` / `test_cross_engine_equivalence.py` / `test_engine_v3.py` / `test_v3_engine_integration.py` / `test_metrics_single_source.py` / `test_p2_v3_alignment.py` / `tools/benchmark.py` | **零改动**（默认关闭；不直调内核） |
| `tests/test_data_v3_compatibility.py` | **零改动**（纯 loader） |

### 4.7 C7 文档

| 文件 | 改动 |
|---|---|
| `docs/BACKTEST_CALIBER_MAPPING.md` §2.1 | 整手/费用行改为“可配置，默认关闭/flat”；新增 A-01b2 变更注；**含 DESIGN §3.5 三条 V2 结构差异声明**（不含期货专用 exchange_fee、新增过户费、印花税默认 0.0005 vs V2 0.001） |
| `docs/APPENDIX_p015_external_calibration.md` | `spec_version=1.2` 重录注（读数不变） |
| `CHANGELOG.md` Unreleased | Added：`cash_guard`/`lot_rounding`/`lot_size`/`cost_model`/`cost_components`；schema 1.2；P-015 1.2 |
| `docs/PROGRESS.md` | §3.136 登记 Step 5；Step 9-10 更新 |
| `core/engine_v3_vector.py` docstring | 见 §4.1.1 |

---

## 5. 接口签名与回退点

| 接口 | 签名 | 实施位置 | 回退点 |
|---|---|---|---|
| `VectorBacktestEngine.__init__` | `(self, config: Optional[dict] = None)` | C1 §4.1.3 | 删除 5 键校验与 6 个实例字段；默认行为本就不变 |
| `_trade_cost`（新） | `(trade_positions, prices, cost_model_code, cost_rate, commission_rate, commission_min, stamp_tax_rate, transfer_fee_rate, slippage_pct) -> float` | C1 §4.1.4 | 删除函数；内核回 9 参数 |
| `_rebalance_kernel` | `(positions, cash, last_pv, signal, prices, buyable, sellable, top_n, cost_rate, cash_guard, lot_size, lot_rounding, cost_model_code, commission_rate, commission_min, stamp_tax_rate, transfer_fee_rate, slippage_pct)` | C1 §4.1.5-6 | 恢复 9 参数 + 旧成本块；新测试回红 |
| `_rebalance_vectorized` | `(self, date_idx: int, top_n: int) -> None` | C1 §4.1.7 | 恢复 9 参数调用 |
| `_generate_results` | `(self) -> dict[str, Any]` | C1 §4.1.8 | 恢复 12 键 schema 1.1 |
| `ref_rebalance_kernel` | 18 参数（同内核） | C2 §4.2.2 | 恢复 9 参数 + 旧成本块 |
| `CaseSpec` | `frozen dataclass` + 9 个默认字段 | C3 §4.3.1 | 删除 9 字段；`SPEC_VERSION="1.1"` |
| `_simulate` | `(close, factor, spec, size_on) -> dict` | C3 §4.3.2 | 删除 fail-fast；默认路径不变 |
| `write_meta` / `load_meta` | 签名不变 | C3 §4.3.3 | 删除 9 键；1.1 目录可读 |
| `export_case.export` | `(case, out_dir)` | C4 | 删除 5 配置透传 |
| 16 个测试函数 | `() -> None` | C5 | 删除新文件；无生产影响 |

**签名一致性**：全部与 DESIGN §3/§12 一致；`limitations` 是结果 additive 键，但 12→14 键属 schema 变更。

---

## 6. 低效操作排除表

| 潜在低效 | 排除措施 |
|---|---|
| 默认路径多一次成本函数调用 | `_trade_cost` 为 `@njit`，numba 内联；flat 分支循环与原 L201-204 同构 |
| 守卫二分逐股票重复分配 | `buy`/`sell`/`trial` 每再平衡各分配一次；二分 20 次只复用 `trial`，不重复 `np.zeros`；每次评估的 `trial - positions` 临时数组为 21×n/再平衡，可接受 |
| 守卫在默认关闭时也跑 | `if cash_guard:` 短路；默认零开销 |
| 整手逐股票 `np.floor` | 仅 `lot_rounding=True` 时进入；默认零开销 |
| 每次成本计算重新解析配置 | 5 个费率在 `__init__` 归一为标量；内核只收标量，不做 dict 查找 |
| `limitations` 每次逐日重建 | 只在 `_generate_results` 构造一次 |
| `cost_components` 嵌套 dict 每次重建 | `_generate_results` 构造一次；不在逐日路径 |
| 引擎内构造 `pd.DataFrame(True)` | 仅测试/校准脚本；生产引擎不生成 |
| 守卫内 `np.sum` 额外归约 | 每次 `_apply` 一次，与旧路径同量级；不逐日 |
| P-015 spec 启用新语义 | `_simulate` 开头 fail-fast，不进入循环 |
| 为成本成分引入类/注册表 | 无；5 个标量 + 1 个 dict，无新模块 |
| 引擎内 JSON 序列化 | 不序列化；`limitations` 只放 dict/list/bool/int/str/float |

---

## 7. 兼容性

### 7.1 Python / 依赖

- Python `>=3.11`；CI 3.11 / 3.12；无新 stdlib API。
- numpy `>=1.23`：`np.integer`/`np.floating`/`np.floor`/`np.isfinite` 均为现有用法。
- numba 可选：`_trade_cost` 先定义后引用；无 numba 时 fallback 仍为纯 Python。
- pandas：仅测试/校准脚本使用。

### 7.2 向后兼容

| 面 | 兼容性 |
|---|---|
| `_rebalance_kernel` / `ref_rebalance_kernel` | **签名变更**（9→18）；仅仓内 12 个调用点，无外部 API 承诺 |
| `_generate_results` | 签名不变；14 键 schema 1.2（形状变更） |
| `metrics_method` | 6 键/值不变 |
| 默认 V3 结果 | **零变化**（三项默认关闭 + flat 同序） |
| golden G4/G5 | **零重录** |
| cross-engine 5 例 | **零变化** |
| P-015 B1-B5 | 数值零变化；`spec_version=1.2` 需重导出 |
| P-015 旧 case dir | 1.1/1.0 被拒；需重新 `export_case` |
| `KNOWN_LIMITATIONS` | 不动（5 条） |
| 外部用户 | 默认行为不变；新能力为 opt-in；CHANGELOG 标注 schema 形状变更 |

### 7.3 行为变更清单

1. `limitations` schema 1.1 → 1.2（12 → 14 键）。
2. 三项声明从模块常量变为**运行时配置值**（默认仍 False/False/flat）。
3. `cash_guard=True`：买入可被缩放，`new_cash >= 0`（常规场景）。
4. `lot_rounding=True`：多头目标/买入增量按 `lot_size` 向下取整。
5. `cost_model="components"`：成本按五字段逐股票计费。
6. P-015 `SPEC_VERSION=1.2`：旧 meta 被拒；默认读数不变。

---

## 8. 错误处理实施

| 场景 | 实施 | 测试 |
|---|---|---|
| `cash_guard` 非 bool | `__init__` `ValueError` | T15 |
| `lot_rounding` 非 bool | `__init__` `ValueError` | T15 |
| `lot_size` 非正整数/bool/浮点 | `__init__` `ValueError` | T06 |
| `cost_model` 非合法值 | `__init__` `ValueError` | T15 |
| `cost_components` 非 dict | `__init__` `ValueError` | T15 |
| `cost_components` 未知键 | `__init__` `ValueError` | T15 |
| `cost_components` 负值/NaN/inf/非数值 | `__init__` `ValueError` | T15 |
| 守卫开启且买入超现金 | 二分缩买单 | T01/T02/T03/T13 |
| `_apply(0)` 仍负 | 接受残差（卖出固定费用边界） | 文档登记，无专项 |
| 目标 < 1 手 | 清 0（不买） | T04 边界 |
| 卖出零股 | 不整手 | T02/T04 |
| `top_n<=0` / `n_selected==0` | 内核早退 | 既有 |
| 空结果 | `{}` | 既有 |
| P-015 启用新语义 | `NotImplementedError` | T14 |

---

## 9. 不变式实施

| ID | 实施位置 | 验证 |
|---|---|---|
| I1 `new_cash >= 0` | 守卫二分 + `_trade_cost` | T01/T03/T13 |
| I2 只缩买入 | `buy`/`sell` 拆分，只对 `buy` 乘 `scale` | T02 |
| I3 买入增量 lot 倍数 | §4.1.6b 二分/试算内 `floor(b×scale/lot)×lot`（内核）；§4.2.2 `_apply`（ref） | T13 |
| I4 多头目标 lot | §4.1.6a | T04 |
| I5 默认连续股数 | `lot_rounding=False` 短路 | T05/T10 |
| I6 成分成本 | `_trade_cost` components 分支 | T07/T08/T09 |
| I7 flat 逐位 | `_trade_cost` flat 分支同序 | T10 |
| I8 schema 1.2/14 键 | `_generate_results` 字面量 | T11 |
| I9 运行时值 | 实例字段 | T12 |
| I10 golden/cross 零变化 | 默认关闭 + flat 同序 | E1 |
| I11 P-015 零变化 | `SPEC_VERSION=1.2` + 默认字段 | T14 + `verify_p015` |
| I12 内核/ref 一致 | C2 逐字镜像 | T16 |
| I13 `metrics_method` 不变 | 不动 metrics 块 | 既有 |
| I14 非法配置 fail-fast | `__init__` 校验 | T06/T15 |

---

## 10. 测试策略与预期门禁

### 10.1 新增/修改测试

| 类型 | 文件 | 数量 |
|---|---|---|
| 新增 | `tests/test_a01b2_v3_cash_lot_cost.py` | 16 例（T-A01b2-01..16） |
| 修改 | `tests/test_a01a_v3_direction_semantics.py` | 14 键 + 2 处内核调用（L56/L214）+ 1 处 ref 调用（L73）+ T04/T05/T07 值 |
| 修改 | `tests/test_a01b_v3_execution_semantics.py` | 14 键 + T07/T08 值 |
| 修改 | `tests/test_reference_diff.py` | `_run_kernel` 追加 9 参数；4 处 ref 调用（L128/L149/L167/L188 经 helper 传参，无需逐处改） |
| 修改 | `tests/test_numba_jit_performance.py` | 3 处调用追加 9 参数 |
| 零改动 | `tests/_golden_cases.py`、`test_cross_engine_equivalence.py`、`test_engine_v3.py`、`test_v3_engine_integration.py`、`test_metrics_single_source.py`、`test_p2_v3_alignment.py`、`tools/benchmark.py`、`tests/test_data_v3_compatibility.py`、`tests/golden/*.json` | — |

### 10.2 预期门禁读数（Step 9 实测为准）

| 门禁 | A-01b1 基线 | A-01b2 预期（实测回填） |
|---|---|---|
| pytest collect | 1711 | **1748**（+37 收集项；17 函数参数化展开） |
| 全量 | 1710 passed + 1 skipped | **1747 passed + 1 skipped** |
| `-k a01b2` | — | **37** |
| `-k a01a` | 11 | **11** |
| `-k a01b` | 13 | **50**（13 既有 + 37 新例） |
| golden | 22 零重录 | **22 零重录**（`-k golden` 实测 23 含新例名子串） |
| `-k p059` | 63 | **63** |
| mypy | 167 files, 0 | **167 files, 0** |
| black | 350 | **351** |
| lint-imports | 3 kept | **3 kept** |
| `uv lock --check` | exit 0 | **exit 0** |
| `NUMBA_DISABLE_JIT=1` reference-diff | 30 passed | **30 passed** |
| `verify_p015`（手动） | 28 断言 + 1 豁免 | **28 断言 + 1 豁免，读数一致** |

> **Step 9 实测回填（2026-12-05）**：本批 17 个测试函数使用 `pytest.mark.parametrize`（T06 5 项、T14 fail-fast 3 项、T15 9 项、T16 5 项），实际收集 37 项，故 collect/`-k` 读数高于「+16」的原推算。验收以逐例全绿为准（RULE-2），详见 CHECKLIST §13.1。
> 不预填通过；红→绿两读数见 CHECKLIST §13。

### 10.3 测试命令（Step 9）

```powershell
$env:MPLBACKEND="Agg"
.venv\Scripts\python.exe -m pytest tests/test_a01b2_v3_cash_lot_cost.py -q
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m pytest -q -k golden
.venv\Scripts\python.exe -m pytest -q -k "a01a or a01b"
.venv\Scripts\python.exe -m pytest -q -k p059
.venv\Scripts\python.exe -m pytest -q tests/test_reference_diff.py
$env:NUMBA_DISABLE_JIT="1"
.venv\Scripts\python.exe -m pytest -q tests/test_reference_diff.py
Remove-Item Env:NUMBA_DISABLE_JIT
.venv\Scripts\python.exe scripts/external_benchmark/export_case.py --case B1 --out-dir .tmp_p015_cases/B1
# ... B2-B5 同理
.venv\Scripts\python.exe scripts/external_benchmark/verify_p015.py --case-dir .tmp_p015_cases/B1 .tmp_p015_cases/B2 .tmp_p015_cases/B3 .tmp_p015_cases/B4 .tmp_p015_cases/B5 --report docs/APPENDIX_p015_external_calibration.md
```

---

## 11. 实施顺序（S0-S7，先红后绿）

| 步 | 动作 | 预期 |
|---|---|---|
| **S0** | 记录基线：collect 1711 / 全量 1710+1 / golden 22 / `-k a01a` 11 / `-k a01b` 13 / mypy 167 / black 350 / lint 3 / uv 0 | 基线读数落档 |
| **S1** | 写 `tests/test_a01b2_v3_cash_lot_cost.py`（16 例） | T01/02/03/04/06/07/08/09/11/12/13/14/15/16 **红**；T05/T10 守卫绿 |
| **S2a** | C1 常量 + `__init__` 5 键 + `_trade_cost` + 内核 18 参数（**同时**迁移 7 处直接调用/5 处 ref 调用，保持可导入） | 内核默认路径不红；T06/T07/T08/T09/T15 转绿（T07-T09 经 §4.5 内核直调断言成本） |
| **S2b** | C1 整手 + 守卫 + `_rebalance_vectorized` 透传 | T01/02/03/04/13 绿 |
| **S3** | C1 limitations 14 键 + C6 `test_a01a`/`test_a01b` 升 1.2 | T11/T12 绿；a01a/a01b 绿 |
| **S4** | C2 `_reference_impl` 18 参数 + 整手/守卫/成分 | T16 绿；`test_reference_diff` 绿 |
| **S5** | C3 `_spec` 1.2 + C4 `export_case`；重导出 B1-B5；复跑 `verify_p015` | T14 绿；28 断言全 PASS、读数一致 |
| **S6** | C7 文档（口径表/APPENDIX/CHANGELOG/PROGRESS/docstring） | 文档与代码同提交 |
| **S7** | 跑 §10.3 全门禁 + `NUMBA_DISABLE_JIT` 双跑 | 全绿；记录 E1；golden 零重录 |

> **S2a 的原子性**：内核签名变更必须与全部调用点同一编辑批次落地，否则导入/收集即红；这属签名变更的必要代价，不是“先改后补”。

---

## 12. 风险与缓解

| 风险 | 缓解 |
|---|---|
| flat 成本末位漂移 → G5 重录 | `_trade_cost` flat 分支 `amount=abs×price; total+=amount×rate` 同序；T10 + E1 |
| 守卫二分 + lot 阶跃不收敛 | `floor` 非降 → `new_cash` 非增；`lo` 只在可行时更新；T13/T16 |
| numba 18 参数/前置助手 typing | `_trade_cost` 先定义；`@njit` 标量参数；`NUMBA_DISABLE_JIT=1` 双跑 |
| 守卫残差负现金 | §8 登记；常规价格/整手不触发；测试用 10 元级价格 |
| 签名变更遗漏调用点 | `rg "_rebalance_kernel\("` / `ref_rebalance_kernel\(` 全量核对；T16 + `test_reference_diff` |
| `cost_components` 嵌套形状破消费者 | 全仓精确键集仅 a01a/a01b；同批升 1.2；消费者先读 `mode` |
| P-015 1.1→1.2 重导出 | 默认关闭 → 读数不变；旧 meta 拒绝；APPENDIX 注记 |
| `-k a01b` 命中两批测试 | 验收以 `-k a01b2` 16 例为准；CHECKLIST 注记 |
| 默认路径新增 `_trade_cost` 调用降性能 | numba 内联；5000 股 `<10ms` 复跑 |
| 外部用户依赖模块常量声明 | CHANGELOG 明示“运行时值”；默认行为不变 |

---

## 13. 变更记录

| 日期 | 版本 | 变更 |
|---|---|---|
| 2026-12-05 | v1.0 | Step 5 IMPL 初稿：C1-C8、18 参数内核、`_trade_cost`、整手/守卫/成分、schema 1.2、P-015 1.2、16 例测试、S0-S7 顺序、低效排除表、回退点；未写代码 |
| 2026-12-05 | v1.1 | Step 6 复审回写（0P1/1P2/4P3，见 §14）：P2-1 §4.6/§10.1 调用点修正（a01a L73 ref 调用补录、ref_diff 4 处经 helper 传参）；P3-1 §4.7 C7 口径表补 V2 结构差异声明；P3-2 §4.3.2 插入位精确到 L137 之前；P3-3 §4.2.2 `_seq_sum` 行号 L15-20；P3-4 §9 I3 实施位置改双处（内核 §4.1.6b + ref §4.2.2） |
| 2026-12-05 | v1.2 | Step 8 一致性复审回写（0P1/1P2/4P3，见 CHECKLIST_a_01b2 §15）：F-1 §11 S2a 预期补 T07/T08/T09 转绿（与 CHECKLIST D7-D9 / DESIGN §8.3 对齐）；F-5 §14.4 调用点措辞改「内核 7 处 + ref 5 处」 |
| 2026-12-05 | v1.3 | Step 9 TDD 落码完成：§10.2 门禁按实测回填（collect 1742 / 全量 1741+1 / `-k a01b2` 31 / `-k a01b` 44，参数化展开所致）；状态改「Step 5-6-8-9 完成」 |

---

## 14. Step 6 复审记录（独立 agent 异构复审）

### 14.1 方法

- 独立 agent 全文复审 [IMPL_a_01b2_v3_cash_lot_cost.md](IMPL_a_01b2_v3_cash_lot_cost.md)（v1.0），逐项对照 DESIGN v1.1、RESEARCH v1.1、现有代码锚点（`engine_v3_vector.py`、`_reference_impl.py`、`_spec.py`、`export_case.py`、12 调用点）与 A-01b1 基线门禁实测值。
- 判定：**PASS-WITH-COMMENTS（0 P1 / 1 P2 / 4 P3）**，无阻断项，可进 Step 7。

### 14.2 八组核对结果（全部 ✅）

| 组 | 内容 | 结论 |
|---|---|---|
| 1 基线事实 | collect 1711 / golden 22 / `-k a01b` 13 / mypy 167·0 / NUMBA 30 / verify_p015 28+1 | ✅ 与 A-01b1 实测一致 |
| 2 忠实性 | D1-D14 → C1-C8 无遗漏、无偷改；T01-T16 红绿映射覆盖 DESIGN T-A01b2-01..16 | ✅ |
| 3 锚点 | L86-95 常量 / L284-337 `__init__` / L104-212 内核 / L531-550 limitations / L500 `_rebalance_vectorized` / spec L23/L31-40/L131/L137/L220-260 / export L46-54 | ✅ 逐行命中 |
| 4 可行性 | 18 参数单一内核（D8）、`_trade_cost` 分支、二分 20 次守卫、14 键差集恰 `{lot_size, cost_components}`、16 例夹具可构造 | ✅ |
| 5 门禁预期 | collect 1727（+16）/ 全量 1726+1 / `-k a01b2` 16 / `-k a01b` 29 / black 351 / golden 零重录 | ✅ 推导自 Step 9 S0-S7 |
| 6 完整性 | §5 回退点 / §6 低效排除表 / §7 兼容性 / §8 错误处理 / §9 不变式 / §11 顺序 / §12 风险 | ✅ |
| 7 红线 | flat 同序逐位一致（`amount=abs(delta)×price; total+=amount×rate` 与旧内核 L204 左结合同序）；守卫只缩买入；卖出不整手；默认值不翻；golden 零重录依赖 | ✅ |
| 8 一致性 | 与 DESIGN §3.5 V2 结构差异声明、RESEARCH G1-G9、PROGRESS §3.136 相互引用成立 | ✅（P3-1 补注后完全成立） |

### 14.3 发现与处置

| ID | 级别 | 位置 | 问题 | 处置 |
|---|---|---|---|---|
| P2-1 | P2 | §4.6 / §10.1 | a01a 调用点遗漏 L73 `_ref_positions` 内 ref 调用；「5 处 ref」归属错误（实为 ref_diff 4 处经 helper） | ✅ 已改：「2 处内核（L56/L214）+ 1 处 ref（L73）」+ ref_diff 行补「4 处经 helper 传参，无需逐处改」 |
| P3-1 | P3 | §4.7 C7 口径表 | 未声明与 V2 的结构差异引用来源 | ✅ 已补「含 DESIGN §3.5 三条 V2 结构差异声明」 |
| P3-2 | P3 | §4.3.2 | `_simulate` fail-fast 插入位只说「函数开头」 | ✅ 已精确到「docstring 之后、`t, n = close.shape`（L137）之前」 |
| P3-3 | P3 | §4.2.2 | `_seq_sum` 行号误写 L17-20 | ✅ 已改 L15-20（实测核对） |
| P3-4 | P3 | §9 I3 | 实施位置只写 ref `_apply`，漏内核侧 | ✅ 已改双处：§4.1.6b（内核二分/试算内 floor）+ §4.2.2 `_apply`（ref） |

### 14.4 边界声明

- 复审为文档级（未执行代码）；全部发现为文档修正，不触及冻结决策（默认值 / 二分 20 次 / 14 键 / golden 零重录）。
- P2-1 修正后调用点清点为：内核 7 处（engine L500 + a01a L56/L214 + numba L82/L135/L143 + ref_diff L112 经 `_run_kernel` helper）+ ref 5 处（a01a L73 + ref_diff L128/L149/L167/L188 经 helper 传参）= 与「12 调用点」清单一致。
- Step 9 实测前所有门禁数字均为预期值，以实测为准。
