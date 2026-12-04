# IMPL — A-01a V3 筛选语义修正（long-only 方向选股 + 结果限制块）

> **批次**：A-01a（A-01 子项；P1，条件性）
> **日期**：2026-12-04
> **状态**：Step 5 IMPLEMENTATION 落盘；**Step 6 独立复审 PASS-WITH-COMMENTS（2026-12-04，独立 agent）**——0 P1 / 2 P2（已回写）/ 3 P3（已裁决/登记），见 §16；**Step 7 CHECKLIST 已落盘**（[CHECKLIST_a_01a](CHECKLIST_a_01a_v3_screening_semantics.md)）；**Step 8 一致性 PASS-WITH-COMMENTS**（主审自查 RULE-4，0 P1/0 P2/3 P3，见 [CHECKLIST_a_01a §15](CHECKLIST_a_01a_v3_screening_semantics.md)）；**Step 9 TDD 已完成**（S0-S6 红→绿，门禁全绿，见 CHECKLIST §13.1）；**Step 10 验收通过**（88/88，CI run 47321054216 四 job 全绿，见 [CHECKLIST_a_01a §14](CHECKLIST_a_01a_v3_screening_semantics.md)）
> **依据**：[DESIGN_a_01a](DESIGN_a_01a_v3_screening_semantics.md)（D1-D9 / M1-M11 / I1-I12 / T-A01a-01..09 / §16 B1-B6）
> **上游**：[RESEARCH_a_01a](RESEARCH_a_01a_v3_screening_semantics.md)；[REVIEW_framework_audit_final §3.1](REVIEW_framework_audit_final_2026-12-04.md)
> **基线**：代码 `916825a`；文档 `8868aa9`；本文行号均为基线，Step 9 落码后回填实际行号
> **档位**：T1（Layer-1 运行时行为 + 结果契约）

---

## 1. 实施概述

A-01a 只改 V3 的两处语义与两处镜像：

1. **选股**（`core/engine_v3_vector.py::_rebalance_kernel`）：`n_stocks > top_n` 时由 `abs(signal)` 改为 **long-only `signal > 0` top_n**；并列按股票索引升序取恰好 `top_n`；`n_stocks <= top_n` 分支逐字不变。
2. **结果**（`_generate_results`）：新增 `limitations` 键（11 键），披露同日收盘/单一费率/无整手/无现金守卫/掩码状态/选股规则/tie-break。
3. **镜像**（`tests/_reference_impl.py::ref_rebalance_kernel`、`scripts/external_benchmark/_spec.py::select_top`）：同步新选股语义，并用 parity 测试防漂移。
4. **文档**：口径表、历史文档注记、CHANGELOG、PROGRESS。

不新增依赖、配置、CLI、模块；不改 V2、golden、cross-engine、P-015 B1-B5 数值基线。

---

## 2. 变更清单（C1-C7）

| ID | 文件 | 类型 | 内容 |
|---|---|---|---|
| **C1** | `core/engine_v3_vector.py` | 修改 | 模块 docstring 增选股语义；新增 8 个模块常量；`_rebalance_kernel` 选股块重写；`_generate_results` 新增 `limitations` |
| **C2** | `tests/_reference_impl.py` | 修改 | `ref_rebalance_kernel` 选股块同步；docstring 标 A-01a |
| **C3** | `scripts/external_benchmark/_spec.py` | 修改 | `select_top` 同步；B4 注释/模块 docstring 更新 |
| **C4** | `tests/test_reference_diff.py` | 修改 | `_kernel_cases` 增 1 个确定性并列 case；不改用例数 |
| **C5** | `tests/test_a01a_v3_direction_semantics.py` | 新增 | 9 例（T-A01a-01..09） |
| **C6** | 文档 6 份 | 修改 | `BACKTEST_CALIBER_MAPPING` + 3 份历史注记 + `CHANGELOG` + `PROGRESS` |
| **C7** | 不修改 | — | `core/engine_v2.py` / `core/config.py` / `core/data_v3.py` / `core/factory.py` / `cli.py` / `live/` / `services/` / `filter/` / `strategies/` / `tests/golden/` / `tests/_golden_cases.py` / `tests/test_cross_engine_equivalence.py` |

---

## 3. 技术栈与版本

| 组件 | 版本 / 约束 | 验证状态 |
|---|---|---|
| Python | `requires-python = ">=3.11"`（pyproject L10）；CI 3.11 / 3.12 | 沿用现状，无变更 |
| numpy | `>=1.23.0`（pyproject L28） | 无新增依赖；`np.argpartition` / `np.partition` / `np.nan_to_num` / `np.where` / `np.zeros` 均为现有用法 |
| numba | 可选依赖；现有 `@njit` + `py_func` fallback | 无新版本；新代码只使用内核已出现的原语（bool 数组 `&`、`np.argpartition`、`np.zeros`、循环、`break`） |
| pandas | `>=2.0.0` | 仅测试夹具使用，无新 API |
| pytest | `>=7.4.0` | 无新插件；新增 9 个收集用例 |
| black / mypy | dev 依赖 `black~=26.0` / `mypy~=2.4.1` | 无变更；新文件纳入 black 计数，mypy 命令不含 `tests/` |

