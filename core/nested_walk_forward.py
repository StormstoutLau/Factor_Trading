"""嵌套 walk-forward 增量（P-064b；DESIGN_p064b D-1..D-14）。

提供：
- ``PurgedWalkForwardSplitter`` / ``PurgedWalkForwardWindow``：rolling-only、真实交易日历
  切片、train→test ``purge_gap``、test→下折 train ``embargo``、折间无重叠、尾部显式状态；
- ``EvidenceKind`` / ``FoldEvidence`` / ``FoldSkip`` / ``robust_score`` / ``NestedReport``：
  ``selected`` / ``cross`` / ``benchmark`` 三类证据行、稳健分 ``0.6×median + 0.4×worst``、
  缺失保持 ``None``（不伪造 0）；
- ``run_nested_walk_forward``：inner 选择 → outer 仅评估胜出者一次；cross 补评其他折
  胜出候选；benchmark 独立评估；跳过原因显式记录；
- ``BacktestFoldEvaluator``：复用 ``BacktestAdapter`` + ``core.oos.run_engine_with_trades``
  的默认候选评估器；
- ``ReleaseGateInput`` / ``ReleaseGateCriteria`` / ``ReleaseDecision`` /
  ``evaluate_release_gate``：五项发布门槛（纯函数，参数化默认）。

边界披露（O-1）：默认评估器复用每候选一次全样本因果回测再按窗切片（与
``core.oos.evaluate_strategy`` 同口径；``Strategy`` 协议无 ``fit``，不重训、不逐折独立
资金）。需要严格物理隔离/逐折重训的调用方应传入自定义 ``evaluate``。
"""

from __future__ import annotations

import math
import statistics
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import asdict, dataclass
from enum import Enum
from typing import TYPE_CHECKING, Any, Optional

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


