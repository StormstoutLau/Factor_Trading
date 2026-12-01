"""
Page 2: Backtest Runner
=======================

U-UI-1：本页不执行长任务（Streamlit 不适合），而是
① 生成可复制的 CLI 命令；② 列出已发现的真实 run 产物。
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from web.streamlit_app import data
from web.streamlit_app.run_context import fmt_money, fmt_pct, require_run, show_gaps


def _runs_table(limit: int = 10) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for path in data.find_runs()[:limit]:
        run = data.load_run(path)
        metrics = data.metrics_of(run.snapshots)
        date_range = run.date_range()
        rows.append(
            {
                "run": run.name,
                "区间": f"{date_range[0]} ~ {date_range[1]}" if date_range else "—",
                "快照": len(run.snapshots),
                "成交": len(run.trades),
                "期末 NAV": fmt_money(metrics.get("final_value")),
                "累计收益": fmt_pct(metrics.get("total_return")),
                "对齐": ("✅" if run.alignment_ok else ("—" if run.residual is None else "❌")),
            }
        )
    if not rows:
        return pd.DataFrame(columns=["run", "区间", "快照", "成交", "期末 NAV", "累计收益", "对齐"])
    return pd.DataFrame(rows)


def render() -> None:
    st.markdown('<div class="section-header">🚀 Backtest Runner</div>', unsafe_allow_html=True)
    st.caption("回测在终端执行（支持并行 / 长任务）；本页负责配置预览与已发现 run 的浏览。")

    # ── Configuration ─────────────────────────────────────────────────────────
    st.markdown("### ⚙️ 配置（生成 CLI 命令）")

    col1, col2 = st.columns(2)
    with col1:
        data_dir = st.text_input("数据目录（--data-dir）", value="./demo_data")
        output_dir = st.text_input("输出目录（--audit-trace-dir）", value="outputs/run_demo")
        initial_capital = st.number_input(
            "Initial Capital",
            min_value=100_000,
            value=10_000_000,
            step=1_000_000,
            format="%d",
        )
    with col2:
        start_date = st.text_input("Start Date", value="2020-01-01")
        end_date = st.text_input("End Date", value="2024-12-31")
        trace_full = st.checkbox("写全 universe 行（--audit-trace-full）", value=False)
        manifest = st.checkbox("写 manifest.json（--write-manifest 若 CLI 支持）", value=True)

    st.markdown("### 🎯 优化器与成本（仅预览，实际以配置文件为准）")
    c1, c2, c3 = st.columns(3)
    with c1:
        opt_method = st.selectbox(
            "Optimizer",
            [
                "equal_weight",
                "min_variance",
                "mean_variance",
                "risk_parity",
                "black_litterman",
                "hrp",
            ],
            index=0,
        )
    with c2:
        rebalance_freq = st.selectbox(
            "Rebalance", ["monthly", "weekly", "daily", "quarterly"], index=0
        )
    with c3:
        commission = st.number_input("Commission Rate", value=0.0003, format="%.4f", step=0.0001)

    st.markdown("---")
    command = (
        f'python cli.py run --data-dir "{data_dir}" '
        f"--start-date {start_date} --end-date {end_date} "
        f"--capital {initial_capital} --optimizer {opt_method} "
        f"--rebalance {rebalance_freq} --commission {commission} "
        f'--audit-trace-dir "{output_dir}"' + (" --audit-trace-full" if trace_full else "")
    )
    st.code(command, language="powershell")
    st.caption(
        f"预览参数：capital={initial_capital:,} / {start_date}~{end_date} / "
        f"{opt_method} / {rebalance_freq} / commission={commission:.4f}"
        + (" / manifest=on" if manifest else "")
    )
    st.info(
        "执行完成后回到本页（或在左侧选择新目录），即可在 Overview / Risk / Performance 页看到真实数据。"
    )

    # ── Discovered Runs ───────────────────────────────────────────────────────
    st.markdown("### 📜 已发现的 Run（按修改时间，最多 10 个）")
    table = _runs_table()
    if table.empty:
        st.caption("未发现 run 产物。执行上面的命令后重新选择目录。")
    else:
        st.dataframe(table, use_container_width=True, hide_index=True)
        st.caption("切换左侧「Run 目录」即可查看对应 run 的详情。")

    run = require_run()
    if run is not None:
        show_gaps(run)
