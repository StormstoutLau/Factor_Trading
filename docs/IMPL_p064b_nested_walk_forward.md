# IMPL — P-064b：嵌套 walk-forward 增量（purge/embargo + 三类证据行 + 稳健分 + 五项发布门槛）（Step 5）

> **批次**：P-064b（P-064 三批第二批；U-1 用户裁决 2026-12-16 = B1c）
> **日期**：2026-12-16
> **状态**：**Step 5-10 完成**（2026-12-16）：Step 6 实施复审首轮 FAIL（1 P1 / 9 P2 / P3）→ 全部落回 → 第 2 轮复验 **PASS（0 P1 / 0 P2）**；Step 9 TDD 落码 **20 passed**、门禁 collect **2014** / 全量 **2013 passed + 1 skipped**（416.97s）/ mypy **176·0** / black **380** / lint **3 kept** / lock exit 0 / golden **25** / 新模块覆盖 **98%**；**Step 10 独立审计 PASS-WITH-COMMENTS（0 P1 / 0 P2 / 5 P3 全落回）**（CHECKLIST §12）。C-1..C-4 / S0-S4 / 16 接口 / T-1..T-20 / 低效排除 10 行 / DV-1..DV-4 / N-1..N-8 / 版本核验表（§10）定稿；**已提交 `0097f7a` 并推送 `origin/master`（`eefb781..0097f7a`，2026-12-16 用户授权）**；工作区干净。
> **上游**：[DESIGN_p064b](DESIGN_p064b_nested_walk_forward.md)（Step 3-4 完成；Step 4 反方复审 **PASS-WITH-COMMENTS 0 P1/6 P2/8 P3 全落回**，§12）／[RESEARCH_p064b](RESEARCH_p064b_nested_walk_forward.md)（Step 1-2 PASS-WITH-COMMENTS）
> **下游**：[CHECKLIST_p064b](CHECKLIST_p064b_nested_walk_forward.md)（Step 7-10 完成；Step 10 审计 PASS-WITH-COMMENTS 0 P1/0 P2/5 P3 全落回，§12）
> **基线**：`eefb781`（干净树）；collect **1994** / 全量 **1993 passed + 1 skipped** / mypy **175 files 0** / black **377 unchanged** / lint **3 kept** / `uv lock --check` exit 0 / golden **25**
> **目标终态**：collect **2014**（+20）；全量 **2013 passed + 1 skipped**；mypy **176 files 0**；black **380 unchanged**（377+3）；lint **3 kept**；lock exit 0；本批 **20/20**；T-R 全绿；golden **25** 零重录。
> **外部复用**：N/A（本批零外部代码/依赖复用；仅仓内复用 `core/oos.py` / `core/metrics.py` / `core/strategy.py` / `core/interfaces.py` 现有 API；方法学来源见 RESEARCH_p064b §4，不复制 TSP 代码）。

---

## 1. 改动清单（C-1..C-4 + DOC）

| # | 文件 | 动作 | 规模（预估） | 对应 DESIGN |
|---|---|---|---|---|
| **C-1** | `core/nested_walk_forward.py` | **新建** | ≈ 520 行 | §3.1 切分 / §3.2 证据与稳健分 / §3.3 orchestrator / §3.4 ReleaseGate / §3.5 默认评估器 / §4 D-1..D-14 |
| **C-2** | `core/oos.py` | 改（加法出口 + 内部委托） | +45 / −15（旧 API 行为零改） | §3.6 `run_engine_with_trades` + `_execute_engine(include_trades=False)` |
| **C-3** | `tests/test_p064b_nested_walk_forward.py`（新，16 例）+ `tests/test_p064b_release_gate.py`（新，4 例） | **新建** | ≈ 850 + 170 行 | §7 T-1..T-20 |
| **C-4** | `docs/IMPL_p064b_*` / `docs/CHECKLIST_p064b_*` / `CHANGELOG.md` / `docs/CODE_WIKI.md` / `docs/PROGRESS.md` | 改（Step 5-10） | — | 文档收口 |

**禁改面**：`core/walk_forward.py`、`core/walk_forward_engine.py`、`core/lifecycle.py`、`core/validation.py`、`core/trials.py`、`core/engine_v2.py`、`core/lookahead.py`、`core/metrics.py`、`core/strategy.py`、`core/selection.py`、`core/negative_control.py`、`core/trial_ledger.py`、`batch_backtest/` 零 diff；`core/oos.py` 仅 C-2 加法。

---

## 2. 实施步骤（S0-S4）

- **S0 基线确认**：`git status --short`（仅文档已有改动）；`collect 1994`；`pytest tests/test_p051c_oos.py` 11 passed；`core/oos.py` 现状复制备份于记忆（不落盘）。
- **S1 红态**：先落两份新测试（C-3），运行 `pytest tests/test_p064b_nested_walk_forward.py tests/test_p064b_release_gate.py -q -p no:cacheprovider` → 预期 **2 collection errors / 0 collected / exit 2**（`ModuleNotFoundError: No module named 'core.nested_walk_forward'`）。记录命令与关键错误行（F5 红读数）。
- **S2 实现**：落 C-1 `core/nested_walk_forward.py` + C-2 `core/oos.py` 加法。
- **S3 绿态**：同命令 → 预期 **20 passed**；若测试暴露实现错误按 TDD 迭代；随后跑 T-R 回归（见 §6）。
- **S4 门禁与文档**：`black`（锁定 26.5.1）→ `mypy` 全串 → `collect` → `lint-imports` → `uv lock --check` → `-k golden` → 全量 pytest；回填 CHECKLIST §10。

---

## 3. 代码设计与落点

### 3.1 C-2：`core/oos.py` 加法（`_execute_engine` + `run_engine_with_trades`）

在 `run_engine` 位置（当前 `core/oos.py:82-119`）保留原逻辑，抽出内部执行，`run_engine` 委托：