def _require_int(name: str, value: Any, min_value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise NestedWalkForwardError(f"{name} 必须为 int（非 bool）: {value!r}")
    if value < min_value:
        raise NestedWalkForwardError(f"{name} 必须 >= {min_value}: {value!r}")
    return int(value)


def _validate_weights(weights: Iterable[float]) -> tuple[float, float]:
    """校验稳健分权重：长度 2、非 bool 数值、有限、非负、和≈1；失败抛错。"""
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
    return str(pd.Timestamp(ts).strftime("%Y-%m-%d"))


@dataclass(frozen=True)
class PurgedWalkForwardWindow:
    """单个 walk-forward 窗口（train/test 日期为输入日历的真实切片）。"""

    window_index: int
    train_start: pd.Timestamp
    train_end: pd.Timestamp
    test_start: pd.Timestamp
    test_end: pd.Timestamp
    train_dates: pd.DatetimeIndex
    test_dates: pd.DatetimeIndex


class PurgedWalkForwardSplitter:
    """rolling-only purged/embargo 切分器（P-064b；与旧 ``WalkForwardSplitter`` 解耦）。"""

    def __init__(
        self,
        dates: pd.DatetimeIndex,
        train_size: int = 252,
        test_size: int = 63,
        purge_gap: int = 5,
        embargo: int = 5,
        step_size: Optional[int] = None,
        method: str = "rolling",
    ) -> None:
        index = pd.DatetimeIndex(dates)
        if len(index) > 0 and (not index.is_monotonic_increasing or index.has_duplicates):
            raise NestedWalkForwardError("dates 必须单调递增且无重复")
        if method != "rolling":
            raise NestedWalkForwardError("P-064b 新 splitter 仅支持 rolling")
        self._dates = index
        self._train_size = _require_int("train_size", train_size, 1)
        self._test_size = _require_int("test_size", test_size, 1)
        self._purge_gap = _require_int("purge_gap", purge_gap, 0)
        self._embargo = _require_int("embargo", embargo, 0)
        min_step = self._train_size + self._purge_gap + self._test_size + self._embargo
        if step_size is None:
            self._step = min_step
        else:
            step = _require_int("step_size", step_size, 1)
            if step < min_step:
                raise NestedWalkForwardError(
                    "step_size 导致折间重叠：需 >= train_size+purge_gap+test_size+embargo"
                )
            self._step = step
        windows, last_test_end_idx = self._build_windows()
        self._windows = windows
        self._last_test_end_idx = last_test_end_idx

    def _build_windows(
        self,
    ) -> tuple[tuple[PurgedWalkForwardWindow, ...], Optional[int]]:
        dates = self._dates
        n = len(dates)
        windows: list[PurgedWalkForwardWindow] = []
        current = 0
        index = 0
        last_test_end_idx: Optional[int] = None
        while True:
            train_start_idx = current
            train_end_idx = train_start_idx + self._train_size - 1
            test_start_idx = train_end_idx + 1 + self._purge_gap
            test_end_idx = test_start_idx + self._test_size - 1
            if test_end_idx >= n:
                break
            windows.append(
                PurgedWalkForwardWindow(
                    window_index=index,
                    train_start=pd.Timestamp(dates[train_start_idx]),
                    train_end=pd.Timestamp(dates[train_end_idx]),
                    test_start=pd.Timestamp(dates[test_start_idx]),
                    test_end=pd.Timestamp(dates[test_end_idx]),
                    train_dates=dates[train_start_idx : train_end_idx + 1],
                    test_dates=dates[test_start_idx : test_end_idx + 1],
                )
            )
            last_test_end_idx = test_end_idx
            index += 1
            current += self._step
        return tuple(windows), last_test_end_idx

    def split(self) -> Iterator[PurgedWalkForwardWindow]:
        return iter(self._windows)

    def get_n_splits(self) -> int:
        return len(self._windows)

    def get_window(self, index: int) -> PurgedWalkForwardWindow:
        if index < 0 or index >= len(self._windows):
            raise IndexError(f"window index out of range: {index}")
        return self._windows[index]

    @property
    def skipped_tail_count(self) -> int:
        """最后一窗 ``test_end`` 之后未使用的日历点数（0 窗时为 ``len(dates)``）。"""
        n = len(self._dates)
        if n == 0 or self._last_test_end_idx is None:
            return n
        return n - 1 - self._last_test_end_idx

    @property
    def tail_skip_reason(self) -> str:
        n = len(self._dates)
        if n == 0:
            return ""
        if not self._windows:
            return "insufficient_dates"
        return "tail_too_short" if self.skipped_tail_count > 0 else ""


class EvidenceKind(str, Enum):
    """证据类别：本折胜出 / 其他折胜出候选补评 / 独立对照。"""

    SELECTED = "selected"
    CROSS = "cross"
    BENCHMARK = "benchmark"


@dataclass(frozen=True)
class FoldEvidence:
    """逐折证据行；``metrics is None`` ⇔ ``skipped_reason`` 非空且 ``trades is None``。"""

    kind: EvidenceKind
    fold_index: int
    candidate_id: str
    metrics: Optional[MetricsResult] = None
    trades: Optional[int] = None
    skipped_reason: str = ""
    test_start: str = ""
    test_end: str = ""

    def __post_init__(self) -> None:
        try:
            normalized_kind = EvidenceKind(self.kind)
        except (ValueError, TypeError) as exc:
            raise NestedWalkForwardError(f"非法 EvidenceKind: {self.kind!r}") from exc
        object.__setattr__(self, "kind", normalized_kind)
        if (
            isinstance(self.fold_index, bool)
            or not isinstance(self.fold_index, int)
            or self.fold_index < 0
        ):
            raise NestedWalkForwardError("fold_index 必须为非负 int")
        if not isinstance(self.candidate_id, str):
            raise NestedWalkForwardError("candidate_id 必须为 str")
        if self.metrics is not None and not isinstance(self.metrics, MetricsResult):
            raise NestedWalkForwardError("metrics 必须为 MetricsResult 或 None")
        if self.trades is not None and (
            isinstance(self.trades, bool) or not isinstance(self.trades, int) or self.trades < 0
        ):
            raise NestedWalkForwardError("trades 必须为非负 int 或 None")
        if not isinstance(self.skipped_reason, str):
            raise NestedWalkForwardError("skipped_reason 必须为 str")
        if not isinstance(self.test_start, str) or not isinstance(self.test_end, str):
            raise NestedWalkForwardError("test_start/test_end 必须为 str")
        if (self.metrics is None) != (self.skipped_reason != ""):
            raise NestedWalkForwardError("metrics 与 skipped_reason 必须且只能有一个提供")
        if self.metrics is None:
            if self.trades is not None:
                raise NestedWalkForwardError("跳过证据的 trades 必须为 None")
        elif not self.candidate_id:
            raise NestedWalkForwardError("有效证据的 candidate_id 必须非空")

    def to_dict(self) -> dict[str, Any]:
        metrics_dict: Optional[dict[str, Any]]
        if self.metrics is None:
            metrics_dict = None
        else:
            if not _metrics_finite(self.metrics):
                raise NestedWalkForwardError("metrics 含非有限值，无法序列化")
            metrics_dict = asdict(self.metrics)
        return {
            "kind": self.kind.value,
            "fold_index": self.fold_index,
            "candidate_id": self.candidate_id,
            "metrics": metrics_dict,
            "trades": self.trades,
            "skipped_reason": self.skipped_reason,
            "test_start": self.test_start,
            "test_end": self.test_end,
        }


@dataclass(frozen=True)
class FoldSkip:
    """折级/全局跳过记录（派生自 selected 跳过行或 orchestrator global_skips）。"""

    fold_index: Optional[int]
    reason: str

    def __post_init__(self) -> None:
        if self.fold_index is not None and (
            isinstance(self.fold_index, bool)
            or not isinstance(self.fold_index, int)
            or self.fold_index < 0
        ):
            raise NestedWalkForwardError("fold_index 必须为非负 int 或 None")
        if not isinstance(self.reason, str) or not self.reason:
            raise NestedWalkForwardError("reason 必须为非空 str")

    def to_dict(self) -> dict[str, Any]:
        return {"fold_index": self.fold_index, "reason": self.reason}


def robust_score(
    values: Iterable[float], *, weights: tuple[float, float] = DEFAULT_ROBUST_WEIGHTS
) -> Optional[float]:
    """稳健分：``w_median × median(values) + w_worst × min(values)``；空 → None。"""
    w_median, w_worst = _validate_weights(weights)
    try:
        iterator = iter(values)
    except TypeError as exc:
        raise NestedWalkForwardError("values 必须为有限数值可迭代对象") from exc
    vals: list[float] = []
    for item in iterator:
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            raise NestedWalkForwardError(f"values 必须为有限数值: {item!r}")
        value = float(item)
        if not math.isfinite(value):
            raise NestedWalkForwardError(f"values 必须为有限数值: {item!r}")
        vals.append(value)
    if not vals:
        return None
    median = float(statistics.median(vals))
    worst = min(vals)
    return float(w_median * median + w_worst * worst)


@dataclass(frozen=True)
class ReleaseGateInput:
    """五项发布门槛输入（越界构造错；NaN/Inf 留给 gate fail-closed）。"""

    valid_folds: int
    positive_folds: int
    oos_sharpe: Optional[float] = None
    oos_max_drawdown: Optional[float] = None
    trades: Optional[int] = None

    def __post_init__(self) -> None:
        if (
            isinstance(self.valid_folds, bool)
            or not isinstance(self.valid_folds, int)
            or self.valid_folds < 0
        ):
            raise NestedWalkForwardError("valid_folds 必须为非负 int")
        if (
            isinstance(self.positive_folds, bool)
            or not isinstance(self.positive_folds, int)
            or self.positive_folds < 0
        ):
            raise NestedWalkForwardError("positive_folds 必须为非负 int")
        if self.positive_folds > self.valid_folds:
            raise NestedWalkForwardError("positive_folds 不得大于 valid_folds")
        for name in ("oos_sharpe", "oos_max_drawdown"):
            value = getattr(self, name)
            if value is not None and (
                isinstance(value, bool) or not isinstance(value, (int, float))
            ):
                raise NestedWalkForwardError(f"{name} 必须为数值或 None")
        if self.trades is not None and (
            isinstance(self.trades, bool) or not isinstance(self.trades, int) or self.trades < 0
        ):
            raise NestedWalkForwardError("trades 必须为非负 int 或 None")


@dataclass(frozen=True)
class ReleaseGateCriteria:
    """五项发布门槛阈值（参数化默认，源自 T3 参考 + 仓内裁决 D-11）。"""

    min_valid_folds: int = 2
    min_positive_fold_ratio: float = 2 / 3
    min_oos_sharpe: float = 0.5
    max_oos_max_drawdown: float = 0.25
    min_trades: int = 60

    def __post_init__(self) -> None:
        if (
            isinstance(self.min_valid_folds, bool)
            or not isinstance(self.min_valid_folds, int)
            or self.min_valid_folds < 1
        ):
            raise NestedWalkForwardError("min_valid_folds 必须为正 int")
        if isinstance(self.min_positive_fold_ratio, bool) or not isinstance(
            self.min_positive_fold_ratio, (int, float)
        ):
            raise NestedWalkForwardError("min_positive_fold_ratio 必须为有限数值")
        ratio = float(self.min_positive_fold_ratio)
        if not math.isfinite(ratio) or ratio < 0.0 or ratio > 1.0:
            raise NestedWalkForwardError("min_positive_fold_ratio 必须在 [0, 1]")
        if (
            isinstance(self.min_oos_sharpe, bool)
            or not isinstance(self.min_oos_sharpe, (int, float))
            or not math.isfinite(float(self.min_oos_sharpe))
        ):
            raise NestedWalkForwardError("min_oos_sharpe 必须为有限数值")
        if isinstance(self.max_oos_max_drawdown, bool) or not isinstance(
            self.max_oos_max_drawdown, (int, float)
        ):
            raise NestedWalkForwardError("max_oos_max_drawdown 必须为有限数值")
        drawdown = float(self.max_oos_max_drawdown)
        if not math.isfinite(drawdown) or drawdown < 0.0 or drawdown > 1.0:
            raise NestedWalkForwardError("max_oos_max_drawdown 必须在 [0, 1]")
        if (
            isinstance(self.min_trades, bool)
            or not isinstance(self.min_trades, int)
            or self.min_trades < 0
        ):
            raise NestedWalkForwardError("min_trades 必须为非负 int")


def _finite_or_none(value: Optional[float]) -> Optional[float]:
    if value is None:
        return None
    out = float(value)
    return out if math.isfinite(out) else None


@dataclass(frozen=True)
class ReleaseDecision:
    """发布门槛判定结果；``to_dict`` 非有限 float 归一 ``None``（JSON 安全）。"""

    passed: bool
    reasons: tuple[str, ...]
    valid_folds: int
    positive_folds: int
    positive_fold_ratio: Optional[float]
    oos_sharpe: Optional[float]
    oos_max_drawdown: Optional[float]
    trades: Optional[int]

    def __post_init__(self) -> None:
        if not isinstance(self.passed, bool):
            raise NestedWalkForwardError("passed 必须为 bool")
        if not isinstance(self.reasons, tuple) or not all(
            isinstance(reason, str) for reason in self.reasons
        ):
            raise NestedWalkForwardError("reasons 必须为 str 元组")
        if (
            isinstance(self.valid_folds, bool)
            or not isinstance(self.valid_folds, int)
            or self.valid_folds < 0
        ):
            raise NestedWalkForwardError("valid_folds 必须为非负 int")
        if (
            isinstance(self.positive_folds, bool)
            or not isinstance(self.positive_folds, int)
            or self.positive_folds < 0
            or self.positive_folds > self.valid_folds
        ):
            raise NestedWalkForwardError("positive_folds 必须为不超过 valid_folds 的非负 int")
        for name in ("positive_fold_ratio", "oos_sharpe", "oos_max_drawdown"):
            value = getattr(self, name)
            if value is not None and (
                isinstance(value, bool) or not isinstance(value, (int, float))
            ):
                raise NestedWalkForwardError(f"{name} 必须为数值或 None")
        if self.trades is not None and (
            isinstance(self.trades, bool) or not isinstance(self.trades, int) or self.trades < 0
        ):
            raise NestedWalkForwardError("trades 必须为非负 int 或 None")

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": bool(self.passed),
            "reasons": list(self.reasons),
            "valid_folds": self.valid_folds,
            "positive_folds": self.positive_folds,
            "positive_fold_ratio": _finite_or_none(self.positive_fold_ratio),
            "oos_sharpe": _finite_or_none(self.oos_sharpe),
            "oos_max_drawdown": _finite_or_none(self.oos_max_drawdown),
            "trades": self.trades,
        }


