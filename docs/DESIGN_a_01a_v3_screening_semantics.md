# DESIGN — A-01a V3 筛选语义修正（long-only 方向选股 + 结果限制块）

> **批次**：A-01a（A-01 子项；P1，条件性）
> **档位**：**T1**（Layer-1：`core/engine_v3_vector.py` 运行时行为 + 结果契约；含测试与文档）
> **决策类型**：**Type-2（可逆）**——代码回退点见 §16，无持久化/真值源迁移；不启动决策矩阵
> **日期**：2026-12-04
> **状态**：Step 3 DESIGN 落盘；**Step 4 独立复审 PASS-WITH-COMMENTS（2026-12-04，独立 agent）**——0 P1 / 1 P2（已回写）/ 2 P3（已回写），见 §20；**Step 5 IMPL + Step 6 复审 PASS-WITH-COMMENTS**（[IMPL_a_01a](IMPL_a_01a_v3_screening_semantics.md) §16）；**Step 7 CHECKLIST 已落盘**（[CHECKLIST_a_01a](CHECKLIST_a_01a_v3_screening_semantics.md)）；**Step 8 一致性 PASS-WITH-COMMENTS**（主审自查 RULE-4，0 P1/0 P2/3 P3，见 [CHECKLIST_a_01a §15](CHECKLIST_a_01a_v3_screening_semantics.md)）；**Step 9 TDD 已完成**（S0-S6 红→绿，门禁全绿）；**Step 10 验收通过**（88/88，CI run 47321054216 四 job 全绿，见 [CHECKLIST_a_01a §14](CHECKLIST_a_01a_v3_screening_semantics.md)）
> **依据**：[RESEARCH_a_01a](RESEARCH_a_01a_v3_screening_semantics.md)（C1-C20 / S1-S5 / K1-K6 / G-A01a-1..9 / U-A01a-1..8 / H-A01a-1..4）
> **上游**：[REVIEW_framework_audit_final §3.1](REVIEW_framework_audit_final_2026-12-04.md)；[PROGRESS §1.4.1 A-01](PROGRESS.md)
> **基线**：代码事实 `916825a`；文档 `8868aa9`；本文行号均指基线，Step 9 落码后回填实际行号
> **作者**：本会话主审；Step 4 reviewer 必须独立（RULE-5）

---

## 1. 目标与非目标

### 1.1 目标（可验收）

| # | 目标 | 验收读数 |
|---|---|---|
| O1 | V3 `n_stocks > top_n` 分支改为 **long-only 方向选股**：只买 `signal > 0`，负信号不买 | 方向红测试转绿；`positions[:, 负信号列] == 0` |
| O2 | `top_n` 精确截断：正信号数 > `top_n` 时取恰好 `top_n`；并列按股票索引升序确定性截断 | 并列夹具 `[1,1,1,1], top_n=2` → 恰好 2 只（索引 0/1） |
| O3 | 结果字典新增 `limitations` 块：5 项限制标记 + `purpose` + `unsupported_features` + `schema_version` + `selection_rule` + `tie_break` + `signal_timing` | schema 精确键集测试转绿 |
| O4 | 两处镜像实现同步：`tests/_reference_impl.py` 与 `scripts/external_benchmark/_spec.py` | 镜像 parity 测试转绿；`test_reference_diff` 转绿 |
| O5 | 口径表与历史文档不产生“abs 选股”矛盾 | `BACKTEST_CALIBER_MAPPING` 更新；历史文档加 superseded 注记 |
| O6 | golden G4/G5 **零重录**；cross-engine 5 例不变；`metrics_method` 键集不变 | 既有门禁读数 |
| O7 | 不新增依赖、不新增配置、不新增模块 | `git diff` 仅 5 个代码/测试文件 + 文档 |

### 1.2 非目标（明确不做）

1. **不修同日收盘成交 / 信号 lag / T+1**：`execution_timing="same_close"` 只披露；自动 lag 拆 A-01b。
2. **不强制掩码必填**：`masks_applied` 只标记；“缺失拒绝运行”拆 A-01b。
3. **不修 `new_cash` 负值 / 现金守卫 / 融资成本**：只写 `cash_guard=False`；拆 A-01b。
4. **不修整手 / 佣金下限 / 印花税 / 滑点**：只写 `cost_model="flat_rate"`、`lot_rounding=False`；拆 A-01b。
5. **不修 `sellable_mask=False` 强制清零、价格无效导致的权重稀释、`±inf` 信号**：观测项 O-A01a-1..3，另立批次。
6. **不新增 long-short 模式**：V3 明确拒绝负持仓；反向因子由调用方先翻转。
7. **不改 golden / cross-engine / P-015 B1-B5 的数值基线**：两处镜像必须同步，但 B1-B5 数据全正且互异，输出不变。

---

## 2. 设计依据与假设

### 2.1 调研结论 → 设计决策

| 调研结论 | 设计决策 | 引用 |
|---|---|---|
| K1 `abs` 分支把负信号买成正仓位 | D1：`n_stocks > top_n` 改为正信号 top_n；负信号不入选 | RESEARCH §3.2 / C2-C3 |
| K2 同日收盘是 decision-time 不一致 | D5：结果写 `execution_timing="same_close"`、`signal_timing="same_close"`；本批不自动 lag | RESEARCH §3.2 / C4-C5 / S1 |
| K3 结果层无免责声明 | D5：新增 `limitations` 块（含 `purpose` / `unsupported_features`） | RESEARCH §3.2 / C9-C10 |
| K4 并列 `>=` 超选 | D1：精确 `top_n` + 股票索引升序 tie-break | RESEARCH §3.2 / C18 |
| K5 掩码缺省全 True | D5/D6：`masks_applied` 记录来源；D9：不拒绝运行（拒绝策略拆 A-01b） | RESEARCH §3.2 / C8 |
| K6 经济偏差方向不可先验 | D5：只声明口径，不声称收益高低 | RESEARCH §3.2 / S1 |
| G-A01a-2 无方向断言 | D7（镜像同步）+ §12.3（TDD 先红后绿）：新增 9 例 + 镜像 parity | RESEARCH §4 |
| G-A01a-9 口径表行号漂移 | D8：同提交更新 `BACKTEST_CALIBER_MAPPING`；历史文档加 superseded 注记 | RESEARCH §4 / C19 |
| H-A01a-1 long-only 语义待定 | D1 裁决：以 `signal > 0` 为 long-only 语义；拒绝保留 `abs` | RESEARCH §6.1 |
| H-A01a-2 `top_n` 上限、不补位 | D3 裁决：保持“先选 top_n，再 `& buyable`，不补位” | RESEARCH §6.1 |
| H-A01a-3 结果消费者允许 additive 键 | D5 裁决：additive；已核对仓内消费面子集/`metrics_method` 精确键集 | 本文 §13.2 |
| H-A01a-4 外部用户依赖旧 abs | B 类：无法仓内验证；CHANGELOG 标注行为变更 | 本文 §17 |