> **无新增依赖**：Step 6 只需核验“未引入新库/新版本”，无需 PyPI 查询新包。

---

## 4. 文件级实施细节

### 4.1 C1 `core/engine_v3_vector.py`

#### 4.1.1 模块 docstring（L1-37 后追加）

在“何时使用 V2”之后追加：

```
选股语义 (A-01a):
    - long-only：只买 signal > 0 的标的；负信号不买。
    - n_stocks > top_n：在正信号中按 signal 降序取恰好 top_n；并列按股票索引升序。
    - n_stocks <= top_n：选全部正信号（与旧版一致）。
    - buyable 掩码在选股后应用；过滤后不补位。
    - 结果 limitations 块携带同日收盘 / 单一费率 / 无整手 / 无现金守卫 / 掩码状态。
```

#### 4.1.2 模块常量（`logger = logging.getLogger(__name__)` 之后，L70 后）

```python
V3_LIMITATION_SCHEMA_VERSION: str = "1.0"
V3_SELECTION_RULE: str = "long_only_signal_desc_top_n"
V3_TIE_BREAK: str = "signal_desc_index_asc"
V3_EXECUTION_TIMING: str = "same_close"
V3_SIGNAL_TIMING: str = "same_close"
V3_COST_MODEL: str = "flat_rate"
V3_LOT_ROUNDING: bool = False
V3_CASH_GUARD: bool = False
```

#### 4.1.3 `_rebalance_kernel` 选股块（替换 L111-121）

```python
    # 选择 top_n 股票（A-01a: long-only 方向选股）
    if top_n <= 0:
        return positions.copy(), cash

    if n_stocks <= top_n:
        selected_mask = signal_clean > 0
    else:
        # work：正信号保留原值，非正信号置 -inf；避免 abs 把负信号选成正腿
        work = np.zeros(n_stocks, dtype=np.float64)
        positive_count = 0
        for i in range(n_stocks):
            if signal_clean[i] > 0:
                work[i] = signal_clean[i]
                positive_count += 1
            else:
                work[i] = -np.inf

        if positive_count == 0:
            selected_mask = np.zeros(n_stocks, dtype=np.bool_)
        elif positive_count <= top_n:
            selected_mask = signal_clean > 0
        else:
            threshold_idx = np.argpartition(work, -top_n)[-top_n]
            threshold = work[threshold_idx]
            selected_mask = np.zeros(n_stocks, dtype=np.bool_)

            # 先选严格大于阈值者，再按索引升序补齐并列，保证恰好 top_n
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

    # 应用可交易过滤（先选后过滤，不补位）
    selected_mask = selected_mask & buyable_mask
```

**实施说明**：

- `np.zeros` 替代 DESIGN 伪代码的 `np.empty`：`work` 每个元素在循环内必被赋值，zeros/empty 语义等价（当前内核 L131 已有 float64 zeros 先例）。
- `dtype=np.bool_` 对齐 DESIGN D1 伪代码与 numba @njit 惯用法——**JIT 内核暂无 bool 数组构造先例**（L131 为 float64 zeros；L380-388 的 `np.ones(dtype=bool)` 在非 @njit 的 `_rebalance_vectorized` 内），编译支持以 Step 9 首跑 `test_numba_jit_performance` 验证（Step 6 P2-2 修正，原引证失实已撤）。
- `signal_clean > 0` 保持与现行 L113 逐字一致（D2/I4「不改比较符」；Step 6 P3-1 修正，原 `> 0.0` 为字面偏差）。
- `top_n <= 0` 早退在 `signal_clean` 之后、任何 `argpartition` 之前，规避 kth=0 退化。
- 目标仓位、sellable 约束、费用、现金逻辑（L123-153）**逐字不变**。
- 不修改函数签名、返回类型、`@njit` 装饰器。

#### 4.1.4 `_generate_results` 限制块（L412-440）

在 `returns = ...` 之后、`return {` 之前插入：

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
```

在 `return { ... }` 中追加：

```python
            "limitations": limitations,
```

**约束**：

- 原有 11 个结果键逐字不变；`metrics_method` 键集/值不变。
- 空结果早退（L414-415 `return {}`）不变；`assert dl is not None` 放在早退之后。
- `purpose` / `unsupported_features` 是类属性，`list(...)` 防共享可变对象。
- `_generate_results` 签名不变。

### 4.2 C2 `tests/_reference_impl.py`

替换 `ref_rebalance_kernel` 的 L44-49 选股块：

```python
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
```

**约束**：

- 不 import 被测实现；保持独立 oracle。
- 目标仓位/费用/现金累加顺序（`_seq_sum`）逐字不变，保证 `test_reference_diff` 比特一致。
- docstring 追加：“A-01a 起选股为 long-only top_n + 索引升序 tie-break”。

### 4.3 C3 `scripts/external_benchmark/_spec.py`

替换 `select_top` L97-104：

```python
def select_top(signal_row: np.ndarray, top_n: int) -> np.ndarray:
    """V3 A-01a 选股规格：long-only signal desc top_n + 索引升序 tie-break。"""
    s: np.ndarray = np.nan_to_num(signal_row, nan=0.0)
    n = len(s)
    if top_n <= 0:
        return np.zeros(n, dtype=bool)
    if n <= top_n:
        return np.asarray(s > 0)

    positive = s > 0
    n_positive = int(positive.sum())
    if n_positive == 0:
        return np.zeros(n, dtype=bool)
    if n_positive <= top_n:
        return positive

    work = np.where(positive, s, -np.inf)
    threshold = np.partition(work, n - top_n)[n - top_n]
    selected = work > threshold
    need = top_n - int(selected.sum())
    for i in range(n):
        if need <= 0:
            break
        if work[i] == threshold:
            selected[i] = True
            need -= 1
    return selected
