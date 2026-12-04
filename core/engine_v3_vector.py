"""
向量回测引擎 V3 - 高性能向量化因子筛选

定位: 快速因子预筛选工具 (Fast Factor Screening)
    - 用于快速评估因子信号的粗略表现，而非完整回测
    - 不支持完整回测所需的高级功能，仅做因子方向性验证

设计目标:
    1. 全向量化计算，避免逐日循环
    2. NumPy 数组操作，无 pandas 开销
    3. 与现有 engine_v2 兼容的接口
    4. 支持批量因子回测

性能预期:
    - 5000股 × 2500天：~10-30秒（对比 engine_v2 的 ~180秒）
    - @njit JIT 加速后：再平衡 0.10ms/次 (5000股)，指标 0.014ms/次 (2500天)

不支持的功能 (与 engine_v2 对比):
    - execution_policy: 无 T+1/T+0 执行策略抽象
    - pending_orders: 无待执行订单队列
    - risk_manager: 无止损/保证金/盯市风险检查
    - universe_filter: 无停牌/涨跌停/ST 过滤
    - signal_translator: 无信号→订单意图转换
    - multi_asset: 仅支持单一资产类型

何时使用 V3:
    - 快速筛选因子方向 (看因子收益是否为正)
    - 批量因子回测 (数百个因子并行评估)
    - 因子衰减分析 (IC decay, 换手率估算)

何时使用 V2:
    - 需要精确模拟 T+1 交易机制
    - 需要待执行订单队列和替补股票
    - 需要风险管理 (止损/保证金)
    - 需要多资产类型 (股票+期货)
    - 需要完整策略回测报告

选股语义 (A-01a):
    - long-only：只买 signal > 0 的标的；负信号不买。
    - n_stocks > top_n：在正信号中按 signal 降序取恰好 top_n；并列按股票索引升序。
    - n_stocks <= top_n：选全部正信号（与旧版一致）。
    - buyable 掩码在选股后应用；过滤后不补位。
    - 结果 limitations 块携带同日收盘 / 单一费率 / 无整手 / 无现金守卫 / 掩码状态。

时点与掩码 (A-01b1):
    - signal_lag 默认 1：再平衡日 i 用 signal[i-1] 决策、close[i] 成交；i-lag<0 不调仓。
    - signal_lag=0 复现 A-01a 的同 bar 行为。
    - mask_policy 默认 "reject"：buyable/sellable 任一缺失即 ValueError。
    - mask_policy="allow_missing"：全 True + 一次性 warning（旧行为逃生口）。
    - limitations schema 1.1 携带 signal_lag / signal_timing / masks_applied.policy。
"""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any, Optional, Dict

import numpy as np
import pandas as pd

try:
    from numba import njit

    _NUMBA_AVAILABLE = True
except ImportError:
    _NUMBA_AVAILABLE = False

    def njit(*args, **kwargs):
        """Fallback: 无 numba 时返回原始函数"""

        def decorator(fn):
            return fn

        if len(args) == 1 and callable(args[0]):
            return args[0]
        return decorator


from core.data_v3 import DataLoaderV3
from core.metrics import METRICS_METHOD

logger = logging.getLogger(__name__)

# A-01a/A-01b1 结果限制块：模块级常量（单一真相源）
V3_LIMITATION_SCHEMA_VERSION: str = "1.1"
V3_SELECTION_RULE: str = "long_only_signal_desc_top_n"
V3_TIE_BREAK: str = "signal_desc_index_asc"
V3_EXECUTION_TIMING: str = "same_close"
V3_SIGNAL_TIMING: str = "same_close"
V3_SIGNAL_TIMING_LAGGED: str = "lagged_close"
V3_COST_MODEL: str = "flat_rate"
V3_LOT_ROUNDING: bool = False
V3_CASH_GUARD: bool = False


# ============================================================
# Numba JIT 内核函数
# ============================================================


