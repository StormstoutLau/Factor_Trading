"""性能分析模块 - 基于Backtest_Opus_2.0架构

提供完整的回测性能分析功能：
- 收益指标计算
- 风险指标计算
- 交易指标分析
- 可视化图表生成
- 详细报告输出
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Mapping, Optional

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from core.benchmark import compute_active_metrics
from core.metrics import DEFAULT_RISK_FREE_RATE, compute_metrics
from core.tracker import PortfolioSnapshot
from core.trials import TrialsContext, TrialsResult, evaluate_trials, snapshot_returns
from core.validation import build_research_watermark

logger = logging.getLogger(__name__)

# 设置中文字体
plt.rcParams["font.sans-serif"] = ["SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


class PerformanceAnalyzer:
    """性能分析器

    负责计算和分析回测的各项性能指标。
    """

    def __init__(self, risk_free_rate: float = DEFAULT_RISK_FREE_RATE):
        """初始化性能分析器

        Args:
            risk_free_rate: 年化无风险利率（P-011 D5；原硬编码 0.03）
        """
        self.snapshots: list[PortfolioSnapshot] = []
        self.trades_df: Optional[pd.DataFrame] = None
        self.benchmark_returns: Optional[pd.Series] = None
        self.trials_context: Optional[TrialsContext] = None
        self.risk_free_rate = float(risk_free_rate)
        logger.info("性能分析器初始化完成")

    def set_data(self, snapshots: list[PortfolioSnapshot], trades_df: pd.DataFrame):
        """设置分析数据

        Args:
            snapshots: 组合快照列表
            trades_df: 交易记录DataFrame
        """
        self.snapshots = snapshots
        self.trades_df = trades_df
        logger.info(f"设置分析数据: {len(snapshots)}个快照, {len(trades_df)}笔交易")

    def set_benchmark_returns(self, returns: pd.Series) -> None:
        """注入基准日收益（可选；未注入 = 现状路径）。"""
        self.benchmark_returns = returns

    def set_trials_context(self, context: Optional[TrialsContext]) -> None:
        """注入试验上下文（U-P051b-8；可选；未注入 = 不做多重检验校正）。

        用 setter 而非给 ``generate_report`` 加形参，保住方法签名锁（DESIGN D-10）。
        """
        self.trials_context = context

    def calculate_performance_metrics(self) -> dict[str, Any]:
        """计算性能指标

        Returns:
            性能指标字典
        """
        if not self.snapshots:
            return {}

        # 提取数据
        dates = [s.date for s in self.snapshots]
        total_values = [s.total_value for s in self.snapshots]
        daily_returns = [s.daily_return for s in self.snapshots if not pd.isna(s.daily_return)]
        cumulative_returns = [s.cumulative_return for s in self.snapshots]

        if not daily_returns:
            return {}

        # compute_metrics 的契约要求 N >= 2；单点序列无统计意义，按"无指标"处理
        if len(total_values) < 2:
            return {}

        # 单一口径（P-011 D5）：收益/波动/夏普/最大回撤由 core.metrics 唯一定义。
        # 差异说明：波动改为 N-1 个差分收益（原含首日 0 收益会低估）；回撤统一非负量级。
        metrics = compute_metrics(total_values, risk_free_rate=self.risk_free_rate)
        total_return = metrics.total_return
        annual_return = metrics.annual_return
        annual_volatility = metrics.annual_volatility
        risk_free_rate = metrics.risk_free_rate
        sharpe_ratio = metrics.sharpe_ratio
        max_drawdown = metrics.max_drawdown
        n_days = metrics.n_periods

        # 索提诺比率（下行风险，快照口径）
        downside_returns = [r for r in daily_returns if r < 0]
        downside_volatility = np.std(downside_returns) * np.sqrt(252) if downside_returns else 0
        sortino_ratio = (
            (annual_return - risk_free_rate) / downside_volatility if downside_volatility > 0 else 0
        )

        # 最大回撤持续期（快照口径，仅用于 duration 统计）
        cumulative_values = [1 + r for r in cumulative_returns]
        peak = np.maximum.accumulate(cumulative_values)
        drawdown = (peak - cumulative_values) / peak
        drawdown_periods = self._calculate_drawdown_periods(drawdown)
        max_drawdown_duration = np.max(drawdown_periods) if drawdown_periods.size > 0 else 0

        # 卡尔玛比率
        calmar_ratio = annual_return / max_drawdown if max_drawdown > 0 else 0

        # 胜率
        win_rate = (
            len([r for r in daily_returns if r > 0]) / len(daily_returns) if daily_returns else 0
        )

        # 盈亏比
        winning_returns = [r for r in daily_returns if r > 0]
        losing_returns = [r for r in daily_returns if r < 0]
        avg_win = np.mean(winning_returns) if winning_returns else 0
        avg_loss = np.mean(losing_returns) if losing_returns else 0
        win_loss_ratio = -avg_win / avg_loss if avg_loss != 0 else 0

        # 交易指标
        trade_metrics = self._calculate_trade_metrics()

        # 基准与超额指标（O-A13-1）：仅注入基准时计算；组合收益口径统一走 core.trials.snapshot_returns
        # （U-P051b-8 DV-2：与本批 trials 路径共用同一 helper，行为不变）
        active_metrics: dict[str, float | int] = {}
        if self.benchmark_returns is not None:
            active_metrics = compute_active_metrics(
                snapshot_returns(self.snapshots), self.benchmark_returns
            )

        return {
            # 收益指标
            "total_return": total_return,
            "annual_return": annual_return,
            "cumulative_return_series": cumulative_returns,
            # 风险指标
            "annual_volatility": annual_volatility,
            "max_drawdown": max_drawdown,
            "max_drawdown_duration": max_drawdown_duration,
            "downside_volatility": downside_volatility,
            # 风险调整收益指标
            "sharpe_ratio": sharpe_ratio,
            "sortino_ratio": sortino_ratio,
            "calmar_ratio": calmar_ratio,
            "risk_free_rate": risk_free_rate,
            # 其他指标
            "win_rate": win_rate,
            "win_loss_ratio": win_loss_ratio,
            "avg_win": avg_win,
            "avg_loss": avg_loss,
            # 交易指标
            **trade_metrics,
            # 基准与超额指标（仅注入基准时出现）
            **active_metrics,
            # 基础信息
            "trading_days": n_days,
            "start_date": dates[0] if dates else None,
            "end_date": dates[-1] if dates else None,
        }

    def _calculate_drawdown_periods(self, drawdown) -> np.ndarray:
        """计算回撤持续期

        Args:
            drawdown: 回撤序列 (list, np.ndarray, or pd.Series)

        Returns:
            回撤持续期序列
        """
        # 【修复E14】统一转换为numpy数组
        drawdown_arr = np.asarray(drawdown)
        in_drawdown = drawdown_arr > 0
        drawdown_periods = []
        current_period = 0

        for is_dd in in_drawdown:
            if is_dd:
                current_period += 1
            else:
                if current_period > 0:
                    drawdown_periods.append(current_period)
                current_period = 0

        if current_period > 0:
            drawdown_periods.append(current_period)

        return np.array(drawdown_periods) if drawdown_periods else np.array([0])

    def _calculate_trade_metrics(self) -> dict[str, Any]:
        """计算交易指标

        Returns:
            交易指标字典
        """
        if self.trades_df is None or self.trades_df.empty:
            return {
                "total_trades": 0,
                "buy_trades": 0,
                "sell_trades": 0,
                "turnover_rate": 0,
                "avg_trade_cost": 0,
            }

        # 基础交易统计
        total_trades = len(self.trades_df)
        buy_trades = len(self.trades_df[self.trades_df["side"] == "BUY"])
        sell_trades = len(self.trades_df[self.trades_df["side"] == "SELL"])

        # 换手率
        if self.snapshots:
            total_values = [s.total_value for s in self.snapshots]
            avg_portfolio_value = np.mean(total_values)
            total_trade_amount = self.trades_df["amount"].sum()
            turnover_rate = (
                total_trade_amount / (avg_portfolio_value * len(self.snapshots))
                if avg_portfolio_value > 0
                else 0
            )
        else:
            turnover_rate = 0

        # 平均交易成本
        avg_trade_cost = self.trades_df["cost"].mean() if not self.trades_df["cost"].empty else 0

        return {
            "total_trades": total_trades,
            "buy_trades": buy_trades,
            "sell_trades": sell_trades,
            "turnover_rate": turnover_rate,
            "avg_trade_cost": avg_trade_cost,
            "total_trade_amount": total_trade_amount if "total_trade_amount" in locals() else 0,
        }

    def generate_monthly_returns_heatmap(
        self, output_path: Optional[Path] = None
    ) -> Optional[plt.Figure]:
        """生成月度收益热图

        Args:
            output_path: 输出路径

        Returns:
            matplotlib图形对象
        """
        if not self.snapshots:
            logger.warning("没有快照数据，无法生成月度收益热图")
            return None

        # 构建月度收益数据
        dates = [s.date for s in self.snapshots]
        daily_returns = [s.daily_return for s in self.snapshots]

        returns_df = pd.DataFrame({"date": dates, "return": daily_returns})
        returns_df.set_index("date", inplace=True)

        # 按年月分组计算累计收益
        monthly_returns = (
            returns_df["return"]
            .groupby([returns_df.index.year, returns_df.index.month])
            .apply(lambda x: (1 + x).prod() - 1)
        )

        # 转换为透视表
        monthly_pivot = monthly_returns.unstack(fill_value=0)

        # 动态生成月份列名
        month_names = [f"{i}月" for i in sorted(monthly_pivot.columns)]
        monthly_pivot.columns = month_names
        monthly_pivot.index.name = "年份"

        # 绘制热图
        plt.figure(figsize=(12, 8))
        sns.heatmap(monthly_pivot, annot=True, fmt=".2%", cmap="RdYlGn", center=0)
        plt.title("月度收益热图")
        plt.tight_layout()

        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches="tight")
            logger.info(f"月度收益热图已保存: {output_path}")

        return plt.gcf()

    def generate_performance_chart(
        self, output_path: Optional[Path] = None
    ) -> Optional[plt.Figure]:
        """生成性能图表

        Args:
            output_path: 输出路径

        Returns:
            matplotlib图形对象
        """
        if not self.snapshots:
            logger.warning("没有快照数据，无法生成性能图表")
            return None

        # 提取数据
        dates = [s.date for s in self.snapshots]
        total_values = [s.total_value for s in self.snapshots]
        cumulative_returns = [s.cumulative_return for s in self.snapshots]

        # 创建子图
        fig, axes = plt.subplots(3, 1, figsize=(15, 12))

        # 净值曲线
        axes[0].plot(dates, total_values, "b-", linewidth=2)
        axes[0].set_title("组合净值曲线")
        axes[0].set_ylabel("组合净值")
        axes[0].grid(True, alpha=0.3)

        # 累计收益曲线
        axes[1].plot(dates, [r * 100 for r in cumulative_returns], "g-", linewidth=2)
        axes[1].set_title("累计收益率曲线")
        axes[1].set_ylabel("累计收益率 (%)")
        axes[1].grid(True, alpha=0.3)

        # 回撤曲线
        cumulative_values = [1 + r for r in cumulative_returns]
        peak = np.maximum.accumulate(cumulative_values)
        drawdown = (peak - cumulative_values) / peak * 100

        axes[2].fill_between(dates, drawdown, 0, alpha=0.3, color="red")
        axes[2].plot(dates, drawdown, "r-", linewidth=1)
        axes[2].set_title("回撤曲线")
        axes[2].set_ylabel("回撤 (%)")
        axes[2].set_xlabel("日期")
        axes[2].grid(True, alpha=0.3)

        plt.tight_layout()

        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches="tight")
            logger.info(f"性能图表已保存: {output_path}")

        return fig

    def generate_report(self, output_dir: Path) -> dict[str, Any]:
        """生成完整报告

        Args:
            output_dir: 输出目录

        Returns:
            报告数据
        """
        # 确保输出目录存在
        output_dir.mkdir(parents=True, exist_ok=True)

        # 计算性能指标
        metrics = self.calculate_performance_metrics()

        # 多重检验校正（U-P051b-8）：未登记 trials → corrected=False，零新增行为
        trials_result = evaluate_trials(
            snapshot_returns(self.snapshots),
            self.trials_context,
            risk_free_rate_annual=self.risk_free_rate,
        )

        # 研究内参水印（A-13）：由能力常量 + per-run 入参派生，所有调用方强制生效（D-A13-5）
        watermark = build_research_watermark(multiple_testing_applied=trials_result.corrected)

        # 生成图表
        performance_chart_path = output_dir / "performance_chart.png"
        self.generate_performance_chart(performance_chart_path)

        monthly_heatmap_path = output_dir / "monthly_returns_heatmap.png"
        self.generate_monthly_returns_heatmap(monthly_heatmap_path)

        # 生成文本报告
        report_path = output_dir / "performance_report.txt"
        self._generate_text_report(metrics, report_path, watermark, trials_result)

        # 生成CSV报告
        csv_report_path = output_dir / "performance_metrics.csv"
        self._generate_csv_report(metrics, csv_report_path, watermark, trials_result)

        report_data = {
            "metrics": metrics,
            "charts": {
                "performance_chart": performance_chart_path,
                "monthly_heatmap": monthly_heatmap_path,
            },
            "reports": {"text_report": report_path, "csv_report": csv_report_path},
            "research_watermark": watermark,
        }

        logger.info(f"完整报告已生成到: {output_dir}")
        return report_data

    def _generate_text_report(
        self,
        metrics: dict[str, Any],
        output_path: Path,
        watermark: Optional[Mapping[str, Any]] = None,
        trials_result: Optional[TrialsResult] = None,
    ):
        """生成文本报告

        Args:
            metrics: 性能指标
            output_path: 输出路径
            watermark: 研究内参水印（A-13；``required`` 为真时写首部 banner）
            trials_result: 试验校正结果（U-P051b-8；仅 ``corrected`` 为真时写「多重检验校正」节）
        """
        with open(output_path, "w", encoding="utf-8") as f:
            if watermark and watermark.get("required"):
                f.write("=" * 60 + "\n")
                f.write(f"[研究内参] {watermark['text']}\n")
                f.write("原因：" + "；".join(watermark["reasons_text"]) + "\n")
                f.write("详见 results.additional_info.validation_declaration\n")
                f.write("=" * 60 + "\n\n")
            f.write("回测性能报告\n")
            f.write("=" * 50 + "\n\n")

            # 基础信息
            f.write("基础信息\n")
            f.write("-" * 20 + "\n")
            f.write(f"回测期间: {metrics.get('start_date')} 至 {metrics.get('end_date')}\n")
            f.write(f"交易天数: {metrics.get('trading_days', 0)}\n\n")

            # 收益指标
            f.write("收益指标\n")
            f.write("-" * 20 + "\n")
            f.write(f"累计收益率: {metrics.get('total_return', 0):.2%}\n")
            f.write(f"年化收益率: {metrics.get('annual_return', 0):.2%}\n")
            f.write(f"胜率: {metrics.get('win_rate', 0):.2%}\n")
            f.write(f"盈亏比: {metrics.get('win_loss_ratio', 0):.2f}\n\n")

            # 风险指标
            f.write("风险指标\n")
            f.write("-" * 20 + "\n")
            f.write(f"年化波动率: {metrics.get('annual_volatility', 0):.2%}\n")
            f.write(f"最大回撤: {metrics.get('max_drawdown', 0):.2%}\n")
            f.write(f"最大回撤持续期: {metrics.get('max_drawdown_duration', 0)}天\n\n")

            # 风险调整收益指标
            f.write("风险调整收益指标\n")
            f.write("-" * 20 + "\n")
            f.write(f"夏普比率: {metrics.get('sharpe_ratio', 0):.3f}\n")
            f.write(f"索提诺比率: {metrics.get('sortino_ratio', 0):.3f}\n")
            f.write(f"卡尔玛比率: {metrics.get('calmar_ratio', 0):.3f}\n\n")

            # 基准与超额指标（O-A13-1）：仅当相对指标可用时出现
            if metrics.get("benchmark_periods", 0) >= 2:
                f.write("基准与超额指标\n")
                f.write("-" * 20 + "\n")
                f.write(f"基准累计收益率: {metrics.get('benchmark_total_return', 0):.2%}\n")
                f.write(
                    "组合同期累计收益率: "
                    f"{metrics.get('portfolio_aligned_total_return', 0):.2%}\n"
                )
                f.write(f"超额收益（算术）: {metrics.get('excess_return_arithmetic', 0):.2%}\n")
                f.write(f"超额收益（几何）: {metrics.get('excess_return_geometric', 0):.2%}\n")
                f.write(f"年化主动收益: {metrics.get('active_return_annual', 0):.2%}\n")
                f.write(f"跟踪误差（年化）: {metrics.get('tracking_error', 0):.2%}\n")
                f.write(f"信息比率: {metrics.get('information_ratio', 0):.3f}\n")
                f.write(
                    f"对齐期数: {metrics.get('benchmark_periods', 0)}"
                    f"（剔除 {metrics.get('benchmark_excluded_periods', 0)} 期）\n\n"
                )

            # 交易指标
            f.write("交易指标\n")
            f.write("-" * 20 + "\n")
            f.write(f"总交易次数: {metrics.get('total_trades', 0)}\n")
            f.write(f"买入交易: {metrics.get('buy_trades', 0)}\n")
            f.write(f"卖出交易: {metrics.get('sell_trades', 0)}\n")
            f.write(f"换手率: {metrics.get('turnover_rate', 0):.2%}\n")
            f.write(f"平均交易成本: {metrics.get('avg_trade_cost', 0):.2f}\n")

            # 多重检验校正（U-P051b-8）：仅本 run 真的完成校正时出现
            if trials_result is not None and trials_result.corrected:
                f.write("\n多重检验校正\n")
                f.write("-" * 20 + "\n")
                f.write(f"搜索标识: {trials_result.search_id}\n")
                f.write(f"试验次数（含失败）: {trials_result.n_attempts}\n")
                f.write(f"有效试验数: {trials_result.n_trials}\n")
                f.write(f"期望最大 Sharpe（SR₀）: {trials_result.sr0:.6f}\n")
                f.write(f"偏差校正后 Sharpe 概率（DSR）: {trials_result.dsr:.6f}\n")
                f.write(f"方法: {trials_result.method}\n")

    def _generate_csv_report(
        self,
        metrics: dict[str, Any],
        output_path: Path,
        watermark: Optional[Mapping[str, Any]] = None,
        trials_result: Optional[TrialsResult] = None,
    ):
        """生成CSV报告

        Args:
            metrics: 性能指标
            output_path: 输出路径
            watermark: 研究内参水印（A-13；``required`` 为真时写表头后首数据行）
            trials_result: 试验校正结果（U-P051b-8；仅 ``corrected`` 为真时写「多重检验校正」节）
        """
        # 准备CSV数据（列 2 既可能是数值也可能是文本；显式 Any 避免 mypy 推断成 list[str]）
        csv_data: list[list[Any]] = []

        # 研究内参水印（A-13）：表头后第一数据行（D-A13-8）
        if watermark and watermark.get("required"):
            csv_data.append(["研究内参（不可对外发布）", "", "；".join(watermark["reasons_text"])])

        # 收益指标
        csv_data.append(["收益指标", "", ""])
        csv_data.append(["累计收益率", f"{metrics.get('total_return', 0):.2%}", ""])
        csv_data.append(["年化收益率", f"{metrics.get('annual_return', 0):.2%}", ""])
        csv_data.append(["胜率", f"{metrics.get('win_rate', 0):.2%}", ""])
        csv_data.append(["盈亏比", f"{metrics.get('win_loss_ratio', 0):.2f}", ""])
        csv_data.append(["", "", ""])

        # 风险指标
        csv_data.append(["风险指标", "", ""])
        csv_data.append(["年化波动率", f"{metrics.get('annual_volatility', 0):.2%}", ""])
        csv_data.append(["最大回撤", f"{metrics.get('max_drawdown', 0):.2%}", ""])
        csv_data.append(["最大回撤持续期", f"{metrics.get('max_drawdown_duration', 0)}天", ""])
        csv_data.append(["", "", ""])

        # 风险调整收益指标
        csv_data.append(["风险调整收益指标", "", ""])
        csv_data.append(["夏普比率", f"{metrics.get('sharpe_ratio', 0):.3f}", ""])
        csv_data.append(["索提诺比率", f"{metrics.get('sortino_ratio', 0):.3f}", ""])
        csv_data.append(["卡尔玛比率", f"{metrics.get('calmar_ratio', 0):.3f}", ""])
        csv_data.append(["", "", ""])

        # 基准与超额指标（O-A13-1）：仅当相对指标可用时出现
        if metrics.get("benchmark_periods", 0) >= 2:
            csv_data.append(["基准与超额指标", "", ""])
            csv_data.append(
                ["基准累计收益率", f"{metrics.get('benchmark_total_return', 0):.2%}", ""]
            )
            csv_data.append(
                [
                    "组合同期累计收益率",
                    f"{metrics.get('portfolio_aligned_total_return', 0):.2%}",
                    "",
                ]
            )
            csv_data.append(
                ["超额收益（算术）", f"{metrics.get('excess_return_arithmetic', 0):.2%}", ""]
            )
            csv_data.append(
                ["超额收益（几何）", f"{metrics.get('excess_return_geometric', 0):.2%}", ""]
            )
            csv_data.append(["年化主动收益", f"{metrics.get('active_return_annual', 0):.2%}", ""])
            csv_data.append(["跟踪误差（年化）", f"{metrics.get('tracking_error', 0):.2%}", ""])
            csv_data.append(["信息比率", f"{metrics.get('information_ratio', 0):.3f}", ""])
            csv_data.append(["对齐期数", metrics.get("benchmark_periods", 0), ""])
            csv_data.append(["剔除期数", metrics.get("benchmark_excluded_periods", 0), ""])
            csv_data.append(["", "", ""])

        # 交易指标
        csv_data.append(["交易指标", "", ""])
        csv_data.append(["总交易次数", metrics.get("total_trades", 0), ""])
        csv_data.append(["买入交易", metrics.get("buy_trades", 0), ""])
        csv_data.append(["卖出交易", metrics.get("sell_trades", 0), ""])
        csv_data.append(["换手率", f"{metrics.get('turnover_rate', 0):.2%}", ""])
        csv_data.append(["平均交易成本", f"{metrics.get('avg_trade_cost', 0):.2f}", ""])

        # 多重检验校正（U-P051b-8）：仅本 run 真的完成校正时出现
        if trials_result is not None and trials_result.corrected:
            csv_data.append(["", "", ""])
            csv_data.append(["多重检验校正", "", ""])
            csv_data.append(["搜索标识", trials_result.search_id, ""])
            csv_data.append(["试验次数（含失败）", trials_result.n_attempts, ""])
            csv_data.append(["有效试验数", trials_result.n_trials, ""])
            csv_data.append(["期望最大 Sharpe（SR₀）", f"{trials_result.sr0:.6f}", ""])
            csv_data.append(["偏差校正后 Sharpe 概率（DSR）", f"{trials_result.dsr:.6f}", ""])
            csv_data.append(["方法", trials_result.method, ""])

        # 写入CSV
        df = pd.DataFrame(csv_data, columns=["指标名称", "数值", "备注"])
        df.to_csv(output_path, index=False, encoding="utf-8-sig")


def generate_report(
    snapshots: list[PortfolioSnapshot],
    trades_df: pd.DataFrame,
    output_dir: Path,
    *,
    risk_free_rate: float = DEFAULT_RISK_FREE_RATE,
    benchmark_returns: Optional[pd.Series] = None,
    trials_context: Optional[TrialsContext] = None,
) -> dict[str, Any]:
    """生成回测报告

    Args:
        snapshots: 组合快照列表
        trades_df: 交易记录DataFrame
        output_dir: 输出目录
        risk_free_rate: 年化无风险利率（P-011 D5）
        benchmark_returns: 基准日收益序列（可选；None = 不输出相对指标）
        trials_context: 试验上下文（U-P051b-8；可选；None = 不做多重检验校正）

    Returns:
        报告数据
    """
    analyzer = PerformanceAnalyzer(risk_free_rate)
    analyzer.set_data(snapshots, trades_df)
    if benchmark_returns is not None:
        analyzer.set_benchmark_returns(benchmark_returns)
    if trials_context is not None:
        analyzer.set_trials_context(trials_context)
    return analyzer.generate_report(output_dir)
