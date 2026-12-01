"""
Page 4: Risk Monitor
====================

U-UI-1：全部指标由真实快照 / 成交计算（回撤、现金占比、集中度、换手近似）。
P-052 的五维 Guard 状态需要实盘 run 的 safety 产物，本页显式标注未采集。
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


def render() -> None:
    st.markdown('<div class="section-header">🛡️ Risk Monitor</div>', unsafe_allow_html=True)
    run = require_run()
    if run is None:
        return

    metrics = data.metrics_of(run.snapshots)
    drawdown = data.drawdown_series(run.snapshots)
    concentration = data.concentration(run.snapshots)
    orders = data.order_summary(run.trace_frames)

    current_dd = float(drawdown["drawdown"].iloc[-1]) if not drawdown.empty else None
    max_dd = metrics.get("max_drawdown")
    cash_ratio = (
        float(concentration["cash_ratio"].iloc[-1])
        if not concentration.empty and concentration["cash_ratio"].notna().any()
        else None
    )
    position_count = (
        int(concentration["position_count"].iloc[-1])
        if not concentration.empty and concentration["position_count"].notna().any()
        else None
    )

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        metric_card(
            "当前回撤", fmt_pct(current_dd), tone="negative" if (current_dd or 0) < 0 else ""
        )
    with col2:
        metric_card("最大回撤", fmt_pct(max_dd), tone="negative")
    with col3:
        metric_card("现金占比（最新）", fmt_pct(cash_ratio))
    with col4:
        metric_card(
            "持仓数量（最新）", str(position_count) if position_count is not None else "未采集"
        )

    # ── 回撤曲线 ──────────────────────────────────────────────────────────────
    st.markdown("### 📉 回撤曲线")
    if drawdown.empty:
        st.caption("未采集：portfolio_snapshots.csv 缺失或不足两行。")
    else:
        st.area_chart(drawdown, x="date", y="drawdown", color="#ef4444")

    # ── 资金部署与集中度 ──────────────────────────────────────────────────────
    st.markdown("### 🎯 资金部署与持仓数量")
    if concentration.empty:
        st.caption("未采集：快照缺少 cash / position_count。")
    else:
        st.line_chart(
            concentration,
            x="date",
            y=["cash_ratio", "position_count"],
            color=["#f59e0b", "#00d4ff"],
        )

    # ── 换手近似 ──────────────────────────────────────────────────────────────
    st.markdown("### 🔁 换手（近似口径）")
    fill_amount = orders.get("fill_amount")
    avg_nav = float(drawdown["nav"].mean()) if not drawdown.empty else None
    if fill_amount is None or avg_nav is None or avg_nav <= 0:
        st.caption("未采集：需 trace_fill.csv（成交额）与快照净值同时存在。")
    else:
        turnover = float(fill_amount) / avg_nav
        st.metric("累计成交额 / 平均净值", f"{turnover:.2f}x")
        st.caption(
            "口径：trace_fill 全部成交额 ÷ 快照平均总市值；非年化、未区分买卖方向，"
            "仅作规模感受，不等同于组合换手率定义。"
        )

    # ── Guard 状态（未采集）───────────────────────────────────────────────────
    st.markdown("### 🧱 实盘安全 Guard（未采集）")
    st.info(
        "P-052 的五维 Guard（kill switch / 网关事前风控 / 账户熔断 / 合规报告 / 审计）"
        "仅在 `live/` 实盘运行路径产生状态；回测 run 产物中不含 Guard 结果。"
        "本页不生成模拟 Guard 状态。"
    )

    # ── 交易成本 ──────────────────────────────────────────────────────────────
    st.markdown("### 💸 成本")
    c1, c2, c3 = st.columns(3)
    with c1:
        metric_card("成交额合计", fmt_money(orders.get("fill_amount")))
    with c2:
        metric_card("交易笔数", str(orders.get("fills", "未采集")))
    with c3:
        metric_card("平均单笔金额", fmt_money(orders.get("avg_amount")))

    if not orders.get("avg_amount"):
        st.caption("未采集：trades.csv 缺失或为空。")
    else:
        st.caption("平均单笔金额来自 trades.csv 的 amount 列。")

    st.markdown("### 📊 快照明细（最近 20 行）")
    if run.snapshots.empty:
        st.caption("未采集。")
    else:
        tail = run.snapshots.tail(20).copy()
        for column in ("cash", "total_value", "daily_return", "cumulative_return"):
            if column in tail.columns:
                tail[column] = pd.to_numeric(tail[column], errors="coerce").map(
                    lambda value: fmt_num(value, 4)
                )
        st.dataframe(tail, use_container_width=True, hide_index=True)

    show_gaps(run)
