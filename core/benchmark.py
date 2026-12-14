"""基准数据链路（O-A13-1）。

口径来源：RESEARCH K-3（逐期主动收益）+ OS-1/OS-2（双实现锚点）。
官方指数点位未实现：不在 SUPPORTED_BENCHMARK_SOURCES 内的 token 在 setup 期
显式 ValueError，不静默降级（DESIGN D-OA13-1 / D-OA13-2）。
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from core.attribution import create_benchmark_from_universe
from core.metrics import ANNUALIZATION_DAYS

BENCHMARK_UNIVERSE_EQUAL = "universe_equal_weight"
BENCHMARK_UNIVERSE_MKTCAP = "universe_mktcap_weight"
SUPPORTED_BENCHMARK_SOURCES = frozenset({BENCHMARK_UNIVERSE_EQUAL, BENCHMARK_UNIVERSE_MKTCAP})
# 年化 TE 低于该阈值视为退化（恒定主动收益的浮点噪声，Step 10 P2-2 落回）：
# 精确判零无法拦截 1e-16 量级的 TE，会让 IR 放大到 1e16 并写进「可对外」报告。
IR_TE_EPSILON = 1e-12
# 预留：官方指数源（如 "index:000300.SH"）待指数 pkl 数据接入后在此注册（O-OA13-2）

BENCHMARK_METHOD: dict[str, object] = {
    "annualization_days": ANNUALIZATION_DAYS,
    "equal_weight": "mean(daily returns of buyable constituents), skipna",
    "mktcap_weight": "sum(r_i*mktcap_i)/sum(mktcap_i) over valid constituents",
    "alignment": "date intersection; drop NaN either side; no ffill; require >=2",
    "active_return": "portfolio_return - benchmark_return (per period, arithmetic)",
    "tracking_error": "std(active_return, ddof=1)*sqrt(252)",
    "information_ratio": "mean(active_return)*252/tracking_error (TE<=1e-12 -> 0.0)",
    "benchmark_total_return": "(1+b).prod()-1 over aligned periods",
    "excess_return_geometric": "(1+portfolio_aligned)/(1+benchmark)-1",
}


def validate_benchmark_source(source: str | None, *, mktcap_available: bool) -> None:
    """setup 期校验（D-OA13-2）：未支持 token / 缺 mktcap → ValueError。"""
    if source is None:
        return
    if source not in SUPPORTED_BENCHMARK_SOURCES:
        raise ValueError(
            "benchmark 仅支持 universe 代理基准 "
            f"{sorted(SUPPORTED_BENCHMARK_SOURCES)}；官方指数点位未实现（接口预留）"
        )
    if source == BENCHMARK_UNIVERSE_MKTCAP and not mktcap_available:
        raise ValueError("benchmark=universe_mktcap_weight 需要配置 mktcap_file")


def build_benchmark_returns(
    source: str,
    universe_returns: pd.DataFrame,
    *,
    buyable: pd.DataFrame | None = None,
    mktcap: pd.DataFrame | None = None,
) -> pd.Series:
    """构造基准日收益（D-OA13-1/3）：mask 外与缺失成分不参与；不 ffill。

    「可买」语义随 next_day_tradable_mode：oracle 模式下 buyable 含次日
    可交易口径（universe_filter_clean.py L494-495），默认 ignored 仅当日
    （DESIGN Step 4 P3-1 披露；本函数不做口径改写，与掩码原样一致）。
    """
    eligible = universe_returns.where(buyable) if buyable is not None else universe_returns
    if source == BENCHMARK_UNIVERSE_EQUAL:
        # 复用既有函数（闭 G-OA13-2）：weights=None → 逐行均值
        return create_benchmark_from_universe(eligible)
    if source == BENCHMARK_UNIVERSE_MKTCAP:
        if mktcap is None:  # setup 已拦截；此处为防御性契约
            raise ValueError("市值加权基准需要 mktcap 面板")
        weights = mktcap.where(eligible.notna())
        denom = weights.sum(axis=1).replace(0.0, np.nan)
        normalized = weights.div(denom, axis=0)
        return (eligible * normalized).sum(axis=1, min_count=1)
    raise ValueError(f"未支持的 benchmark 源: {source!r}")


def compute_active_metrics(
    portfolio_returns: pd.Series,
    benchmark_returns: pd.Series,
    *,
    periods: int = ANNUALIZATION_DAYS,
) -> dict[str, float | int]:
    """逐期主动收益指标（D-OA13-4/5/6）。

    对齐 = 日期交集 + 双侧 dropna；``benchmark_excluded_periods`` 按组合侧期数计。
    有效期 <2 时只返回计数字段（不伪造指标）；退化 TE（<= ``IR_TE_EPSILON``）时 IR 返回 0.0。
    """
    frame = pd.DataFrame({"portfolio": portfolio_returns, "benchmark": benchmark_returns}).dropna()
    n = int(len(frame))
    result: dict[str, float | int] = {
        "benchmark_periods": n,
        "benchmark_excluded_periods": int(len(portfolio_returns) - n),
    }
    if n < 2:
        return result
    active = frame["portfolio"] - frame["benchmark"]
    portfolio_total = float((1.0 + frame["portfolio"]).prod() - 1.0)
    benchmark_total = float((1.0 + frame["benchmark"]).prod() - 1.0)
    tracking_error = float(active.std(ddof=1) * np.sqrt(periods))
    active_annual = float(active.mean() * periods)
    result.update(
        {
            "benchmark_total_return": benchmark_total,
            "portfolio_aligned_total_return": portfolio_total,
            "excess_return_arithmetic": float(active.sum()),
            "excess_return_geometric": float(
                (1.0 + portfolio_total) / (1.0 + benchmark_total) - 1.0
            ),
            "active_return_annual": active_annual,
            "tracking_error": tracking_error,
            "information_ratio": (
                active_annual / tracking_error if tracking_error > IR_TE_EPSILON else 0.0
            ),
        }
    )
    return result
