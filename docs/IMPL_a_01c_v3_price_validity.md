# IMPLEMENTATION — A-01c V3 执行价格有效性与价格矩阵契约

> **批次**：A-01c
> **日期**：2026-12-06
> **上游**：[RESEARCH](RESEARCH_a_01c_v3_price_validity.md)（Step 2 PASS）/ [DESIGN](DESIGN_a_01c_v3_price_validity.md)（Step 4 PASS）
> **基线**：`39fd02e`；collect 1776；全量 1775 + 1 skipped。
> **状态**：Step 5-10 完成（Step 6 复审 PASS-WITH-COMMENTS → PASS，见 §8；Step 9 实测读数见 §9；本批未提交）。

---

## 1. 改动清单（C1-C7）

| ID | 文件 | 改动 | 类型 |
|---|---|---|---|
| **C1** | `core/data_v3.py` | `_validate_frames`（构造入口）+ `validate_arrays()`（load/setup 共用） | 新增 |
| **C2** | `core/engine_v3_vector.py` | `setup()` 调用 `validate_arrays()`；保留 open 存在性检查 | 修改 |
| **C3** | `core/engine_v3_vector.py` | `_trade_cost` 无效价跳过 | 修改 |
| **C4** | `core/engine_v3_vector.py` | `_rebalance_kernel` 无效价目标/卖侧/整手/现金 | 修改 |
| **C5** | `core/engine_v3_vector.py` | schema 1.4 + `price_guard` + 常量 + docstring | 修改 |
| **C6** | `tests/_reference_impl.py` | 参考实现镜像 C3/C4 | 修改 |
| **C7** | 测试 | 新增 `test_a01c_v3_price_validity.py`（17 函数）；4 个既有文件 schema 同步 | 新增/修改 |

---

## 2. 文件级落码

### 2.1 `core/data_v3.py`

**新增模块级私有函数**（放在 `DataLoaderV3` 前）：

```python
def _validate_frames(
    close: pd.DataFrame,
    open: Optional[pd.DataFrame],
    high: Optional[pd.DataFrame],
    low: Optional[pd.DataFrame],
    volume: Optional[pd.DataFrame],
    factor_dict: Optional[Dict[str, pd.DataFrame]],
    buyable: Optional[pd.DataFrame],
    sellable: Optional[pd.DataFrame],
) -> None:
    """A-01c：矩阵形状/索引/列/数值 dtype 契约（单一入口）。"""
    if not isinstance(close, pd.DataFrame):
        raise ValueError(f"close 必须是 pandas.DataFrame，当前为 {type(close).__name__}")
    if close.empty:
        raise ValueError("close 不能为空（至少 1 行 × 1 列）")
    if not np.issubdtype(close.values.dtype, np.number):
        raise ValueError(f"close 必须为数值 dtype，当前为 {close.values.dtype}")

    def _check(name, frame, *, numeric):
        if frame is None:
            return
        if not isinstance(frame, pd.DataFrame):
            raise ValueError(f"{name} 必须是 pandas.DataFrame，当前为 {type(frame).__name__}")
        if not frame.index.equals(close.index):
            raise ValueError(f"{name} 的 index 与 close 不一致")
        if not frame.columns.equals(close.columns):
            raise ValueError(f"{name} 的 columns 与 close 不一致")
        if numeric and not np.issubdtype(frame.values.dtype, np.number):
            raise ValueError(f"{name} 必须为数值 dtype，当前为 {frame.values.dtype}")

    _check("open", open, numeric=True)
    _check("high", high, numeric=True)
    _check("low", low, numeric=True)
    _check("volume", volume, numeric=True)
    _check("buyable", buyable, numeric=False)
    _check("sellable", sellable, numeric=False)
    if factor_dict:
        for name, frame in factor_dict.items():
            _check(f"factor_dict[{name!r}]", frame, numeric=True)
```

- `_load_from_pandas` 第一行调用 `_validate_frames(...)`，再赋值。
- 新增公开方法：

