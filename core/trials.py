"""试验登记与多重检验校正（U-P051b-8）。

纯函数核：无 I/O、无全局写、无随机源。全部量为 **per-period（非年化）**，
与 ``core.metrics`` 的年化口径**不同**（见 ``TRIALS_METHOD``）。

DSR 口径来自单一第三方官方文档（**单源**，见 DESIGN O-6；原文付费墙未回读；
本模块**不 import** 任何第三方实现，仅用 numpy / scipy）：
``DSR = PSR(SR0)``，``SR0 = expected_max_sharpe_ratio(N, sigma, mu=0.0)``。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, Sequence

import numpy as np
import pandas as pd
from scipy.stats import kurtosis, norm, skew

from core.metrics import ANNUALIZATION_DAYS

EULER_MASCHERONI = 0.5772156649015329
MIN_PSR_OBSERVATIONS = 3
_EULER_E = float(np.e)

TRIALS_METHOD: dict[str, str] = {
    "snapshot_returns": "nav(date, keep='last').pct_change().dropna()（公开函数，analytics 与 engine 共用）",
    "per_period_risk_free_rate": "risk_free_rate_annual / annualization_days",
    "per_period_sharpe": "mean(r - rf_p) / std(r, ddof=1)  # 非 METRICS_METHOD.sharpe_ratio",
    "trial_sharpe_ratio_std": "总体标准差 ddof=0（试验集合为穷举）；SR0 对该口径敏感",
    "expected_max_sharpe_ratio": (
        "mu + sigma*[(1-gamma)*Zinv(1-1/N) + gamma*Zinv(1-1/(N*e))]; "
        "N==1 or sigma==0 -> mu（守卫先于求值：Zinv(0) = -inf）"
    ),
    "probabilistic_sharpe_ratio": (
        "Z[(sr - sr_benchmark)*sqrt(T-1)/sqrt(1 - g3*sr + (g4-1)/4*sr^2)]; "
        "g3=skew(bias=False), g4=Pearson kurtosis(fisher=False, bias=False, 正态=3); "
        "T<3 or 无离散 or 方差调整<=0 -> NaN"
    ),
    "deflated_sharpe_ratio": "PSR(SR0)，SR0 = expected_max_sharpe_ratio(N, sigma, mu=0.0)",
    "n_trials": "有效试验数（调用方提供；本模块不持有逐条数组）",
    "n_attempts": "审计次数（含失败）；n_trials <= n_attempts",
}


class SnapshotLike(Protocol):
    """``snapshot_returns`` 的最小入参协议：只要求 ``date`` 与 ``total_value``。"""

    date: pd.Timestamp
    total_value: float


@dataclass(frozen=True)
class TrialsContext:
    """一次搜索的试验上下文（由调用方注入）。

    **仅携带汇总统计**（Step 4 复审 P1-1）：本对象会随 ``BacktestConfig`` 进入
    ``manifest.config``（``core/manifest.py`` 对 dataclass 逐字段递归序列化），
    若携带全量试验 Sharpe 数组，N=5000 时 manifest 膨胀约 72 KB 且写双份。
    DSR 数学上只需 ``N`` / ``sigma`` / ``mu``。
    """

    search_id: str
    n_attempts: int  # 审计次数（含失败）
    n_trials: int  # 有效试验数（有限 Sharpe 的条数）
    trial_sharpe_ratio_mean: float  # per-period；仅报告展示，**不参与 SR0**（DSR 约定 mu≡0）
    trial_sharpe_ratio_std: float  # per-period、ddof=0（总体标准差）
    annualization_days: int = ANNUALIZATION_DAYS


@dataclass(frozen=True)
class TrialsResult:
    """``evaluate_trials`` 的汇总输出（全部为标量，可直接落 ``additional_info``）。"""

    search_id: str | None
    n_attempts: int | None
    n_trials: int | None
    sr0: float | None
    dsr: float | None
    method: (
        str | None
    )  # "dsr" | "none_single_trial" | "insufficient_trials" | "no_dispersion" | None
    corrected: bool


def snapshot_returns(snapshots: Sequence[SnapshotLike]) -> pd.Series:
    """组合日收益（唯一口径）：按 ``date`` 建 Series → 唯一日期 ``keep="last"`` →
    ``pct_change().dropna()``。

    **回退点**：若该函数行为与原分支不一致，回退为保留原分支并在本模块另建副本（须同步 T-R6）。
    """
    if len(snapshots) == 0:
        return pd.Series(dtype=float)
    dates = [snapshot.date for snapshot in snapshots]
    values = [float(snapshot.total_value) for snapshot in snapshots]
    nav = pd.Series(values, index=pd.DatetimeIndex(dates))
    nav = nav[~nav.index.duplicated(keep="last")]
    return nav.pct_change().dropna()


def per_period_sharpe(
    returns: Sequence[float] | np.ndarray, *, risk_free_rate_per_period: float
) -> float:
    """``mean(r - rf_p) / std(r, ddof=1)``；非有限值剔除后样本 < 2 或零方差 → ``NaN``。"""
    arr = np.asarray(returns, dtype=float)
    arr = arr[np.isfinite(arr)]
    if arr.size < 2:
        return float("nan")
    # 常数序列在浮点下 sd 可能只剩舍入噪声（>0），先按极差判零离散，避免产出虚假 Sharpe
    if float(np.ptp(arr)) == 0.0:
        return float("nan")
    sd = float(np.std(arr, ddof=1))
    if sd <= 0:
        return float("nan")
    return (float(np.mean(arr)) - float(risk_free_rate_per_period)) / sd


def expected_max_sharpe_ratio(
    n_trials: float,
    trial_sharpe_ratio_std: float,
    trial_sharpe_ratio_mean: float = 0.0,
) -> float:
    """期望最大 Sharpe（SR0）。

    守卫必须先于公式求值：``Z⁻¹(1-1/1) = -inf``，无守卫时 N=1 且 sigma>0 会产出
    ``-inf``，进而 ``PSR(-inf) = 0.0`` 被误判为有效 DSR（Step 4 探针）。

    Raises:
        ValueError: ``n_trials`` 非有限或 < 1；``trial_sharpe_ratio_std`` 非有限或 < 0；
            ``trial_sharpe_ratio_mean`` 非有限。
    """
    n = float(n_trials)
    sigma = float(trial_sharpe_ratio_std)
    mu = float(trial_sharpe_ratio_mean)
    if not np.isfinite(n) or n < 1:
        raise ValueError(f"n_trials 必须有限且 >= 1，当前={n_trials!r}")
    if not np.isfinite(sigma) or sigma < 0:
        raise ValueError(f"trial_sharpe_ratio_std 必须有限且 >= 0，当前={trial_sharpe_ratio_std!r}")
    if not np.isfinite(mu):
        raise ValueError(f"trial_sharpe_ratio_mean 必须有限，当前={trial_sharpe_ratio_mean!r}")
    if n == 1 or sigma == 0:
        return mu
    return float(
        mu
        + sigma
        * (
            (1 - EULER_MASCHERONI) * norm.ppf(1 - 1 / n)
            + EULER_MASCHERONI * norm.ppf(1 - 1 / (n * _EULER_E))
        )
    )


def probabilistic_sharpe_ratio(
    returns: Sequence[float] | np.ndarray,
    *,
    benchmark_sharpe_ratio: float = 0.0,
    risk_free_rate: float = 0.0,
) -> float:
    """PSR（per-period；``risk_free_rate`` 为**每期**无风险利率）。

    样本 < 3、无离散或方差调整为非正 → ``NaN``（不抛、不伪造）。
    """
    arr = np.asarray(returns, dtype=float)
    arr = arr[np.isfinite(arr)]
    if arr.size < MIN_PSR_OBSERVATIONS:
        return float("nan")
    # 常数序列在浮点下 sd 可能只剩舍入噪声（>0）：先按极差判零离散，
    # 否则三/四阶矩在近似恒定数据上发散（scipy 报 "Precision loss"）且结果不可信
    if float(np.ptp(arr)) == 0.0:
        return float("nan")
    sd = float(np.std(arr, ddof=1))
    if sd <= 0:
        return float("nan")
    sr = (float(np.mean(arr)) - float(risk_free_rate)) / sd
    g3 = float(skew(arr, bias=False))
    g4 = float(kurtosis(arr, fisher=False, bias=False))
    var_adj = 1.0 - g3 * sr + (g4 - 1.0) / 4.0 * sr * sr
    if not np.isfinite(var_adj) or var_adj <= 0:
        return float("nan")
    return float(
        norm.cdf((sr - float(benchmark_sharpe_ratio)) * np.sqrt(arr.size - 1) / np.sqrt(var_adj))
    )


def deflated_sharpe_ratio(
    returns: Sequence[float] | np.ndarray,
    *,
    n_trials: float,
    trial_sharpe_ratio_std: float,
    risk_free_rate: float = 0.0,
) -> float:
    """``PSR(SR0)``；``SR0`` 恒用 ``trial_sharpe_ratio_mean=0.0``（A3 调用约定）。"""
    sr0 = expected_max_sharpe_ratio(n_trials, trial_sharpe_ratio_std, 0.0)
    return probabilistic_sharpe_ratio(
        returns, benchmark_sharpe_ratio=sr0, risk_free_rate=risk_free_rate
    )


def _validate_context(context: TrialsContext) -> None:
    """入参守卫（不静默降级）；``n_trials == 0`` 由判定表第 6 行 fail-safe 处理。"""
    if not isinstance(context.search_id, str) or not context.search_id:
        raise ValueError(f"TrialsContext.search_id 必须为非空字符串，当前={context.search_id!r}")
    for name in ("n_attempts", "n_trials"):
        value = getattr(context, name)
        if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
            raise ValueError(f"TrialsContext.{name} 必须为整数，当前={value!r}")
    if context.n_attempts < 1:
        raise ValueError(f"TrialsContext.n_attempts 必须 >= 1，当前={context.n_attempts}")
    if context.n_trials < 0:
        raise ValueError(f"TrialsContext.n_trials 必须 >= 0，当前={context.n_trials}")
    if context.n_trials > context.n_attempts:
        raise ValueError(
            "TrialsContext.n_trials 不得超过 n_attempts："
            f"n_trials={context.n_trials}, n_attempts={context.n_attempts}"
        )
    if not np.isfinite(float(context.trial_sharpe_ratio_std)) or context.trial_sharpe_ratio_std < 0:
        raise ValueError(
            f"Trial sharpe std 必须有限且 >= 0，当前={context.trial_sharpe_ratio_std!r}"
        )
    if not np.isfinite(float(context.trial_sharpe_ratio_mean)):
        raise ValueError(f"Trial sharpe mean 必须有限，当前={context.trial_sharpe_ratio_mean!r}")
    if int(context.annualization_days) <= 0:
        raise ValueError(
            f"TrialsContext.annualization_days 必须 > 0，当前={context.annualization_days}"
        )


def evaluate_trials(
    returns: Sequence[float] | np.ndarray,
    context: TrialsContext | None,
    *,
    risk_free_rate_annual: float,
) -> TrialsResult:
    """按 DESIGN §3.1 七行判定表产出 ``TrialsResult``（fail-safe：默认与异常一律 ``corrected=False``）。

    分支顺序：未登记 → 有效试验数为 0 → 单次运行（无搜索）→ 搜了但不足 → 常规 DSR。
    """
    if context is None:
        return TrialsResult(None, None, None, None, None, None, False)
    _validate_context(context)
    rf_per_period = float(risk_free_rate_annual) / context.annualization_days

    if context.n_trials == 0:
        return TrialsResult(context.search_id, context.n_attempts, 0, None, None, None, False)

    if context.n_attempts == 1:  # 真无搜索（Step 4 P1-2：不用 n_trials == 1 判）
        dsr = probabilistic_sharpe_ratio(returns, risk_free_rate=rf_per_period)
        return TrialsResult(
            context.search_id,
            1,
            context.n_trials,
            0.0,
            dsr,
            "none_single_trial",
            bool(np.isfinite(dsr)),
        )

    if context.n_trials == 1:  # 搜了但只有一条有效 → 保留水印
        return TrialsResult(
            context.search_id,
            context.n_attempts,
            1,
            None,
            None,
            "insufficient_trials",
            False,
        )

    sr0 = expected_max_sharpe_ratio(context.n_trials, context.trial_sharpe_ratio_std, 0.0)
    dsr = probabilistic_sharpe_ratio(
        returns, benchmark_sharpe_ratio=sr0, risk_free_rate=rf_per_period
    )
    method = "no_dispersion" if context.trial_sharpe_ratio_std == 0 else "dsr"
    return TrialsResult(
        context.search_id,
        context.n_attempts,
        context.n_trials,
        sr0,
        dsr,
        method,
        bool(np.isfinite(dsr)),
    )
