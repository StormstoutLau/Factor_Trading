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
NEFF_METHODS: tuple[str, ...] = ("li_ji", "participation_ratio", "onc")
_WEIGHT_SUM_TOL = 1e-6
_EIGENVALUE_SNAP_TOL = 1e-9
_SIDECAR_KEYS = frozenset({"schema_version", "search_id", "param_ids", "dates", "values"})


class CalibrationError(ValueError):
    """P-064c 新模块统一域错误（参数/数据/协议/状态；不静默降级）。"""


# ------------------------------------------------------------------ 内部校验辅助
def _require_real(value: Any, name: str) -> float:
    """有限实数（拒绝 bool / 字符串 / NaN / Inf）；返回 float。"""
    if isinstance(value, bool) or not isinstance(value, (int, float, np.integer, np.floating)):
        raise CalibrationError(f"{name} 必须为有限实数（非 bool），当前={value!r}")
    out = float(value)
    if not math.isfinite(out):
        raise CalibrationError(f"{name} 必须为有限实数，当前={value!r}")
    return out


def _require_non_bool_int(value: Any, name: str, *, minimum: int | None = None) -> int:
    """非 bool 整数（接受 np.integer）；可设下界；返回 int。"""
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
        raise CalibrationError(f"{name} 必须为整数（非 bool），当前={value!r}")
    out = int(value)
    if minimum is not None and out < minimum:
        raise CalibrationError(f"{name} 必须 >= {minimum}，当前={value!r}")
    return out


