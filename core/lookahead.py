"""未来数据检查器（U-TSP-1）：截点删除/扰动 → 信号重算 → 六态结论。

纯函数模块（无 I/O、无全局状态）：调用方提供「数据 dict + 信号函数 + 截点」，
检测器对每个截点分别构造「截断未来行」与「扰动未来行」的数据副本，重算并比较
截点当日输出。差异出现时用同一输入复算基线，区分「未来数据依赖」与「非确定性」。

能力边界（``BOUNDARY``）：本检查为**抽样**检查，不是全时点无泄漏证明；只覆盖
``signal_fn`` 对其入参数据的依赖，不覆盖通过闭包/全局/磁盘绕过入参读未来数据。
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Mapping, Optional, Sequence

import numpy as np
import pandas as pd

LOOKAHEAD_SCHEMA_VERSION = "1.0"
DEFAULT_RTOL = 1e-6
DEFAULT_ATOL = 1e-7
DEFAULT_MAX_POINTS = 3
DEFAULT_MAX_DIFFERENCES = 5
PERTURB_FACTOR = 1.5

STATUSES = (
    "no_difference",
    "detected",
    "insufficient_data",
    "error",
    "partial",
    "cancelled",
)

BOUNDARY = (
    "本检查为抽样检查，不是全时点无泄漏证明；仅覆盖 signal_fn 对其入参数据的依赖，"
    "不覆盖通过闭包/全局/磁盘绕过入参读取未来数据的情形。"
)

# Vibe-Research 并入：结论可信度四档（差异本身均为直接观测，按“已披露证实”处理）
CONFIDENCE_LEVELS = ("confirmed", "inferred", "unverified", "refuted")

# Vibe-Research 并入（U-VR-1 载体）：事前登记计算链（calculation DAG）
CALCULATIONS: tuple[dict[str, Any], ...] = (
    {"id": "C0", "depends_on": [], "description": "校验数据（close 必需、索引升序唯一、数值列）"},
    {"id": "C1", "depends_on": ["C0"], "description": "选择截点（显式或等距 ≤ max_points）"},
    {
        "id": "C2",
        "depends_on": ["C1"],
        "description": "逐截点计算 baseline / delete / perturb 输出",
    },
    {
        "id": "C3",
        "depends_on": ["C2"],
        "description": "按 rtol/atol 比较，差异每变体上限 max_differences",
    },
    {"id": "C4", "depends_on": ["C3"], "description": "非确定性复算与六态判定"},
)

SignalFn = Callable[[Mapping[str, pd.DataFrame], pd.Timestamp], Any]


@dataclass(frozen=True)
class LookaheadDifference:
    """单条差异（截点 × 变体 × 标的）。"""

    cut: str  # YYYY-MM-DD
    variant: str  # "delete" | "perturb"
    code: str
    baseline: Optional[float]
    tampered: Optional[float]
    abs_diff: Optional[float]


@dataclass(frozen=True)
class LookaheadReport:
    """检测报告（JSON 安全；``to_dict`` 为落盘/渲染的唯一入口）。"""

    status: str
    cut_points: tuple[str, ...]
    checked: int
    failed: int
    skipped: tuple[dict[str, Any], ...]
    differences: tuple[LookaheadDifference, ...]
    tolerance: dict[str, float]
    method: dict[str, Any]
    boundary: str
    recomputed_at: str
    confidence: str = "unverified"
    calculations: tuple[dict[str, Any], ...] = CALCULATIONS
    schema_version: str = LOOKAHEAD_SCHEMA_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "status": self.status,
            "confidence": self.confidence,
            "calculations": [dict(item) for item in self.calculations],
            "boundary": self.boundary,
            "tolerance": dict(self.tolerance),
            "method": dict(self.method),
            "cut_points": list(self.cut_points),
            "checked": int(self.checked),
            "failed": int(self.failed),
            "skipped": [dict(item) for item in self.skipped],
            "differences": [asdict(item) for item in self.differences],
            "recomputed_at": self.recomputed_at,
        }


def check_lookahead(
    data: Mapping[str, pd.DataFrame],
    signal_fn: SignalFn,
    cut_points: Optional[Sequence[Any]] = None,
    *,
    max_points: int = DEFAULT_MAX_POINTS,
    rtol: float = DEFAULT_RTOL,
    atol: float = DEFAULT_ATOL,
    max_differences: int = DEFAULT_MAX_DIFFERENCES,
    now: Optional[datetime] = None,
) -> LookaheadReport:
    """对 ``signal_fn`` 做截点前后一致性检查。

    Args:
        data: 至少含 ``"close"`` 的 ``{名称: DataFrame}``；索引须为升序无重复
            ``DatetimeIndex``，列须为数值 dtype。
        signal_fn: ``fn(data, cut) -> pd.Series | Mapping[str, float] | None``；
            只允许依赖入参（每次调用收到独立副本）。
        cut_points: 显式截点；``None`` 时在「至少 1 个未来行」的日期中等距选
            ``max_points`` 个。
        max_points: 默认截点数上限。
        rtol / atol: 比较容差（TSP 口径）。
        max_differences: 每个「截点 × 变体」保留的差异示例上限。
        now: 注入时钟（测试确定性）；``None`` → 当前 UTC 时间。

    Returns:
        ``LookaheadReport``；**只有** ``status == "no_difference"`` 记为通过。
    """
    frames = _validate_data(data)
    dates = frames["close"].index
    selected, skipped = _select_cuts(dates, cut_points, max_points)

    tolerance = {"rtol": float(rtol), "atol": float(atol)}
    timestamp = (now or datetime.now(timezone.utc)).isoformat(timespec="seconds")

    if not selected:
        return _build_report(
            status="insufficient_data",
            selected=selected,
            checked=0,
            failed=0,
            skipped=skipped,
            differences=[],
            tolerance=tolerance,
            max_points=max_points,
            max_differences=max_differences,
            timestamp=timestamp,
        )

    differences: list[LookaheadDifference] = []
    checked = 0
    failed = 0
    nondeterministic = False

    for cut in selected:
        key = _date_key(cut)
        try:
            baseline = _normalize_output(signal_fn(_copy_frames(frames), cut))
            deleted = _normalize_output(signal_fn(_truncate_frames(frames, cut), cut))
            perturbed = _normalize_output(signal_fn(_perturb_frames(frames, cut), cut))
        except Exception as exc:  # noqa: BLE001 — 检查失败只落报告，不中断其他截点
            skipped.append(_skip_item(key, "exception", exc))
            failed += 1
            continue

        cut_differences = _compare(
            baseline,
            deleted,
            cut=key,
            variant="delete",
            rtol=rtol,
            atol=atol,
            max_differences=max_differences,
        ) + _compare(
            baseline,
            perturbed,
            cut=key,
            variant="perturb",
            rtol=rtol,
            atol=atol,
            max_differences=max_differences,
        )

        if cut_differences:
            try:
                baseline_again = _normalize_output(signal_fn(_copy_frames(frames), cut))
            except Exception as exc:  # noqa: BLE001
                skipped.append(_skip_item(key, "exception", exc))
                failed += 1
                continue
            if _outputs_equal(baseline, baseline_again, rtol, atol):
                differences.extend(cut_differences)
            else:
                nondeterministic = True
                skipped.append({"cut": key, "reason": "nondeterministic"})
        checked += 1

    status = _decide_status(nondeterministic, differences, checked, failed)
    error_reason = None
    if status == "error":
        error_reason = "nondeterministic" if nondeterministic else "all_failed"

    return _build_report(
        status=status,
        selected=selected,
        checked=checked,
        failed=failed,
        skipped=skipped,
        differences=differences,
        tolerance=tolerance,
        max_points=max_points,
        max_differences=max_differences,
        timestamp=timestamp,
        error_reason=error_reason,
    )


# ---------------------------------------------------------------------------
# 内部纯函数
# ---------------------------------------------------------------------------


def _date_key(value: Any) -> str:
    return str(pd.Timestamp(value).strftime("%Y-%m-%d"))


def _validate_data(data: Mapping[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    if not isinstance(data, Mapping) or not data:
        raise ValueError("data 不能为空")
    if "close" not in data:
        raise ValueError("data 必须包含 'close'")
    frames: dict[str, pd.DataFrame] = {}
    for key, frame in data.items():
        name = str(key)
        if not isinstance(frame, pd.DataFrame):
            raise ValueError(f"data[{name!r}] 必须是 DataFrame")
        if not isinstance(frame.index, pd.DatetimeIndex):
            raise ValueError(f"data[{name!r}] 索引必须是 DatetimeIndex")
        if not frame.index.is_monotonic_increasing or frame.index.has_duplicates:
            raise ValueError(f"data[{name!r}] 索引必须升序且无重复")
        if any(not np.issubdtype(dtype, np.number) for dtype in frame.dtypes):
            raise ValueError(f"data[{name!r}] 必须全部为数值列")
        frames[name] = frame
    return frames


def _select_cuts(
    dates: pd.DatetimeIndex,
    cut_points: Optional[Sequence[Any]],
    max_points: int,
) -> tuple[list[pd.Timestamp], list[dict[str, Any]]]:
    skipped: list[dict[str, Any]] = []
    if cut_points is None:
        eligible = dates[:-1]
        if len(eligible) == 0:
            return [], skipped
        count = min(max(1, int(max_points)), len(eligible))
        positions = np.linspace(0, len(eligible) - 1, count).round().astype(int)
        picked = [eligible[int(index)] for index in sorted(set(int(i) for i in positions))]
        return picked, skipped

    eligible_set = set(dates[:-1])
    selected: list[pd.Timestamp] = []
    seen: set[pd.Timestamp] = set()
    for value in cut_points:
        try:
            cut = pd.Timestamp(value)
        except (TypeError, ValueError):
            skipped.append({"cut": str(value), "reason": "not_eligible"})
            continue
        if cut not in eligible_set:
            skipped.append({"cut": _date_key(cut), "reason": "not_eligible"})
            continue
        if cut in seen:
            continue
        seen.add(cut)
        selected.append(cut)
    selected.sort()
    return selected, skipped


def _copy_frames(frames: Mapping[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    return {key: frame.copy() for key, frame in frames.items()}


def _truncate_frames(
    frames: Mapping[str, pd.DataFrame], cut: pd.Timestamp
) -> dict[str, pd.DataFrame]:
    return {key: frame.loc[frame.index <= cut].copy() for key, frame in frames.items()}


def _perturb_frames(
    frames: Mapping[str, pd.DataFrame], cut: pd.Timestamp
) -> dict[str, pd.DataFrame]:
    perturbed: dict[str, pd.DataFrame] = {}
    for key, frame in frames.items():
        copy = frame.copy()
        future = copy.index > cut
        if bool(future.any()):
            values = copy.loc[future].to_numpy(dtype=float)
            scaled = np.where(
                np.isfinite(values) & (values != 0.0), values * PERTURB_FACTOR, values
            )
            copy.loc[future, :] = scaled
        perturbed[key] = copy
    return perturbed


def _normalize_output(value: Any) -> pd.Series:
    if value is None:
        return pd.Series(dtype=float)
    if isinstance(value, Mapping):
        series = pd.Series(dict(value), dtype=float)
    elif isinstance(value, pd.Series):
        series = value.astype(float).copy()
    else:
        raise TypeError(f"signal_fn 返回类型不支持: {type(value).__name__}")
    series.index = [str(code) for code in series.index]
    return series


def _outputs_equal(baseline: pd.Series, other: pd.Series, rtol: float, atol: float) -> bool:
    return not _compare(
        baseline,
        other,
        cut="",
        variant="compare",
        rtol=rtol,
        atol=atol,
        max_differences=1,
    )


def _compare(
    baseline: pd.Series,
    tampered: pd.Series,
    *,
    cut: str,
    variant: str,
    rtol: float,
    atol: float,
    max_differences: int,
) -> list[LookaheadDifference]:
    limit = max(1, int(max_differences))
    differences: list[LookaheadDifference] = []
    codes = sorted(set(baseline.index).union(tampered.index))
    for code in codes:
        left = _to_float(baseline.get(code, np.nan))
        right = _to_float(tampered.get(code, np.nan))
        if _values_equal(left, right, rtol, atol):
            continue
        abs_diff = float(abs(left - right)) if np.isfinite(left) and np.isfinite(right) else None
        differences.append(
            LookaheadDifference(
                cut=cut,
                variant=variant,
                code=str(code),
                baseline=_json_float(left),
                tampered=_json_float(right),
                abs_diff=abs_diff,
            )
        )
        if len(differences) >= limit:
            break
    return differences


def _to_float(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float("nan")


def _json_float(value: float) -> Optional[float]:
    return float(value) if np.isfinite(value) else None


def _values_equal(left: float, right: float, rtol: float, atol: float) -> bool:
    if np.isnan(left) and np.isnan(right):
        return True
    if np.isnan(left) or np.isnan(right):
        return False
    return bool(np.isclose(left, right, rtol=rtol, atol=atol))


def _skip_item(key: str, reason: str, exc: Exception) -> dict[str, Any]:
    return {"cut": key, "reason": reason, "error": f"{type(exc).__name__}: {str(exc)[:200]}"}


def _decide_status(
    nondeterministic: bool,
    differences: Sequence[LookaheadDifference],
    checked: int,
    failed: int,
) -> str:
    if nondeterministic:
        return "error"
    if differences:
        return "detected"
    if checked == 0:
        return "error" if failed > 0 else "insufficient_data"
    if failed > 0:
        return "partial"
    return "no_difference"


def _confidence(status: str, error_reason: Optional[str]) -> str:
    """结论可信度四档（Vibe-Research 并入）：差异=直接观测，抽样无差异=推断。"""
    if status == "detected":
        return "confirmed"
    if status == "no_difference":
        return "inferred"
    if status == "error" and error_reason == "nondeterministic":
        return "refuted"
    return "unverified"


def _build_report(
    *,
    status: str,
    selected: Sequence[pd.Timestamp],
    checked: int,
    failed: int,
    skipped: Sequence[dict[str, Any]],
    differences: Sequence[LookaheadDifference],
    tolerance: Mapping[str, float],
    max_points: int,
    max_differences: int,
    timestamp: str,
    error_reason: Optional[str] = None,
) -> LookaheadReport:
    method: dict[str, Any] = {
        "variants": ["delete", "perturb"],
        "perturb_factor": PERTURB_FACTOR,
        "max_points": int(max_points),
        "max_differences": int(max_differences),
    }
    if error_reason is not None:
        method["error_reason"] = error_reason
    return LookaheadReport(
        status=status,
        cut_points=tuple(_date_key(cut) for cut in selected),
        checked=int(checked),
        failed=int(failed),
        skipped=tuple(dict(item) for item in skipped),
        differences=tuple(differences),
        tolerance={key: float(value) for key, value in tolerance.items()},
        method=method,
        boundary=BOUNDARY,
        recomputed_at=timestamp,
        confidence=_confidence(status, error_reason),
    )
