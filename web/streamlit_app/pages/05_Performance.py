"""
Page 5: Performance Analytics
=============================

U-UI-1：指标由 ``core.metrics``（单一实现）+ Sortino/Calmar 派生，全部来自真实快照。
Brinson 归因需要行业/基准归因产物，本页显式标注未采集。
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from web.streamlit_app import data
from web.streamlit_app.run_context import (
    fmt_money,
    fmt_num,
    fmt_pct,
    metric_card,
    require_run,
    show_gaps,
)

MONTH_LABELS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def render() -> None:
    st.markdown(
        '<div class="section-header">📈 Performance Analytics</div>', unsafe_allow_html=True
    )
    run = require_run()
    if run is None:
        return

    metrics = data.metrics_of(run.snapshots)
    nav_frame = data.drawdown_series(run.snapshots)
    monthly = data.monthly_returns(run.snapshots)
    trade_stats = data.trade_stats(run.trades)

    if not metrics:
        st.caption("未采集：portfolio_snapshots.csv 缺失或不足两行，无法计算指标。")
        show_gaps(run)
        return

    # ── 指标卡 ────────────────────────────────────────────────────────────────
    cards = [
        (
            "Sharpe",
            fmt_num(metrics.get("sharpe_ratio")),
            "positive" if (metrics.get("sharpe_ratio") or 0) >= 0 else "negative",
        ),
        (
            "Sortino",
            fmt_num(metrics.get("sortino_ratio")),
            "positive" if (metrics.get("sortino_ratio") or 0) >= 0 else "negative",
        ),
        ("Calmar", fmt_num(metrics.get("calmar_ratio")), ""),
        (
            "年化收益",
            fmt_pct(metrics.get("annual_return")),
            "positive" if (metrics.get("annual_return") or 0) >= 0 else "negative",
        ),
        ("年化波动", fmt_pct(metrics.get("annual_volatility")), ""),
        ("最大回撤", fmt_pct(metrics.get("max_drawdown")), "negative"),
    ]
    columns = st.columns(6)
    for column, (label, value, tone) in zip(columns, cards):
        with column:
            metric_card(label, value, tone=tone)

    st.caption(
        "口径：日频快照 NAV；无风险利率 3%/年；Sortino 用日收益下行标准差；"
        "Calmar = 年化收益 / |最大回撤|。指标实现复用 `core.metrics.compute_metrics`。"
    )
    n_periods = int(metrics.get("n_periods") or 0)
    if n_periods < 20:
        st.warning(
            f"样本仅 {n_periods} 个交易日：年化收益 / 年化波动 / Sharpe 会被显著放大，"
            "仅供冒烟检查，不可作为策略结论。"
        )

    # ── 净值曲线 ──────────────────────────────────────────────────────────────
    st.markdown("### 📈 净值曲线")
    if nav_frame.empty:
        st.caption("未采集。")
    else:
        st.line_chart(nav_frame, x="date", y="nav", color="#00d4ff")

    # ── 月度收益热力 ──────────────────────────────────────────────────────────
    st.markdown("### 🗓️ 月度收益热力")
    if monthly.empty:
        st.caption("未采集：有效月数不足两个月。")
    else:
        shown = monthly.copy()
        shown.columns = [MONTH_LABELS[month - 1] for month in shown.columns]
        st.dataframe(
            shown.style.background_gradient(cmap="RdYlGn", axis=None).format("{:.2%}"),
            use_container_width=True,
        )

    # ── 最大回撤区间 ──────────────────────────────────────────────────────────
    st.markdown("### 📉 最大回撤区间（Top 3）")
    drawdowns = data.top_drawdowns(run.snapshots)
    if drawdowns.empty:
        st.caption("未采集：净值不足或期间无回撤。")
    else:
        shown_dd = drawdowns.copy()
        shown_dd["drawdown"] = shown_dd["drawdown"].map(lambda value: fmt_pct(value))
        st.dataframe(shown_dd, use_container_width=True, hide_index=True)

    # ── 滚动 Sharpe ───────────────────────────────────────────────────────────
    st.markdown("### 📊 滚动 Sharpe")
    window = st.slider("窗口（交易日）", 20, 120, 60)
    rolling = data.rolling_sharpe(run.snapshots, window=window)
    if rolling.empty:
        st.caption(f"未采集：快照数不足 {window + 1} 个交易日。")
    else:
        st.line_chart(rolling, x="date", y="sharpe", color="#8b5cf6")

    # ── 交易统计 ──────────────────────────────────────────────────────────────
    st.markdown("### 📋 交易统计（trades.csv）")
    if not trade_stats:
        st.caption("未采集：trades.csv 缺失或为空。")
    else:
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            metric_card("成交笔数", str(trade_stats.get("n_trades", "—")))
        with c2:
            metric_card(
                "买入 / 卖出", f"{trade_stats.get('n_buy', 0)} / {trade_stats.get('n_sell', 0)}"
            )
        with c3:
            metric_card("成交额合计", fmt_money(trade_stats.get("amount_sum")))
        with c4:
            metric_card("成本合计", fmt_money(trade_stats.get("cost_sum")))

    # ── 未采集项 ──────────────────────────────────────────────────────────────
    st.markdown("### 🔍 Brinson 归因（未采集）")
    st.info(
        "行业/个股/交互三因子归因需要基准权重与行业分类的逐期归因产物；"
        "当前 run 目录未包含该数据。如需归因，请以 `agents/` 的归因模块离线运行并落盘后接入。"
    )

    show_gaps(run)