```python
def _execute_engine(
    dm: "IDataManager",
    weights: pd.DataFrame,
    *,
    initial_capital: float = DEFAULT_INITIAL_CAPITAL,
    include_trades: bool = False,
) -> tuple[pd.Series, Optional[pd.DataFrame]]:
    """共享回测执行：旧 run_engine 的配置/临时目录/校验逐字不变。

    include_trades=False 时不触碰 executor/trade_log（旧路径调用轨迹/异常面不变）。
    """
    capital = _validate_capital(initial_capital)
    cfg = BacktestConfig(
        output_dir=Path("."),
        factor_files=[],
        initial_capital=capital,
        cost=CostConfig(),
        optimizer=OptimizerConfig(method="equal_weight", target_count=1, max_weight=1.0),
        rebalance=RebalanceConfig(method="fixed", frequency="daily"),
        universe=UniverseConfig(
            exclude_na_factors=False, exclude_suspended=False, exclude_limit_up=False
        ),
        enable_pending_orders=False,
        write_manifest=False,
        invariant_mode="off",
        day_error_mode="off",
    )
    with tempfile.TemporaryDirectory(prefix="p051c_oos_") as tmp:
        cfg.output_dir = Path(tmp)
        engine = BacktestEngineV2(cfg, data_manager=dm, factor_combiner=_NullCombiner())
        engine.setup()
        engine.set_signal(weights, mode="weights")
        results = engine.run()
        pv = results.get("portfolio_value")
        if not isinstance(pv, pd.Series) or pv.empty:
            raise LifecycleError("回测未产生组合价值序列")
        if not include_trades:
            return pv.astype(float).copy(), None
        trades_df = _extract_trades(engine)
        return pv.astype(float).copy(), trades_df


def _extract_trades(engine: BacktestEngineV2) -> pd.DataFrame:
    """取执行器交易账本 DataFrame（空/无 executor → 既有 8 列空表）。"""
    executor = getattr(engine, "executor", None)
    trade_log = getattr(executor, "trade_log", None) if executor is not None else None
    if trade_log is None:
        return pd.DataFrame(
            columns=[
                "date", "stock", "side", "quantity", "price", "amount", "cost", "net_amount",
            ]
        )
    frame: Any = trade_log.get_trades_df()
    if not isinstance(frame, pd.DataFrame):
        raise LifecycleError("trade_log.get_trades_df 未返回 DataFrame")
    return frame


def run_engine(
    dm: "IDataManager",
    weights: pd.DataFrame,
    *,
    initial_capital: float = DEFAULT_INITIAL_CAPITAL,
) -> pd.Series:
    """保持原签名/返回/异常；不触碰 trade_log（include_trades=False）。"""
    pv, _ = _execute_engine(dm, weights, initial_capital=initial_capital, include_trades=False)
    return pv


def run_engine_with_trades(
    dm: "IDataManager",
    weights: pd.DataFrame,
    *,
    initial_capital: float = DEFAULT_INITIAL_CAPITAL,
) -> tuple[pd.Series, pd.DataFrame]:
    """加法出口：返回 (pv, trades_df)，供 P-064b 默认评估器统计交易笔数。"""
    pv, trades_df = _execute_engine(
        dm, weights, initial_capital=initial_capital, include_trades=True
    )
    assert trades_df is not None
    return pv, trades_df
```

- `__all__` 追加 `"run_engine_with_trades"`；`evaluate_strategy` / `to_evidence` / `_segment` / `_chain_segments` 零改。
- **注意**：`run_engine` 的旧路径不调用 `_extract_trades`，即使 `trade_log` 有异常也不影响旧行为（P3-5 落回）。

### 3.2 C-1：`core/nested_walk_forward.py`

**imports / 常量 / 错误**：

```python
from __future__ import annotations

import math
import statistics
from dataclasses import asdict, dataclass
from enum import Enum
from typing import TYPE_CHECKING, Any, Callable, Iterable, Mapping, Optional, Sequence

import numpy as np
import pandas as pd

from core.metrics import MetricsResult, compute_metrics
from core.oos import run_engine_with_trades
from core.strategy import BacktestAdapter, Strategy

if TYPE_CHECKING:
    from core.interfaces import IDataManager

DEFAULT_ROBUST_WEIGHTS: tuple[float, float] = (0.6, 0.4)
SKIPPED_REASONS: tuple[str, ...] = (
    "insufficient_outer_windows",
    "insufficient_inner_windows",
    "no_valid_candidate",
    "window_too_short",
    "invalid_metrics",
)  # 约定词表（D-12：仅约定集合，自定义 skipped_reason 允许；常量供文档/测试引用，不做强校验）


class NestedWalkForwardError(ValueError):
    """嵌套 walk-forward 域错误（参数/协议/状态非法）。"""


def _validate_weights(weights: Iterable[float]) -> tuple[float, float]:
    """校验稳健分权重：长度 2、非 bool 数值、有限、非负、和≈1；失败抛 NestedWalkForwardError。"""
    try:
        items = tuple(weights)
    except TypeError as exc:
        raise NestedWalkForwardError("weights 必须为长度 2 的 (median, worst) 序列") from exc
    if len(items) != 2:
        raise NestedWalkForwardError("weights 必须为长度 2 的 (median, worst) 序列")
    out: list[float] = []
    for item in items:
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            raise NestedWalkForwardError(f"weights 必须为非 bool 数值: {item!r}")
        value = float(item)
        if not math.isfinite(value) or value < 0.0:
            raise NestedWalkForwardError(f"weights 必须为有限非负数: {item!r}")
        out.append(value)
    if abs(sum(out) - 1.0) > 1e-9:
        raise NestedWalkForwardError("weights 之和必须为 1（容差 1e-9）")
    return out[0], out[1]


def _metrics_finite(metrics: MetricsResult) -> bool:
    """MetricsResult 全字段有限性检查。"""
    for name in (
        "total_return",
        "annual_return",
        "annual_volatility",
        "sharpe_ratio",
        "max_drawdown",
        "final_value",
        "n_periods",
        "risk_free_rate",
    ):
        value = getattr(metrics, name)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return False
        if not math.isfinite(float(value)):
            return False
    return True


def _iso(ts: pd.Timestamp) -> str:
    return pd.Timestamp(ts).strftime("%Y-%m-%d")
```

**`PurgedWalkForwardWindow` / `PurgedWalkForwardSplitter`**（§3.1 DESIGN）：

```python
@dataclass(frozen=True)
class PurgedWalkForwardWindow:
    window_index: int
    train_start: pd.Timestamp
    train_end: pd.Timestamp
    test_start: pd.Timestamp
    test_end: pd.Timestamp
    train_dates: pd.DatetimeIndex
    test_dates: pd.DatetimeIndex


class PurgedWalkForwardSplitter:
    def __init__(
        self,
        dates: pd.DatetimeIndex,
        train_size: int = 252,
        test_size: int = 63,
        purge_gap: int = 5,
        embargo: int = 5,
        step_size: Optional[int] = None,
        method: str = "rolling",
    ) -> None: ...
```

实现要点（逐条对应 INV-1/2，DESIGN §3.1）：
- `dates = pd.DatetimeIndex(dates)`；若 `len(dates)` 且非 `is_monotonic_increasing` 或 `has_duplicates` → `NestedWalkForwardError`；空日历允许，`split()` 产出空。
- `_require_int(name, value, min_value)` 拒绝 bool/非 int；`train_size>=1`、`test_size>=1`、`purge_gap>=0`、`embargo>=0`、`step_size` 若给 `>=1`；`method != "rolling"` → `NestedWalkForwardError("P-064b 新 splitter 仅支持 rolling")`（不静默接受 expanding）。
- `min_step = train_size + purge_gap + test_size + embargo`；`step = min_step if step_size is None else step_size`；若 `step < min_step` → `NestedWalkForwardError("step_size 导致折间重叠：需 >= train_size+purge_gap+test_size+embargo")`。
- `split()` 按 §3.1 公式 yield，`train_dates = self._dates[train_start_idx : train_end_idx + 1]`（真实切片）、`test_dates = self._dates[test_start_idx : test_end_idx + 1]`；`window_index` 从 0 递增；`current_idx += step`；`test_end_idx >= n` break。
- `get_n_splits()` / `get_window(index)`（越界 `IndexError`）。
- `skipped_tail_count` property：无窗口直接返回 `len(dates)`（空日历 0）；有窗口则遍历取 `last_test_end_idx`（用 `dates.get_loc(last.test_end)` 或保存位置），返回 `len(dates) - 1 - last_idx`。
- `tail_skip_reason` property：`if len(dates)==0: return ""`；`if n_windows==0: return "insufficient_dates"`；`return "tail_too_short" if skipped_tail_count > 0 else ""`。
- 说明：默认 `embargo=5` 与 `purge_gap=5` 为仓内经验默认（D-11）；`train_dates/test_dates` 切片保证非规则日历不补工作日（P01 反例修复）。