@njit
def _rebalance_kernel(
    positions: np.ndarray,
    cash: float,
    last_portfolio_value: float,
    signal: np.ndarray,
    prices: np.ndarray,
    buyable_mask: np.ndarray,
    sellable_mask: np.ndarray,
    top_n: int,
    cost_rate: float,
):
    """@njit 编译的再平衡计算内核

    Args:
        positions: 当前持仓 (1D, n_stocks)
        cash: 当前现金
        last_portfolio_value: 前一日组合价值
        signal: 当日信号 (1D, n_stocks)
        prices: 当日收盘价 (1D, n_stocks)
        buyable_mask: 可买入掩码 (1D bool, n_stocks)
        sellable_mask: 可卖出掩码 (1D bool, n_stocks)
        top_n: 持仓数量
        cost_rate: 交易费率

    Returns:
        (new_positions, new_cash)
    """
    n_stocks = len(signal)

    # 处理 NaN
    signal_clean = np.nan_to_num(signal, nan=0.0)

    # 选择 top_n 股票（A-01a: long-only 方向选股）
    if top_n <= 0:
        return positions.copy(), cash

    if n_stocks <= top_n:
        selected_mask = signal_clean > 0
    else:
        # work：正信号保留原值，非正信号置 -inf；避免 abs 把负信号选成正腿
        work = np.zeros(n_stocks, dtype=np.float64)
        positive_count = 0
        for i in range(n_stocks):
            if signal_clean[i] > 0:
                work[i] = signal_clean[i]
                positive_count += 1
            else:
                work[i] = -np.inf

        if positive_count == 0:
            selected_mask = np.zeros(n_stocks, dtype=np.bool_)
        elif positive_count <= top_n:
            selected_mask = signal_clean > 0
        else:
            threshold_idx = np.argpartition(work, -top_n)[-top_n]
            threshold = work[threshold_idx]
            selected_mask = np.zeros(n_stocks, dtype=np.bool_)

            # 先选严格大于阈值者，再按索引升序补齐并列，保证恰好 top_n
            n_above = 0
            for i in range(n_stocks):
                if work[i] > threshold:
                    selected_mask[i] = True
                    n_above += 1
            keep_equal = top_n - n_above
            for i in range(n_stocks):
                if keep_equal <= 0:
                    break
                if work[i] == threshold:
                    selected_mask[i] = True
                    keep_equal -= 1

    # 应用可交易过滤（先选后过滤，不补位）
    selected_mask = selected_mask & buyable_mask

    n_selected = np.sum(selected_mask)
    if n_selected == 0:
        return positions.copy(), cash

    target_weight = 1.0 / n_selected
    target_value_per_stock = last_portfolio_value * target_weight

    # 计算目标仓位
    target_positions = np.zeros(n_stocks, dtype=np.float64)
    valid_prices = prices > 0
    for i in range(n_stocks):
        if selected_mask[i] and valid_prices[i]:
            target_positions[i] = target_value_per_stock / prices[i]

    # 处理卖出约束: 不在 sellable 的持仓强制清零
    for i in range(n_stocks):
        if (not sellable_mask[i]) and positions[i] > 0:
            target_positions[i] = 0.0

    # 计算交易
    trade_positions = target_positions - positions

    # 计算交易成本
    trade_costs = 0.0
    for i in range(n_stocks):
        trade_costs += abs(trade_positions[i]) * prices[i] * cost_rate

    # 更新仓位和现金
    new_cash = cash - np.sum(trade_positions * prices) - trade_costs

    return target_positions, new_cash