def evaluate_release_gate(
    data: ReleaseGateInput, criteria: Optional[ReleaseGateCriteria] = None
) -> ReleaseDecision:
    """五项发布门槛（>=\\<= 含等号；缺失/NaN/Inf fail-closed；reason 固定顺序）。"""
    if not isinstance(data, ReleaseGateInput):
        raise NestedWalkForwardError("data 必须为 ReleaseGateInput")
    effective = ReleaseGateCriteria() if criteria is None else criteria
    if not isinstance(effective, ReleaseGateCriteria):
        raise NestedWalkForwardError("criteria 必须为 ReleaseGateCriteria 或 None")
    valid = data.valid_folds
    positive = data.positive_folds
    ratio: Optional[float] = (positive / valid) if valid > 0 else None
    reasons: list[str] = []
    if valid < effective.min_valid_folds:
        reasons.append("valid_folds")
    if ratio is None or ratio < float(effective.min_positive_fold_ratio):
        reasons.append("positive_fold_ratio")
    sharpe = data.oos_sharpe
    if sharpe is None:
        reasons.append("oos_sharpe")
    else:
        sharpe_value = float(sharpe)
        if not math.isfinite(sharpe_value) or sharpe_value < float(effective.min_oos_sharpe):
            reasons.append("oos_sharpe")
    drawdown = data.oos_max_drawdown
    if drawdown is None:
        reasons.append("oos_max_drawdown")
    else:
        drawdown_value = float(drawdown)
        if (
            not math.isfinite(drawdown_value)
            or drawdown_value < 0.0
            or drawdown_value > float(effective.max_oos_max_drawdown)
        ):
            reasons.append("oos_max_drawdown")
    trades = data.trades
    if trades is None or trades < effective.min_trades:
        reasons.append("trades")
    return ReleaseDecision(
        passed=not reasons,
        reasons=tuple(reasons),
        valid_folds=valid,
        positive_folds=positive,
        positive_fold_ratio=ratio,
        oos_sharpe=(float(sharpe) if sharpe is not None else None),
        oos_max_drawdown=(float(drawdown) if drawdown is not None else None),
        trades=trades,
    )