**证据/稳健分**（§3.2 DESIGN）：

```python
class EvidenceKind(str, Enum):
    SELECTED = "selected"
    CROSS = "cross"
    BENCHMARK = "benchmark"


@dataclass(frozen=True)
class FoldEvidence:
    kind: EvidenceKind
    fold_index: int
    candidate_id: str
    metrics: Optional[MetricsResult] = None
    trades: Optional[int] = None
    skipped_reason: str = ""
    test_start: str = ""
    test_end: str = ""

    def __post_init__(self) -> None: ...
    def to_dict(self) -> dict[str, Any]: ...


@dataclass(frozen=True)
class FoldSkip:
    fold_index: Optional[int]
    reason: str

    def __post_init__(self) -> None: ...
    def to_dict(self) -> dict[str, Any]: ...


def robust_score(
    values: Iterable[float], *, weights: tuple[float, float] = DEFAULT_ROBUST_WEIGHTS
) -> Optional[float]: ...
```

- `FoldEvidence.__post_init__`：`try: object.__setattr__(self, "kind", EvidenceKind(self.kind))`，`(ValueError, TypeError)` 包装为 `NestedWalkForwardError`（**frozen dataclass 必须用 `object.__setattr__`**；普通赋值会 `FrozenInstanceError`）；`fold_index` 非负 int（非 bool）；`candidate_id` str；`metrics` None 或 `MetricsResult`；`skipped_reason` str；`test_start/test_end` str；跨字段：`(metrics is None) == (skipped_reason != "")`；`metrics is None` 时 `trades is None`；`metrics is not None` 时 `candidate_id` 非空；`trades` None 或非负 int（非 bool）；`candidate_id` str。
- `FoldEvidence.to_dict()` 固定 8 键：`kind.value`、`fold_index`、`candidate_id`、`metrics`（先经 `_metrics_finite` 校验非有限→`NestedWalkForwardError`，再 `asdict(metrics)` 或 `None`）、`trades`、`skipped_reason`、`test_start`、`test_end`。
- `FoldSkip.__post_init__`：`fold_index` None 或非负 int；`reason` 非空 str；`to_dict()` 返回 `{"fold_index": self.fold_index, "reason": self.reason}`。
- `_validate_weights`：公共辅助（见上），`robust_score` 与 `NestedReport.__post_init__` 共用。
- `robust_score`：`w0, w1 = _validate_weights(weights)`；`vals = []` 遍历 `values`：元素必须为 int/float 且非 bool（否则 `NestedWalkForwardError`），转 float 后必须有限（否则 `NestedWalkForwardError`）；空→`None`；`median = float(statistics.median(vals))`；`worst = min(vals)`；返回 `float(w0 * median + w1 * worst)`（**values 拒绝 bool/非数值/NaN/Inf**）。

**`NestedReport`**（§3.2 DESIGN）：

```python
@dataclass(frozen=True)
class NestedReport:
    evidences: tuple[FoldEvidence, ...]
    aggregate: Optional[MetricsResult]
    robust_score: Optional[float]
    robust_weights: tuple[float, float]
    total_trades: Optional[int]
    global_skips: tuple[FoldSkip, ...] = ()

    @property
    def selected_evidences(self) -> tuple[FoldEvidence, ...]: ...
    @property
    def valid_folds(self) -> int: ...
    @property
    def positive_folds(self) -> int: ...
    @property
    def positive_fold_ratio(self) -> Optional[float]: ...
    @property
    def skipped_folds(self) -> tuple[FoldSkip, ...]: ...
    def evaluate_release_gate(self, criteria: Optional["ReleaseGateCriteria"] = None) -> "ReleaseDecision": ...
    def to_dict(self) -> dict[str, Any]: ...
```

- `__post_init__`：校验 `evidences` 为 tuple/FoldEvidence；`robust_weights` 经 `_validate_weights` 归一为 tuple；`total_trades` None 或非负 int；`global_skips` tuple[FoldSkip]；`aggregate` None 或 `MetricsResult`；`robust_score` None 或有限数。
- `selected_evidences`: 过滤 `kind is EvidenceKind.SELECTED` 按 fold_index 排序。
- `valid_folds`: `sum(1 for e in selected_evidences if e.metrics is not None)`；`positive_folds`: 其中 `e.metrics.total_return > 0`；`positive_fold_ratio`: `positive/valid if valid else None`。
- `skipped_folds`: `tuple(FoldSkip(e.fold_index, e.skipped_reason) for e in selected_evidences if e.metrics is None) + self.global_skips`。
- `evaluate_release_gate(criteria=None)`：`agg = self.aggregate`；返回 `evaluate_release_gate(ReleaseGateInput(valid_folds=self.valid_folds, positive_folds=self.positive_folds, oos_sharpe=(float(agg.sharpe_ratio) if agg is not None else None), oos_max_drawdown=(float(agg.max_drawdown) if agg is not None else None), trades=self.total_trades), criteria)`。
- `to_dict()`：先检查 aggregate（非 None 时）`_metrics_finite` 与 `robust_score`（非 None 时）有限，否则 `NestedWalkForwardError`；输出键：`evidences`（list of `to_dict`）、`aggregate`（`asdict` 或 None）、`robust_score`、`robust_weights`（list）、`total_trades`、`valid_folds`、`positive_folds`、`positive_fold_ratio`、`skipped_folds`（list of `FoldSkip.to_dict`）。`json.dumps(..., allow_nan=False)` 必须成功。

**ReleaseGate**（§3.4 DESIGN）：

```python
@dataclass(frozen=True)
class ReleaseGateInput:
    valid_folds: int
    positive_folds: int
    oos_sharpe: Optional[float] = None
    oos_max_drawdown: Optional[float] = None
    trades: Optional[int] = None

    def __post_init__(self) -> None: ...


@dataclass(frozen=True)
class ReleaseGateCriteria:
    min_valid_folds: int = 2
    min_positive_fold_ratio: float = 2 / 3
    min_oos_sharpe: float = 0.5
    max_oos_max_drawdown: float = 0.25
    min_trades: int = 60

    def __post_init__(self) -> None: ...


@dataclass(frozen=True)
class ReleaseDecision:
    passed: bool
    reasons: tuple[str, ...]
    valid_folds: int
    positive_folds: int
    positive_fold_ratio: Optional[float]
    oos_sharpe: Optional[float]
    oos_max_drawdown: Optional[float]
    trades: Optional[int]

    def to_dict(self) -> dict[str, Any]: ...


def evaluate_release_gate(
    data: ReleaseGateInput, criteria: Optional[ReleaseGateCriteria] = None
) -> ReleaseDecision: ...
```

