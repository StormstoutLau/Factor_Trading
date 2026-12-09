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
    - 结果 limitations 块携带成交价/时点（默认 next_close）/ 单一费率 / 无整手 /
      无现金守卫 / 掩码状态。

时点与掩码 (A-01b1):
    - signal_lag 默认 1：再平衡日 i 用 signal[i-1] 决策、close[i] 成交；i-lag<0 不调仓。
    - signal_lag=0 复现 A-01a 的同 bar 行为。
    - mask_policy 默认 "reject"：buyable/sellable 任一缺失即 ValueError。
    - mask_policy="allow_missing"：全 True + 一次性 warning（旧行为逃生口）。
    - limitations schema 1.4 携带 signal_lag / signal_timing / masks_applied.policy。

账务与成本 (A-01b2):
    - cash_guard 默认 False：True 时只缩买入，使扣费后现金 >= 0；卖出不缩。
    - lot_rounding 默认 False；True 时多头目标与买入增量按 lot_size 向下取整。
    - cost_model 默认 "flat_rate"；"components" 时按佣金（含每笔下限）+
      印花税（卖出单边）+ 过户费（双边）+ 滑点（双边）逐股票计费。
    - limitations schema 1.4 携带 cash_guard / lot_rounding / lot_size /
      cost_model / cost_components（运行时值，非模块常量）。

成交价 (A-01b3):
    - execution_price 默认 "close"：再平衡日 i 用 close[i] 撮合与计费。
    - execution_price="open"：用 open[i] 撮合与计费（信号仍来自 i-signal_lag）。
      要求 signal_lag>=1 且 DataLoaderV3 提供 open；否则 ValueError。
    - 估值始终用 close[i] 盯市（pv = cash + Σpos×close）。
    - limitations schema 1.4 携带 execution_price；execution_timing 由
      (execution_price, signal_lag) 派生：close/0=same_close, close/1=next_close,
      close/≥2=lagged_close, open/1=next_open, open/≥2=lagged_open。

价格有效性 (A-01c):
    - 执行价格 valid = isfinite(p) and p > 0；无效价标的当日不可交易：
      买入剔除（权重留现金、不补位），卖出保留持仓（延迟到下次再平衡）。
    - 所有已提供价格/因子/掩码矩阵须与 close 同形/同索引/同列；价格/因子为数值 dtype。
    - limitations schema 1.5 新增 data_provenance（1.4 新增 price_guard）；无效 close 的估值仍由调用方负责。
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

# A-01a/A-01b1/A-01b2/A-01b3 结果限制块：模块级常量（单一真相源）
V3_LIMITATION_SCHEMA_VERSION: str = "1.5"
V3_SELECTION_RULE: str = "long_only_signal_desc_top_n"
V3_TIE_BREAK: str = "signal_desc_index_asc"
V3_SIGNAL_TIMING: str = "same_close"
V3_SIGNAL_TIMING_LAGGED: str = "lagged_close"
V3_COST_MODEL: str = "flat_rate"
V3_COST_MODEL_COMPONENTS: str = "components"
V3_LOT_ROUNDING: bool = False
V3_CASH_GUARD: bool = False
V3_DEFAULT_LOT_SIZE: int = 100
# A-01b3：成交价（默认 close）与时点词表
V3_EXECUTION_PRICE_CLOSE: str = "close"
V3_EXECUTION_PRICE_OPEN: str = "open"
V3_EXECUTION_TIMING_SAME_CLOSE: str = "same_close"
V3_EXECUTION_TIMING_NEXT_CLOSE: str = "next_close"
V3_EXECUTION_TIMING_LAGGED_CLOSE: str = "lagged_close"
V3_EXECUTION_TIMING_NEXT_OPEN: str = "next_open"
V3_EXECUTION_TIMING_LAGGED_OPEN: str = "lagged_open"
# A-01c：执行价格有效性与矩阵契约
V3_PRICE_VALIDITY_RULE: str = "finite_positive"
V3_INVALID_PRICE_POLICY: str = "untradable_per_stock"
V3_SHAPE_VALIDATION: str = "strict"
V3_CLOSE_VALUE_POLICY: str = "caller_responsible"