@dataclass(frozen=True)
class NestedReport:
    """嵌套 walk-forward 唯一聚合输出（证据事实源 + orchestrator 快照字段）。"""

    evidences: tuple[FoldEvidence, ...]
    aggregate: Optional[MetricsResult]
    robust_score: Optional[float]
    robust_weights: tuple[float, float]
    total_trades: Optional[int]
    global_skips: tuple[FoldSkip, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.evidences, tuple) or not all(
            isinstance(item, FoldEvidence) for item in self.evidences
        ):
            raise NestedWalkForwardError("evidences 必须为 FoldEvidence 元组")
        if self.aggregate is not None and not isinstance(self.aggregate, MetricsResult):
            raise NestedWalkForwardError("aggregate 必须为 MetricsResult 或 None")
        if self.robust_score is not None:
            if isinstance(self.robust_score, bool) or not isinstance(
                self.robust_score, (int, float)
            ):
                raise NestedWalkForwardError("robust_score 必须为有限数值或 None")
            if not math.isfinite(float(self.robust_score)):
                raise NestedWalkForwardError("robust_score 必须为有限数值或 None")
        object.__setattr__(self, "robust_weights", _validate_weights(self.robust_weights))
        if self.total_trades is not None and (
            isinstance(self.total_trades, bool)
            or not isinstance(self.total_trades, int)
            or self.total_trades < 0
        ):
            raise NestedWalkForwardError("total_trades 必须为非负 int 或 None")
        if not isinstance(self.global_skips, tuple) or not all(
            isinstance(item, FoldSkip) for item in self.global_skips
        ):
            raise NestedWalkForwardError("global_skips 必须为 FoldSkip 元组")

    @property
    def selected_evidences(self) -> tuple[FoldEvidence, ...]:
        return tuple(
            sorted(
                (item for item in self.evidences if item.kind is EvidenceKind.SELECTED),
                key=lambda item: item.fold_index,
            )
        )

    @property
    def valid_folds(self) -> int:
        return sum(1 for item in self.selected_evidences if item.metrics is not None)

    @property
    def positive_folds(self) -> int:
        return sum(
            1
            for item in self.selected_evidences
            if item.metrics is not None and item.metrics.total_return > 0
        )

    @property
    def positive_fold_ratio(self) -> Optional[float]:
        valid = self.valid_folds
        if valid == 0:
            return None
        return self.positive_folds / valid

    @property
    def skipped_folds(self) -> tuple[FoldSkip, ...]:
        derived = tuple(
            FoldSkip(item.fold_index, item.skipped_reason)
            for item in self.selected_evidences
            if item.metrics is None
        )
        return derived + self.global_skips

    def evaluate_release_gate(
        self, criteria: Optional[ReleaseGateCriteria] = None
    ) -> ReleaseDecision:
        aggregate = self.aggregate
        return evaluate_release_gate(
            ReleaseGateInput(
                valid_folds=self.valid_folds,
                positive_folds=self.positive_folds,
                oos_sharpe=(float(aggregate.sharpe_ratio) if aggregate is not None else None),
                oos_max_drawdown=(float(aggregate.max_drawdown) if aggregate is not None else None),
                trades=self.total_trades,
            ),
            criteria,
        )

    def to_dict(self) -> dict[str, Any]:
        aggregate_dict: Optional[dict[str, Any]]
        if self.aggregate is None:
            aggregate_dict = None
        else:
            if not _metrics_finite(self.aggregate):
                raise NestedWalkForwardError("aggregate 含非有限值，无法序列化")
            aggregate_dict = asdict(self.aggregate)
        robust_value: Optional[float] = None
        if self.robust_score is not None:
            robust_value = float(self.robust_score)
            if not math.isfinite(robust_value):
                raise NestedWalkForwardError("robust_score 非有限，无法序列化")
        return {
            "evidences": [item.to_dict() for item in self.evidences],
            "aggregate": aggregate_dict,
            "robust_score": robust_value,
            "robust_weights": [
                float(self.robust_weights[0]),
                float(self.robust_weights[1]),
            ],
            "total_trades": self.total_trades,
            "valid_folds": self.valid_folds,
            "positive_folds": self.positive_folds,
            "positive_fold_ratio": self.positive_fold_ratio,
            "skipped_folds": [item.to_dict() for item in self.skipped_folds],
        }