- `ReleaseGateInput.__post_init__`：`valid_folds` 非负 int 非 bool；`positive_folds` 非负 int <= valid；`trades` None 或非负 int 非 bool；`oos_sharpe/oos_max_drawdown` None 或 int/float 非 bool（**不**因 NaN/Inf 抛错，留给 gate fail-closed）。
- `ReleaseGateCriteria.__post_init__`：`min_valid_folds` 正整数；`min_positive_fold_ratio` 有限且 `0<= <=1`；`min_oos_sharpe` 有限；`max_oos_max_drawdown` 有限且 `0<= <=1`；`min_trades` 非负 int；失败 → `NestedWalkForwardError`。
- `evaluate_release_gate`：
  - `criteria = criteria or ReleaseGateCriteria()`；校验 `isinstance(data, ReleaseGateInput)`、criteria type。
  - `ratio = data.positive_folds / data.valid_folds if data.valid_folds > 0 else None`。
  - 检查顺序/条件（完全按 §3.4）：valid_folds < min → `"valid_folds"`；`ratio is None or ratio < min_positive_fold_ratio` → `"positive_fold_ratio"`；`sharpe` None/nonfinite/<min → `"oos_sharpe"`；`dd` None/nonfinite/<0/>max → `"oos_max_drawdown"`；`trades` None/<min → `"trades"`。
  - `passed = not reasons`；`ReleaseDecision(...)` 保留原始值（`to_dict` 归一非有限为 None）。
- `ReleaseDecision.to_dict()`：固定键 `passed/reasons/valid_folds/positive_folds/positive_fold_ratio/oos_sharpe/oos_max_drawdown/trades`；浮点非有限 → None；`reasons` list。
- `ReleaseDecision.__post_init__`（Step 10 P3-3）：`passed` bool；`reasons` str 元组；`valid_folds` 非负 int；`positive_folds` 非负 int 且 `<= valid_folds`；`positive_fold_ratio`/`oos_sharpe`/`oos_max_drawdown` None 或非 bool 数值（允许 NaN/Inf）；`trades` None 或非负 int；失败 → `NestedWalkForwardError`。

**Orchestrator**（§3.3 DESIGN）：

```python
@dataclass(frozen=True)
class FoldEvaluation:
    pv: Optional[pd.Series] = None
    trades: Optional[int] = None
    skipped_reason: str = ""

    def __post_init__(self) -> None:
        if self.pv is not None and not isinstance(self.pv, pd.Series):
            raise NestedWalkForwardError("FoldEvaluation.pv 必须为 pd.Series 或 None")
        if self.trades is not None and (
            isinstance(self.trades, bool) or not isinstance(self.trades, int) or self.trades < 0
        ):
            raise NestedWalkForwardError("FoldEvaluation.trades 必须为非负整数或 None")
        if not isinstance(self.skipped_reason, str):
            raise NestedWalkForwardError("FoldEvaluation.skipped_reason 必须为 str")


def run_nested_walk_forward(
    candidates: Sequence[str],
    *,
    outer_splitter: PurgedWalkForwardSplitter,
    inner_splitter_factory: Callable[[pd.DatetimeIndex], PurgedWalkForwardSplitter],
    evaluate: Callable[[str, PurgedWalkForwardWindow], FoldEvaluation],
    benchmark_id: Optional[str] = None,
    selector: str = "sharpe_ratio",
    robust_weights: tuple[float, float] = DEFAULT_ROBUST_WEIGHTS,
) -> NestedReport: ...
```

实现伪码（精确对应 DESIGN §3.3 / INV-3/4/6/10）：

```python
_validate_candidate_inputs(candidates, benchmark_id, selector,
                           outer_splitter, inner_splitter_factory, evaluate)
weights = _validate_weights(robust_weights)
ordered_outer = sorted(list(outer_splitter.split()), key=lambda w: w.window_index)
if not ordered_outer:
    return NestedReport((), None, None, weights, None,
                        global_skips=(FoldSkip(None, "insufficient_outer_windows"),))

cache: dict[tuple[Any, ...], FoldEvaluation] = {}

def _eval_cached(cid: str, key: tuple[Any, ...], window: PurgedWalkForwardWindow) -> FoldEvaluation:
    if key not in cache:
        result = evaluate(cid, window)
        if not isinstance(result, FoldEvaluation):
            raise NestedWalkForwardError("evaluate 必须返回 FoldEvaluation")
        cache[key] = result
    return cache[key]

def _interpret(ev: FoldEvaluation) -> tuple[Optional[MetricsResult], Optional[int], str]:
    if ev.skipped_reason:
        return None, None, ev.skipped_reason
    if ev.pv is None:
        return None, None, "window_too_short"
    if not isinstance(ev.pv, pd.Series):
        raise NestedWalkForwardError("FoldEvaluation.pv 必须为 pd.Series 或 None")
    if len(ev.pv) < 2:
        return None, None, "window_too_short"
    metrics = compute_metrics(ev.pv.to_numpy(dtype=float))
    if not _metrics_finite(metrics):
        return None, None, "invalid_metrics"
    return metrics, ev.trades, ""

evidences: list[FoldEvidence] = []
winners: dict[int, str] = {}
selected_pvs: list[pd.Series] = []

for ow in ordered_outer:
    j = ow.window_index
    splitter = inner_splitter_factory(ow.train_dates)
    if not isinstance(splitter, PurgedWalkForwardSplitter):
        raise NestedWalkForwardError("inner_splitter_factory 必须返回 PurgedWalkForwardSplitter")
    inner_windows = list(splitter.split())
    for iw in inner_windows:
        if not (set(iw.train_dates) <= set(ow.train_dates) and set(iw.test_dates) <= set(ow.train_dates)):
            raise NestedWalkForwardError("inner 窗口含 outer train 之外的日期")
    if not inner_windows:
        evidences.append(_selected_skip(j, "insufficient_inner_windows", ow))
        continue

    best_cid: Optional[str] = None
    best_score = -math.inf
    for cid in candidates:
        vals: list[float] = []
        for k, iw in enumerate(inner_windows):
            ev = _eval_cached(
                cid, ("inner", cid, j, k, str(iw.test_start), str(iw.test_end)), iw
            )
            metrics, _trades, _reason = _interpret(ev)
            if metrics is not None:
                v = float(getattr(metrics, selector))
                if math.isfinite(v):
                    vals.append(v)
        if vals:
            score = float(np.mean(vals))
            if score > best_score:   # strict: tie keeps declaration order
                best_cid, best_score = cid, score
    if best_cid is None:
        evidences.append(_selected_skip(j, "no_valid_candidate", ow))
        continue

    winners[j] = best_cid
    ev = _eval_cached(best_cid, ("outer", best_cid, j), ow)
    metrics, trades, reason = _interpret(ev)
    if metrics is None:
        evidences.append(FoldEvidence(EvidenceKind.SELECTED, j, best_cid, None, None, reason,
                                      _iso(ow.test_start), _iso(ow.test_end)))
    else:
        evidences.append(FoldEvidence(EvidenceKind.SELECTED, j, best_cid, metrics, trades, "",
                                      _iso(ow.test_start), _iso(ow.test_end)))
        assert ev.pv is not None
        selected_pvs.append(ev.pv)

# cross: other folds' winners evaluated on this fold's outer test
for ow in ordered_outer:
    j = ow.window_index
    other_winners = [c for c in candidates if c in {winners[i] for i in winners if i != j}]
    for cid in other_winners:
        if cid == winners.get(j):
            continue
        ev = _eval_cached(cid, ("outer", cid, j), ow)
        metrics, trades, reason = _interpret(ev)
        evidences.append(FoldEvidence(EvidenceKind.CROSS, j, cid, metrics, trades, reason,
                                      _iso(ow.test_start), _iso(ow.test_end)))

# benchmark
if benchmark_id is not None:
    for ow in ordered_outer:
        j = ow.window_index
        ev = _eval_cached(benchmark_id, ("outer", benchmark_id, j), ow)
        metrics, trades, reason = _interpret(ev)
        evidences.append(FoldEvidence(EvidenceKind.BENCHMARK, j, benchmark_id, metrics, trades, reason,
                                      _iso(ow.test_start), _iso(ow.test_end)))

selected_valid = [e for e in evidences if e.kind is EvidenceKind.SELECTED and e.metrics is not None]
aggregate = _aggregate_from_pvs(selected_pvs) if selected_pvs else None
robust: Optional[float] = None
total_trades: Optional[int] = None
if selected_valid:
    robust_vals: list[float] = []
    for e in selected_valid:
        m = e.metrics
        assert m is not None
        robust_vals.append(float(m.sharpe_ratio))
    robust = robust_score(robust_vals, weights=weights)
    trade_vals = [e.trades for e in selected_valid]
    if all(t is not None for t in trade_vals):
        total_trades = sum(int(t) for t in trade_vals if t is not None)
return NestedReport(tuple(evidences), aggregate, robust, weights, total_trades)
```