@njit
def _metrics_kernel(portfolio_value: np.ndarray, risk_free_rate: float = 0.03):
    """@njit 编译的指标计算内核

    Args:
        portfolio_value: 组合价值序列 (1D)
        risk_free_rate: 年化无风险利率（P-011 D5，与 core.metrics 同口径）

    Returns:
        (total_return, annual_return, volatility, sharpe_ratio,
         max_drawdown, final_value)；``max_drawdown`` 为**负值原语**，
        结果层取量级（``_generate_results``）。
    """
    n = len(portfolio_value)
    if n < 2:
        return 0.0, 0.0, 0.0, 0.0, 0.0, portfolio_value[-1]

    returns = np.diff(portfolio_value) / portfolio_value[:-1]
    total_return = (portfolio_value[-1] / portfolio_value[0]) - 1.0
    annual_return = (1.0 + total_return) ** (252.0 / n) - 1.0
    volatility = np.std(returns) * np.sqrt(252.0)
    sharpe_ratio = (annual_return - risk_free_rate) / volatility if volatility > 0 else 0.0

    # 回撤：显式构造含初始锚点 1.0 的净值曲线（P-011 F-R1：原 cumprod 缺 pv[0]，
    # 会漏掉"从初始净值下跌"的整段回撤），running_max 手写（numba 不支持
    # np.maximum.accumulate）。
    cumulative = np.empty(n, dtype=np.float64)
    cumulative[0] = 1.0
    for t in range(1, n):
        cumulative[t] = cumulative[t - 1] * (1.0 + returns[t - 1])
    running_max = np.empty(n, dtype=np.float64)
    running_max[0] = cumulative[0]
    for t in range(1, n):
        running_max[t] = max(running_max[t - 1], cumulative[t])
    drawdown = (cumulative - running_max) / running_max
    max_drawdown = np.min(drawdown)

    return total_return, annual_return, volatility, sharpe_ratio, max_drawdown, portfolio_value[-1]