### 2.2 职责边界（ADR-0002 式）

**职责内**：V3 的选股方向、top_n 截断、tie-break、结果限制块、两处镜像同步、口径表/历史注记。

**职责外（独立问题域/工具链）**：

- 成交时点与订单执行（T+1 / 开盘价 / 待执行队列 / 涨跌停）——V3 无订单链路，属 V2 或 A-01b。
- 组合优化、风险模型、整手/费用模型、现金约束——A-01b 或后续批次。
- 掩码语义（`sellable` 反向、无效价格稀释）——O-A01a-1/2，建议 A-24。
- 前视检测——U-TSP-1 已独立落地；A-01a 只披露 V3 的 same-close 口径，不重复实现检测器。

**能力边界**：A-01a 不把 V3 变成“可执行回测”；它仍是快速因子预筛选工具，结果必须携带限制块。

### 2.3 假设处置（承接 RESEARCH §6.1）

| 假设 | 处置 | 依据 |
|---|---|---|
| H-A01a-1 long-only 语义 | **A（已裁决）**：`signal > 0`；`abs` 与 long-only/负持仓拒绝矛盾 | C2/C3；D1 |
| H-A01a-2 top_n 上限、不补位 | **A（已裁决）**：保持现状，先选后过滤 | C2；D3 |
| H-A01a-3 additive 键安全 | **A（已核对）**：仓内消费面均为子集取值或仅对 `metrics_method` 精确键集 | §13.2 |
| H-A01a-4 外部用户依赖旧 abs | **B（接受风险）**：V3 为实验性筛选器；CHANGELOG 明示行为变更 | §17 |

---

## 3. 架构与模块划分

### 3.1 整体架构（无新模块）

```
DataLoaderV3 (factor_data / price_data / mask_data)
        │
        ▼
VectorBacktestEngine.setup
  └─ _precompute_signals  → self._signals (n_dates × n_stocks)
        │
        ▼
run() 日循环
  └─ _rebalance_vectorized(i, top_n)
       ├─ signal = self._signals[i]
       ├─ prices = close[i]
       ├─ buyable/sellable = mask_data 或全 True
       └─ _rebalance_kernel  ← D1 long-only top_n 选股
            └─ target_positions / trades / costs / cash
        │
        ▼
_generate_results()
  ├─ _metrics_kernel → 6 指标 + metrics_method（不变）
  └─ limitations（D5：5 项限制 + purpose/unsupported/schema/selection/tie）
```

### 3.2 模块划分

| 文件 | 职责 | 变更 |
|---|---|---|
| `core/engine_v3_vector.py` | 生产内核 + 结果层 | 选股分支重写；新增限制块常量与 `limitations` 键；模块 docstring 增选股语义 |
| `tests/_reference_impl.py` | P-011 参考实现（差分 oracle） | `ref_rebalance_kernel` 选股同步为 long-only top_n + tie-break |
| `scripts/external_benchmark/_spec.py` | P-015 声明式规格（对拍 oracle） | `select_top` 同步；B4 注释更新 |
| `tests/test_a01a_v3_direction_semantics.py` | 新增 9 例 | 方向 / tie / 引擎 / 限制块 / 边界 / 镜像 parity |
| `tests/test_reference_diff.py` | 既有差分用例 | `_kernel_cases` 增确定性并列 case（不改用例数） |
| `docs/BACKTEST_CALIBER_MAPPING.md` | 口径表（活文档） | 新增选股方向行；改选股并列/输出/掩码行；回填 V3 锚点 |
| 历史文档 3 份 | P-015 / P-011 时点记录 | 只加 superseded 注记，不改历史断言 |
| `CHANGELOG.md` / `docs/PROGRESS.md` | 发布说明 / 台账 | 行为变更 + Step 台账 |

### 3.3 不修改清单

`core/engine_v2.py`、`core/config.py`、`core/data_v3.py`、`core/factory.py`、`cli.py`、`live/`、`services/`、`filter/`、`strategies/`、`tests/golden/`、`tests/_golden_cases.py`、`tests/test_cross_engine_equivalence.py` 均零 diff。

---

## 4. 选股语义（D1-D4）

### D1 `_rebalance_kernel` 选股规则

**输入**：`signal`（当日信号）、`top_n`、`buyable_mask`；`signal_clean = np.nan_to_num(signal, nan=0.0)`。

**规则**：

1. `top_n <= 0` → 不产生新目标，返回 `positions.copy(), cash`（维持现有持仓/现金；与 `n_selected == 0` 同语义）。
2. `n_stocks <= top_n` → `selected_mask = signal_clean > 0`（**与现状逐字一致**，保护 golden/cross-engine）。
3. `n_stocks > top_n`：
   - 统计 `positive_count = count(signal_clean > 0)`；
   - `positive_count == 0` → 全 False；
   - `positive_count <= top_n` → `selected_mask = signal_clean > 0`（全选正信号）；
   - `positive_count > top_n` → 在正信号中取**恰好 top_n**：
     - `work[i] = signal_clean[i]` if positive else `-inf`；
     - `threshold = work[argpartition(work, -top_n)[-top_n]]`；
     - 先选 `work > threshold`；再按 `i` 升序补齐 `work == threshold` 直到恰好 `top_n`。
4. `selected_mask = selected_mask & buyable_mask`（**先选后过滤，不补位**，保持 D3）。

**伪代码**：