- `_validate_candidate_inputs`：`candidates` 必须为非空序列（非 str）、每项非空 str、无重复；`benchmark_id` 若给须非空 str 且不在 candidates；`selector in {"sharpe_ratio","total_return"}`；`outer_splitter` isinstance；`inner_splitter_factory`/`evaluate` callable；否则 `NestedWalkForwardError`。
- `_selected_skip(j, reason, ow)` 生成 `FoldEvidence(SELECTED, j, "", None, None, reason, iso start/end)`。
- `_aggregate_from_pvs(pvs)`：按传入顺序（outer fold 升序）`_chain_segments` 同口径实现：`chained=[1.0]`；对每段 `norm = seg.to_numpy(dtype=float) / float(seg.iloc[0])`；`base = chained[-1]`；`chained.extend(float(base * v) for v in norm[1:])`；若 `len(chained) < 2` 返回 `None`；`metrics = compute_metrics(np.asarray(chained))`；若 `not _metrics_finite(metrics)` → 抛 `NestedWalkForwardError("aggregate 指标非有限")`（fail loud，不输出 NaN）；返回 `metrics`。
- `_metrics_finite(m)`：检查 8 字段均为非 bool 数值且 `math.isfinite(float(value))` 全 True。
- `_iso(ts)`：`pd.Timestamp(ts).strftime("%Y-%m-%d")`。
- **缓存键（含 candidate_id，修复 Step 6 P1-1）**：inner 用 `("inner", cid, j, k, str(iw.test_start), str(iw.test_end))`；outer/cross 用 `("outer", cid, j)`；benchmark 用 `("outer", benchmark_id, j)`；同一候选同一折只评估一次；`evaluate` 返回值类型在 `_eval_cached` 校验。

**默认评估器**（§3.5 DESIGN）：

```python
class BacktestFoldEvaluator:
    def __init__(
        self,
        dm: "IDataManager",
        strategies: Mapping[str, Strategy],
        *,
        min_history: int,
        signal: Optional[pd.DataFrame] = None,
        tradable: Optional[pd.DataFrame] = None,
        initial_capital: float = 10_000_000.0,
    ) -> None: ...

    def __call__(self, candidate_id: str, window: PurgedWalkForwardWindow) -> FoldEvaluation: ...
```

- `__init__`：校验 `min_history` 正整数、`strategies` 非空 Mapping 且键均非空 str（非法 → `NestedWalkForwardError`）；存储 dm/strategies/min_history/signal/tradable/initial_capital 与 `_cache: dict[str, tuple[pd.Series, pd.DataFrame, pd.DatetimeIndex, int]]`。
- `_prepare(candidate_id)`：未知 → `NestedWalkForwardError`；若已缓存直接返回；`dates = pd.DatetimeIndex(self._dm.trade_dates)`；`warmup = self._min_history + 1`；若 `len(dates) <= warmup` → `NestedWalkForwardError("样本不足")`；`base_signal = pd.DataFrame(True, index=dates, columns=self._dm.stock_codes) if self._signal is None else self._signal`；`views = BacktestAdapter.views_from_data(self._dm, base_signal, tradable=self._tradable, history_window=warmup)`；`strategy = self._strategies[candidate_id]`；`frame = BacktestAdapter(strategy).signals_frame(views[warmup:])`；`head = pd.DataFrame(0.0, index=dates[:warmup], columns=frame.columns)`；`full = pd.concat([head, frame])`；若 `list(full.index) != list(dates)` → `NestedWalkForwardError`；`pv, trades_df = run_engine_with_trades(self._dm, full, initial_capital=self._initial_capital)`；**pv 索引校验（Step 9 DV-3 实测修正；Step 10 P3-1 收紧）**：须为 `pd.Series` 且 `pv.index.is_monotonic_increasing`、前 `len(dates)` 项逐位等于 `list(dates)`；超出部分至多 1 条且须等于日历末日（真实引擎末交易日追加一条收尾快照；非日期索引转换失败、多余非末日项、>1 条重复均 → `NestedWalkForwardError`）；窗口切片用 `searchsorted(..., side="right")` 与 `core.oos._segment` 同口径（若 `test_end` 为末日，尾部重复点纳入该段）；**交易日期解析一次并缓存**：空 `trades_df` → `trade_dates = pd.DatetimeIndex([])`；非空但缺 `date` 列 → `NestedWalkForwardError`；否则 `trade_dates = pd.DatetimeIndex(pd.to_datetime(trades_df["date"]))`（解析失败 → `NestedWalkForwardError`）；缓存 `(pv, trades_df, trade_dates, warmup)`。
- `__call__`：先 `pv, trades_df, trade_dates, warmup = self._prepare(candidate_id)`；`left = max(int(pv.index.searchsorted(window.test_start)) - 1, warmup)`；`right = int(pv.index.searchsorted(window.test_end, side="right"))`；`seg = pv.iloc[left:right] if right > left else pv.iloc[0:0]`；`trades = 0 if len(trade_dates) == 0 else int(((trade_dates >= window.test_start) & (trade_dates <= window.test_end)).sum())`；reason = `"" if len(seg) >= 2 else "window_too_short"`；返回 `FoldEvaluation(pv=seg, trades=trades, skipped_reason=reason)`。
- 边界：全样本因果回测 + 切片（O-1 披露）；每候选仅运行一次（缓存）；缓存不跨 evaluator 实例共享；T-13 monkeypatch 目标为 `core.nested_walk_forward.run_engine_with_trades`（模块直接 import 绑定，patch `core.oos` 不生效）。

---

## 4. 接口清单（16 项，对齐 DESIGN §6）

| # | 符号 | 文件 | 说明 |
|---|---|---|---|
| 1 | `NestedWalkForwardError` | `core/nested_walk_forward.py` | `ValueError` 子类 |
| 2 | `PurgedWalkForwardWindow` | 同上 | frozen dataclass |
| 3 | `PurgedWalkForwardSplitter` | 同上 | rolling-only 无重叠切分 |
| 4 | `EvidenceKind` | 同上 | `SELECTED/CROSS/BENCHMARK` |
| 5 | `FoldEvidence` | 同上 | 8 键 `to_dict` + 跨字段校验 |
| 6 | `FoldSkip` | 同上 | 全局/派生跳过 |
| 7 | `robust_score` | 同上 | 纯函数 |
| 8 | `NestedReport` | 同上 | 属性/快照字段/`to_dict`/gate 便捷 |
| 9 | `ReleaseGateInput` | 同上 | frozen dataclass |
| 10 | `ReleaseGateCriteria` | 同上 | 默认 2 / 2/3 / 0.5 / 0.25 / 60 |
| 11 | `ReleaseDecision` | 同上 | `to_dict` 非有限归一 None |
| 12 | `evaluate_release_gate` | 同上 | 纯函数五项门槛 |
| 13 | `FoldEvaluation` | 同上 | evaluator 返回 |
| 14 | `run_nested_walk_forward` | 同上 | 嵌套编排 |
| 15 | `BacktestFoldEvaluator` | 同上 | 默认评估器 |
| 16 | `run_engine_with_trades` | `core/oos.py` | 加法出口 `(pv, trades_df)` |