def _normalize_json_parameters(value: Any, *, path: str = "parameters") -> Any:
    """递归 JSON 归一（复制，不共享引用；拒绝 ndarray/对象/非有限浮点/非 str 键）。"""
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value
    if isinstance(value, int):
        return int(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise CalibrationError(f"{path} 包含非有限浮点数: {value!r}")
        return float(value)
    if isinstance(value, Mapping):
        out: dict[str, Any] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise CalibrationError(f"{path} 的 Mapping 键必须为字符串，当前={key!r}")
            out[key] = _normalize_json_parameters(item, path=f"{path}.{key}")
        return out
    if isinstance(value, (list, tuple)):
        return [
            _normalize_json_parameters(item, path=f"{path}[{index}]")
            for index, item in enumerate(value)
        ]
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
    if not np.all(np.isfinite(arr)):
        raise CalibrationError(f"{label} 含非有限值")
    if np.any(arr < 0.0):
        raise CalibrationError(f"{label} 含负权重")
    total = float(np.sum(arr))
    if abs(total - 1.0) > _WEIGHT_SUM_TOL:
        raise CalibrationError(f"{label} 权重和必须为 1±{_WEIGHT_SUM_TOL}，当前={total!r}")
    return np.array(arr, dtype=np.float64, copy=True)


def _reject_bool_elements(value: Any, *, label: str) -> None:
    """逐元素拒绝 bool（纯 bool 数组、bool 与数值混装、object 数组含 bool 均拒绝）。"""
    if isinstance(value, np.ndarray):
        if value.dtype.kind == "b":
            raise CalibrationError(f"{label} 不能为 bool 数组")
        if value.dtype.kind != "O":
            return
        flat = value.reshape(-1)
    else:
        try:
            raw_obj = np.asarray(value, dtype=object)
        except (TypeError, ValueError) as exc:
            raise CalibrationError(f"{label} 不能转数组: {exc}") from exc
        flat = raw_obj.reshape(-1)
    for item in flat:
        if isinstance(item, (bool, np.bool_)):
            raise CalibrationError(f"{label} 不能包含 bool 元素")


def _validate_ts_index(dates: Any, *, name: str = "dates") -> pd.DatetimeIndex:
    """日期索引校验：数值/布尔索引（含 object 容器内数值/布尔元素）直接拒绝。

    否则会被 pandas 静默解释为 epoch ns。其余须可转 DatetimeIndex、tz-naive、
    无 NaT、单调递增、唯一；返回副本。
    """
    if not isinstance(dates, pd.DatetimeIndex):
        try:
            raw = dates.to_numpy() if isinstance(dates, pd.Index) else np.asarray(dates)
        except (TypeError, ValueError) as exc:
            raise CalibrationError(f"{name} 不能转为日期索引: {exc}") from exc
        kind = raw.dtype.kind
        object_numeric = kind == "O" and any(
            isinstance(item, (bool, np.bool_, int, float, complex, np.number))
            for item in raw.reshape(-1)
        )
        if kind in ("i", "u", "f", "b", "c") or object_numeric:
            raise CalibrationError(
                f"{name} 必须为日期索引（DatetimeIndex / datetime64 / 日期字符串），"
                f"当前 dtype={raw.dtype}（数值/布尔索引，含 object 容器内数值/布尔元素，"
                "会被静默解释为 epoch，禁止）"
            )
    try:
        idx = pd.DatetimeIndex(dates)
    except (TypeError, ValueError) as exc:
        raise CalibrationError(f"{name} 不能转为 DatetimeIndex: {exc}") from exc
    if idx.tz is not None:
        raise CalibrationError(f"{name} 必须为 tz-naive DatetimeIndex")
    if bool(idx.isna().any()):
        raise CalibrationError(f"{name} 不能包含 NaT")
    if not idx.is_monotonic_increasing:
        raise CalibrationError(f"{name} 必须单调递增")
    if not idx.is_unique:
        raise CalibrationError(f"{name} 不能包含重复日期")
    return idx.copy()


# ------------------------------------------------------------------ M4：TrialReturns
@dataclass(frozen=True)
class TrialReturns:
    """对齐的有效 trial 收益矩阵（行 = trial 与 param_ids 同序；列 = 时间与 dates 同序）。"""

    search_id: str
    param_ids: tuple[str, ...]
    dates: pd.DatetimeIndex
    values: np.ndarray

    def __post_init__(self) -> None:
        search_id = self.search_id
        if not isinstance(search_id, str) or not search_id.strip():
            raise CalibrationError(f"TrialReturns.search_id 必须为非空字符串，当前={search_id!r}")

        raw_pids = self.param_ids
        if isinstance(raw_pids, (str, bytes)) or not isinstance(raw_pids, Sequence):
            raise CalibrationError("TrialReturns.param_ids 必须为非空字符串序列")
        pids: list[str] = []
        seen: set[str] = set()
        for item in raw_pids:
            if not isinstance(item, str) or not item.strip():
                raise CalibrationError(
                    f"TrialReturns.param_ids 元素必须为非空字符串，当前={item!r}"
                )
            if item in seen:
                raise CalibrationError(f"TrialReturns.param_ids 不允许重复: {item!r}")
            seen.add(item)
            pids.append(item)
        if not pids:
            raise CalibrationError("TrialReturns.param_ids 不能为空")

        dates = _validate_ts_index(self.dates, name="TrialReturns.dates")
        if len(dates) < 2:
            raise CalibrationError(f"TrialReturns.dates 长度必须 >= 2，当前={len(dates)}")

        _reject_bool_elements(self.values, label="TrialReturns.values")
        try:
            raw = np.asarray(self.values)
        except (TypeError, ValueError) as exc:
            raise CalibrationError(f"TrialReturns.values 不能转数组: {exc}") from exc
        try:
            arr = np.asarray(raw, dtype=np.float64)
        except (TypeError, ValueError) as exc:
            raise CalibrationError(f"TrialReturns.values 不能转 float64 矩阵: {exc}") from exc
        if arr.ndim != 2 or arr.shape != (len(pids), len(dates)):
            raise CalibrationError(
                f"TrialReturns.values 形状必须为 ({len(pids)}, {len(dates)})，当前={arr.shape}"
            )
        if not bool(np.all(np.isfinite(arr))):
            raise CalibrationError("TrialReturns.values 含非有限值（NaN/Inf）")

        data = np.array(arr, dtype=np.float64, order="C", copy=True)
        data.setflags(write=False)
        object.__setattr__(self, "param_ids", tuple(pids))
        object.__setattr__(self, "dates", dates)
        object.__setattr__(self, "values", data)


# ------------------------------------------------------------------ M4：N_eff 估计
@dataclass(frozen=True)
class NeffEstimate:
    """有效试验数估计结果 + 审计元数据（method/parameters 必录）。"""

    n_eff: float
    method: str
    n_trials: int
    parameters: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        n_trials = _require_non_bool_int(self.n_trials, "n_trials", minimum=2)
        if not isinstance(self.method, str) or self.method not in NEFF_METHODS:
            raise CalibrationError(f"未知 N_eff 方法: {self.method!r}（允许: {NEFF_METHODS}）")
        n_eff = _require_real(self.n_eff, "n_eff")
        if n_eff < 1.0 or n_eff > float(n_trials):
            raise CalibrationError(
                f"n_eff 必须满足 1.0 <= n_eff <= n_trials，当前 n_eff={self.n_eff!r}, n_trials={n_trials}"
            )
        if not isinstance(self.parameters, Mapping):
            raise CalibrationError("NeffEstimate.parameters 必须为 Mapping")
        normalized = _normalize_json_parameters(self.parameters)
        object.__setattr__(self, "n_eff", n_eff)
        object.__setattr__(self, "n_trials", n_trials)
        object.__setattr__(self, "parameters", normalized)

    def to_dict(self) -> dict[str, Any]:
        return {
            "method": self.method,
            "n_eff": float(self.n_eff),
            "n_trials": int(self.n_trials),
            "parameters": _normalize_json_parameters(self.parameters),
        }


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
    k, t = int(arr.shape[0]), int(arr.shape[1])
    if k < 2:
        raise CalibrationError(f"至少需要 2 个 trial（K>=2），当前 K={k}")
    if t < 3:
        raise CalibrationError(f"至少需要 3 期收益（T>=3），当前 T={t}")
    if not bool(np.all(np.isfinite(arr))):
        raise CalibrationError("returns 含非有限值（NaN/Inf），不排除、不补值")
    if bool(np.any(np.ptp(arr, axis=1) == 0.0)) or bool(np.any(np.std(arr, axis=1, ddof=1) <= 0.0)):
        raise CalibrationError("returns 存在零方差行（常数序列），拒绝估计 N_eff")
    return k, t


def _validate_neff_args(method: str, repeat: int, seed: int) -> tuple[int, int]:
    if not isinstance(method, str) or method not in NEFF_METHODS:
        raise CalibrationError(f"未知 N_eff 方法: {method!r}（允许: {NEFF_METHODS}）")
    repeat_i = _require_non_bool_int(repeat, "repeat", minimum=1)
    seed_i = _require_non_bool_int(seed, "seed", minimum=0)
    if seed_i > 2**32 - 2:
        raise CalibrationError(f"seed 必须满足 0 <= seed <= 2**32 - 2，当前={seed!r}")
    return repeat_i, seed_i


def _correlation_matrix(arr: np.ndarray) -> np.ndarray:
    t = int(arr.shape[1])
    mean = arr.mean(axis=1, keepdims=True)
    std = arr.std(axis=1, ddof=1, keepdims=True)
    z = (arr - mean) / std
    corr: np.ndarray = np.clip((z @ z.T) / (t - 1), -1.0, 1.0)
    corr = 0.5 * (corr + corr.T)
    np.fill_diagonal(corr, 1.0)
    return corr


def _silhouette_from_distance(e_matrix: np.ndarray, labels: np.ndarray) -> np.ndarray:
    n = int(labels.shape[0])
    scores = np.zeros(n, dtype=np.float64)
    uniq = np.unique(labels)
    if len(uniq) < 2:
        return scores
    idx = np.arange(n)
    for i in range(n):
        same = labels == labels[i]
        if int(same.sum()) <= 1:
            continue  # singleton → 0
        a = float(e_matrix[i, same & (idx != i)].mean())
        b = min(float(e_matrix[i, labels == c].mean()) for c in uniq if c != labels[i])
        m = max(a, b)
        scores[i] = 0.0 if m <= 0.0 else (b - a) / m
    return scores


def _estimate_onc_k(corr: np.ndarray, *, repeat: int, seed: int) -> int:
    """ONC 风格基聚类（简化版；无高层再聚类，O-5）。sklearn 仅在此函数体内懒加载。"""
    from sklearn.cluster import KMeans  # 懒加载（仅 onc；顶层无 sklearn）

    k = int(corr.shape[0])
    dist = np.sqrt(np.clip(0.5 * (1.0 - corr), 0.0, 2.0))
    np.fill_diagonal(dist, 0.0)
    e_matrix = cdist(dist, dist)
    best_key: tuple[float, float] | None = None
    k_best = 2
    for n_clusters in range(2, max(k - 1, 2) + 1):
        for r in range(repeat):
            random_state = (seed * 7919 + n_clusters * 1009 + r * 13) % (2**32 - 1)
            labels = (
                KMeans(n_clusters=n_clusters, n_init=1, random_state=random_state).fit(dist).labels_
            )
            sil = _silhouette_from_distance(e_matrix, labels)
            mean = float(np.mean(sil))
            sd = float(np.std(sil, ddof=0))
            q = (float("inf") if mean > 0.0 else 0.0) if sd <= 1e-12 else mean / sd
            key = (q, mean)
            if best_key is None or key > best_key:
                best_key = key
                k_best = n_clusters
    return k_best


def _snap_eigenvalues(lam: np.ndarray, *, tol: float = _EIGENVALUE_SNAP_TOL) -> np.ndarray:
    """把 ``|λ − round(λ)| < tol`` 的浮点噪声吸附回整数。

    Li & Ji 2005 的 ``f(x) = I(x >= 1) + (x - floor(x))`` 在整数左侧有 ≈1 的阶跃；完全共线等
    退化输入的特征值仅差舍入噪声（实测 3.9999999999999996），不吸附会把 ``n_eff`` 静默放大近 1
    （偏离精确公式值；且 ``n_eff`` 越大 ``SR0`` 越高、DSR 越低，噪声放大实际过度惩罚 DSR）。
    吸附使 ``Σf`` 单调不增、还原精确公式值（非保守化）。容差仅覆盖浮点噪声，不改变非整数特征值
    （Step 10 P2-2）。
    """
    rounded = np.round(lam)
    near = np.abs(lam - rounded) < tol
    return np.where(near, rounded, lam)


def _estimate_neff_from_corr(
    corr: np.ndarray, k: int, *, method: str, repeat: int, seed: int
) -> NeffEstimate:
    eig = np.linalg.eigvalsh(corr)
    parameters: dict[str, Any]
    if method == "li_ji":
        lam = _snap_eigenvalues(np.abs(eig))
        frac = (lam >= 1.0).astype(np.float64) + (lam - np.floor(lam))
        n_eff = float(np.clip(float(np.sum(frac)), 1.0, float(k)))
        parameters = {}
    elif method == "participation_ratio":
        lam = np.clip(eig, 0.0, None)
        denom = float(np.sum(lam**2))
        if denom <= 0.0:
            raise CalibrationError("participation_ratio 分母非正（相关矩阵退化）")
        n_eff = float(np.clip((float(np.sum(lam)) ** 2) / denom, 1.0, float(k)))
        parameters = {}
    elif method == "onc":
        k_best = _estimate_onc_k(corr, repeat=repeat, seed=seed)
        n_eff = float(k_best)
        parameters = {"repeat": repeat, "seed": seed}
    else:
        raise CalibrationError(f"未知 N_eff 方法: {method!r}（允许: {NEFF_METHODS}）")
    return NeffEstimate(n_eff=n_eff, method=method, n_trials=k, parameters=parameters)


def estimate_neff(
    returns: TrialReturns | np.ndarray,
    *,
    method: str,
    repeat: int = 5,
    seed: int = 42,
) -> NeffEstimate:
    """估计有效独立试验数（method 必填、无默认估计器；失败 fail-loud）。"""
    repeat_i, seed_i = _validate_neff_args(method, repeat, seed)
    arr = _coerce_return_matrix(returns)
    k, _t = _validate_return_matrix(arr)
    corr = _correlation_matrix(arr)
    return _estimate_neff_from_corr(corr, k, method=method, repeat=repeat_i, seed=seed_i)


def compare_neff_estimators(
    returns: TrialReturns | np.ndarray,
    *,
    methods: Sequence[str],
    repeat: int = 5,
    seed: int = 42,
) -> tuple[NeffEstimate, ...]:
    """显式多估计器并列敏感性披露（按传入顺序返回；不暗中挑选默认）。"""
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
    arr = _coerce_return_matrix(returns)
    k, _t = _validate_return_matrix(arr)
    corr = _correlation_matrix(arr)
    out: list[NeffEstimate] = []
    for m in ordered:
        repeat_i, seed_i = _validate_neff_args(m, repeat, seed)
        out.append(_estimate_neff_from_corr(corr, k, method=m, repeat=repeat_i, seed=seed_i))
    return tuple(out)


# ------------------------------------------------------------------ M4：DSR 有效试验数
def deflated_sharpe_ratio_effective(
    returns: Sequence[float] | np.ndarray,
    *,
    n_eff: float,
    n_trials: int,
    trial_sharpe_ratio_std: float,
    risk_free_rate: float = 0.0,
) -> float:
    """DSR 公式（显式有效试验数 n_eff）：``PSR(SR0), SR0=expected_max_sharpe_ratio(n_eff, sigma, 0.0)``。"""
    n_trials_i = _require_non_bool_int(n_trials, "n_trials", minimum=1)
    ne = _require_real(n_eff, "n_eff")
    if ne < 1.0 or ne > float(n_trials_i):
        raise CalibrationError(
            f"n_eff 必须满足 1 <= n_eff <= n_trials，当前 n_eff={n_eff!r}, n_trials={n_trials!r}"
        )
    sigma = _require_real(trial_sharpe_ratio_std, "trial_sharpe_ratio_std")
    if sigma < 0.0:
        raise CalibrationError(f"trial_sharpe_ratio_std 必须 >= 0，当前={trial_sharpe_ratio_std!r}")
    rf = _require_real(risk_free_rate, "risk_free_rate")
    sr0 = expected_max_sharpe_ratio(float(ne), sigma, 0.0)
    return probabilistic_sharpe_ratio(returns, benchmark_sharpe_ratio=sr0, risk_free_rate=rf)


# ------------------------------------------------------------------ M4：sidecar 构造/I/O
def trial_returns_from_series(
    search_id: str, items: Sequence[tuple[str, pd.Series]]
) -> TrialReturns:
    """从 ``(param_id, Series)`` 序列按传入顺序构造对齐的 ``TrialReturns``（不补零/不截断）。"""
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
        _reject_bool_elements(series, label=f"参数 {pid} 的收益")
        try:
            arr = series.to_numpy(dtype=np.float64)
        except (TypeError, ValueError) as exc:
            raise CalibrationError(f"参数 {pid} 的收益无法转 float64: {exc}") from exc
        if not bool(np.all(np.isfinite(arr))):
            raise CalibrationError(f"参数 {pid} 的收益含非有限值")
        pids.append(pid)
        rows.append(arr)
    if first_idx is None:  # pragma: no cover - 空 items 已在入口拒绝
        raise CalibrationError("items 不能为空")
    return TrialReturns(
        search_id=search_id,
        param_ids=tuple(pids),
        dates=first_idx,
        values=np.vstack(rows),
    )


def write_trial_returns(path: Path, returns: TrialReturns) -> Path:
    """原子写 ``returns.npz``（compressed、显式 dtype、仅 5 键、拒绝覆盖；失败清理 tmp）。"""
    if not isinstance(returns, TrialReturns):
        raise CalibrationError(f"returns 必须为 TrialReturns，当前={type(returns).__name__}")
    target = Path(path)
    if target.exists():
        raise CalibrationError(f"returns sidecar 已存在：{target}")
    tmp = target.with_name(target.name + ".tmp")
    try:
        schema_version = np.array(RETURNS_SCHEMA_VERSION, dtype=np.int64)
        search_id_arr = np.array(returns.search_id, dtype=str)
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
    """严格读取 ``returns.npz``（正好 5 键、存储 dtype 强制、``allow_pickle=False``、schema 校验）。"""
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
                raise CalibrationError(
                    f"schema_version 必须为 0-d int64，当前 dtype={sv_arr.dtype}"
                )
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
                raise CalibrationError(
                    f"dates 必须为 1D datetime64[ns]，当前 dtype={dates_arr.dtype}"
                )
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
    except (FileNotFoundError, OSError, CalibrationError):
        raise
    except (ValueError, TypeError, KeyError) as exc:
        raise CalibrationError(f"returns sidecar 损坏/不可读（{target}）: {exc}") from exc


# ------------------------------------------------------------------ M5：路线② core 协议/结果/驱动
class NoRegretPolicy(Protocol):
    """M5 路线②策略协议（duck typing 校验；策略状态由调用方/适配器持有）。"""

    name: str
    parameters: Mapping[str, Any]

    def update(self, period_returns: np.ndarray, *, date: str | None = None) -> np.ndarray: ...


@dataclass(frozen=True)
class NoRegretEnsembleResult:
    """M5 路线②结果（权重序列/组合收益/最终权重/元数据；非引擎回测净值，O-8）。"""

    param_ids: tuple[str, ...]
    dates: pd.DatetimeIndex
    weights_history: pd.DataFrame
    portfolio_returns: pd.Series
    final_weights: tuple[float, ...]
    policy_name: str
    parameters: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        raw_pids = self.param_ids
        if isinstance(raw_pids, (str, bytes)) or not isinstance(raw_pids, Sequence):
            raise CalibrationError("NoRegretEnsembleResult.param_ids 必须为非空字符串序列")
        pids: list[str] = []
        seen: set[str] = set()
        for item in raw_pids:
            if not isinstance(item, str) or not item.strip():
                raise CalibrationError(
                    f"NoRegretEnsembleResult.param_ids 元素必须为非空字符串，当前={item!r}"
                )
            if item in seen:
                raise CalibrationError(f"NoRegretEnsembleResult.param_ids 不允许重复: {item!r}")
            seen.add(item)
            pids.append(item)
        if not pids:
            raise CalibrationError("NoRegretEnsembleResult.param_ids 不能为空")
        k = len(pids)

        dates = _validate_ts_index(self.dates, name="NoRegretEnsembleResult.dates")
        t_len = len(dates)
        if t_len < 1:
            raise CalibrationError("NoRegretEnsembleResult.dates 长度必须 >= 1")

        wdf = self.weights_history
        if not isinstance(wdf, pd.DataFrame):
            raise CalibrationError("NoRegretEnsembleResult.weights_history 必须为 pd.DataFrame")
        if list(wdf.columns) != pids:
            raise CalibrationError("weights_history.columns 必须精确等于 param_ids（保序）")
        if tuple(wdf.shape) != (t_len, k):
            raise CalibrationError(
                f"weights_history 形状必须为 ({t_len}, {k})，当前={tuple(wdf.shape)}"
            )
        if not wdf.index.equals(dates):
            raise CalibrationError("weights_history.index 必须与 dates 逐位相等")
        w_raw = wdf.to_numpy()
        if w_raw.dtype.kind == "b":
            raise CalibrationError("weights_history 不能为 bool 数组")
        try:
            w_arr = np.asarray(w_raw, dtype=np.float64)
        except (TypeError, ValueError) as exc:
            raise CalibrationError(f"weights_history 不能转 float64: {exc}") from exc
        if not bool(np.all(np.isfinite(w_arr))):
            raise CalibrationError("weights_history 含非有限值")
        if bool(np.any(w_arr < 0.0)):
            raise CalibrationError("weights_history 含负权重")
        row_sums = w_arr.sum(axis=1)
        if not bool(np.all(np.abs(row_sums - 1.0) <= _WEIGHT_SUM_TOL)):
            raise CalibrationError(
                f"weights_history 每行权重和必须为 1±{_WEIGHT_SUM_TOL}，当前={row_sums.tolist()}"
            )

        series = self.portfolio_returns
        if not isinstance(series, pd.Series):
            raise CalibrationError("NoRegretEnsembleResult.portfolio_returns 必须为 pd.Series")
        if len(series) != t_len or not series.index.equals(dates):
            raise CalibrationError("portfolio_returns 长度/index 必须与 dates 一致")
        s_raw = series.to_numpy()
        if s_raw.dtype.kind == "b":
            raise CalibrationError("portfolio_returns 不能为 bool 数组")
        try:
            s_arr = np.asarray(s_raw, dtype=np.float64)
        except (TypeError, ValueError) as exc:
            raise CalibrationError(f"portfolio_returns 不能转 float64: {exc}") from exc
        if not bool(np.all(np.isfinite(s_arr))):
            raise CalibrationError("portfolio_returns 含非有限值")

        final = _validate_simplex(
            self.final_weights, k, label="NoRegretEnsembleResult.final_weights"
        )

        policy_name = self.policy_name
        if not isinstance(policy_name, str) or not policy_name.strip():
            raise CalibrationError("NoRegretEnsembleResult.policy_name 必须为非空字符串")
        if not isinstance(self.parameters, Mapping):
            raise CalibrationError("NoRegretEnsembleResult.parameters 必须为 Mapping")
        normalized = _normalize_json_parameters(self.parameters)

        # 结果持有**独立副本**（输入隔离）；不承诺结果自身不可变——pandas 3.0 Copy-on-Write 下
        # 底层数组只读标记不会阻止 DataFrame/Series 写入（P3-3 文档化边界，见 DESIGN §3.6）。
        object.__setattr__(self, "param_ids", tuple(pids))
        object.__setattr__(self, "dates", dates)
        object.__setattr__(
            self,
            "weights_history",
            pd.DataFrame(w_arr.copy(), index=dates.copy(), columns=list(pids), dtype=np.float64),
        )
        object.__setattr__(
            self,
            "portfolio_returns",
            pd.Series(s_arr.copy(), index=dates.copy(), name=series.name),
        )
        object.__setattr__(self, "final_weights", tuple(float(x) for x in final))
        object.__setattr__(self, "parameters", normalized)

    def to_dict(self) -> dict[str, Any]:
        return {
            "param_ids": list(self.param_ids),
            "dates": [d.strftime("%Y-%m-%d") for d in self.dates],
            "weights_history": [
                [float(x) for x in row] for row in self.weights_history.to_numpy(dtype=np.float64)
            ],
            "portfolio_returns": [
                float(x) for x in self.portfolio_returns.to_numpy(dtype=np.float64)
            ],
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
    """M5 路线②无前视驱动：``weights_history[t]=w_t``、``portfolio[t]=w_t·r_t``、``update(r_t)``→w_{t+1}。"""
    if not isinstance(trial_returns, TrialReturns):
        raise CalibrationError(
            f"trial_returns 必须为 TrialReturns，当前={type(trial_returns).__name__}"
        )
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

    values = trial_returns.values  # (K, T) read-only
    k, t_len = int(values.shape[0]), int(values.shape[1])
    dates = trial_returns.dates
    if initial_weights is None:
        weights = np.full(k, 1.0 / k, dtype=np.float64)
    else:
        weights = _validate_simplex(initial_weights, k, label="initial_weights")
    weights_arr = np.empty((t_len, k), dtype=np.float64)
    port_arr = np.empty(t_len, dtype=np.float64)
    for t in range(t_len):
        weights_arr[t, :] = weights
        r_t = np.array(values[:, t], dtype=np.float64, copy=True)
        portfolio_return = float(np.dot(weights, r_t))
        if not math.isfinite(portfolio_return):
            raise CalibrationError(f"组合收益非有限（t={t}, policy={name}）")
        port_arr[t] = portfolio_return
        new_weights = update_fn(r_t, date=dates[t].strftime("%Y-%m-%d"))
        weights = _validate_simplex(
            new_weights, k, label=f"policy.update 返回值（t={t}, policy={name}）"
        )

    weights_df = pd.DataFrame(
        np.array(weights_arr, dtype=np.float64, copy=True),
        index=dates.copy(),
        columns=list(trial_returns.param_ids),
    )
    port_series = pd.Series(
        np.array(port_arr, dtype=np.float64, copy=True),
        index=dates.copy(),
        name="portfolio_return",
    )
    return NoRegretEnsembleResult(
        param_ids=trial_returns.param_ids,
        dates=dates,
        weights_history=weights_df,
        portfolio_returns=port_series,
        final_weights=tuple(float(x) for x in weights),
        policy_name=name,
        parameters=params,
    )