@dataclass(frozen=True)
class FoldEvaluation:
    """evaluator 对单候选单窗的返回（pv 为已切片的组合价值段）。"""

    pv: Optional[pd.Series] = None
    trades: Optional[int] = None
    skipped_reason: str = ""

    def __post_init__(self) -> None:
        if self.pv is not None and not isinstance(self.pv, pd.Series):
            raise NestedWalkForwardError("FoldEvaluation.pv 必须为 pd.Series 或 None")
        if self.trades is not None and (
            isinstance(self.trades, bool) or not isinstance(self.trades, int) or self.trades < 0
        ):
            raise NestedWalkForwardError("FoldEvaluation.trades 必须为非负 int 或 None")
        if not isinstance(self.skipped_reason, str):
            raise NestedWalkForwardError("FoldEvaluation.skipped_reason 必须为 str")


def _validate_candidate_inputs(
    candidates: Sequence[str],
    benchmark_id: Optional[str],
    selector: str,
    outer_splitter: PurgedWalkForwardSplitter,
    inner_splitter_factory: Callable[[pd.DatetimeIndex], PurgedWalkForwardSplitter],
    evaluate: Callable[[str, PurgedWalkForwardWindow], FoldEvaluation],
) -> tuple[str, ...]:
    if isinstance(candidates, (str, bytes)) or not isinstance(candidates, Sequence):
        raise NestedWalkForwardError("candidates 必须为非空字符串序列")
    cand_list = tuple(candidates)
    if not cand_list:
        raise NestedWalkForwardError("candidates 不能为空")
    seen: set[str] = set()
    for cid in cand_list:
        if not isinstance(cid, str) or not cid:
            raise NestedWalkForwardError("candidates 每项必须为非空 str")
        if cid in seen:
            raise NestedWalkForwardError(f"candidates 含重复候选: {cid!r}")
        seen.add(cid)
    if benchmark_id is not None:
        if not isinstance(benchmark_id, str) or not benchmark_id:
            raise NestedWalkForwardError("benchmark_id 必须为非空 str 或 None")
        if benchmark_id in seen:
            raise NestedWalkForwardError("benchmark_id 不得与候选重复")
    if selector not in ("sharpe_ratio", "total_return"):
        raise NestedWalkForwardError("selector 仅支持 sharpe_ratio / total_return")
    if not isinstance(outer_splitter, PurgedWalkForwardSplitter):
        raise NestedWalkForwardError("outer_splitter 必须为 PurgedWalkForwardSplitter")
    if not callable(inner_splitter_factory):
        raise NestedWalkForwardError("inner_splitter_factory 必须可调用")
    if not callable(evaluate):
        raise NestedWalkForwardError("evaluate 必须可调用")
    return cand_list