---

## 5. 测试映射（T-1..T-20 → 文件）

- **A：`tests/test_p064b_nested_walk_forward.py`（16 例）**
  - T-1 splitter 几何；T-2 splitter 参数非法；T-3 默认/尾部/空日历/get_window；T-4 `robust_score` 公式/权重/空/非有限；T-5 `FoldEvidence`/`EvidenceKind` 校验与 8 键序列化；T-6 `NestedReport` 派生属性/`to_dict` 非有限报错/gate 委托；T-7 orchestrator happy path（positive 定义、partial trades、自定义 robust_weights 传播）；T-8 cross 补评与缓存去重/键隔离（含 4 折×3 候选多 cross 声明顺序）；T-9 benchmark 独立与跳过；T-10 skipped folds（insufficient_inner_windows/no_valid_candidate/outer 跳过/invalid_metrics/custom reason/trades None）；T-11 校验与确定性（候选/selector/evaluate 异常/non-Series pv/FoldEvaluation 构造校验/outer 无窗/tie/inner subset）；T-12 窗口协议泄漏断言（不规则日历/outer test 不可见）；T-13 `BacktestFoldEvaluator` 单元（校验/自定义 signal/切片/交易过滤/缓存/pv 索引；monkeypatch 目标 = `core.nested_walk_forward.run_engine_with_trades`；缓存 parsed trade_dates；至多 1 条尾部末日重复快照可接受，非末日额外项/>1 重复/非日期索引拒绝，DV-3；自定义 tradable 透传）；T-14 端到端真实合成 dm 集成（180 日×6 标的、outer 50/20/2/2 得 2 折、inner 20/10/2/2 每外折 1 折、**min_history=5**（warmup=6，inner test idx 22–31 有效）、2 个 Strategy 候选（如全等权 vs 半数标的等权）、JSON allow_nan=False）；T-15 `run_engine_with_trades` 对拍（pv 相等；pv 索引前 `len(dates)` 项一致且尾部至多 1 条末日重复，DV-3；monkeypatch `core.oos._extract_trades` 断言旧 `run_engine` 不调用而 with_trades 调用；wrapper 捕获 `BacktestEngineV2.run` 的 `additional_info["execution_stats"]["total_trades"]` 与 `trades_df` 行数一致；非法 capital 仍 `LifecycleError`）；T-16 gate 与报告联动（默认/自定义 criteria、cross/benchmark 不影响）。
- **B：`tests/test_p064b_release_gate.py`（4 例）**
  - T-17 Criteria/Input 校验与默认值（含 `trades<0`/positive>valid/bool → `NestedWalkForwardError`）；T-18 五项 inclusive 边界 + valid=0 时其余三项给通过值以精确断言 `reasons==("valid_folds","positive_fold_ratio")` + valid>0/positive=0 单 reason；T-19 fail-closed None/NaN/inf/负回撤/超限/`trades=None`/低于 min_trades + passed 等价；T-20 自定义 criteria + `ReleaseDecision.to_dict()` NaN/Inf 归一 None/JSON 安全。

**夹具**：全部使用 `tmp_path` + `tests/_synth_fixture.py` 合成价格/因子（不读仓内 `data/`）；T-14 使用 180 交易日 × 6 标的（`write_price_fixture`/`write_factor`），`min_history=5`，2 个简单等权策略（不依赖零成本/具体收益正负；`run_engine_with_trades` 固定默认成本，仅断言指标有限/交易数非负/聚合有限/robust 公式/JSON 安全）；`universe` 缺失 warning 可忽略/不进入断言。

---

## 6. 回归与门禁

**T-R（既有契约，零改）**：
- `tests/test_p051c_oos.py` 11（L2，含 `run_engine` 旧路径）；
- `tests/test_p051c_lifecycle.py` 29（L3）；
- `tests/test_walk_forward.py` 6（L4）；
- `tests/test_walk_forward_engine.py` 6（L9）；
- `tests/test_validation_declaration.py` 4 + `tests/test_a13_research_watermark.py` 10（L5/L6）；
- `tests/test_p062_search_trial_registration.py` 16（L7）；
- `tests/test_p064a_fixed_n_selection.py` 14 + `tests/test_p064a_negative_control.py` 5（L10）；
- `-k golden` 25（L8）。

**G 门禁**：
- G1 collect：基线 1994 → **2014**（+20）；
- G2 本批两文件：**20 passed**；
- G3 全量：**2013 passed + 1 skipped**；
- G4 mypy CI 全串：**176 files 0**（+1 新 core 模块）；
- G5 black `--check .`（26.5.1）：**380 unchanged**（377 + 3 新 `.py`：1 模块 + 2 测试）；
- G6 lint-imports：**3 kept, 0 broken**；
- G7 `uv lock --check`：exit 0；
- G8 覆盖率：新模块 ≥90%（目标 90%+；全量不重采则披露）；
- G9 golden：**25 passed** 零重录；
- N-1..N-8 机械检查（见 DESIGN §9）。

**TDD 红→绿**：S1 红（2 collection errors / 0 collected / exit 2，预期）→ S3 绿（20 passed）；F5 读数在 CHECKLIST §10 回填。

---

## 7. 低效操作排除表（10 行）

| # | 低效操作 | 排除方案 |
|---|---|---|
| 1 | 每候选 × 每折重复构造引擎/读数据 | `BacktestFoldEvaluator` 每候选缓存一次全样本 `(pv, trades_df, trade_dates, warmup)`，所有折复用切片 |
| 2 | 同一候选同一折被 selected/cross 重复评估 | orchestrator `_eval_cached` 按含 `candidate_id` 的键缓存（inner：`("inner", cid, j, k, ...)`；outer/cross：`("outer", cid, j)`；benchmark：`("outer", benchmark_id, j)`）；同折只调一次 evaluator |
| 3 | 内层/外层日期用 `freq="B"` 重建 O(n) 重建 | `PurgedWalkForwardSplitter` 直接按索引切片输入 `DatetimeIndex`，零重建 |
| 4 | 在循环内反复 `list(split())` 或 `get_n_splits()` | 一次 `list(outer_splitter.split())` / `list(inner.split())` 物化后复用 |
| 5 | 每折复制全量 DataFrame / deepcopy weights | 复用同一 `full` 权重矩阵与 `pv` Series，仅 `iloc` 切片（零拷贝视图） |
| 6 | `compute_metrics` 对同一 pv 段重复计算 | `_interpret` 在每次缓存 `FoldEvaluation` 解释时算一次（同一候选/折只一次） |
| 7 | 交易过滤每折全表 `to_datetime` 反复解析 | `_prepare` 中一次解析并缓存 `pd.DatetimeIndex` `trade_dates`，`__call__` 仅做布尔掩码 |
| 8 | 内层候选评估做 O(outer×inner×candidates) 次引擎回测 | 默认评估器缓存后引擎调用次数 = 候选数（+benchmark），不随折数增长 |
| 9 | 外层窗口排序重复计算/sort 多次 | 一次 `ordered_outer = sorted(list(outer_splitter.split()), key=...)` 存列表，三层循环复用 |
| 10 | 为 gate 重新遍历证据做聚合 | 一次遍历 selected 有效证据计算 aggregate/robust/total_trades/valid/positive；报告只做轻量属性 |