```python
@njit
def _rebalance_kernel(positions, cash, last_portfolio_value, signal, prices,
                      buyable_mask, sellable_mask, top_n, cost_rate):
    n_stocks = len(signal)
    signal_clean = np.nan_to_num(signal, nan=0.0)

    if top_n <= 0:
        return positions.copy(), cash

    if n_stocks <= top_n:
        selected_mask = signal_clean > 0.0
    else:
        work = np.empty(n_stocks, dtype=np.float64)
        positive_count = 0
        for i in range(n_stocks):
            if signal_clean[i] > 0.0:
                work[i] = signal_clean[i]
                positive_count += 1
            else:
                work[i] = -np.inf

        if positive_count == 0:
            selected_mask = np.zeros(n_stocks, dtype=np.bool_)
        elif positive_count <= top_n:
            selected_mask = signal_clean > 0.0
        else:
            threshold_idx = np.argpartition(work, -top_n)[-top_n]
            threshold = work[threshold_idx]
            selected_mask = np.zeros(n_stocks, dtype=np.bool_)
            n_above = 0
            for i in range(n_stocks):
                if work[i] > threshold:
                    selected_mask[i] = True
                    n_above += 1
            keep_equal = top_n - n_above
            for i in range(n_stocks):
                if keep_equal <= 0:
                    break
                if work[i] == threshold:
                    selected_mask[i] = True
                    keep_equal -= 1

    selected_mask = selected_mask & buyable_mask
    # 以下目标仓位/卖出约束/费用/现金逻辑逐字不变
```

### D2 非 `abs` 分支保持逐字一致

`n_stocks <= top_n` 分支保留 `selected_mask = signal_clean > 0`，不改比较符、不改顺序。目的：golden G4/G5、cross-engine 5 例、`test_metrics_single_source` 的 V3 路径零变化。

### D3 `buyable` 过滤后不补位

保持现状：先按信号选 `top_n`，再 `& buyable_mask`；过滤后 `n_selected < top_n` 时如实持有更少，不从后续信号补位。拒绝“在 buyable 子集内重新选 top_n”的方案（会改变现有语义与测试）。

### D4 反向因子处理

V3 只买正信号；若用户要检验反向因子，应在传入 `factor_data` 前翻转（`factor = -factor`），不在引擎内用 `abs` 或 `selection_mode`。目的：保持单一 long-only 语义，避免“负信号买成正腿”。

---

## 5. 结果限制块（D5-D6）

### D5 `limitations` schema（版本 1.0）

`_generate_results` 在原有键之外新增 **一个** additive 键：

```python
dl = self.dl
assert dl is not None
limitations = {
    "schema_version": V3_LIMITATION_SCHEMA_VERSION,
    "purpose": self.purpose,
    "unsupported_features": list(self.unsupported_features),
    "selection_rule": V3_SELECTION_RULE,
    "tie_break": V3_TIE_BREAK,
    "execution_timing": V3_EXECUTION_TIMING,
    "signal_timing": V3_SIGNAL_TIMING,
    "cost_model": V3_COST_MODEL,
    "lot_rounding": V3_LOT_ROUNDING,
    "cash_guard": V3_CASH_GUARD,
    "masks_applied": {
        "buyable": "buyable" in dl.mask_data,
        "sellable": "sellable" in dl.mask_data,
    },
}
# return {**原有键, "limitations": limitations}
```

**字段语义**：

| 字段 | 类型 | 语义 |
|---|---|---|
| `schema_version` | str | 限制块 schema 版本；本批 `"1.0"`；字段变更须升版 |
| `purpose` | str | 复制 `VectorBacktestEngine.purpose`（不新增真相源） |
| `unsupported_features` | list[str] | 复制类属性（`list(...)` 防共享可变对象） |
| `selection_rule` | str | 本批固定 `"long_only_signal_desc_top_n"` |
| `tie_break` | str | 本批固定 `"signal_desc_index_asc"` |
| `execution_timing` | str | `"same_close"`：索引日 `i` 信号 + `close[i]` 成交 |
| `signal_timing` | str | `"same_close"`：信号与成交同索引日；显式冗余便于审计 |
| `cost_model` | str | `"flat_rate"`：单一 `cost_rate` 对称计费 |
| `lot_rounding` | bool | `False`：连续股数，无 100 股整手 |
| `cash_guard` | bool | `False`：`new_cash` 可为负，无融资成本 |
| `masks_applied` | dict[str,bool] | `buyable`/`sellable` 是否由 `DataLoaderV3` 提供；`True` ≠ 有过滤生效，仅表示来源存在 |

**模块常量**（单一真相源）：

```python
V3_LIMITATION_SCHEMA_VERSION = "1.0"
V3_SELECTION_RULE = "long_only_signal_desc_top_n"
V3_TIE_BREAK = "signal_desc_index_asc"
V3_EXECUTION_TIMING = "same_close"
V3_SIGNAL_TIMING = "same_close"
V3_COST_MODEL = "flat_rate"
V3_LOT_ROUNDING = False
V3_CASH_GUARD = False
```

### D6 `masks_applied` 用 dict 而非 bool

选 `{"buyable": bool, "sellable": bool}`：两个掩码可独立缺失，bool 会丢失“只提供 buyable”的部分信息。`masks_applied` 只表示**来源是否提供**，不表示是否实际过滤掉任何标的；若需要“过滤计数”，属后续批次。

---

## 6. 镜像实现与 parity（D7）

### D7 两处镜像必须同步

| 镜像 | 位置 | 角色 | 同步内容 |
|---|---|---|---|
| P-011 参考实现 | `tests/_reference_impl.py::ref_rebalance_kernel` | 差分 oracle；**禁止 import 被测实现** | 选股块改为 D1；保持成本/现金累加顺序不变 |
| P-015 规格 | `scripts/external_benchmark/_spec.py::select_top` | 对拍 oracle；**禁止 import 被测实现** | 选股块改为 D1；B4 注释更新 |

**参考实现伪代码**：

```python
def ref_rebalance_kernel(...):
    signal_clean = np.nan_to_num(signal, nan=0.0)
    if top_n <= 0:
        return positions.copy(), float(cash)
    if n_stocks <= top_n:
        selected = signal_clean > 0
    else:
        positive = signal_clean > 0
        n_positive = int(np.sum(positive))
        if n_positive == 0:
            selected = np.zeros(n_stocks, dtype=bool)
        elif n_positive <= top_n:
            selected = positive
        else:
            work = np.where(positive, signal_clean, -np.inf)
            threshold = np.partition(work, n_stocks - top_n)[n_stocks - top_n]
            selected = work > threshold
            need = top_n - int(np.sum(selected))
            for i in range(n_stocks):
                if need <= 0:
                    break
                if work[i] == threshold:
                    selected[i] = True
                    need -= 1
    selected = selected & buyable_mask
    # 以下逐字保持
```