```python
def validate_arrays(self) -> None:
    """A-01c：校验已装载数组的 shape/dtype（load 与 engine.setup 共用）。"""
    close = self.price_data.get("close")
    if close is None:
        raise ValueError("DataLoaderV3 缺少 close 价格矩阵")
    if getattr(close, "ndim", 0) != 2:
        raise ValueError(f"close 必须为二维矩阵，当前 ndim={getattr(close, 'ndim', None)}")
    expected = close.shape
    if expected[0] <= 0 or expected[1] <= 0:
        raise ValueError(f"DataLoaderV3 为空：close.shape={expected}")
    if self.n_dates != expected[0] or self.n_stocks != expected[1]:
        raise ValueError(
            f"n_dates/n_stocks=({self.n_dates},{self.n_stocks}) 与 close.shape={expected} 不一致"
        )
    for name, arr in self.price_data.items():
        if arr.shape != expected:
            raise ValueError(f"price_data[{name!r}] shape={arr.shape}，期望 {expected}")
        if not np.issubdtype(arr.dtype, np.number):
            raise ValueError(f"price_data[{name!r}] 必须为数值 dtype，当前为 {arr.dtype}")
    for name, arr in self.factor_data.items():
        if arr.shape != expected:
            raise ValueError(f"factor_data[{name!r}] shape={arr.shape}，期望 {expected}")
        if not np.issubdtype(arr.dtype, np.number):
            raise ValueError(f"factor_data[{name!r}] 必须为数值 dtype，当前为 {arr.dtype}")
    for name, arr in self.mask_data.items():
        if arr.shape != expected:
            raise ValueError(f"mask_data[{name!r}] shape={arr.shape}，期望 {expected}")
```

> `close.shape` 是唯一尺寸真相源；`n_dates/n_stocks` 只做交叉校验（手工 loader 须显式设置，T-10 覆盖）。

- `load()` 在 `_build_maps()` 后调用 `dl.validate_arrays()`。

### 2.2 `core/engine_v3_vector.py` — setup

在 `self.dl = data_loader` 之后、open 存在性检查之前：

```python
data_loader.validate_arrays()
```

`validate_arrays()` 覆盖手工 `DataLoaderV3()` 路径；`open` 存在性检查保持原样。

### 2.3 `core/engine_v3_vector.py` — `_trade_cost`

循环开头新增：

```python
price = prices[i]
if not (np.isfinite(price) and price > 0.0):
    continue
amount = abs(trade_positions[i]) * price
if amount == 0.0:          # 保留既有零额跳过
    continue
```

有效数据下 `price` 有限正数，后续算术与旧实现逐字一致；`components` 的零成交股仍不会误计 `commission_min`。

### 2.4 `core/engine_v3_vector.py` — `_rebalance_kernel`

1. `valid_prices = prices > 0` → `valid_prices = (prices > 0.0) & np.isfinite(prices)`。
2. 目标计算保持 `if selected_mask[i] and valid_prices[i]`。
3. 目标计算之后、`sellable` 之前新增：

```python
# A-01c：持仓且执行价无效 → 保持现状（不交易）
for i in range(n_stocks):
    if positions[i] > 0.0 and not valid_prices[i]:
        target_positions[i] = positions[i]
```

4. `sellable` 循环条件改为：

```python
if (not sellable_mask[i]) and positions[i] > 0 and valid_prices[i]:
    target_positions[i] = 0.0
```

5. 整手条件改为 `if target_positions[i] > 0.0 and valid_prices[i]:`。
6. cash_guard **三处**现金净额（L327 trial / L350 mid / L362-376 最终）统一：

```python
cash_delta = np.sum(np.where(valid_prices, (trial - positions) * prices, 0.0))
```

最终结算仍调用 `_trade_cost`；无 guard 分支：

```python
cash_delta = np.sum(np.where(valid_prices, trade_positions * prices, 0.0))
new_cash = cash - cash_delta - trade_costs
```

### 2.5 `core/engine_v3_vector.py` — 常量 / limitations / docstring

新增：

```python
V3_PRICE_VALIDITY_RULE: str = "finite_positive"
V3_INVALID_PRICE_POLICY: str = "untradable_per_stock"
V3_SHAPE_VALIDATION: str = "strict"
V3_CLOSE_VALUE_POLICY: str = "caller_responsible"
```

`V3_LIMITATION_SCHEMA_VERSION = "1.4"`；`limitations` 末尾新增：

```python
"price_guard": {
    "validity_rule": V3_PRICE_VALIDITY_RULE,
    "invalid_policy": V3_INVALID_PRICE_POLICY,
    "shape_validation": V3_SHAPE_VALIDATION,
    "close_value_policy": V3_CLOSE_VALUE_POLICY,
},
```