---

## 8. 实施偏差预登记（DV-1..DV-4）

| # | 预测 | 触发 / 处置 |
|---|---|---|
| **DV-1** | S1 红态可能是 2 collection errors 或 1 error + 空收集 | 按实际输出记录，不改预期（同 P-064a DV-1） |
| **DV-2** | T-14 真实集成夹具运行时间/快照数量差异 | 夹具 180 日×6 标的、2 折×1 内折×2 策略；若超时改 120–160 日/5–6 标的并记 DV；不改断言口径 |
| **DV-3** | `run_engine_with_trades` 的 `engine.executor` 属性/交易 df 行为与设计假设偏差 | **Step 9 实测触发（已处置；Step 10 P3-1 收紧）**：真实引擎 `pv` 在末交易日追加一条重复快照（`len(pv.index)=len(dates)+1`，尾部与末日相等），原假设 `list(pv.index)==list(dates)` 不成立；校验改为「单调递增 + 前 `len(dates)` 项逐位等于 `trade_dates` + 尾部至多 1 条且等于末日的重复」；T-13 增尾部重复接受/非末日额外拒绝/>1 重复拒绝/非日期索引拒绝用例、T-15 增索引断言；DESIGN §3.5/§7、IMPL §3.2/§5 已同步。`engine.executor.trade_log.get_trades_df()` 与 8 列空表假设实测成立 |
| **DV-4** | T-20 `ReleaseDecision.to_dict` 对 NaN/Inf 归一细节 | 若实现选择保留原始值会破 `allow_nan=False`；按 DESIGN 归一 None；若发现测试边界差异补 DV |

---

## 9. 范围守卫（N-1..N-8）

与 [DESIGN §9](DESIGN_p064b_nested_walk_forward.md) 逐字一致（Step 9 实测读数回填 [CHECKLIST §10](CHECKLIST_p064b_nested_walk_forward.md)）：

| # | 守卫 | 机械检查 |
|---|---|---|
| **N-1** | 不实现 P-064c（M4 N_eff / M5 MCS·SPA / M6 e-process·online FDR / M8 组织门禁 / PBO·CSCV） | 新源码 grep `\bn_eff\b|\bmcs\b|\bspa\b|e-process|online_fdr|\bpbo\b|\bcscv\b` → 0；`core/trials.py` diff 空 |
| **N-2** | 不改既有核心行为 | `git diff --name-only -- core/walk_forward.py core/walk_forward_engine.py core/lifecycle.py core/validation.py core/trials.py core/engine_v2.py core/lookahead.py core/metrics.py core/strategy.py core/selection.py core/negative_control.py core/trial_ledger.py batch_backtest/` → 空；`core/oos.py` diff 限定 `run_engine_with_trades` + 内部 `_execute_engine(..., include_trades=...)` 委托（旧 API 签名/行为零改） |
| **N-3** | 零新依赖/零网络 | `git diff -- pyproject.toml uv.lock .github/workflows/` 空；新源码 grep `\brequests\b|\bhttpx\b|\bopenai\b|\banthropic\b|urllib\.request` → 0 |
| **N-4** | 不复制 TSP 代码 | 新源码无 TSP 标识/无外部代码粘贴（仅仓内复用 `core.oos`/`metrics`/`strategy`） |
| **N-5** | 声明/水印/P-064a 不夹带修复 | `core/validation.py` 零 diff；`core/selection.py` 零 diff；`O-P064a-3`/`O-4..O-6` 未修（仅文档引用） |
| **N-6** | 改动面限定 | `git status --porcelain` 仅 `core/nested_walk_forward.py`、`core/oos.py`、两份新测试、文档（IMPL/CHECKLIST/CHANGELOG/CODE_WIKI/PROGRESS） |
| **N-7** | 旧契约/测试零改 | L1-L10 全部既有测试文件零 diff；`-k golden` 25 零重录 |
| **N-8** | 禁止空壳/占位实现 | 新模块无 `pass` 占位/TODO 主路径；所有公开函数有真实逻辑（Test 覆盖） |

---

## 10. 版本核验表（基线 `eefb781`，2026-12-16 实测）

| 组件 | 实测值 | 说明 / 命令 |
|---|---|---|
| 基线提交 | `eefb781`（feat(p064a) 后干净树） | `git rev-parse --short HEAD` |
| Python | 3.12.11 | `.venv\Scripts\python.exe --version` |
| numpy / pandas / scipy | 2.4.6 / 3.0.3 / 1.17.1 | `.venv\Scripts\python.exe -c "import numpy, pandas, scipy; ..."` |
| pytest / mypy | 9.0.3 / 2.4.1 | `.venv\Scripts\python.exe -m pytest --version` / `-m mypy --version` |
| black | 26.5.1（uv tool 环境 CPython 3.13.5） | `uv tool run --from black==26.5.1 black --version`（锁定命令，不升级） |
| uv | 0.11.14 | `uv --version` |
| 既有基线读数 | collect **1994** / 全量 **1993 passed + 1 skipped** / mypy **175 files 0** / black **377 unchanged** / lint **3 kept** / `uv lock --check` exit 0 / golden **25** | 见 CHECKLIST §10 Step 9 回填 |

- 版本锁定口径：`.venv`（Python 3.12.11）执行测试/mypy/lint；black 经 `uv tool run --from black==26.5.1` 锁定；本批零新依赖（N-3）。
- Step 9 实测时若上述任一版本发生变化，先在 [CHECKLIST §10](CHECKLIST_p064b_nested_walk_forward.md) 记 DV 偏差再继续。

---

## 11. 外部复用与上游锚点（v1.8.0 §11）

- **外部方案扫描**：本批无新增外部库/外部源码复用；方法学来源 [RESEARCH_p064b §4](RESEARCH_p064b_nested_walk_forward.md)（S1-S4/S11-S15）仅作理论/规范依据；**TSP 代码零复制**（Tivelo PolyForm Noncommercial 1.0.0 红线）。
- **源码级锚点**：仓内复用 `core/oos.py:82-119`（`run_engine` 配置/临时目录/校验）、`core/oos.py:122-126`（`_segment` 口径）、`core/oos.py:156-163`（`_chain_segments` 口径）、`core/strategy.py:278-331`（`views_from_data`）、`core/metrics.py:57-105`（`compute_metrics`）、`core/execution.py:83-103`（`get_trades_df`）。全部由本仓 `eefb781` 读码确认，不引入外部代码。
- **复用决策**：内部复用（非 Adopt/Adapter/Fork/Build）；外部复用 N/A。
- **集成与回退**：`core/oos.py` 仅加法；回退 = 删除 `run_engine_with_trades`/恢复原 `run_engine` 函数体；新模块独立文件可整体删除，零迁移。
- **验证锚点**：T-1..T-20 + 既有 L1-L10 回归；`core/oos.py` 旧路径由 `tests/test_p051c_oos.py` 11 例 + T-15 对拍。

