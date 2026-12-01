"""
Page 3: Signal & Exposure
=========================

U-UI-1：trace 产物**不含因子原始值**（factor_files 未进 trace），
因此本页展示真实可得的三类数据——信号、目标权重、持仓暴露——
并显式标注「因子 IC / 相关矩阵 / 衰减」为未采集，不以随机数代替。
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from web.streamlit_app import data
from web.streamlit_app.run_context import fmt_money, fmt_num, metric_card, require_run, show_gaps


def _day_frame(run: data.RunData) -> pd.DataFrame:
    day = run.trace_frames.get("day")
    if day is None or day.empty:
        return pd.DataFrame()
    frame = day.copy()
    for column in ("signal", "target_weight", "target_qty", "position_value", "position_qty"):
        if column in frame.columns:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame["date"] = frame.get("date", pd.Series(dtype=str)).astype(str)
    return frame


def _daily_timeline(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty:
        return pd.DataFrame(columns=["date", "target_weight_sum", "target_qty_positive"])
    grouped = frame.groupby("date", as_index=False).agg(
        target_weight_sum=("target_weight", "sum"),
        target_qty_positive=("target_qty", lambda values: int((values.fillna(0) > 0).sum())),
    )
    return grouped


def render() -> None:
    st.markdown(
        '<div class="section-header">📊 Signal &amp; Exposure</div>', unsafe_allow_html=True
    )
    run = require_run()
    if run is None:
        return

    frame = _day_frame(run)
    summary = data.signal_summary(run.trace_frames)

    if frame.empty:
        st.caption("未采集：trace_day.csv 缺失或为空（需以 --audit-trace-dir 运行回测）。")
        show_gaps(run)
        return

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        metric_card("覆盖标的", str(summary.get("n_stocks", "—")))
    with col2:
        metric_card("覆盖交易日", str(summary.get("n_dates", "—")))
    with col3:
        metric_card("信号均值", fmt_num(summary.get("signal_mean"), 4))
    with col4:
        metric_card("目标权重合计（日均）", fmt_num(summary.get("target_weight_mean_per_day"), 4))

    # ── 信号分布 ──────────────────────────────────────────────────────────────
    st.markdown("### 📈 信号分布（trace_day.signal）")
    signal = frame["signal"].dropna() if "signal" in frame.columns else pd.Series(dtype=float)
    if signal.empty:
        st.caption("未采集：trace_day 无有效 signal 值。")
    else:
        bins = min(20, max(5, int(signal.nunique())))
        counts = pd.cut(signal, bins=bins).value_counts().sort_index()
        chart = pd.DataFrame(
            {"区间": [str(index) for index in counts.index], "数量": counts.to_numpy()}
        )
        st.bar_chart(chart, x="区间", y="数量", color="#00d4ff")

    # ── 目标权重与持仓数时序 ──────────────────────────────────────────────────
    st.markdown("### 🎯 目标权重与目标持仓数（逐日）")
    timeline = _daily_timeline(frame)
    if timeline.empty:
        st.caption("未采集：无法按日聚合。")
    else:
        st.line_chart(
            timeline,
            x="date",
            y=["target_weight_sum", "target_qty_positive"],
            color=["#00d4ff", "#10b981"],
        )

    # ── 最新持仓暴露 ──────────────────────────────────────────────────────────
    st.markdown("### 💼 最新交易日持仓暴露（Top 15）")
    exposure = data.exposure_by_stock(run.trace_frames)
    if exposure.empty:
        st.caption("未采集：trace_day 无持仓市值（可能为空仓或缺少 position_value）。")
    else:
        shown = exposure.copy()
        shown["position_qty"] = shown["position_qty"].fillna(0).astype("int64")
        shown["position_value"] = shown["position_value"].map(fmt_money)
        st.dataframe(shown, use_container_width=True, hide_index=True)

    # ── 掩码统计 ──────────────────────────────────────────────────────────────
    st.markdown("### 🚦 可交易 / 可买 / 可卖掩码（记录口径）")
    masks = data.mask_stats(run.trace_frames)
    if not masks:
        st.caption("未采集：trace_day 无掩码列。")
    else:
        rows = [
            {
                "掩码": name,
                "True": detail["true"],
                "False": detail["false"],
                "空值（非目标行）": detail["blank"],
                "已记录": detail["recorded"],
            }
            for name, detail in masks.items()
        ]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    # ── 未采集项（显式声明）───────────────────────────────────────────────────
    st.markdown("### 🧪 因子检验（未采集）")
    st.info(
        "因子 IC、IC IR、因子相关矩阵与衰减曲线需要 `factor_files` 原始因子值；"
        "trace 产物只记录信号与目标，不含因子截面。本页不生成模拟数据——"
        "如需因子检验，请用 `core/factor.py` + 因子库离线运行。"
    )

    show_gaps(run)