def _interpret(ev: FoldEvaluation) -> tuple[Optional[MetricsResult], Optional[int], str]:
    """解释 FoldEvaluation → (metrics, trades, skipped_reason)；无效指标 fail-closed。"""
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


def _selected_skip(fold_index: int, reason: str, window: PurgedWalkForwardWindow) -> FoldEvidence:
    return FoldEvidence(
        EvidenceKind.SELECTED,
        fold_index,
        "",
        None,
        None,
        reason,
        _iso(window.test_start),
        _iso(window.test_end),
    )


def _aggregate_from_pvs(pvs: Sequence[pd.Series]) -> Optional[MetricsResult]:
    """按 fold 升序把各段首归一后连乘（锚点 1.0，跳过各段首点），再算指标。"""
    chained: list[float] = [1.0]
    for seg in pvs:
        norm = seg.to_numpy(dtype=float) / float(seg.iloc[0])
        base = chained[-1]
        chained.extend(float(base * value) for value in norm[1:])
    if len(chained) < 2:
        return None
    metrics = compute_metrics(np.asarray(chained))
    if not _metrics_finite(metrics):
        raise NestedWalkForwardError("aggregate 指标非有限")
    return metrics


def run_nested_walk_forward(
    candidates: Sequence[str],
    *,
    outer_splitter: PurgedWalkForwardSplitter,
    inner_splitter_factory: Callable[[pd.DatetimeIndex], PurgedWalkForwardSplitter],
    evaluate: Callable[[str, PurgedWalkForwardWindow], FoldEvaluation],
    benchmark_id: Optional[str] = None,
    selector: str = "sharpe_ratio",
    robust_weights: tuple[float, float] = DEFAULT_ROBUST_WEIGHTS,
) -> NestedReport:
    """嵌套 walk-forward 编排（inner 选择 → outer 一次 → cross / benchmark / 跳过）。"""
    cand_list = _validate_candidate_inputs(
        candidates,
        benchmark_id,
        selector,
        outer_splitter,
        inner_splitter_factory,
        evaluate,
    )
    weights = _validate_weights(robust_weights)
    ordered_outer = sorted(list(outer_splitter.split()), key=lambda window: window.window_index)
    if not ordered_outer:
        return NestedReport(
            (),
            None,
            None,
            weights,
            None,
            global_skips=(FoldSkip(None, "insufficient_outer_windows"),),
        )

    cache: dict[tuple[Any, ...], FoldEvaluation] = {}

    def _eval_cached(
        cid: str, key: tuple[Any, ...], window: PurgedWalkForwardWindow
    ) -> FoldEvaluation:
        if key not in cache:
            result = evaluate(cid, window)
            if not isinstance(result, FoldEvaluation):
                raise NestedWalkForwardError("evaluate 必须返回 FoldEvaluation")
            cache[key] = result
        return cache[key]

    evidences: list[FoldEvidence] = []
    winners: dict[int, str] = {}
    selected_pvs: list[pd.Series] = []

    for outer_window in ordered_outer:
        j = outer_window.window_index
        inner_splitter = inner_splitter_factory(outer_window.train_dates)
        if not isinstance(inner_splitter, PurgedWalkForwardSplitter):
            raise NestedWalkForwardError(
                "inner_splitter_factory 必须返回 PurgedWalkForwardSplitter"
            )
        inner_windows = sorted(list(inner_splitter.split()), key=lambda window: window.window_index)
        outer_train_dates = set(outer_window.train_dates)
        for inner_window in inner_windows:
            if not (
                set(inner_window.train_dates) <= outer_train_dates
                and set(inner_window.test_dates) <= outer_train_dates
            ):
                raise NestedWalkForwardError("inner 窗口含 outer train 之外的日期")
        if not inner_windows:
            evidences.append(_selected_skip(j, "insufficient_inner_windows", outer_window))
            continue

        best_cid: Optional[str] = None
        best_score = -math.inf
        for cid in cand_list:
            vals: list[float] = []
            for k, inner_window in enumerate(inner_windows):
                ev = _eval_cached(
                    cid,
                    (
                        "inner",
                        cid,
                        j,
                        k,
                        str(inner_window.test_start),
                        str(inner_window.test_end),
                    ),
                    inner_window,
                )
                metrics, _trades, _reason = _interpret(ev)
                if metrics is not None:
                    value = float(getattr(metrics, selector))
                    if math.isfinite(value):
                        vals.append(value)
            if vals:
                score = float(np.mean(vals))
                if score > best_score:
                    best_cid, best_score = cid, score
        if best_cid is None:
            evidences.append(_selected_skip(j, "no_valid_candidate", outer_window))
            continue

        winners[j] = best_cid
        ev = _eval_cached(best_cid, ("outer", best_cid, j), outer_window)
        metrics, trades, reason = _interpret(ev)
        if metrics is None:
            evidences.append(
                FoldEvidence(
                    EvidenceKind.SELECTED,
                    j,
                    best_cid,
                    None,
                    None,
                    reason,
                    _iso(outer_window.test_start),
                    _iso(outer_window.test_end),
                )
            )
        else:
            evidences.append(
                FoldEvidence(
                    EvidenceKind.SELECTED,
                    j,
                    best_cid,
                    metrics,
                    trades,
                    "",
                    _iso(outer_window.test_start),
                    _iso(outer_window.test_end),
                )
            )
            assert ev.pv is not None
            selected_pvs.append(ev.pv)

    for outer_window in ordered_outer:
        j = outer_window.window_index
        other_winners = [cid for cid in cand_list if cid in {winners[i] for i in winners if i != j}]
        for cid in other_winners:
            if cid == winners.get(j):
                continue
            ev = _eval_cached(cid, ("outer", cid, j), outer_window)
            metrics, trades, reason = _interpret(ev)
            evidences.append(
                FoldEvidence(
                    EvidenceKind.CROSS,
                    j,
                    cid,
                    metrics,
                    trades,
                    reason,
                    _iso(outer_window.test_start),
                    _iso(outer_window.test_end),
                )
            )

    if benchmark_id is not None:
        for outer_window in ordered_outer:
            j = outer_window.window_index
            ev = _eval_cached(benchmark_id, ("outer", benchmark_id, j), outer_window)
            metrics, trades, reason = _interpret(ev)
            evidences.append(
                FoldEvidence(
                    EvidenceKind.BENCHMARK,
                    j,
                    benchmark_id,
                    metrics,
                    trades,
                    reason,
                    _iso(outer_window.test_start),
                    _iso(outer_window.test_end),
                )
            )

    selected_valid = [
        item
        for item in evidences
        if item.kind is EvidenceKind.SELECTED and item.metrics is not None
    ]
    aggregate = _aggregate_from_pvs(selected_pvs) if selected_pvs else None
    robust: Optional[float] = None
    total_trades: Optional[int] = None
    if selected_valid:
        robust_vals: list[float] = []
        for item in selected_valid:
            m = item.metrics
            assert m is not None
            robust_vals.append(float(m.sharpe_ratio))
        robust = robust_score(robust_vals, weights=weights)
        trade_vals = [item.trades for item in selected_valid]
        if all(value is not None for value in trade_vals):
            total_trades = sum(int(value) for value in trade_vals if value is not None)
    return NestedReport(tuple(evidences), aggregate, robust, weights, total_trades)