def _execution_timing(execution_price: str, signal_lag: int) -> str:
    """A-01b3：由成交价与信号滞后派生执行时点（相对信号 bar）。"""
    if execution_price == V3_EXECUTION_PRICE_OPEN:
        if signal_lag == 0:
            raise ValueError("execution_price='open' 不允许 signal_lag=0（前视）")
        if signal_lag == 1:
            return V3_EXECUTION_TIMING_NEXT_OPEN
        return V3_EXECUTION_TIMING_LAGGED_OPEN
    if signal_lag == 0:
        return V3_EXECUTION_TIMING_SAME_CLOSE
    if signal_lag == 1:
        return V3_EXECUTION_TIMING_NEXT_CLOSE
    return V3_EXECUTION_TIMING_LAGGED_CLOSE


# ============================================================
# Numba JIT 内核函数
# ============================================================


@njit
def _trade_cost(
    trade_positions: np.ndarray,
    prices: np.ndarray,
    cost_model_code: int,
    cost_rate: float,
    commission_rate: float,
    commission_min: float,
    stamp_tax_rate: float,
    transfer_fee_rate: float,
    slippage_pct: float,
) -> float:
    """逐股票交易成本。

    cost_model_code=0：flat_rate，``Σ |Δqty| × price × cost_rate``（与 A-01b1 同序）。
    cost_model_code=1：components，佣金（含每笔下限）+ 过户费 + 滑点 + 卖出印花税。
    """
    total = 0.0
    for i in range(len(trade_positions)):
        price = prices[i]
        if not (np.isfinite(price) and price > 0.0):
            continue
        amount = abs(trade_positions[i]) * price
        if amount == 0.0:
            continue
        if cost_model_code == 0:
            total += amount * cost_rate
        else:
            commission = amount * commission_rate
            if commission < commission_min:
                commission = commission_min
            total += commission
            total += amount * transfer_fee_rate
            total += amount * slippage_pct
            if trade_positions[i] < 0.0:
                total += amount * stamp_tax_rate
    return total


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
    cash_guard: bool,
    lot_size: int,
    lot_rounding: bool,
    cost_model_code: int,
    commission_rate: float,
    commission_min: float,
    stamp_tax_rate: float,
    transfer_fee_rate: float,
    slippage_pct: float,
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
        cash_guard: 是否只缩买入以保证扣费后现金 >= 0
        lot_size: 整手股数
        lot_rounding: 是否对多头目标/买入增量按 lot_size 向下取整
        cost_model_code: 0=flat_rate，1=components
        commission_rate / commission_min / stamp_tax_rate /
            transfer_fee_rate / slippage_pct: 成分成本参数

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
    valid_prices = (prices > 0.0) & np.isfinite(prices)
    for i in range(n_stocks):
        if selected_mask[i] and valid_prices[i]:
            target_positions[i] = target_value_per_stock / prices[i]

    # A-01c：持仓且执行价无效 → 保持现状（不交易；卖侧延迟到下次再平衡）
    for i in range(n_stocks):
        if positions[i] > 0.0 and not valid_prices[i]:
            target_positions[i] = positions[i]

    # 处理卖出约束: 不在 sellable 的持仓强制清零（仅在价格有效时）
    for i in range(n_stocks):
        if (not sellable_mask[i]) and positions[i] > 0 and valid_prices[i]:
            target_positions[i] = 0.0

    # A-01b2：目标整手（仅多头；卖出零股不受限；A-01c：无效价持仓不取整）
    if lot_rounding:
        for i in range(n_stocks):
            if target_positions[i] > 0.0 and valid_prices[i]:
                target_positions[i] = np.floor(target_positions[i] / lot_size) * lot_size

    # A-01b2：现金守卫（只缩买入；卖出不缩）
    if cash_guard:
        buy = np.zeros(n_stocks, dtype=np.float64)
        sell = np.zeros(n_stocks, dtype=np.float64)
        for i in range(n_stocks):
            delta = target_positions[i] - positions[i]
            if delta > 0.0:
                buy[i] = delta
            elif delta < 0.0:
                sell[i] = -delta

        trial = np.empty(n_stocks, dtype=np.float64)

        # scale=1 试算
        for i in range(n_stocks):
            b = buy[i]
            if lot_rounding:
                b = np.floor(b / lot_size) * lot_size
            trial[i] = positions[i] + b - sell[i]
        trial_cost = _trade_cost(
            trial - positions,
            prices,
            cost_model_code,
            cost_rate,
            commission_rate,
            commission_min,
            stamp_tax_rate,
            transfer_fee_rate,
            slippage_pct,
        )
        trial_cash = (
            cash - np.sum(np.where(valid_prices, (trial - positions) * prices, 0.0)) - trial_cost
        )

        if trial_cash < 0.0:
            lo = 0.0
            hi = 1.0
            for _ in range(20):
                mid = 0.5 * (lo + hi)
                for i in range(n_stocks):
                    b = buy[i] * mid
                    if lot_rounding:
                        b = np.floor(b / lot_size) * lot_size
                    trial[i] = positions[i] + b - sell[i]
                mid_cost = _trade_cost(
                    trial - positions,
                    prices,
                    cost_model_code,
                    cost_rate,
                    commission_rate,
                    commission_min,
                    stamp_tax_rate,
                    transfer_fee_rate,
                    slippage_pct,
                )
                mid_cash = (
                    cash
                    - np.sum(np.where(valid_prices, (trial - positions) * prices, 0.0))
                    - mid_cost
                )
                if mid_cash < 0.0:
                    hi = mid
                else:
                    lo = mid

            for i in range(n_stocks):
                b = buy[i] * lo
                if lot_rounding:
                    b = np.floor(b / lot_size) * lot_size
                trial[i] = positions[i] + b - sell[i]
            target_positions = trial
            new_cash = (
                cash
                - np.sum(np.where(valid_prices, (trial - positions) * prices, 0.0))
                - _trade_cost(
                    trial - positions,
                    prices,
                    cost_model_code,
                    cost_rate,
                    commission_rate,
                    commission_min,
                    stamp_tax_rate,
                    transfer_fee_rate,
                    slippage_pct,
                )
            )
        else:
            target_positions = trial
            new_cash = trial_cash
    else:
        trade_positions = target_positions - positions
        trade_costs = _trade_cost(
            trade_positions,
            prices,
            cost_model_code,
            cost_rate,
            commission_rate,
            commission_min,
            stamp_tax_rate,
            transfer_fee_rate,
            slippage_pct,
        )
        new_cash = (
            cash - np.sum(np.where(valid_prices, trade_positions * prices, 0.0)) - trade_costs
        )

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

        # A-01b3：成交价（默认 close；open 需 lag>=1，避免同日收盘信号在开盘成交的前视）
        execution_price = self.cfg.get("execution_price", V3_EXECUTION_PRICE_CLOSE)
        if not isinstance(execution_price, str) or execution_price not in {
            V3_EXECUTION_PRICE_CLOSE,
            V3_EXECUTION_PRICE_OPEN,
        }:
            raise ValueError(
                "execution_price 必须为 'close' 或 'open'，" f"当前为 {execution_price!r}"
            )
        if execution_price == V3_EXECUTION_PRICE_OPEN and self._signal_lag == 0:
            raise ValueError(
                "execution_price='open' 需要 signal_lag>=1；"
                "signal_lag=0 会用当日收盘信号在当日开盘成交（前视）"
            )
        self._execution_price = execution_price

        mask_policy = self.cfg.get("mask_policy", "reject")
        if mask_policy not in {"reject", "allow_missing"}:
            raise ValueError(
                "mask_policy 必须为 'reject' 或 'allow_missing'，" f"当前为 {mask_policy!r}"
            )
        self._mask_policy = mask_policy
        self._mask_warning_emitted = False

        # A-01b2：账务与成本配置（默认全部关闭）
        cash_guard = self.cfg.get("cash_guard", V3_CASH_GUARD)
        if not isinstance(cash_guard, bool):
            raise ValueError(f"cash_guard 必须为 bool，当前为 {cash_guard!r}")
        self._cash_guard = cash_guard

        lot_rounding = self.cfg.get("lot_rounding", V3_LOT_ROUNDING)
        if not isinstance(lot_rounding, bool):
            raise ValueError(f"lot_rounding 必须为 bool，当前为 {lot_rounding!r}")
        self._lot_rounding = lot_rounding

        lot_size = self.cfg.get("lot_size", V3_DEFAULT_LOT_SIZE)
        if (
            isinstance(lot_size, bool)
            or not isinstance(lot_size, (int, np.integer))
            or int(lot_size) < 1
        ):
            raise ValueError(f"lot_size 必须为正整数，当前为 {lot_size!r}")
        self._lot_size = int(lot_size)

        cost_model = self.cfg.get("cost_model", V3_COST_MODEL)
        if cost_model not in {V3_COST_MODEL, V3_COST_MODEL_COMPONENTS}:
            raise ValueError(
                "cost_model 必须为 'flat_rate' 或 'components'，" f"当前为 {cost_model!r}"
            )
        self._cost_model = cost_model
        self._cost_model_code = 0 if cost_model == V3_COST_MODEL else 1

        default_components = {
            "commission_rate": 0.0003,
            "commission_min": 5.0,
            "stamp_tax_rate": 0.0005,
            "transfer_fee_rate": 0.00001,
            "slippage_pct": 0.001,
        }
        raw_components = self.cfg.get("cost_components")
        if raw_components is None:
            raw_components = {}
        if not isinstance(raw_components, dict):
            raise ValueError(
                "cost_components 必须为 dict，当前为 " f"{type(raw_components).__name__}"
            )
        unknown = set(raw_components) - set(default_components)
        if unknown:
            raise ValueError(f"cost_components 含未知键: {sorted(unknown)}")
        components = {**default_components}
        for key, value in raw_components.items():
            if isinstance(value, bool) or not isinstance(
                value, (int, float, np.integer, np.floating)
            ):
                raise ValueError(f"cost_components[{key!r}] 必须为数值，当前为 {value!r}")
            if not np.isfinite(value) or value < 0:
                raise ValueError(f"cost_components[{key!r}] 必须为有限非负数，当前为 {value!r}")
            components[key] = float(value)
        self._cost_components = components
        self._cost_rate = float(self.cfg.get("cost_rate", 0.001))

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

        # A-01c：矩阵形状/索引契约（覆盖手工构造与反序列化路径）
        data_loader.validate_arrays()

        # A-01b3：open 成交需要 open 价格列，缺失即 fail-fast
        if self._execution_price == V3_EXECUTION_PRICE_OPEN and "open" not in self.dl.price_data:
            raise ValueError(
                "execution_price='open' 需要 DataLoaderV3 提供 open 价格；"
                "请传入 open=... 或改回 execution_price='close'"
            )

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

        # 获取价格（A-01b3：成交价列由配置决定；估值仍用 close）
        price_key = "open" if self._execution_price == V3_EXECUTION_PRICE_OPEN else "close"
        prices = dl.price_data[price_key][date_idx].astype(np.float64)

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
            float(self._cost_rate),
            self._cash_guard,
            self._lot_size,
            self._lot_rounding,
            self._cost_model_code,
            self._cost_components["commission_rate"],
            self._cost_components["commission_min"],
            self._cost_components["stamp_tax_rate"],
            self._cost_components["transfer_fee_rate"],
            self._cost_components["slippage_pct"],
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
            "execution_timing": _execution_timing(self._execution_price, self._signal_lag),
            "execution_price": self._execution_price,
            "signal_timing": (
                V3_SIGNAL_TIMING if self._signal_lag == 0 else V3_SIGNAL_TIMING_LAGGED
            ),
            "signal_lag": self._signal_lag,
            "cost_model": self._cost_model,
            "cost_components": (
                {"mode": V3_COST_MODEL, "rate": self._cost_rate}
                if self._cost_model == V3_COST_MODEL
                else {"mode": V3_COST_MODEL_COMPONENTS, **self._cost_components}
            ),
            "lot_rounding": self._lot_rounding,
            "lot_size": self._lot_size,
            "cash_guard": self._cash_guard,
            "masks_applied": {
                "buyable": "buyable" in dl.mask_data,
                "sellable": "sellable" in dl.mask_data,
                "policy": self._mask_policy,
            },
            "data_provenance": dict(dl.data_provenance),
            "price_guard": {
                "validity_rule": V3_PRICE_VALIDITY_RULE,
                "invalid_policy": V3_INVALID_PRICE_POLICY,
                "shape_validation": V3_SHAPE_VALIDATION,
                "close_value_policy": V3_CLOSE_VALUE_POLICY,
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