docstring 追加 A-01c 块（执行价有效价、逐标的不可交易、close 值责任、schema 1.4）；同步旧注释 L51/L58/L66 中的 `schema 1.3` 为 `1.4`，并在 `_rebalance_vectorized` 的价格取值处加一行注释说明内核负责无效价语义。

### 2.6 `tests/_reference_impl.py`

镜像 §2.3/§2.4：

- `_ref_trade_cost` 循环开头 `if not (np.isfinite(prices[i]) and prices[i] > 0): continue`。
- `valid = (prices > 0) & np.isfinite(prices)`。
- 目标/无效持仓/sellable/整手条件同步。
- `_apply` 与无 guard 现金改用 `np.where(valid, ..., 0.0)`。

### 2.7 测试

新增 `tests/test_a01c_v3_price_validity.py`（17 函数，T-01..T-17，见 DESIGN §6）。夹具复用 A-01b3 风格：3 天 × 2 股、`close=10`、`open=10`、`factor` 常量、`buyable/sellable` 全 True、`initial_capital=1000`、`rebalance_freq=1`、`cost_rate=0`、`signal_lag=1`、`execution_price="open"`。

既有 4 文件同步：`LIMITATION_KEYS` 加 `price_guard`（15→16）；**仅** `limitations["schema_version"]` 断言 `"1.3"`→`"1.4"`；**P-015 `SPEC_VERSION=="1.3"` 保持不变**（a01b2/a01b3 各有一处，不得机械替换）；模块头注释 1.4。

---

## 3. 实施顺序（S0-S7）

| 步骤 | 动作 | 验证 |
|---|---|---|
| S0 | 基线确认：`git status` 干净、collect 1776 | E1 |
| S1 | 只写新测试 + 4 文件 schema 断言（不改生产） | 预期新文件大量红、既有 4 文件红 |
| S2 | C1 + C2（DataLoader/setup 契约） | T-07..T-10/T-17 转绿 |
| S3 | C3（成本跳过） | T-02/T-03 仍红→部分转绿 |
| S4 | C4（内核目标/卖侧/现金） | T-01..T-06/T-14/T-15 转绿 |
| S5 | C5（schema/声明） | T-11/T-16 转绿 |
| S6 | C6（参考实现镜像） | T-13 转绿 |
| S7 | 全量门禁 + P-015 | §5 目标 |

---

## 4. 低效排除