class BacktestFoldEvaluator:
    """默认候选评估器：每候选一次全样本因果回测 + 按窗切片（O-1 边界披露）。"""

    def __init__(
        self,
        dm: "IDataManager",
        strategies: Mapping[str, Strategy],
        *,
        min_history: int,
        signal: Optional[pd.DataFrame] = None,
        tradable: Optional[pd.DataFrame] = None,
        initial_capital: float = 10_000_000.0,
    ) -> None:
        if isinstance(min_history, bool) or not isinstance(min_history, int) or min_history < 1:
            raise NestedWalkForwardError("min_history 必须为正 int")
        if not isinstance(strategies, Mapping) or not strategies:
            raise NestedWalkForwardError("strategies 必须为非空映射")
        for key in strategies:
            if not isinstance(key, str) or not key:
                raise NestedWalkForwardError("strategies 键必须为非空 str")
        self._dm = dm
        self._strategies: dict[str, Strategy] = dict(strategies)
        self._min_history = int(min_history)
        self._signal = signal
        self._tradable = tradable
        self._initial_capital = float(initial_capital)
        self._cache: dict[str, tuple[pd.Series, pd.DataFrame, pd.DatetimeIndex, int]] = {}

    def _prepare(self, candidate_id: str) -> tuple[pd.Series, pd.DataFrame, pd.DatetimeIndex, int]:
        if candidate_id not in self._strategies:
            raise NestedWalkForwardError(f"未知候选: {candidate_id!r}")
        cached = self._cache.get(candidate_id)
        if cached is not None:
            return cached
        dates = pd.DatetimeIndex(self._dm.trade_dates)
        warmup = self._min_history + 1
        if len(dates) <= warmup:
            raise NestedWalkForwardError("样本不足：交易日数必须大于 warmup")
        base_signal = (
            pd.DataFrame(True, index=dates, columns=self._dm.stock_codes)
            if self._signal is None
            else self._signal
        )
        views = BacktestAdapter.views_from_data(
            self._dm, base_signal, tradable=self._tradable, history_window=warmup
        )
        strategy = self._strategies[candidate_id]
        frame = BacktestAdapter(strategy).signals_frame(views[warmup:])
        head = pd.DataFrame(0.0, index=dates[:warmup], columns=frame.columns)
        full = pd.concat([head, frame])
        if list(full.index) != list(dates):
            raise NestedWalkForwardError("权重矩阵日期与交易日历不一致")
        pv, trades_df = run_engine_with_trades(
            self._dm, full, initial_capital=self._initial_capital
        )
        if not isinstance(pv, pd.Series) or not pv.index.is_monotonic_increasing:
            raise NestedWalkForwardError("组合价值序列索引与交易日历不一致")
        try:
            pv_index = pd.DatetimeIndex(pv.index)
        except (TypeError, ValueError) as exc:
            raise NestedWalkForwardError("组合价值序列索引与交易日历不一致") from exc
        if list(pv_index[: len(dates)]) != list(dates):
            raise NestedWalkForwardError("组合价值序列索引与交易日历不一致")
        # DV-3：真实引擎在末交易日追加一条收尾快照（同日重复）；最多允许 1 条且
        # 必须等于日历末日，前 len(dates) 项必须与交易日历逐位一致。
        extra = len(pv_index) - len(dates)
        if extra > 1 or (extra == 1 and pv_index[-1] != dates[-1]):
            raise NestedWalkForwardError("组合价值序列索引与交易日历不一致")
        if len(trades_df) == 0:
            trade_dates = pd.DatetimeIndex([])
        else:
            if "date" not in trades_df.columns:
                raise NestedWalkForwardError("trade DataFrame 缺少 date 列")
            try:
                trade_dates = pd.DatetimeIndex(pd.to_datetime(trades_df["date"]))
            except (TypeError, ValueError) as exc:
                raise NestedWalkForwardError("trade DataFrame 的 date 列无法解析") from exc
        result = (pv, trades_df, trade_dates, warmup)
        self._cache[candidate_id] = result
        return result

    def __call__(self, candidate_id: str, window: PurgedWalkForwardWindow) -> FoldEvaluation:
        pv, _trades_df, trade_dates, warmup = self._prepare(candidate_id)
        left = max(int(pv.index.searchsorted(window.test_start)) - 1, warmup)
        right = int(pv.index.searchsorted(window.test_end, side="right"))
        seg = pv.iloc[left:right] if right > left else pv.iloc[0:0]
        if len(trade_dates) == 0:
            trades = 0
        else:
            mask = (trade_dates >= window.test_start) & (trade_dates <= window.test_end)
            trades = int(mask.sum())
        reason = "" if len(seg) >= 2 else "window_too_short"
        return FoldEvaluation(pv=seg, trades=trades, skipped_reason=reason)
