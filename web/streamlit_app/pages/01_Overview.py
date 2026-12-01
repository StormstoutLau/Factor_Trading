"""
Page 1: Run Overview
====================

U-UI-1：数据来自真实 run 产物（快照 / 交易 / trace / manifest）；
缺失分项显式标注「未采集」，不以 0 代替。
"""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from web.streamlit_app import data
from web.streamlit_app.run_context import (
    fmt_exp,
    fmt_money,
    fmt_pct,
    metric_card,
    require_run,
    show_gaps,
)


def _order_table(order_summary: dict[str, Any]) -> pd.DataFrame:
    status_counts: dict[str, int] = order_summary.get("status_counts") or {}
    reject_counts: dict[str, int] = order_summary.get("reject_counts") or {}
    rows: list[dict[str, object]] = []
    for name, count in sorted(status_counts.items(), key=lambda item: -int(item[1])):
        rows.append({"类型": "订单状态", "取值": name, "数量": count})
    for name, count in sorted(reject_counts.items(), key=lambda item: -int(item[1])):
        rows.append({"类型": "拒单原因", "取值": name, "数量": count})
    if not rows:
        return pd.DataFrame(columns=["类型", "取值", "数量"])
    return pd.DataFrame(rows)


def render() -> None:
    st.markdown('<div class="section-header">📋 Run Overview</div>', unsafe_allow_html=True)
    run = require_run()
    if run is None:
        return

    metrics = data.metrics_of(run.snapshots)
    orders = data.order_summary(run.trace_frames)
    date_range = run.date_range()

    total_return = metrics.get("total_return")
    tone = "positive" if (total_return or 0) >= 0 else "negative"

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        metric_card(
            "日期区间",
            f"{date_range[0]} ~ {date_range[1]}" if date_range else "未采集",
        )
    with col2:
        metric_card("快照数", f"{len(run.snapshots)}")
    with col3:
        metric_card("期末 NAV", fmt_money(metrics.get("final_value")))
    with col4:
        metric_card("累计收益", fmt_pct(total_return), tone=tone)

    col5, col6, col7, col8 = st.columns(4)
    with col5:
        metric_card("订单", str(orders.get("orders", "未采集")))
    with col6:
        metric_card("成交", str(orders.get("fills", "未采集")))
    with col7:
        metric_card("成交额", fmt_money(orders.get("fill_amount")))
    with col8:
        metric_card(
            "对齐残差",
            fmt_exp(run.residual) if run.residual is not None else "未采集",
            tone="positive" if run.alignment_ok else "negative",
        )

    # ── Run 身份 ──────────────────────────────────────────────────────────────
    st.markdown('<div class="section-header">🪪 Run 身份</div>', unsafe_allow_html=True)
    identity = pd.DataFrame(
        [
            {"项": "目录", "值": run.name},
            {"项": "git commit", "值": run.git_commit() or "未采集"},
            {"项": "input_fingerprint", "值": run.fingerprint() or "未采集"},
            {
                "项": "trace schema",
                "值": str(run.trace_payload.get("schema_version", "未采集")),
            },
            {
                "项": "trace 核心产物",
                "值": "齐全" if run.trace_core_ok else "缺失（见下方缺口）",
            },
        ]
    )
    st.dataframe(identity, use_container_width=True, hide_index=True)

    # ── 订单分布 ──────────────────────────────────────────────────────────────
    st.markdown('<div class="section-header">📦 订单与拒单分布</div>', unsafe_allow_html=True)
    table = _order_table(orders)
    if table.empty:
        st.caption("未采集：trace_order.csv 缺失或为空。")
    else:
        st.dataframe(table, use_container_width=True, hide_index=True)

    # ── 架构（静态描述，非运行数据）───────────────────────────────────────────
    with st.expander("🏗️ 框架分层（静态说明，非运行数据）", expanded=False):
        st.code(
            """
┌──────────────────────────────────────────────────────┐
│                  APPLICATION LAYER                    │
│  CLI Runner  │  Streamlit Dashboard  │  trace.html    │
├──────────────────────────────────────────────────────┤
│               ANALYTICS & AGENTS LAYER                │
│  Lifecycle / OOS  │  Virtual Account  │  Attribution  │
├──────────────────────────────────────────────────────┤
│                  CORE ENGINE LAYER                    │
│  Engine V2  │  Factor Pipeline  │  Optimizer (BL/HRP) │
│  Execution  │  Risk Overlay     │  Safety Guards      │
├──────────────────────────────────────────────────────┤
│                     DATA LAYER                        │
│  DataManager  │  Factor_DB(Parquet) │  Trace Collector│
└──────────────────────────────────────────────────────┘
            """,
            language=None,
        )
        st.caption("运行数据全部来自左侧所选 run 目录；本块仅描述代码分层，不含运行数字。")

    show_gaps(run)