| 操作 | 排除理由 |
|---|---|
| 逐日逐股 Python 循环做有效性过滤 | 内核已按日调用；`valid_prices` 为 O(n_stocks) 布尔数组，numba 内完成 |
| 构造时全矩阵数值扫描 | 只校验 shape/dtype（O(#arrays)）；值域不在本批 |
| 每次 rebalance 复制完整价格矩阵 | 只复制 `np.where` 的 O(n_stocks) 临时数组，必要 |
| 在 `run()` 内 pandas 操作 | 无；保持 NumPy/numba 路径 |
| 为无效价单独增加配置开关/分支 | 始终开启；避免二义性与测试矩阵翻倍 |

---

## 5. 预期门禁（Step 9 目标值）

| 门禁 | 预期 |
|---|---|
| 新文件 | 17 函数，约 24-28 收集项全绿 |
| collect | 1776 → 约 1800-1804 |
| 全量 | 1775 + 新增 + 1 skipped，无回归 |
| golden | 24 零重录 / `tests/golden/` 零 diff |
| mypy / black | 167 files 0 / 352→353 unchanged |
| lint-imports / uv | 3 kept / exit 0 |
| P-015 | 28+1，读数不变 |
| `NUMBA_DISABLE_JIT` | reference + a01a + a01b + a01b3 + a01c 全绿 |

**行为变更声明**：`price==0` 且持仓 + `sellable=False` 的场景，由旧的"强制清零卖出"变为"保留持仓"；属无效数据修正，有效数据（价格 >0）不受影响，需 golden/跨引擎复跑留证。

**构造点核对**：已 grep `DataLoaderV3.from_pandas_dataframes` 调用点（E2）；测试/工具夹具均为同 index/columns，若全量出现转红按契约修复调用方。

---

## 6. 回退点

1. **内核语义**：还原 `_trade_cost`/`_rebalance_kernel` 与 `_reference_impl`；同时移除 `limitations.price_guard` 并回退 schema 1.3。禁止"保留 price_guard 但内核不防护"。
2. **契约校验**：移除 `_validate_frames`/`validate_arrays` 调用；测试 T-07..T-10/T-17 同步删/跳过（需登记）。
3. **单文件**：C1-C7 均单提交可逆；无数据迁移。
4. **P-015**：本批无 P-015 代码改动，回退不影响外部基准。

---

## 7. 未决项承接

见 DESIGN §1.2 / RESEARCH §5；本 IMPL 不新增未决项。

---

## 8. Step 6 复审记录

**第一轮（2026-12-06，独立 agent，未参与写作）**：**PASS-WITH-COMMENTS**——0 P1 / 2 P2 / 4 P3。

| 级别 | 发现 | 处置 |
|---|---|---|
| P2-1 | 4 文件同步未区分 `limitations.schema_version` 与 P-015 `SPEC_VERSION` | §2.7 明确只改前者，后者保持 1.3 |
| P2-2 | `validate_arrays` 用 n_dates/n_stocks 作 expected，手工 loader 0 值误报 | §2.1 改为 close.shape 为真相源 + 交叉校验；T-10 显式设置 |
| P3-1 | `_trade_cost` 示例漏 `amount==0` 跳过 | §2.3 补回并说明佣金下限 |
| P3-2 | 零价 + sellable=False 行为变更未登记 | DESIGN §5 / IMPL §5 登记 |
| P3-3 | 旧 docstring schema 1.3 未列 | §2.5 补 L51/L58/L66 |
| P3-4 | 构造点数量无证据 | §5 改 grep E2 口径 |

**第二轮（同日，同一审查 agent 复核）**：**PASS**——P1/P2 清零；仅剩非阻断 P3（非 ndarray 输入抛 AttributeError），不在本批范围。

---

## 9. Step 9 实测读数（2026-12-06 回填）

| 项 | 目标 | 实测 |
|---|---|---|
| S1 红 | 新文件大量红 + 4 既有文件转红 | **21 failed / 87 passed**（5 文件；baseline `39fd02e` + 新/改测试的 `git worktree` 复跑，与 S1 会话读数一致） |
| S2 后 | T-07..T-10/T-17 绿 | 终态复跑全绿（逐步中间计数未单独落盘，以逐例 PASS 为证） |
| S3/S4 后 | T-01..T-06/T-14/T-15 绿 | 终态复跑全绿（同上） |
| S5 后 | T-11/T-16 绿 | 终态复跑全绿（同上） |
| S6 后 | T-13 绿 | 终态复跑全绿（同上） |
| 新文件 / 相关 5 文件 | 17 函数 / 约 24-28 收集项 | **22 passed** / **108 passed**（22.18s，black 复跑） |
| collect / 全量 | ≈1800-1804 / 1775+新增+1 skip | **1798** / **1797 passed + 1 skipped**（221.44s） |
| `-k` 读数 | a01a 11 / a01b 78 / a01b2 37 / a01c 全绿 / golden 24 | **11 / 78 / 37 / 22 / 25**（golden 25 = A-01b3 的 24 + a01c T-12 例名匹配） |
| golden | 24 / 零 diff | **25 passed**；`git status --short tests/golden` **空输出** |
| mypy / black / lint / uv | 167 / 353 / 3 / exit 0 | **167 files 0 errors** / **353 unchanged**（首检 2 reformat 后）/ **3 kept, 0 broken** / **exit 0** |
| P-015 | 28+1，读数不变 | **28 断言 0 失败 + 1 豁免**；§2 归一化逐行一致（`SECTION2_IDENTICAL_NORMALIZED`）；B1-B5 v3/vbt 读数与 A-01b3 相同 |
| NUMBA_DISABLE_JIT | reference + a01a + a01b + a01b3 + a01c 全绿 | **80 passed**（reference-diff 9 + 四文件 71） |
| cross-engine | 5 例不变 | **5 passed** |

> **collect 偏差**：17 个测试函数参数化展开为 **22** 项，低于 §5 预估 24-28，collect 1798 低于预估下限 1800；验收以逐例全绿为准（RULE-2）。
