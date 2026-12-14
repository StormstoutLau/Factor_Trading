"""回测偏差声明（P-011 D6）。

设计依据：DESIGN_backtest_validation.md §4.3。本模块定义"本回测**不声称**什么"，
字段全部来自运行时状态或能力常量；禁止在报告里就地硬编码 ``True``。
"""

from __future__ import annotations

from typing import Any, Mapping

from core.metrics import SHARPE_METHOD

SCHEMA_VERSION = "1.0"

# 能力常量：随能力实现而修改，禁止在调用处硬编码
PIT_SUPPORTED = False
MULTIPLE_TESTING_SUPPORTED = False
BENCHMARK_SUPPORTED = True  # universe 代理基准已实现；官方指数点位未实现（core/benchmark.py）
WALK_FORWARD_AVAILABLE = True

# 已知限制文案（A-13）：KNOWN_LIMITATIONS 与水印原因共用同一真值源，
# 避免两条文案在声明与水印之间漂移（DESIGN D-A13-2 / Step 4 P2-1）
_LIMITATION_NO_MULTI_TESTING = "未做多重检验校正（无 trials 登记）"
_LIMITATION_NO_PIT = "数据层无 point-in-time 版本轴"
_LIMITATION_NO_BENCHMARK = "基准仅支持股票池代理（等权/市值加权），不支持官方指数点位"
_LIMITATION_V2_LOT_BUFFER = "V2 目标持仓为整数股且含 0.985 现金缓冲系数"
_LIMITATION_V3_FILTER = "V3 为筛选器定位：同日收盘成交、无风控/待执行队列"

KNOWN_LIMITATIONS = [
    _LIMITATION_NO_MULTI_TESTING,
    _LIMITATION_NO_PIT,
    _LIMITATION_NO_BENCHMARK,
    _LIMITATION_V2_LOT_BUFFER,
    _LIMITATION_V3_FILTER,
]

# 研究内参水印（A-13）：缺基准实现或缺多重检验校正时，报告产物强制带水印
RESEARCH_WATERMARK_TEXT = "研究内参，仅供内部研究，不可对外发布"

_WATERMARK_REASON_TEXT: dict[str, str] = {
    "benchmark_unsupported": _LIMITATION_NO_BENCHMARK,
    "multiple_testing_unsupported": _LIMITATION_NO_MULTI_TESTING,
}


def build_validation_declaration(
    *,
    risk_free_rate: float,
    universe_report: Mapping[str, Any],
    execution_timing: str,
    benchmark_configured: bool = False,
    benchmark_applied: bool = False,
) -> dict[str, Any]:
    """构造可被第三方复核的偏差声明。

    Args:
        risk_free_rate: 本run 实际使用的年化无风险利率。
        universe_report: ``engine_v2._universe_report()`` 的输出。
        execution_timing: 成交时点口径（V2 = ``"next_open"``）。
        benchmark_configured: 是否配置了基准（仅登记，不声称可比）。
        benchmark_applied: 本次是否产出可对齐的相对指标（per-run 可比性的唯一来源）。

    Returns:
        声明字典（键集固定，见 DESIGN §4.3）。
    """
    survivorship_source = universe_report.get("survivorship") or "unknown"
    return {
        "schema_version": SCHEMA_VERSION,
        "multiple_testing": {"corrected": MULTIPLE_TESTING_SUPPORTED, "n_trials": None},
        "survivorship": {
            "corrected": survivorship_source == "corrected",
            "source": survivorship_source,
        },
        "pit_data": PIT_SUPPORTED,
        "benchmark": {
            "configured": bool(benchmark_configured),
            # per-run：能力具备且本次真的算出可对齐的主动指标（O-A13-1 D-OA13-7）
            "comparable": bool(BENCHMARK_SUPPORTED and benchmark_applied),
        },
        "out_of_sample": {
            "walk_forward_available": WALK_FORWARD_AVAILABLE,
            "used_in_this_run": False,
        },
        "risk_free_rate": float(risk_free_rate),
        "sharpe_method": SHARPE_METHOD,
        "execution_timing": execution_timing,
        "known_limitations": list(KNOWN_LIMITATIONS),
    }


def requires_research_watermark() -> bool:
    """缺基准实现或缺多重检验校正时，报告必须带「研究内参」水印。"""
    return not (BENCHMARK_SUPPORTED and MULTIPLE_TESTING_SUPPORTED)


def build_research_watermark() -> dict[str, Any]:
    """构造结构化水印（报告产物与 ``additional_info`` 共用）。

    条件由能力常量派生：``BENCHMARK_SUPPORTED`` 与 ``MULTIPLE_TESTING_SUPPORTED``
    同时为 True 时水印自动消失，调用点无需改动。

    Returns:
        键集固定 4 键：``required`` / ``text`` / ``reasons`` / ``reasons_text``。
    """
    reasons: list[str] = []
    if not BENCHMARK_SUPPORTED:
        reasons.append("benchmark_unsupported")
    if not MULTIPLE_TESTING_SUPPORTED:
        reasons.append("multiple_testing_unsupported")
    return {
        "required": requires_research_watermark(),
        "text": RESEARCH_WATERMARK_TEXT if reasons else None,
        "reasons": reasons,
        "reasons_text": [_WATERMARK_REASON_TEXT[reason] for reason in reasons],
    }
