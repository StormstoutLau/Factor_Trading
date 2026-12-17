# IMPL — P-064c：校正深化（M4 收益 sidecar + `N_eff` + M5 路线②不取最大；M6/M8 延后或流程）（Step 5）

> **批次**：P-064c（P-064 三批拆分之第三批；U-1 用户裁决 2026-12-16 = B1c）
> **日期**：2026-12-16
> **状态**：**Step 5-6 完成（2026-12-16）；下游 Step 7-9 完成——Step 8 一致性校验 PASS（0 P1 / 0 P2 / 3 P3 全落回，CHECKLIST §11）；Step 9 TDD 落码完成（CHECKLIST §10：C-1..C-5 落盘、24 passed、collect 2038、全量 2037+1 skipped、mypy 178·0、black 384、T-R 137、golden 25）；下游 Step 10 独立审查验收完成（独立只读子代理 ADD 审计 **PASS-WITH-COMMENTS**：0 P1 / 2 P2 / 8 P3；P2-1/P2-2 与 P3-1..P3-5 落回、P3-6..P3-8 文档化处置；修复后复跑见 CHECKLIST §10.1；实现回写见本文 §13；2026-12-17 复核补丁 R-1/R-2 见 §13 与 CHECKLIST §12.7）**。Step 6 实施复审 **PASS-WITH-COMMENTS（0 P1 / 0 P2 / 3 P3 全落回，§12；探针 `%TEMP%\p064c_step6\`，同会话同基座非异构如实披露）**，**放行 Step 7 CHECKLIST**。承接 [DESIGN_p064c](DESIGN_p064c_calibration_deepening.md) Step 3-4（Step 4 反方复审 **PASS-WITH-COMMENTS 0 P1 / 0 P2 / 4 P3 全落回**，DESIGN §13；**放行 Step 5**）与 [RESEARCH_p064c §8.2 裁决](RESEARCH_p064c_calibration_deepening.md)（U-P064c-1..9 采纳补充调研修订建议；U-P064c-10/11 按设计约束承接并于 2026-12-17 用户指令关闭，§13）。C-1..C-5 / S0-S4 / 接口 18 项 / T-1..T-24 / 低效排除 10 行 / DV-1..DV-5 / N-1..N-8 / 版本核验表（§10）/ §11 外部复用五节定稿（含 §12 P3 落回修订）。IMPL 步零代码 / 零测试改动 / 未提交（Step 9 落码见 CHECKLIST §10）。
> **上游**：[DESIGN_p064c](DESIGN_p064c_calibration_deepening.md)（Step 3-4 完成；§13 复审记录）；[RESEARCH_p064c](RESEARCH_p064c_calibration_deepening.md)（Step 1-2 PASS-WITH-COMMENTS，§11）；[RESEARCH_p064c_step3_supplement](RESEARCH_p064c_step3_supplement.md)（S18-S30 / Q1-Q3 / §5-§6）
> **下游**：[CHECKLIST_p064c_calibration_deepening.md](CHECKLIST_p064c_calibration_deepening.md)（Step 7-9 完成；Step 8 一致性校验 PASS 0 P1/0 P2/3 P3 全落回，§11；Step 9 落码完成，§10；Step 10 独立审查验收完成，§12）；Step 6 实施复审已完成（§12，放行 Step 7）。
> **基线**：`25c4ab2`（代码与 `0097f7a` 相同；工作树当前 5 个文档项：`M docs/PROGRESS.md`、`M docs/RESEARCH_p064_selection_bias_mechanisms.md`、`?? docs/RESEARCH_p064c_calibration_deepening.md`、`?? docs/RESEARCH_p064c_step3_supplement.md`、`?? docs/DESIGN_p064c_calibration_deepening.md`；本文件为第 6 项）；collect **2014**（本轮 `pytest tests/ --collect-only -q -p no:cacheprovider` → `2014 tests collected in 5.06s`）；全量 **2013 passed + 1 skipped** / mypy **176 files 0** / black **380 unchanged** / lint-imports **3 kept** / `uv lock --check` exit 0 / `-k golden` **25**（沿用 P-064b 终态，纯文档步未重跑，E5 披露）。
> **档案位**：T1（Layer-1：新 `core/calibration.py` + 新 `agents/calibration_adapter.py` + `core/trial_ledger.py` 加法字段 + `batch_backtest/engine.py` opt-in hook + 新测试 2 文件 24 例）
> **目标终态**（若按本实施落码）：collect **2038**（+24）；全量 **2037 passed + 1 skipped**；mypy **178 files 0**（+2 新 `.py`：`core/calibration.py`、`agents/calibration_adapter.py`）；black **384 unchanged**（380+4 新 `.py`：2 源码 + 2 测试文件）；lint-imports **3 kept**；`uv lock --check` exit 0；本批 **24/24**；新模块覆盖率 **≥90%**；golden **25** 零重录。
> **外部复用**：见 §11（`决策: Build` ONC 基聚类自研最小实现；`决策: Adopt` 既有核心依赖 scikit-learn `KMeans` / scipy `cdist` / numpy `eigvalsh`；`决策: Adapter` 仓内 `agents.strategy_allocator.StrategyAllocationManager` 经新适配器复用；**零新依赖、零外部源码复制、TSP 零代码**）。

---

## 1. 改动清单（C-1..C-5 + DOC）

| # | 文件 | 动作 | 规模（预估） | 对应 DESIGN |
|---|---|---|---|---|
| **C-1** | `core/calibration.py` | **新建** | ≈ 430 行 | §3.1 `TrialReturns` / §3.2 `N_eff` 估计器 / §3.3 DSR 有效试验数 / §3.4 sidecar I/O / §3.6 M5 core 驱动 / §4 D-1..D-5,D-8 / §5 INV-1..INV-8,INV-11 |
| **C-2** | `agents/calibration_adapter.py` | **新建** | ≈ 90 行 | §3.7 M5 路线② agents 适配器 / §4 D-7 / §5 INV-9 |
| **C-3** | `core/trial_ledger.py` | 改（加法） | +~12 / −0 | §3.5 `SearchOptions.persist_returns: bool = False`（末尾字段）+ `__post_init__` bool 校验；旧字段/JSONL/CSV/summary 零改 |
| **C-4** | `batch_backtest/engine.py` | 改（opt-in） | +~25 / −2 | §3.5 `_run_search` 捕获有效 trial `returns` + `finalize` 前写 sidecar；默认 `persist_returns=False` 零行为 |
| **C-5** | `tests/test_p064c_calibration.py`（新，14 例）+ `tests/test_p064c_ensemble.py`（新，10 例） | **新建** | ≈ 520 + 330 行 | §5 测试映射 T-1..T-24；夹具 `tests/_synth_fixture.py` + `tmp_path`（不读 `data/`） |
| **DOC** | `docs/CHECKLIST_p064c_*` / `CHANGELOG.md` / `docs/CODE_WIKI.md` / `docs/PROGRESS.md` | 改（Step 7-10） | — | 文档收口（本步仅 IMPL + 状态回写） |

**禁改面**：`core/trials.py`、`core/validation.py`、`core/selection.py`、`core/negative_control.py`、`core/nested_walk_forward.py`、`core/oos.py`、`core/lifecycle.py`、`core/engine_v2.py`、`core/analytics.py`、`core/registry.py`、`core/strategy.py`、`core/metrics.py` 零 diff；`core/trial_ledger.py` 仅 C-3 加法（`SearchOptions` 末尾字段+校验）；`batch_backtest/engine.py` 仅 C-4 opt-in 接线及 import；既有测试文件零 diff。

> **Step 10 实测规模注记（2026-12-16，落码终态；2026-12-17 复核补丁后；P3-8）**：上表「规模（预估）」为实施步估算；实测 `core/calibration.py` **771 行**、`agents/calibration_adapter.py` **154 行**、`tests/test_p064c_calibration.py` **919 行 / 14 例**、`tests/test_p064c_ensemble.py` **867 行 / 10 例**、`core/trial_ledger.py` **+7 / −0**、`batch_backtest/engine.py` **+18 / −0**（C-3/C-4 与预估 +~12 / +~25−2 同量级）。偏差主因：fail-loud 校验分支与测试夹具/断言密度被低估；**接口 18 项 / 契约锁 L1-L10 / 语义零变更**。

---

## 2. 实施步骤（S0-S4，TDD）

- **S0 基线确认（Step 9 开工时）**：`git status --short`（仅既有文档 6 项）；`pytest tests/ --collect-only -q -p no:cacheprovider` → **2014**；`pytest tests/test_p062_search_trial_registration.py tests/test_p064a_fixed_n_selection.py tests/test_p064b_nested_walk_forward.py -q -p no:cacheprovider` 基线可通过（L7/L10 契约锁）；`core/trial_ledger.py` / `batch_backtest/engine.py` 改动前先读当前行号确认（基线行号见 §3.6/§3.7；若已有文档变化导致偏移，按锚点文本定位，不按行号盲改）。
- **S1 红态**：先落 C-5 两份测试文件；运行：
  `.venv\Scripts\python.exe -B -m pytest tests/test_p064c_calibration.py tests/test_p064c_ensemble.py -q -p no:cacheprovider`
  → 预期 **2 collection errors / 0 collected / exit 2**（`ModuleNotFoundError: No module named 'core.calibration'`；`agents.calibration_adapter` 缺失/间接缺失）。记录命令与关键错误行（F5 红读数；实际形态记 DV-1）。
- **S2 实现**：落 C-1 `core/calibration.py` → C-2 `agents/calibration_adapter.py` → C-3 `core/trial_ledger.py` 加法 → C-4 `batch_backtest/engine.py` opt-in 接线。先满足 T-1..T-14（M4）再 T-15..T-24（M5）与集成；每步按 TDD 迭代。
- **S3 绿态**：同命令 → 预期 **24 passed**（不参数化）；随后跑 T-R（§6）确认 L1-L10 既有测试零回归；若测试暴露实现错误按 TDD 修复（不改测试锁/不弱化断言）。
- **S3c 格式化**：`uv tool run --from black==26.5.1 black .`（仅格式化 4 个新 `.py`；不得改既有文件格式）。
- **S4 门禁与文档**：`uv tool run --from black==26.5.1 black --check .` → `mypy` CI 全串（命令见 §10）→ `collect` → `lint-imports` → `uv lock --check` → `-k golden` → 全量 pytest；回填 [CHECKLIST_p064c]（Step 7 创建）§10 的 F5 红→绿与 G1..G9 实测读数；**禁止预填**（RULE-1）。

---

## 3. 代码设计与落点

### 3.1 C-1：`core/calibration.py` 骨架、异常、`TrialReturns`

**模块头/依赖（INV-11 / T-21）**：
```python
"""P-064c：M4 有效试验数与收益 sidecar + M5 路线② no-regret 集成（纯函数/显式 I/O）。

设计依据：DESIGN_p064c_calibration_deepening.md §3 / IMPL_p064c §3。
依赖方向：只依赖 stdlib + numpy/pandas/scipy + core.trials；不 import agents/batch_backtest/
live/services/strategies/core.engine_v2/core.validation/core.selection/core.nested_walk_forward/core.oos。
sklearn 仅在 estimate_neff(method="onc") 内懒加载（不置模块顶层）。
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Protocol, Sequence

import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist  # 仅 onc 使用；已在核心依赖（scipy>=1.10）

from core.trials import expected_max_sharpe_ratio, probabilistic_sharpe_ratio

RETURNS_SIDECAR = "returns.npz"
RETURNS_SCHEMA_VERSION = 1
NEFF_METHODS = ("li_ji", "participation_ratio", "onc")
_WEIGHT_SUM_TOL = 1e-6
_EIGENVALUE_SNAP_TOL = 1e-9  # Step 10 P2-2：li_ji 特征值取整吸附容差（仅覆盖浮点舍入噪声）
_SIDECAR_KEYS = frozenset({"schema_version", "search_id", "param_ids", "dates", "values"})


class CalibrationError(ValueError):
    """P-064c 新模块统一域错误（参数/数据/协议/状态；不静默降级）。"""
```
> 注：顶层 import `scipy.spatial.distance.cdist` 与 `core.trials`；**不在顶层 import sklearn**（T-21 静态断言；`from sklearn.cluster import KMeans` 放 `_estimate_onc_k` 函数体内）。`core/calibration.py` 不 import `core.trial_ledger`（避免与引擎/账本耦合，sidecar 位置由调用方传入 `Path`）。

**内部校验辅助（非公开接口；供 `TrialReturns`/`NeffEstimate`/结果/驱动复用）**：
- `_require_real(value, name) -> float`：拒绝 `bool`，接受 `int/float/np.integer/np.floating`，转 float 且要求 `math.isfinite`；否则 `CalibrationError`。
- `_require_non_bool_int(value, name, *, minimum=None) -> int`：拒绝 bool/非整数（接受 `np.integer`），转 int；可设下界。
- `_normalize_json_parameters(value, *, path="parameters") -> Any`：递归归一（`None/bool/int/float/str`；float 必须有限；list/tuple→list；Mapping 键必须 str→dict；拒绝 ndarray/object/函数/NaN/Inf）；用于 `NeffEstimate.parameters` / `NoRegretEnsembleResult.parameters` / `NoRegretPolicy.parameters`（复制，不共享引用）。
- `_validate_simplex(weights, n, *, label) -> np.ndarray`：转 `np.asarray(weights)`；拒绝 bool dtype；转 `float64`；必须 1D len `n`、全部有限、`>= 0`、`abs(sum - 1.0) <= _WEIGHT_SUM_TOL`（不自动归一）；返回 float64 copy；失败 `CalibrationError`（消息含 `label`）。
- `_validate_ts_index(dates, *, name="dates") -> pd.DatetimeIndex`：**Step 10 P2-1**——非 `DatetimeIndex` 输入先取 `to_numpy()`/`np.asarray` 判 dtype，`kind in ("i","u","f","b","c")` 或 `kind == "O"` 且元素含 `bool`/数值（数值/布尔，含 `pd.Series` 默认 `RangeIndex`、`object` 容器内数值/布尔；object 容器为 2026-12-17 复核补漏）→ `CalibrationError`（否则被 pandas 静默解释为 1970 epoch ns）；其余 `pd.DatetimeIndex(dates)`（异常→`CalibrationError`）；拒绝 tz-aware（`tz is not None`）、含 NaT、非单调递增、重复；返回副本。
- `_reject_bool_elements(value, *, label) -> None`：**Step 10 P3-2**——`np.ndarray` 且 `dtype.kind == "b"` → 报错；`dtype.kind != "O"` 直接返回；其余（object 数组 / 非 ndarray）转 object 数组逐元素检查 `isinstance(item, (bool, np.bool_))` → 报错（防 `np.asarray([True, 0.5])` 静默转 `1.0/0.5`）。
- `_snap_eigenvalues(lam, *, tol=_EIGENVALUE_SNAP_TOL) -> np.ndarray`：**Step 10 P2-2**——`np.where(|lam - round(lam)| < tol, round(lam), lam)`；仅 `li_ji` 使用（`f(x)` 在整数左侧有 ≈1 阶跃，退化输入特征值仅差舍入噪声时会静默放大 `n_eff`；吸附使 `Σf` 单调不增、还原精确公式值（非保守化），不改变非整数特征值）。

**`TrialReturns`（frozen dataclass）**：
```python
@dataclass(frozen=True)
class TrialReturns:
    search_id: str
    param_ids: tuple[str, ...]
    dates: pd.DatetimeIndex
    values: np.ndarray

    def __post_init__(self) -> None:
        # 1) search_id: 非空 str（strip 后非空）
        # 2) param_ids: 拒绝 str/bytes；转 tuple；非空；逐项非空 str；去重（保序）；K = len >= 1
        # 3) dates: _validate_ts_index（Step 10 P2-1：数值/布尔索引 → CalibrationError，不静默解释为 epoch ns）；
        #    tz-naive / 无 NaT / 单调递增 / 唯一；len(T) >= 2
        # 4) values: _reject_bool_elements（Step 10 P3-2：纯 bool 数组 / object 混 bool / 嵌套 list 含 bool 均拒）
        #    → np.asarray(values, dtype=float64)（TypeError/ValueError → CalibrationError）；
        #    ndim == 2 且 shape == (K, T)；np.all(np.isfinite(values))
        # 5) arr = np.array(values, dtype=np.float64, order="C", copy=True); arr.setflags(write=False)
        # 6) object.__setattr__ 归一化写入（frozen）；失败统一 CalibrationError
```
- 回退点：本类完全独立，无旧模块依赖；若后续 schema 调整只需同步 §3.4 I/O 与测试。

### 3.2 C-1：`NeffEstimate`、`estimate_neff`、`compare_neff_estimators`

**`NeffEstimate`**（frozen dataclass）：
```python
@dataclass(frozen=True)
class NeffEstimate:
    n_eff: float
    method: str
    n_trials: int
    parameters: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # n_trials: 非 bool int >= 2；method: str ∈ NEFF_METHODS；
        # n_eff: 非 bool 实数、有限、1.0 <= n_eff <= n_trials；
        # parameters: Mapping → _normalize_json_parameters → dict（深拷贝）
        ...
    def to_dict(self) -> dict[str, Any]:
        return {
            "method": self.method,
            "n_eff": float(self.n_eff),
            "n_trials": int(self.n_trials),
            "parameters": _normalize_json_parameters(self.parameters),
        }
```

**内部准备函数**：
```python
def _coerce_return_matrix(returns: TrialReturns | np.ndarray) -> np.ndarray:
    if isinstance(returns, TrialReturns):
        return returns.values
    try:
        arr = np.asarray(returns, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        raise CalibrationError(f"returns 不能转 float64 矩阵: {exc}") from exc
    if arr.ndim != 2:
        raise CalibrationError(f"returns 必须为 2D（行 trial/列时间），当前={arr.shape}")
    return arr

def _validate_return_matrix(arr: np.ndarray) -> tuple[int, int]:
    # K,T = arr.shape；K>=2；T>=3；全有限；每行 np.ptp(band)!=0 且 std(ddof=1)>0
    # 失败 → CalibrationError（不排除、不补值）
    ...

def _validate_neff_args(method: str, repeat: int, seed: int) -> tuple[int, int]:
    # method ∈ NEFF_METHODS；repeat 非 bool int >= 1；seed 非 bool int 0 <= seed <= 2**32-2
    ...

def _correlation_matrix(arr: np.ndarray) -> np.ndarray:
    # mean/std(ddof=1, keepdims=True) 标准化；corr = clip((z @ z.T)/(T-1), -1, 1)；
    # np.fill_diagonal(corr, 1.0)；返回对称矩阵
    ...
```
> `_validate_neff_args` 对 `repeat/seed` **所有 method 均校验**（即使 li_ji/PR 不使用，避免参数静默忽略，符合 DESIGN §3.2）。

**`estimate_neff`（method 必填；无默认）**：
```python
def estimate_neff(
    returns: TrialReturns | np.ndarray,
    *,
    method: str,
    repeat: int = 5,
    seed: int = 42,
) -> NeffEstimate:
    _validate_neff_args(method, repeat, seed)
    arr = _coerce_return_matrix(returns)
    k, _t = _validate_return_matrix(arr)
    corr = _correlation_matrix(arr)
    return _estimate_neff_from_corr(corr, k, method=method, repeat=repeat, seed=seed)
```
**`_estimate_neff_from_corr`（共享相关矩阵，避免 compare 重复计算）**：
- `eig = np.linalg.eigvalsh(corr)`（numpy，非 scipy；Step 4 P3-2）。
- `li_ji`：`lam = _snap_eigenvalues(np.abs(eig))`（**Step 10 P2-2**：`|λ - round(λ)| < 1e-9` 吸附回整数，容差仅覆盖浮点噪声）；`f = (lam >= 1.0).astype(float) + (lam - np.floor(lam))`；`n_eff = float(np.clip(np.sum(f), 1.0, float(k)))`；`parameters = {}`。公式本身零变更（`Meff = Σ f(|λ|)`）。
- `participation_ratio`：`lam = np.clip(eig, 0.0, None)`；`denom = float(np.sum(lam**2))`；`denom <= 0 → CalibrationError`；`n_eff = float(np.clip((np.sum(lam)**2)/denom, 1.0, float(k)))`；`parameters = {}`。**不可达分支披露（Step 10 P3-5）**：`corr` 对角线恒为 1 ⇒ `Σλ = K > 0` ⇒ `Σλ² > 0`，故 `denom <= 0` 分支不可达，仅作 fail-loud 兜底，不另造测试。
- `onc`：`k_best = _estimate_onc_k(corr, repeat=repeat, seed=seed)`；`n_eff = float(k_best)`；`parameters = {"repeat": repeat, "seed": seed}`。
- 返回 `NeffEstimate(n_eff, method, k, parameters)`。

**ONC 基聚类（内部；S20 文档描述的干净室实现，基聚类简化版；无高层再聚类，O-5）**：
```python
def _silhouette_from_distance(E: np.ndarray, labels: np.ndarray) -> np.ndarray:
    n = labels.shape[0]
    s = np.zeros(n, dtype=float)
    uniq = np.unique(labels)
    if len(uniq) < 2:
        return s
    idx = np.arange(n)
    for i in range(n):
        same = labels == labels[i]
        if int(same.sum()) <= 1:
            continue  # singleton → 0
        a = float(E[i, same & (idx != i)].mean())
        b = min(float(E[i, labels == c].mean()) for c in uniq if c != labels[i])
        m = max(a, b)
        s[i] = 0.0 if m <= 0.0 else (b - a) / m
    return s

def _estimate_onc_k(corr: np.ndarray, *, repeat: int, seed: int) -> int:
    from sklearn.cluster import KMeans  # 懒加载（仅 onc；顶层无 sklearn）
    k = corr.shape[0]
    D = np.sqrt(np.clip(0.5 * (1.0 - corr), 0.0, 2.0))
    np.fill_diagonal(D, 0.0)
    E = cdist(D, D)
    best_key: tuple[float, float] | None = None
    k_best = 2
    for n_clusters in range(2, max(k - 1, 2) + 1):
        for r in range(repeat):
            rs = (seed * 7919 + n_clusters * 1009 + r * 13) % (2**32 - 1)
            labels = KMeans(n_clusters=n_clusters, n_init=1, random_state=rs).fit(D).labels_
            sil = _silhouette_from_distance(E, labels)
            mean = float(np.mean(sil))
            sd = float(np.std(sil, ddof=0))
            q = (float("inf") if mean > 0.0 else 0.0) if sd <= 1e-12 else mean / sd
            key = (q, mean)
            if best_key is None or key > best_key:  # 完全并列保留先遇到者（k 升序、r 升序）
                best_key = key
                k_best = n_clusters
    return k_best
```
- 说明：`D` 行向量为观测，`E=cdist(D,D)`；`k=2..K-1`（K=2 仅 k=2）；`repeat` 次不同初始化；q 并列保留先出现；不把 q 当显著性（O-5）。
- 基线边界：若 Step 9 实测 `sklearn` 报 serialization/版本 warning，不改算法/随机公式，只记录 DV-3；K 大时慢（不优化，O-5/D-12）。

**`compare_neff_estimators`**：
```python
def compare_neff_estimators(
    returns: TrialReturns | np.ndarray,
    *,
    methods: Sequence[str],
    repeat: int = 5,
    seed: int = 42,
) -> tuple[NeffEstimate, ...]:
    if isinstance(methods, (str, bytes)) or not isinstance(methods, Sequence) or len(methods) == 0:
        raise CalibrationError("methods 必须为非空方法名序列")
    seen: set[str] = set()
    ordered: list[str] = []
    for m in methods:
        if not isinstance(m, str) or m not in NEFF_METHODS:
            raise CalibrationError(f"未知 N_eff 方法: {m!r}（允许: {NEFF_METHODS}）")
        if m in seen:
            raise CalibrationError(f"methods 不允许重复: {m!r}")
        seen.add(m)
        ordered.append(m)
    arr = _coerce_return_matrix(returns)  # 相关矩阵只算一次（低效 #1）
    k, _t = _validate_return_matrix(arr)
    corr = _correlation_matrix(arr)
    out = []
    for m in ordered:
        _validate_neff_args(m, repeat, seed)
        out.append(_estimate_neff_from_corr(corr, k, method=m, repeat=repeat, seed=seed))
    return tuple(out)
```

### 3.3 C-1：`deflated_sharpe_ratio_effective`

```python
def deflated_sharpe_ratio_effective(
    returns: Sequence[float] | np.ndarray,
    *,
    n_eff: float,
    n_trials: int,
    trial_sharpe_ratio_std: float,
    risk_free_rate: float = 0.0,
) -> float:
    n_trials_i = _require_non_bool_int(n_trials, "n_trials", minimum=1)
    ne = _require_real(n_eff, "n_eff")
    if ne < 1.0 or ne > float(n_trials_i):
        raise CalibrationError(f"n_eff 必须满足 1 <= n_eff <= n_trials，当前 n_eff={n_eff!r}, n_trials={n_trials!r}")
    sigma = _require_real(trial_sharpe_ratio_std, "trial_sharpe_ratio_std")
    if sigma < 0.0:
        raise CalibrationError(f"trial_sharpe_ratio_std 必须 >= 0，当前={trial_sharpe_ratio_std!r}")
    rf = _require_real(risk_free_rate, "risk_free_rate")
    sr0 = expected_max_sharpe_ratio(float(ne), sigma, 0.0)
    return probabilistic_sharpe_ratio(
        returns, benchmark_sharpe_ratio=sr0, risk_free_rate=rf
    )
```
- **INV-3 逐位等价**：与 `core.trials.deflated_sharpe_ratio` 唯一差别是新函数以 `n_trials` 校验上界；`sr0` 与 PSR 调用同序同参；旧函数在 `core/trials.py` 零改。
- 短样本/常数序列沿用 `probabilistic_sharpe_ratio` → `NaN`（不抛）；`n_eff` 允许浮点（Li-Ji/PR 输出）；`n_trials` 非 bool int ≥1。
- 不处理 `n_attempts==1`/`n_trials==1` 分支（那是 `evaluate_trials` 判定表；M4 新函数只做 DSR 公式）。`n_eff=1` 时 `expected_max_sharpe_ratio(1.0, sigma, 0.0)==0.0`，与旧函数一致。

### 3.4 C-1：sidecar 构造/写入/读取

**`trial_returns_from_series`（纯构造；无 I/O）**：
```python
def trial_returns_from_series(
    search_id: str, items: Sequence[tuple[str, pd.Series]]
) -> TrialReturns:
    if isinstance(items, (str, bytes)) or not isinstance(items, Sequence) or len(items) == 0:
        raise CalibrationError("items 必须为非空 (param_id, Series) 序列")
    pids: list[str] = []
    rows: list[np.ndarray] = []
    first_idx: pd.DatetimeIndex | None = None
    for item in items:
        if not isinstance(item, tuple) or len(item) != 2:
            raise CalibrationError("items 元素必须为 (param_id, Series) 二元组")
        pid, series = item
        if not isinstance(pid, str) or not pid.strip() or pid in pids:
            raise CalibrationError(f"param_id 非法或重复: {pid!r}")
        if not isinstance(series, pd.Series) or len(series) < 2:
            raise CalibrationError(f"参数 {pid} 的收益必须为长度 >=2 的 pd.Series")
        idx = _validate_ts_index(series.index, name=f"{pid}.index")
        if first_idx is None:
            first_idx = idx
        elif not idx.equals(first_idx):
            raise CalibrationError(f"参数 {pid} 的日期索引与首个 trial 不一致（不截断/不补零）")
        try:
            arr = series.to_numpy(dtype=np.float64)
        except (TypeError, ValueError) as exc:
            raise CalibrationError(f"参数 {pid} 的收益无法转 float64: {exc}") from exc
        if not np.all(np.isfinite(arr)):
            raise CalibrationError(f"参数 {pid} 的收益含非有限值")
        pids.append(pid)
        rows.append(arr)
    assert first_idx is not None
    return TrialReturns(
        search_id=search_id,
        param_ids=tuple(pids),
        dates=first_idx,
        values=np.vstack(rows),
    )
```

**`write_trial_returns` / `read_trial_returns`**：
```python
def write_trial_returns(path: Path, returns: TrialReturns) -> Path:
    if not isinstance(returns, TrialReturns):
        raise CalibrationError(f"returns 必须为 TrialReturns，当前={type(returns).__name__}")
    target = Path(path)
    if target.exists():
        raise CalibrationError(f"returns sidecar 已存在：{target}")
    tmp = target.with_name(target.name + ".tmp")
    try:
        schema_version = np.array(RETURNS_SCHEMA_VERSION, dtype=np.int64)  # 0-d int64
        search_id_arr = np.array(returns.search_id, dtype=str)              # 显式 <U 非 object
        param_ids_arr = np.array(list(returns.param_ids), dtype=str)
        dates_arr = returns.dates.to_numpy(dtype="datetime64[ns]")
        values_arr = np.asarray(returns.values, dtype=np.float64)
        with tmp.open("wb") as fh:
            np.savez_compressed(
                fh,
                schema_version=schema_version,
                search_id=search_id_arr,
                param_ids=param_ids_arr,
                dates=dates_arr,
                values=values_arr,
            )
        tmp.replace(target)
    except Exception:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    return target

def read_trial_returns(path: Path) -> TrialReturns:
    target = Path(path)
    if not target.is_file():
        raise FileNotFoundError(str(target))
    try:
        with np.load(target, allow_pickle=False) as data:
            keys = set(data.files)
            if keys != _SIDECAR_KEYS:
                raise CalibrationError(f"returns sidecar 键集不符: {sorted(keys)}")
            sv_arr = np.asarray(data["schema_version"])
            if sv_arr.ndim != 0 or sv_arr.dtype != np.dtype(np.int64):
                raise CalibrationError(f"schema_version 必须为 0-d int64，当前 dtype={sv_arr.dtype}")
            if int(sv_arr.item()) != RETURNS_SCHEMA_VERSION:
                raise CalibrationError(f"不支持 schema_version={int(sv_arr.item())}")
            sid_arr = np.asarray(data["search_id"])
            if sid_arr.ndim != 0 or sid_arr.dtype.kind != "U":
                raise CalibrationError("search_id 必须为 0-d Unicode")
            pid_arr = np.asarray(data["param_ids"])
            if pid_arr.ndim != 1 or pid_arr.dtype.kind != "U":
                raise CalibrationError("param_ids 必须为 1D Unicode")
            dates_arr = np.asarray(data["dates"])
            if dates_arr.ndim != 1 or dates_arr.dtype != np.dtype("datetime64[ns]"):
                raise CalibrationError(f"dates 必须为 1D datetime64[ns]，当前 dtype={dates_arr.dtype}")
            dates = pd.DatetimeIndex(dates_arr)
            values_arr = np.asarray(data["values"])
            if values_arr.ndim != 2 or values_arr.dtype != np.dtype(np.float64):
                raise CalibrationError(
                    f"values 必须为 2D float64，当前 shape={values_arr.shape} dtype={values_arr.dtype}"
                )
            values = values_arr
        return TrialReturns(
            search_id=str(sid_arr.item()),
            param_ids=tuple(str(x) for x in pid_arr.tolist()),
            dates=dates,
            values=values,
        )
    except FileNotFoundError:
        raise
    except OSError:
        raise
    except CalibrationError:
        raise
    except (ValueError, TypeError, KeyError) as exc:
        raise CalibrationError(f"returns sidecar 损坏/不可读（{target}）: {exc}") from exc
```
- 写入文件句柄 `fh` 避免 numpy 给 `.tmp` 追加 `.npz`（已由 Step 4 探针验证）；失败清理 tmp、原异常上抛（不吞）；目标存在拒绝覆盖。
- 读 `allow_pickle=False`；object 数组会触发 `ValueError` → 包装 `CalibrationError`；缺失文件 `FileNotFoundError`；`OSError` 原样；`TrialReturns` 最终统一校验 shape/finite/日期。
- **读侧存储 dtype 强制（Step 10 P3-1）**：`schema_version` 0-d `int64`、`dates` 1D `datetime64[ns]`、`values` 2D `float64`；`int32` schema / `datetime64[s]` dates / `int64`·`float32`·`bool` values 一律 `CalibrationError`（读侧不再宽松 `np.asarray(..., dtype=np.float64)`，避免时间与数值精度被静默改写；T-11 严格 dtype 循环覆盖）。
- 回退点：若需回退 sidecar，删除 C-4 接线即可（默认 `persist_returns=False` 不触发）；已写文件可手工删除。

### 3.5 C-3/C-4：`SearchOptions` 加法与 `_run_search` opt-in 接线

**C-3 `core/trial_ledger.py`（基线 `:161-172` `SearchOptions`）**：
```python
@dataclass(frozen=True)
class SearchOptions:
    search_id: str | None = None
    ledger_dir: Path | None = None
    isolate_outputs: bool = True
    prefix: str = "search"
    resume: bool = False
    provenance: SearchProvenance | None = None  # P-064a 加法
    prereg_path: Path | None = None  # P-064a 加法（由 batch 层 load/校验）
    persist_returns: bool = False  # P-064c M4 加法（末尾字段；默认关闭）

    def __post_init__(self) -> None:
        if not isinstance(self.persist_returns, bool):
            raise ValueError(
                f"SearchOptions.persist_returns 必须为 bool，当前={self.persist_returns!r}"
            )
```
- 旧字段/顺序/默认值零改；位置参数调用（现有调用均关键字或前 2 参）不受影响；旧 JSONL/CSV/summary 常量/方法零改。
- 回退点：删除字段与 `__post_init__` 即可（需同步 C-4 引用 `search.persist_returns`）。

**C-4 `batch_backtest/engine.py`（基线 import `:20-47`、`_run_search` `:336-564`）**：
1. imports（在 `core.trial_ledger` import 块后加）：
```python
from core.calibration import (
    RETURNS_SIDECAR,
    CalibrationError,
    trial_returns_from_series,
    write_trial_returns,
)
```
2. `_run_search` 循环前（基线 `invalid = 0` 之后，约 `:407`）：
```python
persisted_returns: list[tuple[str, pd.Series]] = []
```
3. 循环内有效 trial 分支（基线 `:444-449`）：
```python
if np.isfinite(value):
    sharpes.append(float(value))
    sharpe = float(value)
    if search.persist_returns:
        persisted_returns.append((param_id, returns.copy()))
else:
    invalid += 1
    error_kind = "invalid_returns"  # status 仍 success（D-3）
```
4. 循环后、`mean, std = compute_trial_stats(sharpes)`（`:497-498`）之后、`if n_trials == 0:`（`:499`）之前：
```python
if search.persist_returns and persisted_returns:
    try:
        payload = trial_returns_from_series(search_id, persisted_returns)
        write_trial_returns(ledger.ledger_dir / RETURNS_SIDECAR, payload)
    except (CalibrationError, OSError) as exc:
        logger.error("trial returns sidecar 写入失败: %s", exc)
        raise RuntimeError(f"trial returns sidecar 写入失败（登记即承诺，中止）: {exc}") from exc
```
- 插入点语义：sidecar 写入在 `refresh_results`/`backfill`/`ledger.finalize` 之前；失败时 `trials.jsonl` 已追加（循环内），`summary.json` 未写、`returns.npz` 不存在，error 上抛 `RuntimeError`（消息前缀固定）；`n_trials==0` 时 `persisted_returns` 空 → 不写 sidecar，ledger 正常走 `skipped_no_valid_trials`；默认 `persist_returns=False` 零行为/零 I/O（旧测试 L7/L10 零回归）。
- `engine.py` `search` 旧对象若缺少 `persist_returns` 属性？`SearchOptions` 统一提供；不处理 duck type 旧对象（batch 层只接受 SearchOptions）。
- 回退点：回退 C-4 仅需删 import + 上述 4 处（恢复基线 `25c4ab2` 行为）；`SearchOptions` 字段可保留（默认 False）或同步删除。

### 3.6 C-2：`agents/calibration_adapter.py`（M5 路线② agents 适配器）

```python
"""P-064c M5 路线②：既有 StrategyAllocationManager 的确定性适配器（不修改旧 agents 模块）。"""
from __future__ import annotations

import copy
from datetime import datetime
from typing import Any, Mapping, Sequence

import numpy as np

from agents.strategy_allocator import StrategyAllocationManager
from core.calibration import CalibrationError

ALLOWED_ALLOCATOR_TYPES = ("hedge", "ftrl", "ucb", "mean_variance")


class StrategyAllocatorPolicy:
    def __init__(
        self,
        strategy_names: Sequence[str],
        *,
        allocator_type: str = "hedge",
        adapt_meta: bool = True,
        **allocator_kwargs: Any,
    ) -> None:
        if isinstance(strategy_names, (str, bytes)) or not isinstance(strategy_names, Sequence) or len(strategy_names) == 0:
            raise CalibrationError("strategy_names 必须为非空序列")
        names = list(strategy_names)
        if any(not isinstance(n, str) or not n.strip() for n in names) or len(set(names)) != len(names):
            raise CalibrationError("strategy_names 必须为非空唯一字符串")
        if not isinstance(allocator_type, str) or allocator_type not in ALLOWED_ALLOCATOR_TYPES:
            if allocator_type == "thompson":
                raise CalibrationError(
                    "allocator_type='thompson' 使用全局 np.random，不在本批确定性适配范围（O-4）"
                )
            raise CalibrationError(
                f"不支持的 allocator_type: {allocator_type!r}（允许: {ALLOWED_ALLOCATOR_TYPES}）"
            )
        if not isinstance(adapt_meta, bool):
            raise CalibrationError("adapt_meta 必须为 bool")
        # kwargs JSON-safe 校验（递归；失败 CalibrationError）；归一副本仅用于对外 parameters
        validated = _validate_kwargs(copy.deepcopy(dict(allocator_kwargs)))
        self._kwargs: dict[str, Any] = copy.deepcopy(dict(validated))
        self._names = tuple(names)
        self._allocator_type = allocator_type
        self._adapt_meta = adapt_meta
        # Step 10 P3-4：manager 收到**原始** kwargs 深拷贝（保留 tuple 等原始类型，不被 JSON 归一改写）
        self._manager = StrategyAllocationManager(
            list(names), allocator_type=allocator_type, **copy.deepcopy(dict(allocator_kwargs))
        )
        self.name = f"strategy_allocator:{allocator_type}"
        self._parameters: dict[str, Any] = {
            "allocator_type": allocator_type,
            "adapt_meta": adapt_meta,
            "allocator_kwargs": copy.deepcopy(self._kwargs),
        }

    @property
    def parameters(self) -> dict[str, Any]:
        """策略元数据（对外返回深拷贝，防外部改内部）。"""
        return copy.deepcopy(self._parameters)

    def update(self, period_returns: np.ndarray, *, date: str | None = None) -> np.ndarray:
        raw = np.asarray(period_returns)
        if raw.dtype == bool:
            raise CalibrationError("period_returns 不能为 bool 数组")
        try:
            arr = np.asarray(raw, dtype=np.float64)
        except (TypeError, ValueError) as exc:
            raise CalibrationError(f"period_returns 不能转 float64: {exc}") from exc
        if arr.ndim != 1 or arr.shape[0] != len(self._names) or not np.all(np.isfinite(arr)):
            raise CalibrationError(
                f"period_returns 必须为长度 {len(self._names)} 的有限 1D 数组，当前 shape={arr.shape}"
            )
        dt: datetime | None = None
        if date is not None:
            if not isinstance(date, str):
                raise CalibrationError(f"date 必须为 ISO 字符串或 None，当前={type(date).__name__}")
            try:
                dt = datetime.fromisoformat(date)
            except ValueError as exc:
                raise CalibrationError(f"date 非法 ISO 字符串: {date!r}") from exc
        weights = self._manager.update(np.array(arr, dtype=np.float64, copy=True), date=dt, adapt_meta=self._adapt_meta)
        return _validate_simplex(weights, len(self._names), label="StrategyAllocatorPolicy.update 返回值")
```
- `parameters` 为 **property**，返回深拷贝（对外/内部 dict 隔离；T-19/T-20 检查键与深拷贝；Step 10 P3-4 后 T-20 另以 `__init__` spy 断言 manager 收到**原始** kwargs，`tuple` 不被归一为 `list`）；适配器内定义本地 `_validate_kwargs`（递归 JSON-safe：str/int/float/bool/None/list/dict；float 有限；拒绝对象）与 `_validate_simplex`（1D len K、finite、>=0、sum 1±1e-6、拒绝 bool），与 core 校验同口径但**不 import core 私有符号**（保持适配器自洽；不复制既有 `agents/strategy_allocator.py` 逻辑）。
- **`StrategyAllocationManager` 构造行为**：`allocators.get(allocator_type, FTRLAllocator)` 对未知类型会静默回退（`agents/strategy_allocator.py:788`）——适配器在构造前先拒绝未知类型；`thompson` 使用全局 `np.random.normal`（`:567`）排除。
- **对拍顺序**：manager `update` 先 `evaluator.update` → `portfolio_return = dot(current_weights, strategy_returns)`（`:823-825`）→ `allocator.allocate` 返回新权重；driver 在调用 `policy.update(r_t)` 前计算 `dot(w_t, r_t)`，故 `portfolio_returns` 与 manager 逐位一致（T-19/T-22）。
- 回退点：删除 `agents/calibration_adapter.py` 即可；`core/calibration.py` 不依赖它（调用方可注入自定义 `NoRegretPolicy`）。

### 3.7 C-1：M5 core 协议、结果与驱动

```python
class NoRegretPolicy(Protocol):
    name: str
    parameters: Mapping[str, Any]
    def update(self, period_returns: np.ndarray, *, date: str | None = None) -> np.ndarray: ...


@dataclass(frozen=True)
class NoRegretEnsembleResult:
    param_ids: tuple[str, ...]
    dates: pd.DatetimeIndex
    weights_history: pd.DataFrame
    portfolio_returns: pd.Series
    final_weights: tuple[float, ...]
    policy_name: str
    parameters: dict[str, Any] = field(default_factory=dict)
    # __post_init__ 校验（全部失败 CalibrationError）：
    #  param_ids 非空唯一 str tuple；dates tz-naive 单调唯一 len T>=1；
    #  weights_history DataFrame、columns 精确等于 param_ids（保序）、shape==(T,K)、
    #    数值 float64 有限、>=0、每行和 1±1e-6；复制为 float64；
    #  portfolio_returns Series、index.equals(dates)、len T、数值有限；
    #  final_weights len K 有限 >=0 和 1±1e-6（归一为 tuple[float]）；
    #  policy_name 非空 str；parameters Mapping→JSON-safe dict 深拷贝
    def to_dict(self) -> dict[str, Any]:
        return {
            "param_ids": list(self.param_ids),
            "dates": [d.strftime("%Y-%m-%d") for d in self.dates],
            "weights_history": [[float(x) for x in row] for row in self.weights_history.to_numpy(dtype=float)],
            "portfolio_returns": [float(x) for x in self.portfolio_returns.to_numpy(dtype=float)],
            "final_weights": [float(x) for x in self.final_weights],
            "policy_name": self.policy_name,
            "parameters": _normalize_json_parameters(self.parameters),
        }


def run_no_regret_ensemble(
    trial_returns: TrialReturns,
    *,
    policy: NoRegretPolicy,
    initial_weights: Sequence[float] | None = None,
) -> NoRegretEnsembleResult:
    if not isinstance(trial_returns, TrialReturns):
        raise CalibrationError(f"trial_returns 必须为 TrialReturns，当前={type(trial_returns).__name__}")
    name = getattr(policy, "name", None)
    if not isinstance(name, str) or not name.strip():
        raise CalibrationError("policy.name 必须为非空字符串")
    raw_params = getattr(policy, "parameters", None)
    if not isinstance(raw_params, Mapping):
        raise CalibrationError("policy.parameters 必须为 Mapping")
    params = _normalize_json_parameters(raw_params)
    update_fn = getattr(policy, "update", None)
    if not callable(update_fn):
        raise CalibrationError("policy.update 必须可调用")
    values = trial_returns.values  # (K,T) read-only
    k, t_len = values.shape
    dates = trial_returns.dates
    w = np.full(k, 1.0 / k, dtype=np.float64) if initial_weights is None else _validate_simplex(initial_weights, k, label="initial_weights")
    weights_arr = np.empty((t_len, k), dtype=np.float64)
    port_arr = np.empty(t_len, dtype=np.float64)
    for t in range(t_len):
        weights_arr[t, :] = w
        r_t = np.array(values[:, t], dtype=np.float64, copy=True)
        pr = float(np.dot(w, r_t))
        if not math.isfinite(pr):
            raise CalibrationError(f"组合收益非有限（t={t}, policy={name}）")
        port_arr[t] = pr
        new_w = update_fn(r_t, date=dates[t].strftime("%Y-%m-%d"))
        w = _validate_simplex(new_w, k, label=f"policy.update 返回值（t={t}, policy={name}）")
    weights_df = pd.DataFrame(weights_arr, index=dates, columns=list(trial_returns.param_ids))
    port_series = pd.Series(port_arr, index=dates, name="portfolio_return")
    return NoRegretEnsembleResult(
        param_ids=trial_returns.param_ids,
        dates=dates,
        weights_history=weights_df,
        portfolio_returns=port_series,
        final_weights=tuple(float(x) for x in w),
        policy_name=name,
        parameters=params,
    )
```
- 语义：`weights_arr[t]` 是**第 t 期应用权重**（`w_t`），`portfolio_returns[t]=w_t·r_t`；update 在看到 `r_t` 后返回 `w_{t+1}`；`final_weights=w_T` 不参与收益；update 调用恰 T 次；`policy.update` 异常不捕获（原样传播）；返回值违反 simplex 才抛 `CalibrationError`（含 t 与 policy）。
- 回退点：删除 M5 驱动/结果/协议即可，不影响 M4；若需只保留接口，可删 `run_no_regret_ensemble`（调用方可自写循环）。

### 3.8 声明/水印/M6/M8/P-064a/b 边界（实现零改）

- 不实现 M6/M8/M5 路线①/③（N-1/N-8）；`§3.8` 预留契约只在 DESIGN 文档，无代码符号。
- `core/validation.py`、`core/selection.py`、`core/registry.py`、`core/strategy.py`、`core/trials.py`、`core/nested_walk_forward.py`、`core/oos.py`、`core/engine_v2.py`、`core/analytics.py` 零 diff。
- 不修改 `HypothesisSpec.max_rounds`、不改 `additional_info["trials"]` 7 键、`TRIALS_METHOD` 9 键、声明/水印；`SearchSummary` 字段不变。

---

## 4. 接口清单（18 项，对齐 DESIGN §6；签名 + 回退点）

| # | 符号 | 文件 | 签名/形态（对齐 DESIGN §6） | 回退点 |
|---|---|---|---|---|
| 1 | `CalibrationError` | `core/calibration.py` | `class CalibrationError(ValueError)` | 改为直接 `ValueError` 或删模块；旧路径零引用 |
| 2 | `RETURNS_SIDECAR` | 同上 | `str = "returns.npz"` | 文件名唯一来源 writer/reader/engine；改动只影响新文件 |
| 3 | `RETURNS_SCHEMA_VERSION` | 同上 | `int = 1` | 升级需新增 reader 分支；回退保持 1 |
| 4 | `NEFF_METHODS` | 同上 | `("li_ji", "participation_ratio", "onc")` | 可删单个估计器常量/分支；显式 `n_eff` 函数保留 |
| 5 | `TrialReturns` | 同上 | frozen dataclass：`search_id: str`、`param_ids: tuple[str,...]`、`dates: pd.DatetimeIndex`、`values: np.ndarray`（K×T float64 只读、finite） | 独立类，无旧引用；可直接删除或保留侧车读取 |
| 6 | `trial_returns_from_series` | 同上 | `(search_id: str, items: Sequence[tuple[str, pd.Series]]) -> TrialReturns` | 纯构造；回退 C-4 后不再调用，函数可留作工具 |
| 7 | `write_trial_returns` | 同上 | `(path: Path, returns: TrialReturns) -> Path` | 原子写；回退 C-4 即不写盘；删函数同步删测试 T-10/T-11 |
| 8 | `read_trial_returns` | 同上 | `(path: Path) -> TrialReturns` | 读侧独立；默认无磁盘依赖；删函数可保留 `TrialReturns` 直接构造路径 |
| 9 | `NeffEstimate` | 同上 | frozen dataclass：`n_eff: float`、`method: str`、`n_trials: int`、`parameters: dict[str, Any]` + `to_dict()` | 独立结果类型；回退删估计器不影响旧 DSR |
| 10 | `estimate_neff` | 同上 | `(returns: TrialReturns 或 np.ndarray, *, method: str, repeat: int = 5, seed: int = 42) -> NeffEstimate` | method 必填；可只保留显式 n_eff 使用方；删除估计器不影响 `deflated_sharpe_ratio_effective` |
| 11 | `compare_neff_estimators` | 同上 | `(returns: TrialReturns 或 np.ndarray, *, methods: Sequence[str], repeat: int = 5, seed: int = 42) -> tuple[NeffEstimate, ...]` | 纯并行包装；可在不删 `estimate_neff` 时单独移除 |
| 12 | `deflated_sharpe_ratio_effective` | 同上 | `(returns: Sequence[float] 或 np.ndarray, *, n_eff: float, n_trials: int, trial_sharpe_ratio_std: float, risk_free_rate: float = 0.0) -> float` | 独立函数；回退直接调用旧 `deflated_sharpe_ratio`（n_eff==n_trials 时等价） |
| 13 | `NoRegretPolicy` | 同上 | `Protocol`：`name: str`、`parameters: Mapping[str, Any]`、`update(period_returns: np.ndarray, *, date: str 或 None = None) -> np.ndarray` | 类型契约，运行时不强依赖；删 driver 即可回退 |
| 14 | `NoRegretEnsembleResult` | 同上 | frozen dataclass 七字段 + `to_dict()` | 独立结果；调用方自算权重即可回退 |
| 15 | `run_no_regret_ensemble` | 同上 | `(trial_returns: TrialReturns, *, policy: NoRegretPolicy, initial_weights: Sequence[float] 或 None = None) -> NoRegretEnsembleResult` | 纯驱动；删除不影响 M4/旧接口 |
| 16 | `ALLOWED_ALLOCATOR_TYPES` | `agents/calibration_adapter.py` | `("hedge", "ftrl", "ucb", "mean_variance")` | 缩 allowlist 或删适配器；回退到调用方自定义 policy |
| 17 | `StrategyAllocatorPolicy` | 同上 | `__init__(strategy_names, *, allocator_type="hedge", adapt_meta=True, **allocator_kwargs)` + `name`/`parameters`/`update(period_returns, *, date=None)` | 删除新文件即零影响（既有 `StrategyAllocationManager` 零改） |
| 18 | `SearchOptions.persist_returns` | `core/trial_ledger.py` | `bool = False`（末尾字段 + `__post_init__` bool 校验） | 删除字段与 C-4 引用恢复基线；默认 False 已是零行为 |

---

## 5. 测试映射（T-1..T-24 → 文件；夹具表）

**文件 A** `tests/test_p064c_calibration.py`（14 例）：
- T-1 DSR effective 与旧 `deflated_sharpe_ratio` 逐位对拍/`sr0` 一致/rf/`n_eff=1`；
- T-2 DSR effective 非法参数 → `CalibrationError`；短样本/常数 → `NaN`；
- T-3 `li_ji` 谱夹具（单位阵→K、全同→1、K=4 ρ=0.9→`pytest.approx(2.0)` 容差）；
- T-4 `participation_ratio` 谱夹具（K=4 ρ=0.9→`16/13.72` 容差、单位/全同、[1,K]）；
- T-5 `onc` 两块夹具（整数、∈[2,K-1]、固定夹具+seed 的预期在 Step 9 校准锁定、不跨 seed 硬断言；同 seed 确定性；parameters）；
- T-6 `estimate_neff`/`NeffEstimate` 校验（非 2D/K<2/T<3/NaN/零方差行/未知 method/bool/非法 repeat seed；`to_dict` JSON-safe）；
- T-7 `compare_neff_estimators` 顺序/等于单独调用/空重复未知报错/JSON-safe；
- T-8 `TrialReturns` 校验（param_ids/dates/values/只读/finite/路径错误）；
- T-9 `trial_returns_from_series` 对齐/保序/不一致报错/不补零（输出行数不符即错）；
- T-10 sidecar write/read roundtrip（5 键/dtypes/时间精度/`allow_pickle=False`/无 tmp/覆盖拒绝/返回 path）；
- T-11 sidecar 缺失/损坏/缺键/多键/schema 错/形状错/non-finite/object 拒绝（`CalibrationError`）；
- T-12 engine opt-in 集成（真实小夹具 `run_param_grid(persist_returns=True)`：`returns.npz` 可读、param_ids=有效 trial、行=n_trials、列=期数、旧 JSONL 12 键/CSV 9 列/summary 9 键/results 6 键/`additional_info` 仅 +trials、`last_search` 字段不变；默认 `SearchOptions()` 无 sidecar 且旧产物一致）；
- T-13 engine 失败/invalid 排除（失败 trial 不进 sidecar、ledger 仍记录；`n_trials==0` 无 sidecar 且 `skipped_no_valid_trials`；`SearchOptions(persist_returns="yes")` → `ValueError`）；
- T-14 engine sidecar 失败包装（monkeypatch `batch_backtest.engine.write_trial_returns` 抛 `OSError`/`CalibrationError` → `RuntimeError` 含固定前缀；sidecar/summary 不存在、jsonl 残留；默认关闭路径不调用分派）。

**文件 B** `tests/test_p064c_ensemble.py`（10 例）：
- T-15 驱动 happy path（脚本化 fake policy：weights_history/portfolio_returns/final_weights、update 调 T 次、参数副本、ISO 日期、无前视）；
- T-16 `initial_weights`（None→1/K、自定义、非法、K=1）；
- T-17 policy 契约/异常传播（缺 name/parameters/update、空 name、非 JSON-safe、非法返回权重、自定义异常原样传播、不改 `TrialReturns`）；
- T-18 `NoRegretEnsembleResult` 校验 + `to_dict` JSON-safe/深拷贝；
- T-19 适配器对拍（循环 hedge/ftrl/ucb/mean_variance 与 `StrategyAllocationManager.update` 逐位相等；name/parameters/kwargs；driver `portfolio_returns` 与 manager 逐位相等）；
- T-20 适配器校验（空/重复名；`thompson` 显式拒绝；未知类型拒绝；adapt_meta 非 bool；收益长度/非有限/1D；非法 date；`date=None` vs ISO 字符串）；
- T-21 零新依赖/方向静态守卫（AST：`core/calibration.py` 允许 import 列表；无 `agents`/`batch_backtest`/...；`sklearn` 仅函数内懒加载；`agents/calibration_adapter.py` 顶层允许 `core.calibration` + `agents.strategy_allocator`；`core/` grep 无 agents import；不做 git 调用）；
- T-22 M4→M5 端到端共享入口（构造→sidecar roundtrip→估计器→DSR effective→适配器 ensemble→JSON-safe）；
- T-23 估计器敏感性（分块相关收益；Li-Ji/PR ≠ K 且与单独调用一致；同一 best trial DSR 随估计器变化有限且不相同；不锁跨版本绝对值或在 Step 9 锁固定 seed 关键值并记 CHECKLIST）；
- T-24 适配器+核心组合/边界（真实 `TrialReturns` K=2,T=5；重复调用确定性；非 TrialReturns 拒绝；缺 `parameters` 的 fake 拒绝）。

**夹具表（来源标注）**：

| 夹具 | 来源/构造 | 可复现性 | 使用 |
|---|---|---|---|
| **谱夹具** `spectral_returns(C, T=None)` | 仓内自造：`T >= K+1`；`Z = DCT-II 基第 1..K 行`（零均值正交行）；`X = U diag(sqrt(λ*(T-1))) Z`（`C=U diag(λ) U^T`，λ 和=K）→ `corr(X)=C` 精确 | 无随机源（确定性） | T-3、T-4、T-5（K=4 等组 ρ=0.9；K=6 两块） |
| **分块合成收益** | `np.random.default_rng(20261216)` 固定种子；`T=60/120` 块内高相关/块间低相关 | 固定 seed | T-5（另 seed 0/42/20261216 记录 DF-3）、T-23 |
| **engine 小夹具** | `tests/_synth_fixture.py` + `tmp_path`：`write_price_fixture(tmp_path, DATES, CODES, prices)`（首参 `out_dir`，Step 6 P3-1 补注；实际签名 `_synth_fixture.py:38`）+ `write_factor(...)`；复用 `test_p062` 模式（DATES 20 交易日、4 标的、factor_value、最小 `BacktestConfig` equal_weight target_count=2、N_days=3） | 固定 rng seed 20261215 | T-12、T-13、T-14（不读仓内 `data/`；`universe` 缺 warning 如实披露） |
| **进程内异常注入** | `monkeypatch` `BacktestEngineV2.run`（按 param 抛异常）与 `batch_backtest.engine.write_trial_returns` | 确定性 | T-13、T-14 |
| **临时目录** | `tmp_path` 写 `returns.npz`/ledger | 隔离 | T-10..T-14 |

> 测试计数：T-1..T-14=14 + T-15..T-24=10 = **24**；**不参数化**（循环写在单测试内）以保持 collect 精确 +24；若 Step 9 实际参数化必须同步更新 DESIGN/IMPL/CHECKLIST 计数并不得静默漂移。fixture 不引入外部出版物副本，无须版权标注。

---

## 6. 回归与门禁

**T-R 回归（既有契约，零改；L1-L10 映射同 DESIGN §8）**：
- L1 `tests/test_u_p051b_8_trials_multiple_testing.py` 16；
- L2 `tests/test_p051c_oos.py` 11；
- L3 `tests/test_p051c_lifecycle.py` 29；
- L4 `tests/test_walk_forward.py` 6；
- L5 `tests/test_validation_declaration.py` 4；L6 `tests/test_a13_research_watermark.py` 10；
- L7 `tests/test_p062_search_trial_registration.py` 16；
- L8 `-k golden` 25（零重录）；
- L9 `tests/test_walk_forward_engine.py` 6；
- L10 `tests/test_p064a_fixed_n_selection.py` 14 + `tests/test_p064a_negative_control.py` 5 + `tests/test_p064b_nested_walk_forward.py` 16 + `tests/test_p064b_release_gate.py` 4 = 39。

**G 门禁（Step 9 实测 / Step 10 重跑）**：
- **G1** `pytest tests/ --collect-only -q -p no:cacheprovider`：基线 **2014** → 目标 **2038**（+24）；
- **G2** 本批两文件：**24 passed**；
- **G3** 全量 pytest：目标 **2037 passed + 1 skipped**；
- **G4** mypy CI 全串（命令见 §10）：基线 176 → 目标 **178 files 0**（+`core/calibration.py` +`agents/calibration_adapter.py`）；
- **G5** `uv tool run --from black==26.5.1 black --check .`：基线 380 → 目标 **384 unchanged**（380+4 新 `.py`：2 源码 + 2 测试）；
- **G6** `lint-imports`：**3 kept, 0 broken**；
- **G7** `uv lock --check`：**exit 0**；
- **G8** 覆盖率：`core/calibration.py` 与 `agents/calibration_adapter.py` 各自 **≥90%**（全量覆盖率未重采时披露 E5）；
- **G9** `-k golden`：**25 passed** 零重录；
- **N-1..N-8** 机械检查（§9 保真复制 DESIGN §9；Step 9/10 回填实测读数）。

**TDD 红→绿（F5）**：S1 红（预期 2 collection errors / 0 collected / exit 2）→ S3 绿（24 passed）；命令与关键输出写入 CHECKLIST §10（Step 9 落码时回填）。

---

## 7. 低效操作排除表（10 行）

| # | 低效操作 | 排除方案 |
|---|---|---|
| 1 | `compare_neff_estimators` 对每个 method 重复标准化/相关矩阵 | `_coerce_return_matrix` + `_validate_return_matrix` + `_correlation_matrix` 一次；`_estimate_neff_from_corr` 复用 corr（`estimate_neff` 单 method 路径同一实现） |
| 2 | ONC 每 k/repeat 重新构造距离矩阵 `D`/`E` | `_estimate_onc_k` 进入循环前一次性算 `D=sqrt(0.5(1-corr))`、`E=cdist(D,D)`；循环仅 KMeans/silhouette |
| 3 | `sklearn` 顶层 import 拖慢默认/非 ONC 调用 | `from sklearn.cluster import KMeans` 仅置于 `_estimate_onc_k` 函数体（懒加载；T-21 断言） |
| 4 | 默认 `persist_returns=False` 路径拷贝收益/写盘开销 | 循环仅 `if search.persist_returns` 时才 `.copy()` 入列表；默认零追加、零 I/O、零序列化 |
| 5 | `trial_returns_from_series` 逐行 Python 拼接/重复日期转换 | 每行一次 `to_numpy(float64)`；最后 `np.vstack` 一次；首索引一次转换，其余 `idx.equals(first_idx)` 比较 |
| 6 | sidecar 写盘生成中间 CSV/JSON 或多 pass 压缩 | 单次 `np.savez_compressed(fh, ...)` 直接流式写 zig；tmp+replace 一次 rename；无中间文件 |
| 7 | `deflated_sharpe_ratio_effective` 重复计算 sr0/PSR 或重复转换 returns | 一次 `expected_max_sharpe_ratio` + 一次 `probabilistic_sharpe_ratio`（其内部做 ndarray/finite 过滤）；不额外转换/不重复调旧 DSR |
| 8 | `run_no_regret_ensemble` 循环内反复 `pd.concat`/DataFrame 重建 | 预分配 `weights_arr (T,K)` 与 `port_arr (T,)`；循环内只写 numpy 行；结束时一次构造 DataFrame/Series |
| 9 | 适配器每步重建 manager / 重新 inspect 参数过滤 | manager 仅在 `__init__` 构造一次（既有 manager 在构造时 `inspect.signature` 过滤 kwargs）；`update` 仅做 np 数组校验+一次 `datetime.fromisoformat`+调用 manager |
| 10 | 测试/集成夹具全量重跑/读仓内 data | 矩阵测试用确定性小夹具/谱夹具（ms 级）；engine 集成用 20 日×4 标的临时 pkl（`tests/_synth_fixture.py`）；不读 `data/`；只在两个新测试文件内循环复用夹具 |

---

## 8. 实施偏差预登记（DV-1..DV-5）

| # | 预测 | 触发 / 处置 |
|---|---|---|
| **DV-1** | S1 红态可能为 2 collection errors（`core.calibration` 缺失 + 间接 `agents.calibration_adapter` 缺失）或部分模块先可收集 | 按实际输出记录 F5 红读数（不改预期）；S2 落模块后按 TDD 转绿；不预填 |
| **DV-2** | sidecar npz 键 dtype / 版本/句柄写入细节与探针差异（`np.savez_compressed(fh)` 文件句柄不追加后缀、Unicode 宽度、`datetime64[ns]` 往返） | 按 DESIGN §3.4 固定 schema；若 `np.load` 报错/键顺序差异，只修实现不改 schema；若需 schema 变更必须回写 DESIGN/DV 并复审，不得静默改 |
| **DV-3** | ONC 聚类对 seed/夹具敏感（**T-5 预期值以 Step 9 实测为准，不沿用 Step 4 探针读数**——Step 6 复审 P3-3：其读数因夹具细节不同不可交叉复核） | T-5 不跨 seed 硬断言；固定夹具+固定 seed 的预期值在 Step 9 实测后锁定并记 CHECKLIST；`parameters` 必须记录 repeat/seed；O-5 披露 |
| **DV-4** | engine 集成夹具（`run_param_grid`）实际 `n_trials`/日期长度/收益列数或失败行与假设不同；universe 缺失 warning | 记录实际读数；T-12 断言「sidecar 行数=`n_trials`、列数=首条有效 `snapshot_returns` 长度、param_ids 集合=有效 trial」；失败行进 ledger 不进 sidecar；warning 如实披露不影响断言 |
| **DV-5** | 门禁计数/覆盖率/black/mypy 与目标有差异（如 mypy 文件计数/新文件格式、覆盖率工具口径） | 按实际读数回填 CHECKLIST §10；不得改门禁命令或放宽测试；任何文件计数差先核对 `pyproject.toml`/CI 命令再记 DV 并同步 DESIGN/IMPL 计数 |

---

## 9. 范围守卫（N-1..N-8；与 DESIGN §9 语义一致（N-3 省略溯源括注，词表与 `\b` 词边界完整保留，Step 6 P3-2），Step 9/10 回填实测）

| # | 守卫 | 机械检查 |
|---|---|---|
| **N-1** | 不实现 M6/M8/M5 路线①③/PBO：无 e-process/online FDR、`max_rounds` 多轮、MCS/SPA/StepM/winner's curse、registry 审核态 | 新源码 grep（分别匹配）`onlineFDR`、`online_fdr`、`e_process`、`e-value`、`e_value`、`\bmcs\b`、`\bspa\b`、`\bstepm\b`、`winner.s.curse`、`HypothesisSpec`、`max_rounds` → 0（`core/calibration.py`/`agents/calibration_adapter.py`）；`core/selection.py`/`core/validation.py`/`core/registry.py`/`core/strategy.py`/`core/nested_walk_forward.py` diff 空 |
| **N-2** | 不改既有核心行为 | `git diff --name-only -- core/trials.py core/validation.py core/selection.py core/negative_control.py core/nested_walk_forward.py core/oos.py core/lifecycle.py core/engine_v2.py core/analytics.py core/registry.py core/strategy.py core/metrics.py` → 空；允许改动仅 `core/trial_ledger.py`（仅 `SearchOptions` 加法）与 `batch_backtest/engine.py`（仅 opt-in sidecar 捕获/写入及 import）；`core/calibration.py`/`agents/calibration_adapter.py` 新建 |
| **N-3** | 零新依赖/零网络/零 TSP | `git diff -- pyproject.toml uv.lock .github/workflows/` → 空；新源码 grep（统一加 `\b` 词边界，防 `search_id` 含 "arch" 误报）：`\brequests\b`、`\bhttpx\b`、`\burllib\.request\b`、`\bsocket\b`、`\bopenai\b`、`\banthropic\b`、`\barch\b`、`\bpyarrow\b`、`\bfastparquet\b` → 0；无 TSP 标识/代码复制 |
| **N-4** | 声明/水印/P-064a/b 不夹带 | `core/validation.py`/`core/selection.py`/`core/negative_control.py`/`core/nested_walk_forward.py`/`core/oos.py` 零 diff；`core/trials.py` 零 diff；`core/trial_ledger.py` 旧常量/字段/方法零改；`additional_info`/声明/水印/legacy JSONL 12 键零改；不修 U-P064a-1/O-P064a-3/O-P064b-1..5 |
| **N-5** | 改动面限定 | `git status --porcelain` 仅 `core/calibration.py`、`agents/calibration_adapter.py`、`core/trial_ledger.py`、`batch_backtest/engine.py`、`tests/test_p064c_calibration.py`、`tests/test_p064c_ensemble.py`、`docs/*`（CHANGELOG/CODE_WIKI/PROGRESS/DESIGN/IMPL/CHECKLIST）；无新目录/无 CLI/CI 文件 |
| **N-6** | 旧测试零改/新测试独立 | L1-L10 对应既有测试文件 `git diff` 空；`-k golden` 25 零重录；新测试仅 `tests/test_p064c_*.py` 两个文件、共 24 函数 |
| **N-7** | 标准化序列化/无 pickle | sidecar `np.load(..., allow_pickle=False)` 可读；新代码无 `allow_pickle=True` / `pickle` import / `eval`/`exec`；`NeffEstimate`/`NoRegretEnsembleResult.to_dict()` 通过 `json.dumps(..., allow_nan=False)` |
| **N-8** | 禁止空壳/占位实现 | 新模块无 `pass` 占位/TODO 主路径/`NotImplementedError` 公开函数；路线①③仅设计文档预留（DESIGN §3.8，无代码符号）；所有公开函数均有真实逻辑与 T-1..T-24 覆盖；`core/calibration.py` 模块顶层无 `sklearn` 导入（仅 onc 懒加载） |

---

## 10. 版本核验表（基线 `25c4ab2`，2026-12-16 实测）

| 组件 | 实测值 | 说明 / 命令 |
|---|---|---|
| 基线提交 | `25c4ab2`（docs(p064b) 收口；代码与 `0097f7a` 相同） | `git rev-parse --short HEAD` |
| Python | 3.12.11 | `.venv\Scripts\python.exe -B -c "import sys; print(sys.version.split()[0])"` |
| numpy / pandas / scipy / scikit-learn | 2.4.6 / 3.0.3 / 1.17.1 / 1.9.0 | `.venv\Scripts\python.exe -B -c "import numpy, pandas, scipy, sklearn; ..."` |
| pytest / mypy | 9.0.3 / 2.4.1 (compiled) | `.venv\Scripts\python.exe -m pytest --version` / `-m mypy --version` |
| black | 26.5.1（uv tool 环境 CPython 3.13.5） | `uv tool run --from black==26.5.1 black --version`（锁定命令，不升级） |
| uv | 0.11.14 (3fdfdc7d4 2026-05-12) | `uv --version` |
| collect | **2014**（本轮实测 5.06s） | `$env:MPLBACKEND="Agg"; .venv\Scripts\python.exe -B -m pytest tests/ --collect-only -q -p no:cacheprovider` |
| 全量/mypy/black/lint/lock/golden | 2013 passed+1 skipped / 176 files 0 / 380 unchanged / lint 3 kept / lock exit 0 / golden 25（沿用 P-064b 终态，纯文档步未重跑，E5 披露） | 见 DESIGN §头部 / PROGRESS §3.167-3.168 |
| mypy CI 全串命令 | `uv run python -m mypy --explicit-package-bases --check-untyped-defs core agents filter scripts batch_backtest strategy_evaluation strategies cli.py order_strategy web factor_library tools examples live services` | `.github/workflows/tests.yml:41`（新增两 `.py` → 预计 **178 files**） |
| black 命令 | `uv run black --check .`（锁定 26.5.1） | `.github/workflows/tests.yml:64` |

- 版本锁定口径：`.venv`（Python 3.12.11）执行测试/mypy/collect/lint；black 经 `uv tool run --from black==26.5.1` 锁定；本批零新依赖（N-3）；`sklearn 1.9.0` / `scipy 1.17.1` / `numpy 2.4.6` 均为既有核心依赖。
- Step 9 实测时若任一版本变化，先在 CHECKLIST §10 记 DV 偏差再继续（不得静默改版本/锁）。

---

## 11. 外部复用与上游锚点（v1.8.0 §11）

### 11.1 外部方案扫描（≥2 候选）

| 候选（包/文档） | 版本 / 发布 | 许可证 | 维护/成熟度证据 | 适配度 | 结论 |
|---|---|---|---|---|---|
| `arch`（Python；SPA/RealityCheck、StepM、MCS） | 9.0.0（PyPI 2026-11-12）；文档 latest 7.2.0/devel 9.0.1（版本页不一致已披露） | NCSA | 活跃维护（Kevin Sheppard）；多方法成熟实现 | 面向路线①/③（MCS 输入 T×k 损失；SPA/StepM 需 benchmark）；本批不实现①/③ | **不采用**（不在核心依赖/零新依赖；路线①③本批仅预留；若未来引入需另裁决） |
| R `MCS`（CRAN） | 0.2.1（canonical 2026-10-19；index 残留 0.2.0）；论文 arXiv:1410.8504 | GPL-2 | CRAN 包；Hansen-Lunde-Nason 2011 实现 | R 生态、非 Python 核心；路线① | **不采用**（语言/生态 + GPL-2 + 零新依赖） |
| OpenQuant `onc` 模块文档（ONC 算法） | 无版本号（官方项目文档；页面自述「not yet reviewed by a human」） | 未提供许可证/源码包核验（仅文档） | 页面自述未人工审阅；算法来自 López de Prado & Lewis 2019 / MLfAM Ch4 | 仅作为 ONC 基聚类公式/注意事项参考（S20） | **不采用源码/依赖；决策 `Build` 最小自研实现**（§11.3；仅参考公开公式与注意事项，不复制代码） |
| `scikit-learn`（既有核心依赖） | 1.9.0（本机实测；`pyproject.toml:38` `>=1.3.0`） | BSD-3-Clause | 广泛使用/活跃维护；既有核心依赖 | `KMeans(n_clusters, n_init=1, random_state)` 可直接支撑 ONC 基聚类 | **采用（Adopt 仅调用既有 API；不新增依赖、不复制源码）** |
| `numpy` / `scipy`（既有核心依赖） | 2.4.6 / 1.17.1（本机实测；`pyproject.toml:28,30`） | BSD-3-Clause | 既有核心依赖 | `numpy.linalg.eigvalsh` / `scipy.spatial.distance.cdist` / `np.savez_compressed` | **采用（Adopt 既有 API）** |
| Li & Ji 2005 特征值 `Meff`（方法学文献，非代码） | *Heredity* 95(3):221-227；online 2005-08-03；DOI `10.1038/sj.hdy.6800717` | 文献引用，不复制代码 | 同行评议期刊（T1，S30） | `Meff=Σ f(abs(λ))` 作为 `li_ji` 估计器公式 | **仅方法学公式采用（不引用源码；跨域披露）** |

### 11.2 算法/源码级锚点

- **外部方法学（不复制代码）**：
  - Li & Ji 2005（S30），*Heredity* 95(3):221-227，Eq. (5)：`Meff = Σ_{i=1..M} f(|λ_i|)`，`f(x)=I(x≥1)+(x−floor(x))`；输入为相关矩阵特征值（非负、总和=M）；复杂度 `O(K^3)`（eigvalsh）；边界 `1 ≤ Meff ≤ M`；无源码复制。
  - OpenQuant `onc` 文档（S20，无版本，页面自述未经人工审阅）：`d_ij=sqrt(0.5(1-ρ_ij))`、行向量为观测、`KMeans(n_init=1)`、silhouette `q=E[S]/sqrt(V[S])`（选择分非显著性）、`k=2..K-1`；其注意事项（seed 依赖、`O(N^3)` 或更高、无结构也返回 ≥2 簇、partition 非结构证据、负相关距离、输入 PSD）作为边界披露；**仅按公开文档公式自写基聚类简化版（无高层再聚类）**，不复制源码。
  - `arch` 9.0.0 / R `MCS` 0.2.1：仅作 §11.1 扫描与拒绝依据，无 API 调用/无源码复制。
- **既有核心依赖 API（本机实测；不复制源码）**：
  - `scikit-learn 1.9.0` `sklearn.cluster.KMeans(n_clusters=k, n_init=1, random_state=rs)`：输入 `D`（K×K 有限 float64 2D），输出 `.labels_`（长度 K）；仅 `estimate_neff(method="onc")` 内懒加载；无线程/网络副作用；随机源由 `rs` 固定（Step 4 探针确认 `random_state` 合法范围 `[0, 2**32-1]`，本公式最大 `2**32-2`）。
  - `scipy 1.17.1` `scipy.spatial.distance.cdist(D, D)`：K×K 欧氏距离矩阵；`numpy 2.4.6` `np.linalg.eigvalsh(corr)`：对称相关矩阵特征值（非 `scipy.linalg.eigh`）；`np.savez_compressed(file_handle, ...)` 写 `.npz`（文件句柄不追加后缀，Step 4 探针 P1）。
- **仓内源码级锚点（`Factor_Trading_v3.0@25c4ab2`）**：
  - `core/trials.py#L118-L150`：`expected_max_sharpe_ratio`（`n_trials` 守卫/公式；`n_eff` 复用于新函数）；
  - `core/trials.py#L153-L196`：`probabilistic_sharpe_ratio` / `deflated_sharpe_ratio`（PSR/SR0/mu=0 约定；新函数逐位对齐）；
  - `core/trials.py#L86-L98`：`snapshot_returns`（唯一收益口径；sidecar 数据来源）；
  - `core/trial_ledger.py#L127-L134`：`compute_trial_stats`（std ddof=0；Q1/测试口径）；
  - `core/trial_ledger.py#L161-L172`：`SearchOptions`（C-3 在末尾追加 `persist_returns`）；
  - `batch_backtest/engine.py#L440-L449`：`returns = snapshot_returns(...)` / `per_period_sharpe` / 有限分支；
  - `batch_backtest/engine.py#L497-L498`、`#L538-L550`：stats 与 `ledger.finalize`（sidecar 插入点在其间/前）；
  - `agents/strategy_allocator.py#L752-L839`：`StrategyAllocationManager.__init__` / `update`（`:824` dot 顺序）；`#L567` 全局 `np.random`（thompson 排除）；`#L788` `allocators.get(..., FTRLAllocator)` 默认回退（适配器前置拒绝未知类型）；
  - `core/lifecycle.py#L496`：docstring「不 import agents」（分层约定）；
  - `pyproject.toml#L27-L48`（核心依赖）与 `#L108-L136`（importlinter C2 未列 agents）。

### 11.3 复用决策（四选一声明 + 拒绝理由 + 代价）

- **ONC 基聚类编排**：`决策: Build`
  - **为何不用成熟方案**：`arch` 9.0.0 与 R `MCS` 0.2.1 只覆盖 MCS/SPA/StepM（路线①③，本批不实现且不在核心依赖/零新依赖）；OpenQuant `onc` 模块无版本/未进仓依赖、页面自述未经人工审阅、且包含高层再聚类/整包依赖超出本批 opt-in 基聚类范围；按 U-P064c-4 裁决实现可插拔估计器（含 ONC 风格）且零新依赖。
  - **Build 条件**：核心差异化且无法上游化（剥离最小基聚类 + 固定可复现 seed 公式 + `NeffEstimate` 元数据契约属本仓 M4 接口要求，无法直接上游化；且有零新依赖/范围约束）。**代价**：约 80 行实现 + 测试（T-5/T-6/T-7/T-23）；简化版无高层再聚类、seed 依赖、成本高（O-5/D-12 披露）。
- **既有核心依赖 API（scikit-learn/scipy/numpy）**：`决策: Adopt`（仅调用已声明核心依赖，不升版本/不改 `uv.lock`/不复制源码；懒加载 sklearn）。
- **M5 路线②适配器（仓内 `agents.strategy_allocator.StrategyAllocationManager`）**：`决策: Adapter`（内部复用，非外部包；新 `agents/calibration_adapter.py` 适配确定性 allowlist，core 不 import agents；thompson 显式拒绝 + 未知类型拒绝；既有 manager 零改）。
- **被拒候选及代价**：`arch`（引入新依赖/路线③缺 benchmark 流/本批仅预留）；R `MCS`（R 生态/GPL-2/非核心）；OpenQuant 包/源码（无版本/未审阅/新依赖/无源码复制红线）；平均相关经验式 `K/(1+(K−1)ρ̄)`（T4 未验证线索，补充调研 §9 明确不采用；仅 Q1 对照）。

### 11.4 集成与回退

- **版本 pin**：不新增依赖；沿用 `pyproject.toml` 既有声明（numpy>=1.23.0、pandas>=2.0.0、scipy>=1.10.0、scikit-learn>=1.3.0、statsmodels 等）；`uv.lock` 零 diff；不升级/不降级 black/mypy 锁。
- **API 映射**：`core.trials.expected_max_sharpe_ratio`/`probabilistic_sharpe_ratio` → `deflated_sharpe_ratio_effective`；`sklearn.cluster.KMeans` → `_estimate_onc_k`；`scipy.spatial.distance.cdist` → silhouette 距离矩阵；`StrategyAllocationManager.update` → `StrategyAllocatorPolicy.update`；`snapshot_returns` → `engine._run_search` 收集 → `trial_returns_from_series` → `write_trial_returns`。
- **适配层边界**：`agents/calibration_adapter.py` 仅 agents→core；`core/calibration.py` 无外部/agents import；`batch_backtest/engine.py` 仅 import core.calibration 并 opt-in 分支；`core/trial_ledger.py` 仅末尾字段。
- **失败回退**：sidecar 写入失败 → `RuntimeError` 中止（不写 summary/不部分写）；默认 `persist_returns=False` 零影响；删除 C-4 接线/删除 sidecar 文件即可回退；M5 适配器删除后可由调用方自定义 policy 注入（core driver 不依赖 agents）；M4 估计器可回退到显式 `n_eff` + `deflated_sharpe_ratio_effective`；新模块可整文件删除（旧接口零引用）。
- **升级路径**：sidecar schema 变更须升 `RETURNS_SCHEMA_VERSION` 并在 `read_trial_returns` 兼容分支；ONC 基聚类后端可替换估计器但保持 `NeffEstimate` 字段；若未来引入 `arch`/R 走新依赖裁决批；`core/trials.py` 旧 DSR 公式保持不变。
- **安全/许可证**：零外部源码复制；仅使用 BSD-3 既有依赖 API；不引入 GPL/NCSA 代码；不读取/写入网络/凭证；sidecar 用 `allow_pickle=False` 防任意代码执行；测试不写仓内数据目录。

### 11.5 验证锚点

- **上游方法学/算法向量**：Li & Ji 2005 Eq.(5) 由 T-3 谱夹具（K=4 ρ=0.9 → `Meff≈2.0`）+ 单位/全同边界验证；PR 由 T-4（`16/13.72`）验证；ONC 由 T-5 两块夹具 + 同 seed 确定性 + 参数记录验证（不复制上游代码，故无上游单测可复用；公式锚点 S20/S30）。
- **仓内锚点验证**：`deflated_sharpe_ratio_effective` 与 `core.trials.deflated_sharpe_ratio` 逐位对拍（T-1；Step 4 P3 已证实 n=5/10.0/5.5 × rf=0/0.03/252 一致）；`StrategyAllocatorPolicy` 与 `StrategyAllocationManager.update` 权重/`portfolio_returns` 逐位对拍（T-19/T-22）；`SearchOptions` 末尾字段位置参兼容（T-13/Step 4 P2）。
- **回归**：L1-L10 按 §6 各文件计数逐项跑（16/11/29/6/4/10/16/25/6/39），golden 25 零重录；N-1..N-8 机械检查。
- **测试向量/边界**：T-1..T-24 覆盖正常/边界/错误/异常传播/静态方向（详见 §5）；所有测试为仓内合成夹具、零外部出版物副本。

---

## 12. Step 6 实施复审记录（2026-12-16 执行完毕）

> **复审形态**：独立只读 general-purpose 子代理（同会话同基座 GLM-5.3-Flash，**非异构**如实披露；未读作者探针 `%TEMP%\p064c_supplement\`/`p064c_step1\`/`p064c_step2\`/`p064c_step4\`；自写探针仅落 `%TEMP%\p064c_step6\`（`probe_step6.py`/`probe_out.txt`，仓内零写入）；独立读码 + 独立 collect/红态重放）。
> **结论**：**PASS-WITH-COMMENTS（0 P1 / 0 P2 / 3 P3）**；3 P3 当轮全落回（§12.2）→ **放行 Step 7 CHECKLIST**。

### 12.1 复审确认要点（A-G 全 ✅）

- **A DESIGN↔IMPL 对齐**：接口 18 项签名逐字一致（§4 vs DESIGN §6）；C-1..C-5 与 DESIGN §2 一致（含禁改面）；T-1..T-24 映射一致且 T-3（approx 容差）/T-5（Step 9 锁定不跨 seed）承接 Step 4 P3-1/P3-4 落回；目标终态 2038/2037+1/178/384/24/25 三处一致；L1-L10 计数一致（16/11/29/6/4/10/16/25/6/39）；N-1..N-8 实质一致（P3-2 修后齐）。
- **B 签名可实现性（探针 9 组全过）**：frozen `TrialReturns`（`object.__setattr__`+`setflags(write=False)`+shape/tz/重复拒绝）；`SearchOptions` 末尾字段位置参 3/5/7 映射不变 + `persist_returns="yes"`→ValueError；npz 句柄写不追加 `.npz`、5 键 roundtrip（int64 0-d/`<U`/`datetime64[ns]`/float64）、object dtype 被 `allow_pickle=False` 拒；`KMeans(n_init=1, random_state=int)`（sklearn 1.9.0）+`cdist`+`np.linalg.eigvalsh`、`2**32-2` 不越界；浮点 `n_eff=5.5` SR0 + 新旧 DSR 逐位等价 + 短样本/常数 NaN；真实 `StrategyAllocationManager`(hedge) 对拍 `portfolio_returns` **max_abs_diff=0.000e+00**；ONC 基聚类 k 可达。探针初版两处 FAIL 均为探针笔误（bool 检查顺序、DCT 直流行），按 IMPL 伪码顺序复验 6/6 拒绝、谱夹具 allclose@1e-12（λ=[3.7,0.1,0.1,0.1]、Li-Ji=2.0、PR=16/13.72 逐位）。
- **C 版本核验**：§10 逐项一致；mypy CI 全串命令与 `tests.yml:41` 逐字一致、black 与 `:64` 一致；178=176+2、384=380+4 算术正确；`pyproject.toml:27-48/:28,30/:38/:108-136`（C2 未列 agents）全命中；`MIN_PSR_OBSERVATIONS=3` 与 T-2 一致。
- **D 外部复用七条**：§11 五节齐全；`决策: Build/Adopt/Adapter` 陈述行合法；Build 有「为何不用成熟方案」+条件+代价；被拒候选理由+代价齐备；抽 10 条锚点行号全命中；许可证声明齐备；无外部代码复制。
- **E 低效/DV/N**：§7 十行可实现（corr 单次复用/懒加载/预分配/manager 单次构造均在伪码落实；`inspect.signature` 过滤与 `strategy_allocator.py:790-796` 一致）；DV-1..DV-5 覆盖五类风险；N 词表可机械执行。
- **F TDD/门禁/F5**：S1 红态实测 **2 errors during collection / exit 2 / `ModuleNotFoundError`** 与 IMPL 预期一致；S3c black 锁定命令正确；G1..G9 一致；F5 回填 CHECKLIST §10（Step 7 待建）无预填；§12 按 RULE-1 未预填。
- **G 诚实性/一致性**：E5 披露如实；内部数字自洽（24=14+10、接口 18、低效 10、DV 5、N 8）。
- **collect 重放**：`2014 tests collected in 6.76s` ✅。

### 12.2 P3 问题与落回（3/3 当轮全修）

| 编号 | 级别 | 复审证据 | 落回位置（本文件） |
|---|---|---|---|
| **P3-1** | P3 | §5 夹具表 `write_price_fixture(DATES, CODES, prices)` 缺首参 `out_dir`（`_synth_fixture.py:38`） | §5 补 `tmp_path` 首参并注实际签名 |
| **P3-2** | P3 | §9 自称「与 DESIGN §9 逐字一致」但 N-3 省略溯源括注与建议句（词表/`\b` 完整保留） | §9 标题改「语义一致（N-3 省略溯源括注，词表与 `\b` 词边界完整保留）」 |
| **P3-3** | P3（披露级） | DV-3 引 Step 4 探针 seed 读数不可交叉复核（复审独立复现三 seed 均 k=2，夹具细节不同） | DV-3 改「T-5 预期值以 Step 9 实测为准，不沿用 Step 4 探针读数」 |

### 12.3 未验证项与诚实披露（复审者声明）

- 全量 pytest / mypy / black / lint-imports / `uv lock --check` / golden 未重放（E5 纯文档步口径）。
- T-12/13/14 engine 集成 `run_param_grid` 真实跑通性未运行（需 Step 9 落码）；行数预估仅结构层判断；lint-imports 对新 `agents/calibration_adapter.py` 实际行为未运行。
- DV-3 的 Step 4 探针读数不可独立复核（作者探针目录按边界禁读）；复审独立复现读数不同（已按 P3-3 处置，不影响 DV-3 机制稳健性）。
- **同会话同基座非异构**：与作者同为 GLM-5.3-Flash；独立性靠「未读作者探针目录」+「自写探针」+「独立读码/collect/红态重放」保障。

### 12.4 放行判定

**PASS-WITH-COMMENTS（0 P1 / 0 P2 / 3 P3 全落回）→ 放行 Step 7 CHECKLIST**。Step 7 须承接：§4 接口 18 项 / §5 T-1..T-24 与夹具表（含 P3-1 修正签名）/ §6 T-R+G1..G9 / §8 DV-1..DV-5（含 P3-3）/ §9 N-1..N-8 / §10 版本核验 / §11 外部复用五节；Step 9 落码时 T-5 预期值以实测为准并回填 F5 红→绿与 G 实测读数。

---

## 13. Step 10 实现回写（2026-12-16；独立审查验收落回）

> 审计形态 / 结论 / 取证矩阵见 [CHECKLIST §12](CHECKLIST_p064c_calibration_deepening.md)；契约侧回写见 DESIGN §14。本节只记录**实现与测试落回**。独立只读子代理 ADD 审计 **PASS-WITH-COMMENTS（0 P1 / 2 P2 / 8 P3）**。

| 编号 | 级别 | 实现落回 | 测试落回 |
|---|---|---|---|
| **P2-1** | P2 | `core/calibration.py` `_validate_ts_index`：非 `DatetimeIndex` 输入先判 dtype，`kind in ("i","u","f","b","c")` 或 `kind == "O"` 且元素含 bool/数值 → `CalibrationError`（不再被静默解释为 1970 epoch ns；object 容器为 2026-12-17 复核补漏） | T-8 增 `[1,2]` / `[1.0,2.0]` / `RangeIndex` / `Index([1,2])` / `[True,False]` / `np.array([1,2], dtype=object)` / `pd.Index([1,2], dtype=object)` / `np.array([True,False], dtype=object)`；T-9 增默认 `RangeIndex` Series 与 object 数值索引 Series |
| **P2-2** | P2 | 新增 `_snap_eigenvalues` + `_EIGENVALUE_SNAP_TOL = 1e-9`；`li_ji` 分支 `lam = _snap_eigenvalues(np.abs(eig))`（公式不变；吸附使 `Σf` 单调不增、还原精确公式值——**非保守化**，复核订正） | T-3 跨 `T ∈ (8, 20, 60)` 全同相关 + 完全共线 `np.tile` 均断言 ≈1.0 |
| **P3-1** | P3 | `read_trial_returns` 读侧存储 dtype 强制（`int64` 0-d / `datetime64[ns]` 1D / `float64` 2D） | T-11 严格 dtype 循环（`schema_int32` / `dates_s` / `values_int64` / `values_float32` / `values_bool`） |
| **P3-2** | P3 | 新增 `_reject_bool_elements`；`TrialReturns.__post_init__` 与 `trial_returns_from_series` 逐元素拒绝 bool | T-8 / T-9 增纯 bool 数组、object 混 bool、嵌套 list 含 bool |
| **P3-3** | P3 | **撤回**只读尝试（`setflags(write=False)` 底层数组经探针验证在 pandas 3.0 CoW 下无效）；`NoRegretEnsembleResult.__post_init__` 保留 `w_arr.copy()` / `s_arr.copy()` 并加边界注释 | 不新增断言（不可达语义不造测试）；T-18 既有「输入隔离」断言保留 |
| **P3-4** | P3 | `agents/calibration_adapter.py`：manager 收 `**copy.deepcopy(dict(allocator_kwargs))`（保留 `tuple` 等原始类型）；`_kwargs` 归一副本仅用于 `parameters`（property 深拷贝） | T-20 增 `StrategyAllocationManager.__init__` spy：断言 `tuple` 原样传入、`parameters` 为归一副本、传入对象与内部隔离 |
| **P3-5** | P3 | 写失败清理 tmp / ONC `random_state` 公式 / 退化 ONC 合法性已实现，缺测试 | T-10 增 `np.savez_compressed` 抛 `OSError` 用例（断言原异常上抛 + 无 `fail.npz` + 无 `.tmp`）；T-5 增 KMeans `random_state` spy + 全同矩阵退化 ONC；`participation_ratio` 分母非正与「组合收益非有限」披露为**不可达防御分支**（§3.2，不强行造测试） |
| **P3-6..P3-8** | P3 | 无实现改动 | 20 处构造性/恒真断言保留为不变式文档化（CHECKLIST §12）；CHECKLIST §10 skip 归因改正；规模实测回写（§1） |

- **零改动面确认**：`core/trials.py` 等 12 核心文件零 diff；`core/trial_ledger.py` 仍为 **+7 / −0**、`batch_backtest/engine.py` 仍为 **+18 / −0**；`pyproject.toml` / `uv.lock` / `.github/` 零 diff；既有测试零 diff；golden **25** 零重录。
- **U-P064c-10/11 关闭（2026-12-17，用户指令「提交并关闭 U-P064c-10/11」）**：U-P064c-10（依赖/性能/测试门禁）按设计约束落地并实测——零新依赖（`pyproject.toml`/`uv.lock`/`.github/` 零 diff，无 `arch`/`pyarrow`/`fastparquet`）；成本披露（DESIGN §3.2 Q1/Q2）；新测试独立 2 文件 24 例 + 低规模合成夹具；终态门禁 collect **2038** / 全量 **2037 passed + 1 skipped**（322.28s）/ mypy **178·0**（无 numba 基线口径；as-is 仅既有 `core/engine_v3_vector.py:94`）/ black **384** / lint **3 kept** / lock exit 0 / 覆盖 **94%·100%** / golden **25** 零重录。U-P064c-11（与 P-064a/b 接线边界）按设计约束落地——P-064a/b 既有契约文件（`core/selection.py`/`core/negative_control.py`/`core/nested_walk_forward.py`/`core/oos.py`/`core/trials.py` 等）零 diff；M4 sidecar 从 `_run_search` 现有 `snapshot_returns` 中间量 opt-in 产出；M5 共享 `read_trial_returns`/直接矩阵；未使用 `NestedReport` 逐折 `pv`；旧观察项 U-P064a-1/O-P064a-3/O-P064b-1..5 保持原状态。详见 RESEARCH §8.3 / DESIGN §15 / CHECKLIST §12.8；**已提交并推送 origin/master（2026-12-17 用户授权；提交 8951e12，0097f7a..8951e12）**。
- **2026-12-17 审查意见复核补丁**：① 订正回写中「恒保守方向」表述错误——DSR 随 `n_eff` 增大而减小，故原噪声放大（`n_eff` 被高估）属过度惩罚 DSR；吸附使 `Σf` 单调不增、还原精确 Li-Ji 公式值，不是保守化方向；② 补 P2-1 残余——`object` 容器内数值/布尔索引此前仍被静默解释为 epoch ns，`_validate_ts_index` 已拒绝并增 T-8/T-9 用例；终态行数 `core/calibration.py` 771 / `tests/test_p064c_calibration.py` 919；复核探针 `%TEMP%\p064c_step10_fix2\probe_rereview.py` OK=11/BAD=0；详见 CHECKLIST §12.7。
