"""P-064c M5 路线②：既有 StrategyAllocationManager 的确定性适配器（不修改旧 agents 模块）。

依赖方向：agents → core 单向（``core`` 不 import 本模块）；allowlist 仅确定性分配器
``hedge / ftrl / ucb / mean_variance``；显式拒绝 ``thompson``（全局 np.random，O-4）与未知类型
（防既有 manager 静默回退 FTRL）。本模块自带 JSON-safe/单纯形校验，不 import core 私有符号。
"""

from __future__ import annotations

import copy
from datetime import datetime
from typing import Any, Mapping, Sequence

import numpy as np

from agents.strategy_allocator import StrategyAllocationManager
from core.calibration import CalibrationError

ALLOWED_ALLOCATOR_TYPES = ("hedge", "ftrl", "ucb", "mean_variance")
_WEIGHT_SUM_TOL = 1e-6


def _validate_kwargs(value: Any, *, path: str = "allocator_kwargs") -> Any:
    """递归 JSON-safe 校验/归一（复制，不共享引用；拒绝 ndarray/对象/非有限浮点/非 str 键）。"""
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value
    if isinstance(value, int):
        return int(value)
    if isinstance(value, float):
        if not np.isfinite(value):
            raise CalibrationError(f"{path} 包含非有限浮点数: {value!r}")
        return float(value)
    if isinstance(value, Mapping):
        out: dict[str, Any] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise CalibrationError(f"{path} 的 Mapping 键必须为字符串，当前={key!r}")
            out[key] = _validate_kwargs(item, path=f"{path}.{key}")
        return out
    if isinstance(value, (list, tuple)):
        return [_validate_kwargs(item, path=f"{path}[{index}]") for index, item in enumerate(value)]
    raise CalibrationError(f"{path} 包含非 JSON-safe 值（{type(value).__name__}）")


def _validate_simplex(weights: Any, n: int, *, label: str) -> np.ndarray:
    """1D len n、有限、非负、和 ∈ [1±1e-6]（不自动归一）；返回 float64 副本。"""
    try:
        raw = np.asarray(weights)
    except (TypeError, ValueError) as exc:
        raise CalibrationError(f"{label} 不能转数组: {exc}") from exc
    if raw.dtype.kind == "b":
        raise CalibrationError(f"{label} 不能为 bool 数组")
    try:
        arr = np.asarray(raw, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        raise CalibrationError(f"{label} 不能转 float64: {exc}") from exc
    if arr.ndim != 1 or arr.shape[0] != n:
        raise CalibrationError(f"{label} 必须为长度 {n} 的 1D 权重，当前 shape={arr.shape}")
    if not bool(np.all(np.isfinite(arr))):
        raise CalibrationError(f"{label} 含非有限值")
    if bool(np.any(arr < 0.0)):
        raise CalibrationError(f"{label} 含负权重")
    total = float(np.sum(arr))
    if abs(total - 1.0) > _WEIGHT_SUM_TOL:
        raise CalibrationError(f"{label} 权重和必须为 1±{_WEIGHT_SUM_TOL}，当前={total!r}")
    return np.array(arr, dtype=np.float64, copy=True)


class StrategyAllocatorPolicy:
    """``agents.strategy_allocator.StrategyAllocationManager`` 的确定性 policy 适配器。"""

    def __init__(
        self,
        strategy_names: Sequence[str],
        *,
        allocator_type: str = "hedge",
        adapt_meta: bool = True,
        **allocator_kwargs: Any,
    ) -> None:
        if (
            isinstance(strategy_names, (str, bytes))
            or not isinstance(strategy_names, Sequence)
            or len(strategy_names) == 0
        ):
            raise CalibrationError("strategy_names 必须为非空序列")
        names = list(strategy_names)
        if any(not isinstance(n, str) or not n.strip() for n in names) or len(set(names)) != len(
            names
        ):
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
        validated = _validate_kwargs(copy.deepcopy(dict(allocator_kwargs)))
        self._kwargs: dict[str, Any] = copy.deepcopy(dict(validated))
        self._names = tuple(names)
        self._allocator_type = allocator_type
        self._adapt_meta = adapt_meta
        # manager 收到**原始** kwargs（深拷贝，保留 tuple 等原始类型，不改变既有签名过滤行为）；
        # JSON 归一副本仅用于对外 parameters（Step 10 P3-4）。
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
        """观测当期各 trial 收益（长度 K）→ 返回下一期权重（simplex 校验）。"""
        try:
            raw = np.asarray(period_returns)
        except (TypeError, ValueError) as exc:
            raise CalibrationError(f"period_returns 不能转数组: {exc}") from exc
        if raw.dtype.kind == "b":
            raise CalibrationError("period_returns 不能为 bool 数组")
        try:
            arr = np.asarray(raw, dtype=np.float64)
        except (TypeError, ValueError) as exc:
            raise CalibrationError(f"period_returns 不能转 float64: {exc}") from exc
        if arr.ndim != 1 or arr.shape[0] != len(self._names) or not bool(np.all(np.isfinite(arr))):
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
        weights = self._manager.update(
            np.array(arr, dtype=np.float64, copy=True), date=dt, adapt_meta=self._adapt_meta
        )
        return _validate_simplex(
            weights, len(self._names), label="StrategyAllocatorPolicy.update 返回值"
        )