---

## 12. Step 6 实施复审记录（2026-12-16 执行）

> **复审形态**：独立只读 general-purpose 子代理（同会话同基座非异构，如实披露）；未读作者探针 `%TEMP%\p064b_step1/2/4`，自写探针仅落 `%TEMP%\p064b_step6\`；仓内零修改。
> **首轮结论**：**FAIL（1 P1 / 9 P2 / P3）** → 全部落回后复验。

### 12.1 P1 落回（1/1）

| # | 发现 | 落回（§3.2 orchestrator 伪码 + §5 T-8） |
|---|---|---|
| **P1-1** | `_eval_cached` 缓存键缺 `candidate_id`：不同候选在同一 inner/outer 折共享缓存 → 返回错误候选的评估结果（`("inner", j, k, ...)` / `("outer", j)`） | inner 键改 `("inner", cid, j, k, str(iw.test_start), str(iw.test_end))`；outer/cross 改 `("outer", cid, j)`；benchmark 改 `("outer", benchmark_id, j)`；T-8 断言不同候选/内外层键隔离 |

### 12.2 P2 落回（9/9）

| # | 发现 | 落回 |
|---|---|---|
| **P2-1** | `FoldEvidence.__post_init__` 在 frozen dataclass 上普通赋值 `kind` 抛 `FrozenInstanceError` | §3.2 改用 `object.__setattr__(self, "kind", EvidenceKind(self.kind))`，`(ValueError, TypeError)` 包装为 `NestedWalkForwardError` |
| **P2-2** | `FoldEvaluation` 缺 `__post_init__` 校验规格 | §3.2 补齐：`pv` None/Series、`trades` None/非负 int 非 bool、`skipped_reason` str |
| **P2-3** | 稳健分权重/values 校验散落、未定义公共 `_validate_weights`、values 未拒绝 bool/NaN/Inf | §3.2 定义 `_validate_weights`（长度 2、非 bool 数值、有限、非负、和≈1 容差 1e-9）供 `robust_score` 与 `NestedReport` 共用；values 元素非 bool 数值且有限否则 `NestedWalkForwardError` |
| **P2-4** | `_aggregate_from_pvs` 非有限未处置；`NestedReport.evaluate_release_gate` 缺方法体 | §3.2 明确 aggregate 非有限抛 `NestedWalkForwardError`（fail loud）；补 `evaluate_release_gate` 方法体（`ReleaseGateInput(valid_folds, positive_folds, agg.sharpe_ratio, agg.max_drawdown, total_trades)`） |
| **P2-5** | 类型收窄/标注不完整（`_interpret`、`_extract_trades`、`sum(int(t) ...)`、`best_score=-math.inf`、未用 import/常量） | §3.1 `_extract_trades` 用 `getattr` + `Any` + `isinstance` 校验；§3.2 `_interpret` 返回标注明确、`assert m is not None`/`assert ev.pv is not None`、`int(t)` 过滤、`best_score = -math.inf`（strict `>` 平分保留声明顺序）；移除未用 `_EVIDENCE_KEYS` 与 `json` import（仅测试用 `json.dumps`） |
| **P2-6** | 默认评估器边界：`pv.index` 单调未校验、`__call__` 应先 `_prepare`、T-13 patch 目标、空表/缺 `date` 列顺序、每折重复 `to_datetime` | §3.2 BacktestFoldEvaluator：`pv.index == list(dates)` 且 `is_monotonic_increasing` 否则错；`__call__` 先 `_prepare`；空 `trades_df` → 空 `DatetimeIndex`（无需 date 列），非空缺 date 列 → `NestedWalkForwardError`；`_prepare` 一次解析并缓存 `trade_dates`；T-13 patch 目标 = `core.nested_walk_forward.run_engine_with_trades` |
| **P2-7** | T-14 集成夹具参数不明确/依赖零成本假设 | §5 T-14 固定 180 日 × 6 标的、outer `50/20/2/2`（2 折）、inner `20/10/2/2`（每外折 1 折）、**`min_history=5`**（warmup=6，inner test idx 22–31 有效）、2 个简单等权策略；去除「成本全 0」类断言（`run_engine_with_trades` 固定默认 `CostConfig`） |
| **P2-8** | T-15/T-18/T-19 断言口径不精确 | T-15：monkeypatch `core.oos._extract_trades` 断言旧 `run_engine` 不调用/with_trades 调用，wrapper 捕获 `BacktestEngineV2.run` 的 `additional_info["execution_stats"]["total_trades"]` 与 `trades_df` 行数一致，非法 capital 仍 `LifecycleError`；T-18：valid=0 夹具其余三项给通过值以精确断言 `reasons == ("valid_folds","positive_fold_ratio")`；T-19：负 trades 归 T-17 构造校验，fail-closed 只测 None/NaN/Inf/低于阈值 |
| **P2-9** | 文档收口：§9 仍为压缩摘要、缺版本核验表、编号 §10/§11 错位、Step 6 记录占位 | §9 替换为 DESIGN §9 完整 N-1..N-8 表（含机械检查）；新增 §10 版本核验表（基线 `eefb781` + 工具实测版本）；外部复用改 §11；Step 6 记录改 §12 并回填本记录 |

### 12.3 P3 落回

- 低效表 #2 缓存键含 `candidate_id` 同步更新；#7 交易日期一次解析缓存；#9 `ordered_outer` 一次物化复用；
- `FoldEvidence.to_dict()` metrics 有限性校验（非有限 → `NestedWalkForwardError`）与 `FoldSkip.to_dict()` 键（`fold_index`/`reason`）写入 §3.2；
- 文档编号/交叉引用统一（§9 范围守卫 / §10 版本核验 / §11 外部复用 / §12 Step 6 记录）。

### 12.4 复验判定（第 2 轮）

- **复验结论**：P1-1 / P2-1..P2-9 全部确认落回且自洽；无残留 P1 / P2；仅余 3 项 P3 小残留 + 3 项对齐注记，已即时修齐：
  - P3-1 DESIGN §7 T-19「trades=负」与 §3.4/T-17 矛盾 → DESIGN T-19 改「`trades=None/低于`」、T-17 显式列 `trades<0`、T-18 明确其余三项给通过值（与 IMPL §5 一致）；
  - P3-2 IMPL §7 低效表 #1 缓存元组残留旧写法 → 改 `(pv, trades_df, trade_dates, warmup)`；
  - P3-3 IMPL `skipped_tail_count` 0 窗分支措辞歧义 → 改「无窗口直接返回 `len(dates)`（空日历 0）；有窗口返回 `len(dates) - 1 - last_idx`」；
  - 注记对齐：DESIGN T-6 `fold_skip` 转换 → `skipped_folds` 派生（`FoldSkip` 映射）；IMPL `SKIPPED_REASONS` 注明为 D-12 约定词表（供文档/测试引用，不做强校验）；DESIGN §3.6 `_execute_engine` 签名与 IMPL §3.1 关键字参数一致。
- **判定**：**PASS**（0 P1 / 0 P2；P3 全落回）→ 放行 **Step 7**（[CHECKLIST_p064b](CHECKLIST_p064b_nested_walk_forward.md)）。