```

**同步修改**：

- 模块 docstring（L3-6）：`规格 = DESIGN_p015...` 后加“A-01a 起选股改为 long-only top_n（DESIGN_a_01a §4）”。
- B4 注释（L84）：改为“翻转日 i=3：变序不变值域（互异 → 无并列；A-01a 后按 signal top_n，新旧选中集一致）”。
- 不 import `core.engine_v3_vector`；保持声明式规格独立。

### 4.4 C4 `tests/test_reference_diff.py`

在 `_kernel_cases()` 的 `return cases` 之前追加 1 个确定性并列 case：

```python
    cases.append(
        {
            "positions": np.zeros(4),
            "cash": 1_000_000.0,
            "last_pv": 1_000_000.0,
            "signal": np.array([1.0, 1.0, 1.0, 1.0]),
            "prices": np.full(4, 10.0),
            "buyable": np.ones(4, dtype=bool),
            "sellable": np.ones(4, dtype=bool),
            "top_n": 2,
            "cost_rate": 0.0,
        }
    )
```

**目的**：在 P-011 差分 oracle 中锁定 tie-break；不改测试函数数量（`_kernel_cases` 内部 case 数 +1）。

### 4.5 C5 `tests/test_a01a_v3_direction_semantics.py`（新增 9 例）

**文件头**：

```python
"""A-01a V3 方向选股 / tie-break / 结果限制块回归（T-A01a-01..09）。"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts" / "external_benchmark"))

from core.data_v3 import DataLoaderV3
from core.engine_v3_vector import VectorBacktestEngine, _rebalance_kernel
from _reference_impl import ref_rebalance_kernel
from _spec import select_top
```

**测试函数（9 个收集用例）**：

| ID | 函数 | 关键断言 |
|---|---|---|
| **T01** | `test_t01_negative_signal_not_bought_kernel` | `signal=[2,-3,1,0.5], top_n=2` → positions[1]==0；[0]/[2]>0；[3]==0 |
| **T02** | `test_t02_tie_exact_top_n_kernel` | `signal=[1,1,1,1], top_n=2` → 恰好索引 0/1 >0；2/3==0 |
| **T03** | `test_t03_engine_direction_and_tie` | 4 股 × 3 日、factor 行 `[2,-3,1,0.5]`、`top_n=2, rebalance_freq=1` → 每日负信号列全 0，持仓数==2 |
| **T04** | `test_t04_limitations_schema_no_masks` | 无掩码 → `set(limitations)==11 键`；`masks_applied=={"buyable":False,"sellable":False}`；`purpose/unsupported_features` 与引擎一致且 list 为副本；`metrics_method` 键集仍 6 键 |
| **T05** | `test_t05_masks_applied_partial_and_no_backfill` | 只传 buyable → `{"buyable":True,"sellable":False}`；`signal=[4,3,2,1], top_n=2`、索引 0 不可买 → 只剩索引 1（不补位到 2）；再传两者 → `{True,True}`。**红源 = limitations/masks_applied KeyError**；“不补位”断言在新旧语义下输出相同，属守卫性（Step 4 P3-2） |
| **T06** | `test_t06_non_abs_branch_unchanged` | `n=2, top_n=2, signal=[1,-1]` → 索引 0>0、索引 1==0（守卫，绿） |
| **T07** | `test_t07_top_n_nonpositive_holds_existing` | `positions=[1,2,3,4], cash=100, top_n=0` → 返回 positions 原样、cash==100；全负信号同 |
| **T08** | `test_t08_mirror_parity` | **单函数循环 7 组**（混合/并列/全负/全零/含 NaN/`n<=top_n`/`top_n=0`）：① 每组附新语义期望 mask；② kernel/ref/spec 逐元素相等 |
| **T09** | `test_t09_spec_select_top_semantics` | `select_top([2,-3,1,0.5],2)==[T,F,T,F]`；`select_top([1,1,1,1],2)==[T,T,F,F]` |

**T08 的固定 7 组**（单函数内循环，**不用 `pytest.mark.parametrize`**，保持 `-k a01a` = 9）：

> **命名说明（Step 6 P3-3）**：函数名带 `test_t01_` 等 ID 前缀，偏离 DESIGN §12.1 规划名（无前缀）；利于追溯、不影响 `-k a01a`，Step 9 落码与记录用名保持一致。

| # | signal | top_n | 期望 mask |
|---|---|---|---|
| 1 | `[2,-3,1,0.5]` | 2 | `[T,F,T,F]` |
| 2 | `[1,1,1,1]` | 2 | `[T,T,F,F]` |
| 3 | `[-1,-2,-3,-4]` | 2 | `[F,F,F,F]` |
| 4 | `[0,0,0,0]` | 2 | `[F,F,F,F]` |
| 5 | `[nan,2,-1,3]` | 2 | `[F,T,F,T]` |
| 6 | `[1,-1]` | 2 | `[T,F]` |
| 7 | `[1,2,3,4]` | 0 | `[F,F,F,F]` |

**夹具约定**：

- kernel 调用：`positions=zeros(n)`, `cash=1e6`, `last_pv=1e6`, `prices=ones(n)`（或 10.0）, `buyable=sellable=ones(n,bool)`；用 `new_positions > 0` 还原 mask。
- T03/T04/T05 引擎夹具：`close` 全 10.0（或正数），`factor` 为指定行重复；`rebalance_freq=1`，至少 3 日；`cost_rate=0.0`。
- T05 的 `buyable` 用 `pd.DataFrame` 显式传入 `DataLoaderV3.from_pandas_dataframes`；`sellable=None` 时 `masks_applied["sellable"]==False`。

### 4.6 C6 文档与台账

| 文档 | 变更 |
|---|---|
| `docs/BACKTEST_CALIBER_MAPPING.md` | 新增“选股方向”行；改“选股并列”（精确 top_n + 索引升序）；“输出”加 `limitations`；“可交易掩码”加 `masks_applied`；回填 V3 锚点；表头加 A-01a 变更注；顺带更正复权行 `from_data_manager` 过时描述 |
| `docs/DESIGN_p015_external_benchmark.md` | 加 superseded 注记：L46/L96/L162 的 `abs` 描述为 P-015 时点；B1-B5 全正互异，结论不变 |
| `docs/IMPL_backtest_validation.md` | §4.2 L283 加注：`ref_rebalance_kernel` 已随 A-01a 更新为 long-only top_n |
| `docs/CHECKLIST_p015_external_benchmark.md` | L166 锚点行加注：P-015 时点逐字翻译；A-01a 后已同步 |
| `CHANGELOG.md` | `Unreleased` 增 `Fixed`（负信号被买入）/ `Added`（limitations）/ `Changed`（V3 选股语义） |
| `docs/PROGRESS.md` | §3.123 Step 5 记录 |

**口径表具体行**（基线行号；Step 9 回填实际行号）：

- L30 信号时点 `:257-277` → `:282-302`；
- L31 成交时点 `:315-317`/`:366` → `:378-391`/`:397-407`；
- L32 目标缓冲 `:126-127` → `:127-128`；
- L34 选股并列 → 新增“选股方向”行；并列行改为“恰好 top_n，索引升序”；
- L35 费用 `:145-150` → `:146-151`；
- L37 掩码 `:355-363` → `:380-388`；
- L38 估值 `:318-320` → `:343-345`；
- L40 输出 `:387-410` → `:412-440`，加 `limitations`；
- 复权行 `data_v3.py:103-128` / `from_data_manager` → `DataLoaderV3.from_pandas_dataframes`（L100-126），注明“价格由调用方传入，不做复权转换”。

> **历史读数口径**：`docs/CHECKLIST_backtest_validation.md` B2 的“32 组参数网格”为 P-011 时点读数；现网格 26 组（P-011 后网格去重所致，漂移早于 A-01a），A-01a 加 1 个并列 case 后为 27 组（测试函数/collect 数不变）。**Step 6 裁决：无需强制加注**（B2 引用的命令与通过状态在其时点为真）；Step 9 顺手加注时写明上述口径（Step 6 P3-2）。

---

## 5. 接口签名与回退点

| 接口 | 签名（不变） | 实施位置 | 回退点 |
|---|---|---|---|
| `_rebalance_kernel` | `(positions, cash, last_portfolio_value, signal, prices, buyable_mask, sellable_mask, top_n, cost_rate)` | C1 §4.1.3 | 恢复 L111-121 旧 `abs` 块；新测试回红 |
| `_generate_results` | `(self) -> dict[str, Any]` | C1 §4.1.4 | 删除 `limitations` 与 8 常量；T04/T05 回红 |
| 模块常量 | 8 个模块级 str/bool | C1 §4.1.2 | 删除；无运行时其他影响 |
| `ref_rebalance_kernel` | `(positions, cash, last_portfolio_value, signal, prices, buyable_mask, sellable_mask, top_n, cost_rate)` | C2 §4.2 | 恢复旧 `abs` 块；`test_reference_diff` 回旧口径 |
| `select_top` | `(signal_row: np.ndarray, top_n: int) -> np.ndarray` | C3 §4.3 | 恢复旧 `abs` 块；T08/T09 回红 |
| 9 个测试函数 | `() -> None` | C5 §4.5 | 删除新文件；无生产影响 |

**签名一致性**：全部与 DESIGN §7 一致；无新增公开 API；`limitations` 是结果字典 additive 键。

---

## 6. 低效操作排除表

| 潜在低效 | 排除措施 |
|---|---|
| 全量排序 `np.argsort`（O(n log n)） | 用 `np.argpartition` + 3 次 O(n) 扫描；总复杂度 O(n) |
| 内核内 Python list/dict / pandas | 全部使用 `np.ndarray` + 标量循环，保持 `@njit` |
| 为选股构造两个数组（`abs_signal` + 原信号） | 只构造 1 个 `work` 数组；非正置 `-inf` |
| 内核内 `np.where` 布尔索引 | 用标量循环填 `work`，避免 numba 对 fancy indexing 的不确定性 |
| 每日重建 `limitations` / 常量字符串 | 只在 `_generate_results` 构造一次；常量在模块 import 时定义 |
| 每日重复 `dl.mask_data` 成员检查 | 只在结果层检查一次（`_rebalance_vectorized` 每日已按需取掩码） |
| 深拷贝 full signal/price 矩阵 | kernel 只读视图；仅在 `n_selected==0`/`top_n<=0` 保留既有 `positions.copy()` |
| 引擎内 JSON 序列化 | 不序列化；`limitations` 只放 dict/list/bool/str，调用方自行落盘 |
| 逐日 Python 循环重算指标 | 指标仍走 `_metrics_kernel`；本批不动 |
| 结果层重复 `list(self.unsupported_features)` | 每次 `_generate_results` 一次；非逐日 |

---

## 7. 兼容性

### 7.1 Python / 依赖

- Python `>=3.11`；CI 3.11 / 3.12；无 3.10 承诺，无新 stdlib API。
- numpy `>=1.23`：`np.argpartition`、`np.partition`、`np.nan_to_num`、`np.where`、`np.zeros` 均为现有依赖版本可用。
- numba 可选：无 numba 时 `@njit` fallback 直接执行；新代码只用现有原语。Step 9 需同时跑 JIT 与 `NUMBA_DISABLE_JIT=1` 的 `test_reference_diff` 路径。

### 7.2 向后兼容

| 面 | 兼容性 |
|---|---|
| `_rebalance_kernel` 签名 | 不变 |
| `_generate_results` 签名 | 不变；仅新增 `limitations` 键 |
| `metrics_method` | 键集/值不变 |
| golden G4/G5 | `top_n=n_codes` 走 `n_stocks<=top_n` 分支，零重录 |
| cross-engine 5 例 | 2 股/`top_n=2` 走不变分支 |
| P-015 B1-B5 | 因子全正且互异；新旧选中集一致，输出不变 |
| `test_numba_jit_performance` | 断言（不可买/不可卖/`<=top_n`）新语义下仍成立 |
| 结果消费者 | additive 键；§13.2 消费面均为子集/`metrics_method` 精确键集 |
| 外部 abs 用户 | 行为变更；CHANGELOG 明示，V3 为实验性筛选器 |

### 7.3 行为变更清单

1. `n_stocks > top_n` 且存在负信号：负信号不再入选。
2. 并列阈值：不再超选，按索引升序取恰好 `top_n`。
3. `top_n <= 0`：旧实现全选 → 新实现不产生新目标（维持持仓/现金）。
4. 结果新增 `limitations` 键（additive）。

---

## 8. 错误处理实施

| 场景 | 实施 | 测试 |
|---|---|---|
| `top_n <= 0` | kernel 早退 `positions.copy(), cash` | T07 |
| `positive_count == 0` | `selected_mask` 全 False → `n_selected==0` → 原样返回 | T08 组 3/4；既有 all-NaN |
| `buyable` 过滤后 `n_selected==0` | 原样返回 | 既有零价/不可买测试 |
| 掩码未提供 | 全 True；结果 `masks_applied` 对应 False | T04/T05 |
| 选中价格 `<=0` | 目标 0，但计入 `n_selected`（已知 O-A01a-2） | 既有 `test_v3_engine_with_price_filter` |
| 信号 NaN | `nan_to_num(nan=0.0)` → 非正 → 不入选 | T08 组 5；既有 all-NaN |
| 信号 `±inf` | 保持现状；`+inf` 可能入选（O-A01a-3） | 本批不测 |
| `top_n` 非整数 | 不新增校验，沿用现有行为 | 本批不测 |
| `_portfolio_value` 为空 | `_generate_results` 早退 `{}` | 既有 |
| `self.dl is None` | `run()` 既有 `RuntimeError`；`_generate_results` 在空结果早退后 assert | 既有 |

---

## 9. 不变式实施

| ID | 实施位置 | 验证 |
|---|---|---|
| I1 选中 ⇒ `signal_clean>0` | kernel `work` 仅正信号赋值；`selected_mask` 只从 work/positive 产生 | T01/T03/T08 |
| I2 选股数 = `min(top_n, positive_count)` | `positive_count` 三分支 + tie 补齐 | T02/T08 |
| I3 tie 按索引升序 | 第二个循环 `for i in range(n_stocks)` + `break` | T02/T08 |
| I4 非 abs 分支逐字一致 | `n_stocks<=top_n` 保留 `signal_clean > 0.0` | T06/golden/cross |
| I5 无负目标仓位 | 目标仓位公式不变；负信号不入选 | T01/T03 |
| I6 `n_selected==0` 原样 | 既有 `return positions.copy(), cash` | all-NaN/零价/T07 |
| I7 `top_n<=0` 原样 | kernel 早退 | T07 |
| I8 先选后过滤、不补位 | `selected_mask & buyable_mask` 位置不变 | T05 |
| I9 `limitations` 11 键 | `_generate_results` 构造 + 精确键集测试 | T04/T05 |
| I10 `metrics_method` 不变 | 不改 `metrics_method` 表达式 | 既有 `test_metrics_single_source` |
| I11 golden/cross 零变化 | 非 abs 分支不变 | E1 门禁 |
| I12 性能 `<10ms` | O(n)+argpartition | 既有性能测试 |

---

## 10. 测试策略与预期门禁

### 10.1 新增/修改测试

| 文件 | 收集数 | 说明 |
|---|---|---|
| `tests/test_a01a_v3_direction_semantics.py` | **9** | T01-T09；T08 单函数循环 7 组，T09 循环 2 组，避免 parametrize 膨胀 |
| `tests/test_reference_diff.py` | 不变 | `_kernel_cases` +1 个并列 case；测试函数数不变 |

### 10.2 预期门禁读数（Step 9 实测为准）

| 门禁 | 基线（PROGRESS §3.119） | 预期 |
|---|---|---|
| pytest collect | 1690 | **1699**（+9） |
| 全量 | 1689 passed + 1 skipped | **1698 passed + 1 skipped** |
| `-k a01a` | 0 | **9** |
| golden | 22 | **22 零重录** |
| `-k p059` | 63 | **63** |
| mypy（CI 同口径 14 目录） | 167 files, 0 errors | **167 files, 0**（tests 不在 mypy 面） |
| black | 348 | **349**（+1 新测试文件） |
| lint-imports | 3 kept / 0 broken | **3 kept / 0** |
| `uv lock --check` | exit 0（139 packages） | **exit 0** |
| `verify_p015.py`（手动） | 28 断言 + 1 豁免 exit 0 | **不变** |

> 上表为**预期**，不是 E1 读数；Step 9 必须贴实际命令与输出。工作区未受信任，本 Step 5 不执行。
> **Step 9 实测更正（D-S9-1）**：`-k a01a` 实测 **10**（9 新增 + 既有 `test_p060a_a01a_commission_floor_applies` 名称含 a01a）；其余读数全部与上表一致（collect 1699 / 1698+1 / golden 22 / p059 63 / mypy 167·0 / black 349 / lint 3 / lock 0 / `verify_p015` 28+1 exit 0）。

### 10.3 测试命令（Step 9）

```powershell
.venv\Scripts\python.exe -m pytest tests/test_a01a_v3_direction_semantics.py -q
.venv\Scripts\python.exe -m pytest tests/test_reference_diff.py -q
.venv\Scripts\python.exe -m pytest tests/test_numba_jit_performance.py -q
.venv\Scripts\python.exe -m pytest tests/ -q -k "golden"
.venv\Scripts\python.exe -m pytest tests/ -q -k "p059"
.venv\Scripts\python.exe -m pytest tests/ -q
$env:NUMBA_DISABLE_JIT="1"; .venv\Scripts\python.exe -m pytest tests/test_reference_diff.py -q
.venv\Scripts\python.exe -m mypy --explicit-package-bases --check-untyped-defs core agents filter scripts batch_backtest strategy_evaluation strategies cli.py order_strategy web factor_library tools examples live services
.venv\Scripts\python.exe -m black --check .
.venv\Scripts\lint-imports.exe
uv lock --check
.venv\Scripts\python.exe scripts/external_benchmark/verify_p015.py --case-dir <case_dir> ...
```

---

## 11. 实施顺序（S0-S6，先红后绿）

| 步 | 动作 | 文件 | 预期读数 |
|---|---|---|---|
| **S0** | 基线冻结：`git status --short`、collect、golden、p059 | — | 工作区干净；基线 1690/22/63 |
| **S1** | 写新测试 + tie case | C4/C5 | T01/02/03/04/05/07/08/09 **红**；T06 绿；`test_reference_diff` 旧-旧仍绿 |
| **S2** | 更新参考镜像 | C2 | `test_reference_diff` **红**（旧内核 vs 新参考）——记录“镜像漂移红” |
| **S3** | 更新内核选股 | C1 §4.1.3 | 新测试 T01/02/03/06/07 绿；**T08 仍红**（spec 未改，三方 parity 未对齐——Step 6 P2-1 修正）；T04/05 仍红（无 limitations）；T09 红（spec 未改）；`test_reference_diff` 绿 |
| **S4** | 加结果 `limitations` | C1 §4.1.4 | T04/05 绿；`metrics_method` 既有测试绿 |
| **S5** | 更新 P-015 规格 | C3 | T08/T09 绿；`verify_p015` 手动 exit 0 |
| **S6** | 文档/CHANGELOG/PROGRESS + 全量门禁 | C6 | collect 1699 / 1698+1 / golden 22 / p059 63 / mypy 167·0 / black 349 / lint 3 / lock 0 |

**回退点**：

- S1：删除新文件、撤销 tie case。
- S2：恢复参考旧 `abs`；`test_reference_diff` 回旧-旧绿。
- S3：恢复内核旧 `abs`；需与 S2 一起回退，避免新旧错配。
- S4：删除 `limitations` 与常量；T04/05 回红。
- S5：恢复 `select_top` 旧 `abs`；T08/09 回红。
- S6：纯文档回退；不影响运行时。

---

## 12. 派生实施决策（D-IMPL）

| ID | 决策 | 理由 | 设计对齐 |
|---|---|---|---|
| **D-IMPL-1** | T08 用**单函数循环 7 组**，不用 `pytest.mark.parametrize` | 保持 `-k a01a` = 9 收集数，与 DESIGN T-A01a-01..09 一致；避免 collect 膨胀到 15 | DESIGN §12.1 “参数化 7 组”按“单函数循环”落地；语义不变 |
| **D-IMPL-2** | 内核用 `np.zeros`（float64 / `np.bool_`），不用 `np.empty` | `work` 每元素必赋值 → zeros/empty 等价；`np.bool_` 对齐 DESIGN D1 伪代码与 numba 惯用法（JIT 内无 bool 构造先例，Step 9 首跑验证——Step 6 P2-2 修正，原“已有 bool 先例”引证撤回） | DESIGN §4 D1 伪代码语义不变 |
| **D-IMPL-3** | 内核用标量循环填 `work`，不用 `np.where` | 避免 numba fancy-indexing 不确定性；参考/规格侧仍用 `np.where` | DESIGN §6 D7 语义不变 |
| **D-IMPL-4** | `limitations` 只在 `_generate_results` 构造，不缓存到 `self` | 无新增状态；每次 run 结果自描述 | DESIGN §5 D5 |
| **D-IMPL-5** | `test_reference_diff` 增 1 个并列 case，不改测试函数数 | 让 P-011 差分 oracle 也覆盖 tie；不影响 collect | DESIGN §3.2/§12.2 |

---

## 13. 风险与缓解（实施级）

| 风险 | 缓解 |
|---|---|
| numba 对 `np.zeros`/`-inf`/`break` 编译失败 | 使用现有内核原语；Step 9 先跑 `test_numba_jit_performance`；失败则退回 `np.full`/`np.empty` 等价物并记录 |
| 性能 >10ms | `argpartition` + 3 次 O(n)；若超限，合并“填 work”和“计数”循环，保持 O(n) |
| 参考/规格镜像漂移 | T08 parity + `test_reference_diff`；三者同批更新 |
| golden 意外变化 | 非 abs 分支逐字保留；S3 后立即跑 golden |
| P-015 输出变化 | B1-B5 全正互异；S5 后手动 `verify_p015` |
| 结果键破坏下游 | additive；`metrics_method` 不变；§13.2 消费面已核 |
| `top_n<=0` 行为变更 | T07 锁定；CHANGELOG 标注 |
| 历史文档继续声称 abs | 3 份 superseded 注记 + 口径表更新 |

---

## 14. Step 6 复审输入

Step 6 由独立 reviewer 执行，逐条核对：

1. **依赖/版本**：无新增依赖；Python `>=3.11`；numpy/numba/pytest 版本沿用；无虚构 API。
2. **签名**：`_rebalance_kernel` / `_generate_results` / `ref_rebalance_kernel` / `select_top` 签名与 DESIGN §7 一致；无新增公开 API。
3. **可实现性**：C1-C5 代码块可落地；`np.zeros`/`-inf`/`break`/bool `&` 在 numba 的静态判断；`np.partition`/`np.where` 在参考/规格侧可用。
4. **设计对齐**：每个 DESIGN D1-D9 / I1-I12 / T-A01a-01..09 在 C1-C6 有对应物；D-IMPL-1..5 已登记。
5. **低效排除**：§6 非空且覆盖排序/内存/重复计算/I/O/序列化。
6. **兼容性**：golden/cross/P-015/reference-diff 四链与 §7.2 一致；`metrics_method` 不变。
7. **回退点**：§5/§11 每个接口/步骤有回退；S2-S3 必须成对回退。
8. **测试**：9 例收集数、T08 单函数循环、T05 红源（limitations KeyError）、T06 守卫绿、S1-S6 红绿顺序。

> 本文**不预勾选** Step 6 checkbox；复审结论由独立 pass 单独落档。

---

## 15. 变更记录

| 日期 | 版本 | 变更 |
|---|---|---|
| 2026-12-04 | v1.0 | Step 5 IMPL 初稿：C1-C7、S0-S6、签名/回退点、低效排除、D-IMPL-1..5、门禁预期；未写代码 |
| 2026-12-04 | v1.1 | Step 6 独立复审回写（P2-1/P2-2/P3-1/P3-2/P3-3）：S3 行 T08 改「仍红」；`dtype=np.bool_` 对齐 DESIGN D1 并撤回失实引证；`> 0` 恢复与现行 L113 逐字一致；B2「32 组」裁决为不强制加注；新增 §16 复审记录 |
| 2026-12-04 | v1.2 | Step 8 一致性复审（主审自查 RULE-4）：I1-I7 全过，0 P1/0 P2/3 P3；头部状态行更新；详见 CHECKLIST §15 |
| 2026-12-04 | v1.3 | Step 9 TDD 回写：§10.2 加实测更正（`-k a01a`=10，D-S9-1）；C1-C5 已按本文件落码；门禁读数见 CHECKLIST §13.1 |
| 2026-12-04 | v1.4 | Step 10：验收有条件通过（87/88，X8 CI 待提交）；详见 CHECKLIST §14 |

---

## 16. Step 6 独立复审记录（2026-12-04，独立 agent）

> **复审人**：独立 agent（未参与 Step 1-5；输出只作标记）
> **结论**：**PASS-WITH-COMMENTS**——**0 P1 / 2 P2 / 3 P3**；**可进 Step 7**（两项 P2 均为文档标注级修正，已回写）。
> **基线核实**：HEAD=`8868aa9`、父=`916825a`；工作区 = PROGRESS 修改 + 三份未提交文档，与「Step 5 落盘、未写代码」相符。

### 16.1 判定汇总（IMPL §14 八项）

| 项 | 判定 | 要点 |
|---|---|---|
| 依赖/版本 | 确认 | pyproject L10/L28/L29/L52/L62/L68 逐项吻合；numba 为 try/except 可选；numpy 原语清单（zeros/argpartition/partition/where/nan_to_num/asarray/sum/-inf/bool&/break）均为 ≥1.23 常规 API，无虚构 |
| 签名一致性 | 确认 | 4 个接口签名与现行代码逐参一致；8 常量 + `limitations` 11 键与 DESIGN D5 逐键同名/同型/同值 |
| 可实现性 | 确认（P2-2 修正后） | kernel 块与现行 L106-121 对位正确；`partition≡argpartition` threshold 同值；三方 NaN/±inf 行为一致；`select_top` 返回类型对调用方（verify_p015/export_case 经 `_simulate` 消费）无影响；tie case 比特一致（cost_rate=0 精确浮点） |
| 设计对齐 | 确认 | D1-D9/I1-I12/T01-09 在 C1-C6 各有对应物；T08 七组期望 mask 逐组桌面推演全对；T05 红源标注与 Step 4 P3-2 一致；D-IMPL-1..5 与 DESIGN 无冲突 |
| 低效排除 | 确认 | §6 十行覆盖主要面；未列项仅“每调仓日一次 work 分配”（O(n) 必要）与测试侧循环 |
| 兼容性 | 确认 | 门禁算术（1699/1698+1/349/167）；**mypy 面不含 tests/**（workflows L46 命令逐字核对，scripts/ 在面内）；`-k` 匹配模块名（历史先例：PROGRESS L2391/L2721、`-k p060b`=38）→ 9 例全命中、不含 p059 → 63 不变；`_spec` 全仓唯一无冲突；四链闭合 + `metrics_method` 6 键不变 |
| 回退点 | 确认 | 六接口 + S0-S6 均有回退；S2-S3 成对回退成立；S4 回退仅 T04/05 回红 |
| 文档/台账 | 确认 | §4.6 与 DESIGN §13.3 一一对应；口径表八处锚点与现状吻合；`from_data_manager` 死引用属实 |

### 16.2 发现与处置

| 级别 | 发现 | 处置 |
|---|---|---|
| **P2-1** | §11 S3 行标注“T08 绿”错误：T08 parity 含 `_spec.select_top`，S3 时三方未对齐必红，与 DESIGN §12.3（P2-1 修正）及自身 S5 矛盾 | **已回写**：S3 改「T08 仍红」，T08 转绿仅在 S5 |
| **P2-2** | §4.1.3 引证失实：称 `np.zeros(dtype=bool)` 有内核先例（L131/L380-388）——实为 L131 float64 zeros、L380-388 非 @njit 的 `np.ones(bool)`；JIT 内核无 bool 构造先例 | **已回写**：`dtype=bool` → `np.bool_`（对齐 DESIGN D1 与 numba 惯用法）；撤回失实引证；Step 9 首跑 `test_numba_jit_performance` 验证编译 |
| P3-1 | §4.1.3 `> 0.0` 与现行 `> 0` 字面偏差，违背 D2/I4「逐字一致」承诺 | **已回写**：替换块恢复 `> 0`（三处） |
| P3-2 | B2「32 组」条件式注记悬置 | **已裁决**：无需强制加注；现网格 26 组（P-011 后去重，早于 A-01a）+1 并列 = 27 组；Step 9 顺手加注时写明口径 |
| P3-3 | 测试函数名带 `test_t01_` 前缀偏离 DESIGN §12.1 规划名 | **已登记**：无害偏差，利于追溯，Step 9 用名保持一致 |

### 16.3 复审边界（诚实声明）

- 未执行任何仓内 Python；numba 对 `np.zeros(dtype=np.bool_)` / `-np.inf` / `break` 的编译支持为**静态判断**（惯用法 + 仓内先例），留 Step 9 首跑实测——这也是 P2-2 改用 `np.bool_` 后仍保留首跑验证的原因。
- collect/`-k`/black/mypy/golden 读数均为静态推算；T08 七组与 tie case 为桌面推演（含精确浮点表示分析）；golden/P-015 基线未重放（零重录基于分支不变性，承接 Step 4 同口径）。
- `_generate_results` 直接调用面仅 3 处（test_p023/test_mypy_layerb/test_p031），均为 V2/StrategyEngine，非 VectorBacktestEngine——新增 assert 无影响。