**parity 测试**：新增 `T-A01a-08`，在 `positions=0 / prices=1 / buyable=sellable=True` 下比较：

- `_rebalance_kernel(...).positions > 0`
- `ref_rebalance_kernel(...).positions > 0`
- `_spec.select_top(signal, top_n)`

三者对同一组 `signal/top_n` 必须**逐元素相等**，覆盖：混合正负、并列、全负、全零、`n_stocks <= top_n`、`top_n <= 0`、含 NaN。

> 目的：两处镜像都是独立 oracle，不能 import 被测实现；parity 测试是防漂移的唯一机械保护。

### D8 文档同步与历史注记

1. **活文档**：`docs/BACKTEST_CALIBER_MAPPING.md` 同提交更新——新增“选股方向”行；改“选股并列”“输出”“可交易掩码”行；回填 V3 实际行号；表头加 A-01a 变更注。**顺带更正复权行**：当前 `DataLoaderV3` 无 `from_data_manager`（P-004 已删除死 API），V3 价格由调用方传入，不做复权转换；该行为历史漂移，非 A-01a 引入。
2. **历史文档**（只加 superseded 注记，不改原断言/读数）：
   - `docs/DESIGN_p015_external_benchmark.md`：§3.4/§8 的 `abs(signal)` 为 P-015 时点事实；B1-B5 全正互异，结论不变。
   - `docs/IMPL_backtest_validation.md`：§4.2 的 `ref_rebalance_kernel` 镜像已随 A-01a 更新。
   - `docs/CHECKLIST_p015_external_benchmark.md`：`_spec.py:97-103` 的“逐字翻译”为 P-015 时点记录；A-01a 后已同步新语义。
3. **发布/台账**：`CHANGELOG.md`（Fixed/Added/Changed）+ `docs/PROGRESS.md` §3.122。

### D9 范围冻结（不在 A-01a）

| 项 | 处置 |
|---|---|
| 同日收盘 / 信号 lag / T+1 | 只写 `execution_timing/signal_timing`；自动 lag 拆 A-01b |
| 掩码缺失拒绝运行 | 只写 `masks_applied`；拒绝策略拆 A-01b |
| `new_cash` 负值 / 现金守卫 / 融资成本 | 只写 `cash_guard=False`；拆 A-01b |
| 整手 / 佣金下限 / 印花税 / 滑点 | 只写 `cost_model/lot_rounding`；拆 A-01b |
| `sellable_mask=False` 语义 | O-A01a-1；建议 A-24 |
| 无效价格权重稀释 | O-A01a-2；A-01b |
| `±inf` 信号 | O-A01a-3；A-01b / 输入校验批 |
| long-short 模式 | 拒绝（M4）；V3 明确 long-only |

---

## 7. 接口签名与数据结构

### 7.1 `_rebalance_kernel`（签名不变）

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
) -> tuple[np.ndarray, float]:
    ...
```

不新增参数、不改返回类型；`_reference_impl` / `test_reference_diff` / `test_numba_jit_performance` 调用点零改动。

### 7.2 `_generate_results`（签名不变，新增键）

```python
def _generate_results(self) -> dict[str, Any]:
    ...
    return {
        # 原有键逐字不变
        "portfolio_value": ...,
        "returns": ...,
        "total_return": ...,
        "annual_return": ...,
        "volatility": ...,
        "sharpe_ratio": ...,
        "max_drawdown": ...,
        "risk_free_rate": ...,
        "metrics_method": ...,
        "final_value": ...,
        "initial_value": ...,
        # 新增
        "limitations": {...},
    }
```

`metrics_method` 键集与值不变；`limitations` 为唯一新增顶层键。空结果（`_portfolio_value` 为空）仍返回 `{}`，不新增键。

### 7.3 `select_top`（签名不变，语义更新）

```python
def select_top(signal_row: np.ndarray, top_n: int) -> np.ndarray:
    """V3 A-01a 选股规格：long-only signal desc top_n + 索引升序 tie-break。"""
