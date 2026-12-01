"""页面共享的「当前 run」上下文与展示辅助（U-UI-1）。

各页统一通过 ``require_run()`` 取数，避免每页各写一套路径解析；
格式化函数统一「缺口显示 ``—``」而非 0（对应缺口不当 0 纪律）。
"""

from __future__ import annotations

from typing import Any

import streamlit as st

from web.streamlit_app import data

EMPTY = "—"


def current_run() -> data.RunData | None:
    """读取 session 中选定的 run；未选择返回 ``None``。"""
    path = st.session_state.get("run_path")
    if not path:
        return None
    return data.load_run(str(path))


def require_run() -> data.RunData | None:
    """取当前 run；未选择时给出统一引导并返回 ``None``。"""
    run = current_run()
    if run is None:
        st.warning(
            "未选择 run 目录。请在左侧「Run 目录」中选择，或手动填写含 "
            "`portfolio_snapshots.csv` / `trace_day.csv` 的目录。"
        )
        return None
    return run


def show_gaps(run: data.RunData) -> None:
    """缺口展示（缺口不当 0：显式列出缺失产物）。"""
    if not run.missing:
        return
    with st.expander(f"⚠️ 缺失产物 {len(set(run.missing))} 项（相关分项已标注为未采集）"):
        st.dataframe(data.list_missing(run), use_container_width=True, hide_index=True)


# ── 格式化（缺口一律 ``—``，不写成 0）──────────────────────────────────────────


def fmt_pct(value: Any, digits: int = 2) -> str:
    if value is None:
        return EMPTY
    try:
        return f"{float(value) * 100:.{digits}f}%"
    except (TypeError, ValueError):
        return EMPTY


def fmt_num(value: Any, digits: int = 2) -> str:
    if value is None:
        return EMPTY
    try:
        return f"{float(value):.{digits}f}"
    except (TypeError, ValueError):
        return EMPTY


def fmt_money(value: Any) -> str:
    if value is None:
        return EMPTY
    try:
        return f"{float(value):,.0f}"
    except (TypeError, ValueError):
        return EMPTY


def fmt_exp(value: Any) -> str:
    if value is None:
        return EMPTY
    try:
        return f"{float(value):.2e}"
    except (TypeError, ValueError):
        return EMPTY


def metric_card(label: str, value: str, *, tone: str = "") -> None:
    """统一指标卡（tone: ``positive`` / ``negative`` / 空）。"""
    color = {"positive": "#10b981", "negative": "#ef4444"}.get(tone, "#00d4ff")
    st.markdown(
        f"""
    <div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value" style="color:{color};">{value}</div>
    </div>
    """,
        unsafe_allow_html=True,
    )