class VectorBacktestEngine:
    """向量回测引擎

    核心设计：
        - 预计算所有信号
        - 向量化仓位计算
        - 向量化收益计算

    Example:
        dl = DataLoaderV3.from_pandas_dataframes(
            close=close_df, open=open_df,
            buyable=buyable_df, sellable=sellable_df,  # 默认 mask_policy="reject" 要求掩码
        )
        engine = VectorBacktestEngine(config)
        engine.setup(dl)
        results = engine.run()

        # 旧行为逃生口（无掩码、全 True、一次性 warning）
        engine = VectorBacktestEngine({**config, "mask_policy": "allow_missing"})
    """

    # 引擎定位 (P2.1)
    purpose = "快速因子预筛选工具 (Fast Factor Screening)"
    unsupported_features = [
        "execution_policy (T+1/T+0 执行策略)",
        "pending_orders (待执行订单队列)",
        "risk_manager (止损/保证金/盯市)",
        "universe_filter (停牌/涨跌停/ST 过滤)",
        "signal_translator (信号→订单意图)",
        "multi_asset (多资产类型)",
    ]

    def __init__(self, config: Optional[dict] = None):
        """初始化向量回测引擎

        Args:
            config: 配置字典
        """
        self.cfg = config or {}

        # P-050：期货 / 股票负持仓为 V2 专属能力，V3 明确拒绝（I-P050-8）
        unsupported = []
        if self.cfg.get("futures_symbols"):
            unsupported.append("futures_symbols")
        if self.cfg.get("allow_negative_stock_positions"):
            unsupported.append("allow_negative_stock_positions")
        # U-P061-7：止损状态机仅 V2 支持（V3 无订单/成交链路，无法执行延迟平仓）
        if self.cfg.get("stops"):
            unsupported.append("stops")
        if unsupported:
            raise ValueError(
                "V3 向量引擎不支持 P-050 能力: "
                + ", ".join(unsupported)
                + "（请使用 V2 引擎或关闭这些配置）"
            )

        # A-01b1：时点与掩码配置（默认安全值）
        signal_lag = self.cfg.get("signal_lag", 1)
        if (
            isinstance(signal_lag, bool)
            or not isinstance(signal_lag, (int, np.integer))
            or int(signal_lag) < 0
        ):
            raise ValueError(f"signal_lag 必须为非负整数，当前为 {signal_lag!r}")
        self._signal_lag = int(signal_lag)

        mask_policy = self.cfg.get("mask_policy", "reject")
        if mask_policy not in {"reject", "allow_missing"}:
            raise ValueError(
                "mask_policy 必须为 'reject' 或 'allow_missing'，" f"当前为 {mask_policy!r}"
            )
        self._mask_policy = mask_policy
        self._mask_warning_emitted = False

        self.dl: Optional[DataLoaderV3] = None

        # 预计算数据
        self._signals: Optional[np.ndarray] = None
        self._positions: Optional[np.ndarray] = None
        self._cash: Optional[np.ndarray] = None
        self._portfolio_value: Optional[np.ndarray] = None

        # 结果
        self._results: Optional[dict] = None

        logger.info("VectorBacktestEngine 初始化完成")

    def setup(self, data_loader: DataLoaderV3) -> None:
        """设置引擎

        Args:
            data_loader: DataLoaderV3 实例
        """
        t0 = time.perf_counter()
        logger.info("设置 VectorBacktestEngine...")

        self.dl = data_loader

        # 初始化仓位和现金
        n_dates, n_stocks = self.dl.n_dates, self.dl.n_stocks
        self._positions = np.zeros((n_dates, n_stocks))
        self._cash = np.ones(n_dates) * self.cfg.get("initial_capital", 10000000.0)
        self._portfolio_value = np.zeros(n_dates)

        # 预计算信号
        self._precompute_signals()

        elapsed = time.perf_counter() - t0
        logger.info(f"VectorBacktestEngine 设置完成，耗时: {elapsed:.3f}秒")

    def _precompute_signals(self) -> None:
        """预计算交易信号"""
        dl = self.dl
        assert dl is not None

        logger.info("预计算交易信号...")

        if "factor" in dl.factor_data:
            factor = dl.factor_data["factor"]
        elif dl.factor_data:
            # 使用第一个因子
            factor = list(dl.factor_data.values())[0]
        else:
            # 使用价格动量作为默认信号
            close = dl.price_data["close"]
            factor = np.zeros_like(close)
            factor[1:] = (close[1:] - close[:-1]) / close[:-1]
            factor[0] = 0

        self._signals = factor
        logger.info(f"信号预计算完成: {self._signals.shape}")

    def run(self) -> dict[str, Any]:
        """运行向量回测

        Returns:
            回测结果字典
        """
        if self.dl is None:
            raise RuntimeError("请先调用 setup() 方法")

        positions = self._positions
        cash = self._cash
        pv = self._portfolio_value
        assert positions is not None and cash is not None and pv is not None

        t0 = time.perf_counter()
        logger.info("开始向量回测...")

        n_dates, n_stocks = self.dl.n_dates, self.dl.n_stocks
        close_prices = self.dl.price_data["close"]

        # 再平衡频率
        rebalance_freq = self.cfg.get("rebalance_freq", 20)
        top_n = self.cfg.get("top_n", 50)

        # 向量化主循环
        for i in range(n_dates):
            if i == 0:
                # 首日初始化
                pv[i] = cash[i]
                continue

            # 复制前一日仓位
            positions[i] = positions[i - 1]
            cash[i] = cash[i - 1]

            # 再平衡日
            if i % rebalance_freq == 0 and i > 0:
                self._rebalance_vectorized(i, top_n)

            # 计算当日市值
            position_value = np.sum(positions[i] * close_prices[i])
            pv[i] = cash[i] + position_value

        # 生成结果
        self._results = self._generate_results()

        elapsed = time.perf_counter() - t0
        logger.info(f"向量回测完成，耗时: {elapsed:.3f}秒")

        return self._results

    def _rebalance_vectorized(self, date_idx: int, top_n: int) -> None:
        """向量化再平衡

        Args:
            date_idx: 日期索引
            top_n: 持仓数量
        """
        dl = self.dl
        signal_matrix = self._signals
        positions = self._positions
        cash = self._cash
        pv = self._portfolio_value
        assert (
            dl is not None
            and signal_matrix is not None
            and positions is not None
            and cash is not None
            and pv is not None
        )

        n_stocks = dl.n_stocks

        # A-01b1：lag 后的信号；不足 lag 则不调仓（run 已复制前日持仓/现金）
        signal_idx = date_idx - self._signal_lag
        if signal_idx < 0:
            return
        signal = signal_matrix[signal_idx].astype(np.float64)

        # A-01b1：掩码缺失默认拒绝；allow_missing 为逃生口
        mask_data = dl.mask_data
        missing_masks = [k for k in ("buyable", "sellable") if k not in mask_data]
        if missing_masks:
            if self._mask_policy == "reject":
                raise ValueError(
                    "V3 缺少可交易掩码: "
                    + ", ".join(missing_masks)
                    + "；请传入 buyable/sellable，或显式设置 "
                    "mask_policy='allow_missing'"
                )
            if not self._mask_warning_emitted:
                logger.warning(
                    "V3 mask_policy='allow_missing'：缺少 %s，按全 True 运行；"
                    "结果的可交易性受限",
                    ", ".join(missing_masks),
                )
                self._mask_warning_emitted = True

        buyable_mask = (
            mask_data["buyable"][date_idx]
            if "buyable" in mask_data
            else np.ones(n_stocks, dtype=bool)
        )
        sellable_mask = (
            mask_data["sellable"][date_idx]
            if "sellable" in mask_data
            else np.ones(n_stocks, dtype=bool)
        )

        # 获取价格
        prices = dl.price_data["close"][date_idx].astype(np.float64)

        # 前一日组合价值
        last_pv = pv[date_idx - 1] if date_idx > 0 else cash[date_idx]

        # 调用 @njit 内核
        new_positions, new_cash = _rebalance_kernel(
            positions[date_idx].astype(np.float64),
            float(cash[date_idx]),
            float(last_pv),
            signal,
            prices,
            buyable_mask,
            sellable_mask,
            top_n,
            float(self.cfg.get("cost_rate", 0.001)),
        )

        positions[date_idx] = new_positions
        cash[date_idx] = new_cash

    def _generate_results(self) -> dict[str, Any]:
        """生成回测结果"""
        if self._portfolio_value is None or len(self._portfolio_value) == 0:
            return {}

        # 调用 @njit 内核计算指标（rf 与 V2 同源：P-011 D5）
        risk_free_rate = float(self.cfg.get("risk_free_rate", 0.03))
        total_return, annual_return, volatility, sharpe_ratio, max_drawdown, final_value = (
            _metrics_kernel(self._portfolio_value, risk_free_rate)
        )

        # 计算 returns 序列 (用于后续分析)
        returns = np.diff(self._portfolio_value) / self._portfolio_value[:-1]

        dl = self.dl
        assert dl is not None
        limitations = {
            "schema_version": V3_LIMITATION_SCHEMA_VERSION,
            "purpose": self.purpose,
            "unsupported_features": list(self.unsupported_features),
            "selection_rule": V3_SELECTION_RULE,
            "tie_break": V3_TIE_BREAK,
            "execution_timing": V3_EXECUTION_TIMING,
            "signal_timing": (
                V3_SIGNAL_TIMING if self._signal_lag == 0 else V3_SIGNAL_TIMING_LAGGED
            ),
            "signal_lag": self._signal_lag,
            "cost_model": V3_COST_MODEL,
            "lot_rounding": V3_LOT_ROUNDING,
            "cash_guard": V3_CASH_GUARD,
            "masks_applied": {
                "buyable": "buyable" in dl.mask_data,
                "sellable": "sellable" in dl.mask_data,
                "policy": self._mask_policy,
            },
        }

        return {
            "portfolio_value": self._portfolio_value,
            "returns": returns,
            "total_return": total_return,
            "annual_return": annual_return,
            "volatility": volatility,
            "sharpe_ratio": sharpe_ratio,
            # 量级约定（P-011 D5）：kernel 保持负值原语，结果层统一为 >= 0
            "max_drawdown": -float(max_drawdown),
            "risk_free_rate": risk_free_rate,
            # 指标口径声明（P-011 D5 / DESIGN §5.4）：rf 用运行时值覆盖默认
            "metrics_method": {**METRICS_METHOD, "risk_free_rate": risk_free_rate},
            "final_value": final_value,
            "initial_value": self._portfolio_value[0],
            "limitations": limitations,
        }

    def get_positions(self) -> Optional[np.ndarray]:
        """获取仓位序列"""
        return self._positions

    def get_portfolio_value(self) -> Optional[np.ndarray]:
        """获取组合价值序列"""
        return self._portfolio_value