```

### 7.4 模块常量

见 §5 D5；均为模块级不可变值，不引入新配置/新类。

---

## 8. 数据流与控制流

1. `setup(dl)`：`_precompute_signals` 写入 `self._signals`（因子或默认动量）；不改。
2. `run()`：`i==0` 估值；`i>0` 复制前日仓位；`i % rebalance_freq == 0` 调 `_rebalance_vectorized(i, top_n)`。
3. `_rebalance_vectorized`：取 `signal[i]`、`close[i]`、掩码（缺省全 True）；调 `_rebalance_kernel`；写回 `positions[i]`、`cash[i]`。
4. `_rebalance_kernel`：D1 选股 → `& buyable` → `n_selected` → 等权目标 → sellable 约束 → 交易/费用/现金。
5. `_generate_results`：`_metrics_kernel` 指标 + `metrics_method`（不变）+ `limitations`（D5）。
6. 无新增状态；`masks_applied` 从 `self.dl.mask_data` 现算，不缓存。

---

## 9. 错误处理与边界

| 场景 | 处理 | 用户可见 |
|---|---|---|
| `top_n <= 0` | 不产生新目标，返回 `positions.copy(), cash` | 无异常；持仓/现金维持 |
| `positive_count == 0`（全负/全零/全 NaN） | `selected_mask` 全 False → `n_selected==0` → 返回原持仓/现金 | 无异常；不买入负信号 |
| `n_selected == 0`（buyable 过滤后） | 返回原持仓/现金 | 无异常；可能持有更少 |
| 掩码未提供 | 全 True；`masks_applied` 对应 false | 结果块可见 |
| 选中标的价格 `<= 0` | 目标仓位 0，但计入 `n_selected`（权重稀释） | 已知 O-A01a-2；本批不改 |
| 信号 NaN | `nan_to_num(nan=0.0)` → 非正 → 不入选 | 与现状一致 |
| 信号 `±inf` | 保持 `nan_to_num(nan=0.0)` 现状；`+inf` 可能入选 | 已知 O-A01a-3；本批不改 |
| `top_n` 非整数 | 不在本批新增校验；沿用现有行为 | 保持现状 |
| `_portfolio_value` 为空 | 返回 `{}` | 与现状一致 |
| `self.dl is None` | `run()` 已有 `RuntimeError`；`_generate_results` 空结果早退 | 与现状一致 |

---

## 10. 不变式（ADD 审计依据）

| ID | 不变式 | 验证 |
|---|---|---|
| I1 | `selected_mask[i]` 为 True ⇒ `signal_clean[i] > 0` | T-A01a-01 / 03 |
| I2 | `n_stocks > top_n` 时，`sum(selected_mask before buyable) == min(top_n, positive_count)` | T-A01a-02 / 08 |
| I3 | 并列阈值处按股票索引升序保留；同输入结果逐元素确定 | T-A01a-02 / 08 |
| I4 | `n_stocks <= top_n` 分支与现状逐字一致 | T-A01a-06 / golden / cross-engine |
| I5 | 目标仓位不产生负值；负信号列目标为 0 | T-A01a-01 / 03 |
| I6 | `n_selected == 0` 时持仓/现金原样返回 | 既有 all-NaN / 零价测试；T-A01a-07 |
| I7 | `top_n <= 0` 时不产生新目标 | T-A01a-07 |
| I8 | `buyable` 在选股后应用；过滤后不补位；`sum(selected & buyable) <= top_n` | T-A01a-05 |
| I9 | 非空结果必含 `limitations`，键集恰为 §5 D5 的 11 个键 | T-A01a-04 |
| I10 | `metrics_method` 键集/值不变 | 既有 `test_metrics_single_source` |
| I11 | golden G4/G5 零重录；cross-engine 5 例不变 | E1 门禁 |
| I12 | 5000 股再平衡仍 `<10ms`（现有性能测试） | E1 门禁 |

---

## 11. 替代方案（拒绝记录）

| 方案 | 描述 | 拒绝理由 | 代价 |
|---|---|---|---|
| **M1 保留 `abs`** | 仅加限制块，不改选股 | 负信号仍被买成正腿；与 long-only/负持仓拒绝矛盾；不满足 A-01 验收 | 缺陷保留，A-01a 无意义 |
| **M2 可配置 `selection_mode`** | 默认 long-only，显式 `absolute` 保留旧行为 | 新增配置面；`absolute` 仍会把负信号买成正腿，易误用；无用户需求 | 配置/文档/测试面扩大 |
| **M3 先按信号排序再过滤负值** | 取全市场前 top_n，再剔除负值 | 若前 top_n 含负值，正信号持仓 < top_n，且与“取正信号前 top_n”不一致 | 选股数量不稳定，解释成本高 |
| **M4 按 `abs` 选股 + 负信号做空** | 保留 abs 经济含义，允许负仓位 | V3 明确拒绝 `allow_negative_stock_positions`；无保证金/风控/期货会计 | 大范围新面，超出筛选器定位 |
| **M5 自动 lag/ T+1** | 引擎内 `signal.shift(1)` 或次日开盘成交 | 改变所有结果；需 golden 裁决；A-01a 只披露 | 行为面过大，拆 A-01b |
| **M6 掩码必填** | 缺失 `buyable/sellable` 直接拒绝运行 | 破坏现有大量无掩码测试/调用；A-01a 只标记 | 迁移面大，拆 A-01b |
| **M7 保留 `>=` 并列超选** | 不修 tie，只改方向 | 违反 `top_n` 上限；现有测试已断言 `<= top_n`，只是随机数据未命中 | 不变量不成立，后续难解释 |
| **M8 tie-break 用 `argsort`/随机** | 稳定排序或随机选择 | `argsort` O(n log n) 且 tie 稳定性依赖实现；随机破坏确定性 | 性能/可复现性风险 |
| **M9 限制块用 flat keys** | 把 `execution_timing` 等直接放结果顶层 | 污染顶层命名空间；未来字段冲突；schema 版本难带 | 迁移/命名成本 |
| **M10 `masks_applied` 用 bool** | 只记“是否有掩码” | 丢失 buyable/sellable 独立信息 | 审计信息不足 |
| **M11 镜像不更新/import 内核** | 只改生产内核；或让镜像 import 内核 | 不更新会导致 `test_reference_diff`/P-015 G1 红；import 内核使 oracle 变成同义反复 | 差分证据失效 |

---

## 12. 测试映射（9 例新增 + 既有回归）

### 12.1 新增 `tests/test_a01a_v3_direction_semantics.py`

| ID | 用例 | 输入 / 断言 | 预期红/绿 |
|---|---|---|---|
| **T-A01a-01** | `test_negative_signal_not_bought_kernel` | `signal=[2,-3,1,0.5], top_n=2`，全 buyable，prices=10，positions=0，last_pv=1000 → 索引 1 仓位 **0**；索引 0/2 >0；索引 3=0 | **红**（现选 0/1）→ 绿 |
| **T-A01a-02** | `test_tie_exact_top_n_kernel` | `signal=[1,1,1,1], top_n=2` → 恰好索引 0/1 >0，2/3=0 | **红**（现 4 只）→ 绿 |
| **T-A01a-03** | `test_engine_direction_and_tie` | 4 股 × 3 日，factor 行 `[2,-3,1,0.5]`，`top_n=2`, `rebalance_freq=1` → 每个再平衡日负信号列全 0，持仓数 ==2 | **红** → 绿 |
| **T-A01a-04** | `test_limitations_schema_no_masks` | 无掩码运行 → `set(results["limitations"])` == 11 键；`masks_applied=={"buyable":False,"sellable":False}`；`purpose/unsupported_features` 与引擎一致；`unsupported_features is not engine.unsupported_features` | **红**（KeyError）→ 绿 |
| **T-A01a-05** | `test_masks_applied_partial` | 只传 `buyable` → `{"buyable":True,"sellable":False}`；再传两者 → `{True,True}`；`signal=[4,3,2,1], top_n=2`、索引 0 不可买 → 选 0/1 后过滤只剩索引 1，**不补位**到索引 2 | **红** → 绿；**红源 = limitations/masks_applied KeyError**（“不补位”断言在新旧选股语义下输出相同，属守卫性断言；Step 9 红读数勿误记为行为转红，Step 4 P3-2） |
| **T-A01a-06** | `test_non_abs_branch_unchanged` | `n_stocks=2, top_n=2, signal=[1,-1]` → 索引 0 >0、索引 1=0（与旧行为一致） | 绿（守卫） |
| **T-A01a-07** | `test_top_n_nonpositive_holds_existing` | `top_n=0`，已有持仓 + 正信号 → 持仓/现金原样；全负信号 → 原样 | **红**（现 top_n=0 全选）→ 绿 |
| **T-A01a-08** | `test_mirror_parity` | 参数化 7 组 signal/top_n（混合正负/并列/全负/全零/含 NaN/`n<=top_n`/`top_n<=0`）；**双重断言**：① 每组附**新语义期望 mask**（与 T09 同构）；② `_rebalance_kernel` vs `ref_rebalance_kernel` vs `_spec.select_top` 逐元素相等（parity） | **红**（步骤 1 即红：旧内核不满足期望 mask；步骤 2-5 三镜像分别更新期间 parity 破裂续红）→ 三者对齐后绿。**Step 4 P2-1 修正**：原标注“纯 parity、步骤 1 绿”不成立，已按复审方案 (a) 补期望 mask |
| **T-A01a-09** | `test_spec_select_top_semantics` | `select_top([2,-3,1,0.5],2)` → `[T,F,T,F]`；`select_top([1,1,1,1],2)` → `[T,T,F,F]` | **红** → 绿 |

### 12.2 既有测试（回归）

| 测试 | 期望 | 说明 |
|---|---|---|
| `tests/test_reference_diff.py` | 绿 | 参考实现同步；`_kernel_cases` 增确定性并列 case |
| `tests/test_numba_jit_performance.py` | 绿 | 方向修正后 `<= top_n` / 不可买 / 不可卖断言仍成立；性能 `<10ms` |
| `tests/test_engine_v3.py` | 绿 | 结果键/仓位非负/性能断言宽；结果数值可变 |
| `tests/test_p2_v3_alignment.py` | 绿 | 结果键为子集断言；`purpose/unsupported_features` 不变 |
| `tests/test_metrics_single_source.py` | 绿 | `metrics_method` 精确键集不受影响 |
| `tests/test_cross_engine_equivalence.py` | 绿 | 2 股 / `top_n=2` 非 abs 分支 |
| `tests/_golden_cases.py` G4/G5 | 绿 | `top_n=n_codes` 非 abs 分支；**零重录** |
| `scripts/external_benchmark/verify_p015.py` | 绿（手动） | B1-B5 因子全正且互异；`select_top` 新旧输出一致 |

### 12.3 TDD 顺序（先红后绿）

1. **写新测试**（T-A01a-01..09）：T01/T02/T03/T04/T05/T07/T08/T09 红（T08 因附新语义期望 mask，步骤 1 即红；步骤 2-5 三镜像分别更新期间 parity 破裂续红——Step 4 P2-1 修正）；T06 守卫绿。
2. **更新 `tests/_reference_impl.py`**：`test_reference_diff` 转红（旧内核 vs 新参考）——记录“镜像漂移红”。
3. **更新 `core/engine_v3_vector.py` 选股**：新测试 + `test_reference_diff` 转绿。
4. **更新结果 `limitations`**：T04/T05 绿。
5. **更新 `_spec.select_top`**：T08/T09 绿；P-015 手动复跑。
6. **文档/口径表/CHANGELOG/PROGRESS**：Step 8 前完成。

---

## 13. 兼容性与影响面

### 13.1 行为影响

| 面 | 影响 | 保护 |
|---|---|---|
| V3 选股 | 仅 `n_stocks > top_n` 且存在负信号时改变；全正信号用户结果不变（除并列超选修正） | 方向/tie 测试 |
| V3 `top_n<=0` | 从“旧实现全选”改为“不产生新目标，维持持仓/现金” | T-A01a-07；CHANGELOG 行为变更 |
| V3 结果 | 新增 `limitations`；原指标键不变 | schema 测试；`metrics_method` 既有测试 |
| golden | G4/G5 非 abs 分支；零重录 | E1 |
| cross-engine | 2 股 / `top_n=2` 非 abs；5 例不变 | E1 |
| P-015 B1-B5 | 因子全正且互异；输出不变 | 手动 `verify_p015` |
| 性能 | O(n) + `argpartition`；无 `argsort` | 5000 股 `<10ms` 测试 |
| 外部用户 | 依赖 abs 的用户结果会变 | CHANGELOG 行为变更；V3 实验性定位 |

### 13.2 结果消费者核对（H-A01a-3）

| 消费者 | 读取方式 | additive 安全性 |
|---|---|---|
| `tools/benchmark.py` | `results["total_return"/"sharpe_ratio"/"max_drawdown"/"final_value"]` 子集 | 安全 |
| `scripts/external_benchmark/export_case.py` | `engine.get_positions()` / `_cash` / `get_portfolio_value()`，不读结果字典 | 安全 |
| `tests/test_metrics_single_source.py` | 仅 `metrics_method` 精确键集 | 安全（不改该键集） |
| `tests/test_p2_v3_alignment.py` | `assertIn` 子集 | 安全 |
| `tests/test_v3_engine_integration.py` | `assertIn` 子集 | 安全 |
| `tests/test_engine_v3.py` | 子集 | 安全 |
| `tests/test_numba_jit_performance.py` | 子集 | 安全 |
| `tests/test_cross_engine_equivalence.py` | `portfolio_value` / positions | 安全 |
| `tests/_golden_cases.py` | metrics 子集 | 安全 |

未发现结果字典**顶层严格键集**断言；`metrics_method` 的精确键集是唯一严格面，保持不变。

### 13.3 文档影响

| 文档 | 变更 |
|---|---|
| `docs/BACKTEST_CALIBER_MAPPING.md` | 新增“选股方向”行；改“选股并列”“输出”“掩码”行；回填 V3 锚点（Step 9 实际行号）；表头加 A-01a 变更注；**顺带更正复权行 `from_data_manager` 的过时描述** |
| `docs/DESIGN_p015_external_benchmark.md` | 加 superseded 注记：§3.4/§8 的 `abs(signal)` 为 P-015 时点事实；B1-B5 结论不变 |
| `docs/IMPL_backtest_validation.md` | §4.2 加注：`ref_rebalance_kernel` 已随 A-01a 改为 long-only top_n |
| `docs/CHECKLIST_p015_external_benchmark.md` | 锚点行加注：P-015 时点逐字翻译；A-01a 后已同步新语义 |
| `CHANGELOG.md` | `Fixed`（负信号被买入）+ `Added`（limitations）+ `Changed`（选股语义） |
| `docs/PROGRESS.md` | §3.122 Step 3 记录 |

> 历史文档只加注，不改原断言/原读数；`docs/CHECKLIST_backtest_validation.md` B1/B2 只检查函数存在与差分通过，无需改。

---

## 14. ADR-0010 三问（新增面）

> 三问：① 是否真被用到（激活条件）？② 放哪层？③ 未激活时副作用是否为 0？

| 新增面 | ① 激活条件 | ② 层级 | ③ 未激活副作用 |
|---|---|---|---|
| 结果 `limitations` 键 | 每次 `_generate_results` 非空结果 | Layer-1 代码 | 0：不读该键的调用方行为不变；不新增 I/O |
| 模块常量 8 个 | import 时定义 | Layer-1 代码 | 0：纯常量，无 I/O/启动 |
| `select_top` 语义更新 | 手动 P-015 脚本 | Layer-1 脚本 | 0：不被生产模块 import |
| 新增测试文件 | `pytest` 收集 | Layer-1 测试资产 | 0：不被生产 import |
| 历史文档注记 | 人工阅读 | Layer-0 文档 | 0：无运行时 |
| 口径表更新 | 人工阅读 | Layer-0 文档 | 0：无运行时 |

**无新增**：配置项、CLI 参数、模块文件、第三方依赖、后台任务。

---

## 15. 风险与缓解

| 风险 | 缓解 |
|---|---|
| 参考实现/规格镜像与内核漂移 | `T-A01a-08` parity；`test_reference_diff` 差分 |
| golden 意外变化 | 非 abs 分支逐字保留；G4/G5 零重录 |
| P-015 校准漂移 | B1-B5 全正互异；`verify_p015` 手动复跑；`_spec.select_top` 同步 |
| 性能回归 | `argpartition` + O(n) 循环；现有 5000 股 `<10ms` 测试 |
| 结果键破坏下游 | additive；`metrics_method` 不变；消费面核对 §13.2 |
| 外部用户依赖 abs | CHANGELOG 明示；V3 定位为实验性筛选器 |
| `top_n<=0` 行为变化 | 明确“不产生新目标”；T-A01a-07 |
| 限制块 schema 漂移 | `schema_version` + 精确键集测试 |
| 历史文档继续声称 abs | 3 份历史文档加 superseded 注记 |

---

## 16. 对 Step 5（实施）的输入

| 阶段 | 任务 | 文件 |
|---|---|---|
| **B1 选股** | D1-D4 内核选股块；`top_n<=0` 早退；模块 docstring | `core/engine_v3_vector.py` |
| **B2 结果** | D5-D6 常量 + `limitations`；断言 `self.dl` 非空 | `core/engine_v3_vector.py` |
| **B3 镜像** | `ref_rebalance_kernel` / `select_top` 同步；`_kernel_cases` 增 tie case | `tests/_reference_impl.py`、`scripts/external_benchmark/_spec.py`、`tests/test_reference_diff.py` |
| **B4 测试** | 9 例新增；红→绿记录 | `tests/test_a01a_v3_direction_semantics.py` |
| **B5 文档** | 口径表、历史注记、CHANGELOG、PROGRESS | §13.3 |
| **B6 门禁** | collect / 全量 / golden / p059 / mypy / black / lint-imports / uv lock / `verify_p015` | 见 §12.2 |

**回退点**：

- B1 回退 = 恢复旧选股块；新测试回红，镜像可一并回退。
- B2 回退 = 删除 `limitations` 键与常量；无其他行为。
- B3 回退 = 恢复旧参考/规格；`test_reference_diff` 回到旧口径。
- B5 纯文档回退；不影响运行时。

**实施约束**：

1. 先写红测试，再改生产代码；不得先改内核再补测。
2. 不得让 `_reference_impl` / `_spec` import 被测实现（保持 oracle 独立性）。
3. 不得改 `metrics_method` 键集。
4. 不得改 `n_stocks <= top_n` 分支的比较符/顺序。
5. 不得顺手修 O-A01a-1/2/3（sellable/无效价格/±inf）。
6. 口径表/历史注记与代码**同一提交**。

---

## 17. 未决项登记（四元块）

| ID | 判据 | 触发条件 | 当前倾向 | 证据等级 |
|---|---|---|---|---|
| **U-A01a-9** `±inf` 信号处理 | 明确定义并测试 `±inf` 的选股/目标仓位语义 | A-01b 或输入校验批次 | 保持现状 `nan_to_num(nan=0.0)`；`+inf` 可能入选，已知 O-A01a-3 | E3 |
| **U-A01a-10** `sellable_mask=False` 语义 | 明确“不可卖”应持有还是清零，并改测试 | A-01b / 建议 A-24 | 本批不改；现有测试锁定“清零”，但与命名相反 | E3 |
| **U-A01a-11** 无效价格导致权重稀释 | 目标仓位语义批次给出 `n_selected` 是否只计有效价格 | A-01b | 本批不改；O-A01a-2 | E3 |
| **U-A01a-12** 外部用户依赖旧 abs | 发布后无回归投诉 / 或用户确认 | 发布说明发出后 | 接受风险；V3 实验性筛选器 | 待核（仓外不可验证） |

> 本批**关闭**的未决项：U-A01a-1..8（RESEARCH §6）——D1-D9 已裁决；H-A01a-1..3 转 A，H-A01a-4 转 B。

---

## 18. Step 4 复审输入

Step 4 由**独立 reviewer**执行（RULE-5；不得与本文作者同基座同会话），逐条核对：

1. **依据**：D1-D9 是否可追溯到 RESEARCH K/G/U/H；有无未验证假设（H-A01a-4 是否已按 B 类处理）。
2. **替代方案**：M1-M11 是否覆盖主要分歧；拒绝理由/代价是否成立；是否遗漏“反向因子在因子层翻转”的说明。
3. **职责边界**：A-01a 是否误吞 A-01b 的 lag/掩码/现金/整手；O-A01a-1/2/3 是否被误纳入。
4. **兼容性**：golden/cross-engine/P-015/reference-diff 四条证据链是否闭合；两处镜像是否都列出。
5. **形态**：结果 schema 是否可机器校验；`masks_applied` dict 是否比 bool 更有必要；`top_n<=0` 语义是否可接受。
6. **风险**：性能、schema、外部用户行为变更是否有缓解。

> 本文**不预勾选** Step 4 checkbox；Review 结论由独立 pass 单独落档。

---

## 19. 变更记录

| 日期 | 版本 | 变更 |
|---|---|---|
| 2026-12-04 | v1.0 | Step 3 DESIGN 初稿：D1-D9、M1-M11、I1-I12、T-A01a-01..09、ADR-0010 三问、未决项 U-A01a-9..12；未写代码 |
| 2026-12-04 | v1.1 | Step 4 独立复审回写（P2-1/P3-1/P3-2）：T-A01a-08 补新语义期望 mask 并改红预期；T-A01a-05 标注红源；§2.1 两行引用补正（D7→D7+§12.3、K5→D5/D6+D9）；新增 §20 复审记录 |
| 2026-12-04 | v1.2 | Step 8 一致性复审（主审自查 RULE-4）：I1-I7 全过，0 P1/0 P2/3 P3；头部状态行更新；详见 CHECKLIST §15 |
| 2026-12-04 | v1.3 | Step 9-10：TDD 先红后绿门禁全绿；验收有条件通过（87/88，X8 CI 待提交） |

---

## 20. Step 4 独立复审记录（2026-12-04，独立 agent）

> **复审人**：独立 agent（未参与 Step 1-3；RULE-5 异构；输出只作标记）
> **结论**：**PASS-WITH-COMMENTS**——**0 P1 / 1 P2 / 2 P3**；D1-D9 设计本体与 §16 B1-B6 实施输入均成立，**可进 Step 5**。
> **基线核实**：HEAD=`8868aa9`，父提交 `916825a`，核心代码零改动，DESIGN 行号绑定成立。

### 20.1 复审方法（agent 自报边界）

- 完整读取 DESIGN/RESEARCH；读码核对 `core/engine_v3_vector.py`（内核/`__init__`/`_rebalance_vectorized`/`_generate_results`）、golden G4/G5、cross-engine、`test_reference_diff.py` 全部 kernel cases、`test_numba_jit_performance.py`、两处镜像现状、`_spec.py`（select_top + B1-B5 build_data）、`core/data_v3.py`、9 个结果消费文件、口径表与 3 份历史文档锚点。
- 两最小反例、tie 补齐存在性/不多补证明、`top_n=0` 旧行为（`argpartition(abs,-0)[-0]`≡取最小值→全选）、B4 新旧选中集相等、T-A01a 红/绿预期均为**读码桌面推演**；全仓 `assert set(...)` 扫描核实无表外严格键集消费者。
- **未做**：未执行任何仓内代码；numba 兼容性为静态判断（依据内核既有 @njit 先例：argpartition L116 / bool& L121 / zeros L131 / empty L182）；variant 0 转红为固定种子概率论证；S1-S5 沿用 Step 2 已通过读数；golden 基线未重放（零重录基于分支不变性静态论证）。

### 20.2 判定汇总

| 组 | 判定 | 要点 |
|---|---|---|
| D1-D9 | **9/9 确认** | D1 可溯 K1/K4/H-A01a-1；D7 两镜像 threshold 取值位置等价（`partition(work,n-top_n)[n-top_n]` ≡ `argpartition(work,-top_n)[-top_n]`）且 tie-break 同为索引升序；D8 确认口径表 5 处锚点漂移与 `from_data_manager` 死引用；D9 冻结清晰 |
| M1-M11 | **11/11 确认** | 与 RESEARCH M-A..M-D 对应；M7 引 C18 `n_held<=top_n` 断言核实；无归因扭曲（K2/S1 仅用于披露口径，未声称收益方向） |
| I1-I12 | 确认 | I7 旧行为属实且**全仓无既有测试依赖 top_n=0 全选**（实参扫描：_kernel_cases {1,n//2,n} / golden n_codes / cross-engine 2 / test_numba 10-100 均 ≥1） |
| T-A01a-01..09 | 8 红→绿 + 1 守卫绿 | 红推演全部成立；唯 T08 红预期标注错误（P2-1，已修正） |
| 兼容性四链 | **全部闭合** | golden（top_n=n_codes）/ cross-engine（2 股 top_n=2）/ P-015（B4 旧 `abs>=3`={2,3} ≡ 新 {3}+补{2}，翻转日同理）/ reference-diff（variant 0 含负信号 7 组 abs 分支 case 更新参考后必红；variant 1 全 abs 连续无并列不贡献红） |
| 结果消费面 | 确认 | §13.2 九项逐一核实；全仓仅 2 处 `assert set(...)`（均 `metrics_method`） |

### 20.3 算法正确性证明（复审补充）

记 `a = count(work > threshold)`、`c = count(work == threshold)`。partition 语义给出 `a < top_n ≤ a + c` → `keep_equal = top_n - a ≤ c` 必可补齐，且 `break` 防多补；`threshold > 0`（`positive_count > top_n ≥ 1`）→ `-inf` 哨兵永不误入；`argpartition` 仅在 `top_n ≥ 1` 分支调用，规避 kth=0 退化。

### 20.4 发现与处置

| 级别 | 发现 | 处置 |
|---|---|---|
| **P2-1** | T-A01a-08 原标注“纯 parity、TDD 步骤 1 绿”与 §12.3 矛盾：三镜像旧语义对 7 组参数彼此相等，步骤 1 实为绿；红窗口在步骤 2-5 之间 → F5 红读数会失真 | **已按复审方案 (a) 修正**：T08 补新语义期望 mask 断言（§12.1），步骤 1 即红、三镜像更新期间 parity 破裂续红；§12.3 步骤 1 同步更正 |
| P3-1 | §2.1 两行引用不精确：G-A01a-2 行 D7 未含 §12.3；K5 行 D6 未含 D9 | **已回写**：G-A01a-2 → D7 + §12.3；K5 → D5/D6 + D9 |
| P3-2 | T-A01a-05 红源说明：其“不补位”断言新旧语义输出相同（守卫性），红实际来自 limitations KeyError | **已回写**：§12.1 T05 行标注红源，Step 9 红读数勿误记 |

### 20.5 Step 4 门禁（SPEC_PROCESS）

- [x] 设计基于已验证的调研结论（D1-D9 全部可溯 RESEARCH K/G/U/H；复审逐条核对）
- [x] 无未经验证的假设（H-A01a-1..3 转 A、H-A01a-4 转 B 显式登记；无假设被当已验证使用）
- [x] 无论证驱动的归因扭曲（K2/S1 仅用于“披露口径”，未声称收益方向；M 表拒绝理由含代价）
- [x] 替代方案至少列 2 个并被否决（M1-M11 共 11 条，均含拒绝理由与代价）
- [x] 职责边界清晰（D9 范围冻结 8 项；§16 约束 5 明令不修 O-A01a-1/2/3；无 A-01b 吞并）
