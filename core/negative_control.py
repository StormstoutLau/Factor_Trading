"""负对照 / 泄漏审计 harness（P-064a M7）。

设计依据：DESIGN_p064a §3.2 / IMPL_p064a §3.2。
- 泄漏 oracle：复用 core.lookahead.check_lookahead（delete + perturb；perturb 即未来扰动测试）；
- 安慰剂搜索：零漂移正态收益上重跑「选最优 + DSR」统计层；假阳性 = DSR >= 1-alpha。
纯函数/确定性（显式 seed/now），不写盘、不联网。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Mapping, Optional, Sequence

import numpy as np
import pandas as pd

from core.lookahead import LookaheadReport, check_lookahead
from core.trials import deflated_sharpe_ratio, per_period_sharpe

DEFAULT_PLACEBO_EXPERIMENTS = 200
DEFAULT_PLACEBO_TRIALS = 8
DEFAULT_PLACEBO_DAYS = 250
DEFAULT_PLACEBO_ALPHA = 0.05
DEFAULT_PLACEBO_SEED = 20261216
PLACEBO_RETURN_STD = 0.01
Z_CRITICAL_BOUND = 3.0
ORACLE_DATES = 12
ORACLE_CODES = ("000001", "000002")


@dataclass(frozen=True)
class LeakageOracleReport:
    passed: bool
    leaky_status: str
    safe_status: str
    leaky_report: LookaheadReport
    safe_report: LookaheadReport

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "leaky_status": self.leaky_status,
            "safe_status": self.safe_status,
            "leaky": self.leaky_report.to_dict(),
            "safe": self.safe_report.to_dict(),
        }


def _default_oracle_frames() -> dict[str, pd.DataFrame]:
    dates = pd.bdate_range("2024-01-02", periods=ORACLE_DATES)
    rows = np.arange(ORACLE_DATES, dtype=float)[:, None]
    cols = np.arange(len(ORACLE_CODES), dtype=float)[None, :]
    close = 10.0 + rows + 0.1 * cols
    return {"close": pd.DataFrame(close, index=dates, columns=list(ORACLE_CODES))}


def _leaky_signal(data: Mapping[str, pd.DataFrame], cut: pd.Timestamp) -> pd.Series:
    return data["close"].iloc[-1]


def _safe_signal(data: Mapping[str, pd.DataFrame], cut: pd.Timestamp) -> pd.Series:
    frame = data["close"]
    return frame.loc[frame.index <= cut].tail(3).mean()


def run_leakage_oracle(
    data: Optional[Mapping[str, pd.DataFrame]] = None,
    *,
    cut_points: Optional[Sequence[Any]] = None,
    now: Optional[datetime] = None,
) -> LeakageOracleReport:
    """泄漏 oracle（M7①）：leaky 必须 detected 且 safe 必须 no_difference 才 passed。"""
    frames = _default_oracle_frames() if data is None else data
    leaky_report = check_lookahead(frames, _leaky_signal, cut_points, now=now)
    safe_report = check_lookahead(frames, _safe_signal, cut_points, now=now)
    passed = leaky_report.status == "detected" and safe_report.status == "no_difference"
    return LeakageOracleReport(
        passed=passed,
        leaky_status=leaky_report.status,
        safe_status=safe_report.status,
        leaky_report=leaky_report,
        safe_report=safe_report,
    )


@dataclass(frozen=True)
class PlaceboAuditResult:
    n_experiments: int
    n_trials: int
    n_days: int
    alpha: float
    seed: int
    false_positives: int
    n_finite: int
    false_positive_rate: float
    max_rate: float
    passed: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "n_experiments": self.n_experiments,
            "n_trials": self.n_trials,
            "n_days": self.n_days,
            "alpha": self.alpha,
            "seed": self.seed,
            "false_positives": self.false_positives,
            "n_finite": self.n_finite,
            "false_positive_rate": self.false_positive_rate,
            "max_rate": self.max_rate,
            "passed": self.passed,
        }


def _require_int(value: Any, name: str, minimum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} 必须为 >= {minimum} 的整数: {value!r}")
    return value


def _require_alpha(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"alpha 必须为 (0, 0.5] 内的数: {value!r}")
    alpha = float(value)
    if not math.isfinite(alpha) or not 0.0 < alpha <= 0.5:
        raise ValueError(f"alpha 必须为 (0, 0.5] 内的有限数: {value!r}")
    return alpha


def run_placebo_audit(
    *,
    n_experiments: int = DEFAULT_PLACEBO_EXPERIMENTS,
    n_trials: int = DEFAULT_PLACEBO_TRIALS,
    n_days: int = DEFAULT_PLACEBO_DAYS,
    alpha: float = DEFAULT_PLACEBO_ALPHA,
    seed: int = DEFAULT_PLACEBO_SEED,
) -> PlaceboAuditResult:
    """安慰剂搜索（M7②，纯统计层）：零漂移正态收益 → 选最大 Sharpe → DSR；n_finite 守退化。"""
    n_exp = _require_int(n_experiments, "n_experiments", 1)
    n_tr = _require_int(n_trials, "n_trials", 2)
    n_d = _require_int(n_days, "n_days", 3)
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError(f"seed 必须为整数: {seed!r}")
    alpha_v = _require_alpha(alpha)
    false_positives = 0
    n_finite = 0
    for index in range(n_exp):
        rng = np.random.default_rng(seed + index)
        returns = rng.normal(0.0, PLACEBO_RETURN_STD, size=(n_tr, n_d))
        pairs: list[tuple[float, int]] = []
        for trial_index in range(n_tr):
            sr = per_period_sharpe(returns[trial_index], risk_free_rate_per_period=0.0)
            if np.isfinite(sr):
                pairs.append((float(sr), trial_index))
        if len(pairs) < 2:
            continue
        best_index = max(pairs, key=lambda item: item[0])[1]
        trial_std = float(np.std([item[0] for item in pairs], ddof=0))
        dsr = deflated_sharpe_ratio(
            returns[best_index],
            n_trials=len(pairs),
            trial_sharpe_ratio_std=trial_std,
            risk_free_rate=0.0,
        )
        if not np.isfinite(dsr):
            continue
        n_finite += 1
        if float(dsr) >= 1.0 - alpha_v:
            false_positives += 1
    rate = false_positives / n_exp
    max_rate = min(1.0, alpha_v + Z_CRITICAL_BOUND * math.sqrt(alpha_v * (1.0 - alpha_v) / n_exp))
    passed = n_finite == n_exp and rate <= max_rate
    return PlaceboAuditResult(
        n_experiments=n_exp,
        n_trials=n_tr,
        n_days=n_d,
        alpha=alpha_v,
        seed=seed,
        false_positives=false_positives,
        n_finite=n_finite,
        false_positive_rate=rate,
        max_rate=max_rate,
        passed=passed,
    )
