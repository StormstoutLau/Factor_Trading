"""
Factor Trading v3.2 — Streamlit Dashboard
=========================================

Multi-page quant dashboard (Bloomberg Terminal dark theme).

U-UI-1：数据源已切换为**真实 run 产物**（``portfolio_snapshots.csv`` /
``trades.csv`` / ``trace_*.csv`` / ``manifest.json``），不再使用演示数据。
若某分项产物缺失，页面显式标注「未采集」，不以 0 代替。

Usage:
    streamlit run web/streamlit_app/main.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure project root is on sys.path
_project_root = Path(__file__).resolve().parents[2]
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

import streamlit as st

from web.streamlit_app import data as run_data

# ── Page Config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Factor Trading v3.2",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Dark Theme CSS ───────────────────────────────────────────────────────────
st.markdown(
    """
<style>
    /* Bloomberg Terminal inspired dark theme */
    :root {
        --bg-primary: #0a0e1a;
        --bg-card: #141824;
        --text-primary: #e2e8f0;
        --accent-cyan: #00d4ff;
        --accent-green: #10b981;
        --accent-red: #ef4444;
    }
    .stApp { background-color: #0a0e1a; }
    .metric-card {
        background: #141824;
        border: 1px solid #2a3040;
        border-radius: 8px;
        padding: 16px;
        margin: 4px 0;
    }
    .metric-value { font-size: 28px; font-weight: 700; color: #00d4ff; }
    .metric-label { font-size: 12px; color: #64748b; text-transform: uppercase; }
    .positive { color: #10b981; }
    .negative { color: #ef4444; }
    .section-header {
        color: #00d4ff;
        font-size: 18px;
        font-weight: 600;
        border-bottom: 1px solid #2a3040;
        padding-bottom: 8px;
        margin: 24px 0 12px 0;
    }
</style>
""",
    unsafe_allow_html=True,
)

# ── Sidebar Header ───────────────────────────────────────────────────────────
st.sidebar.markdown(
    """
<div style="text-align:center; padding:16px 0;">
    <h1 style="color:#00d4ff; font-size:24px; margin:0;">📊 Factor Trading</h1>
    <p style="color:#64748b; font-size:12px; margin:4px 0;">v3.2 — Multi-Agent Quant Framework</p>
</div>
""",
    unsafe_allow_html=True,
)

st.sidebar.markdown("---")

# ── Run Selector（U-UI-1：真实产物）───────────────────────────────────────────
st.sidebar.markdown("### 📁 Run 目录")


def _short(path: str) -> str:
    try:
        return str(Path(path).relative_to(run_data.ROOT))
    except ValueError:
        return path


_auto_runs = [str(found) for found in run_data.find_runs()]
_manual = st.sidebar.text_input(
    "手动路径（可选，优先于自动发现）",
    value="",
    key="run_manual",
    placeholder="outputs/my_run 或绝对路径",
)

if _manual.strip():
    selected_run = _manual.strip()
elif _auto_runs:
    selected_run = st.sidebar.selectbox(
        "自动发现（按修改时间排序）",
        _auto_runs,
        index=0,
        format_func=_short,
        key="run_auto",
    )
else:
    selected_run = ""
    st.sidebar.caption("未发现 run 产物。可手动填写路径，或先执行一次回测。")

st.session_state.run_path = selected_run

if selected_run:
    _run = run_data.load_run(selected_run)
    _range = _run.date_range()
    st.sidebar.caption(
        f"{len(_run.snapshots)} 个快照 · {len(_run.trades)} 笔成交"
        + (f" · {_range[0]} ~ {_range[1]}" if _range else "")
    )
    if _run.residual is not None:
        _mark = "✅" if _run.alignment_ok else "❌"
        st.sidebar.caption(f"{_mark} 对齐残差 {_run.residual:.2e}")
    if _run.git_commit():
        st.sidebar.caption(f"commit `{_run.git_commit()}`")

st.sidebar.markdown("---")

# Navigation state
if "nav_page" not in st.session_state:
    st.session_state.nav_page = "📋 Overview"

pages = {
    "📋 Overview": "Run 概览：日期区间、净值、订单成交与对齐状态",
    "🚀 Backtest Runner": "CLI 配置预览与已发现 run 列表",
    "📊 Factor Analysis": "信号、目标权重、持仓暴露与掩码统计",
    "🛡️ Risk Monitor": "回撤、集中度、换手与资金部署",
    "📈 Performance": "指标、净值、月度收益、回撤区间与交易统计",
}

selected = st.sidebar.radio(
    "Navigation",
    list(pages.keys()),
    format_func=lambda x: f"{x}",
    index=0,
    label_visibility="collapsed",
)

st.sidebar.markdown("---")
st.sidebar.caption(pages[selected])

# ── Route to Page ────────────────────────────────────────────────────────────
st.session_state.nav_page = selected

page_modules = {
    "📋 Overview": "pages.01_Overview",
    "🚀 Backtest Runner": "pages.02_Backtest_Runner",
    "📊 Factor Analysis": "pages.03_Factor_Analysis",
    "🛡️ Risk Monitor": "pages.04_Risk_Monitor",
    "📈 Performance": "pages.05_Performance",
}

module_name = page_modules[selected]
try:
    __import__(module_name)
    mod = sys.modules[module_name]
    if hasattr(mod, "render"):
        mod.render()
    else:
        st.error(f"Page module `{module_name}` missing `render()` function.")
except ImportError as e:
    st.error(f"Failed to load page: {e}")
