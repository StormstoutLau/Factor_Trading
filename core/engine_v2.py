"""回测引擎核心 V2 - 插拔式架构

基于依赖注入的解耦设计，所有组件通过接口交互。
支持Mock测试、模块替换和独立升级。
"""

from __future__ import annotations

import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Literal, Optional, cast

import numpy as np
import pandas as pd

from core import __api_version__
from core.analytics import generate_report
from core.benchmark import (
    BENCHMARK_METHOD,
    BENCHMARK_UNIVERSE_MKTCAP,
    build_benchmark_returns,
    validate_benchmark_source,
)
from core.change_report import LayerDumper
from core.config import AssetType, BacktestConfig
from core.data import DataManager
from core.event_log import EventLog, EventType, IEventBus
from core.execution import ExecutionSimulator, is_valid_price
from core.invariants import InvariantViolationError, check_all
from core.manifest import build_manifest, write_manifest
from core.metrics import METRICS_METHOD
from core.sizing import apply_sizing, estimate_buy_cash
from core.stops import StopBar, StopEngine, StopState
from core.trace import CLOSE_REASONS, TraceCollector, TraceConfig, classify_reject
from core.execution_policy import (
    ExecutionPolicy,
    SignalTranslator,
    T1StockPolicy,
)
from core.target_positions import (
    TargetPosition,
    build_target_positions,
    compute_portfolio_value,
)
from core.volatility import TRADING_DAYS
from core.factor import FactorCombiner, FactorPipeline
from core.futures_accounting import (
    ContractSpec,
    liquidation_requests,
    roll_orders,
    split_reversal,
)
from core.interfaces import (
    IDataManager,
    IExecutionSimulator,
    IFactorCombiner,
    IFactorPipeline,
    IOptimizer,
    IPendingOrderQueue,
    IPositionTracker,
    IRebalanceTrigger,
    IUniverseFilter,
)
from core.pending import (
    OrderSide,
    PendingOrder,
    PendingOrderQueue,
    create_pending_order,
    select_fallback_stocks,
)
from core.portfolio import (
    InfeasibleConstraintError,
    OptimizationResult,
    build_optimizer,
    estimate_cov,
    project_industry_cap,
)
from core.diagnostics import DayErrorCollector
from core.rebalance import build_trigger
from core.risk_manager import MarkToMarketPolicy
from core.risk_overlay import apply_overlay
from core.tracker import PortfolioSnapshot, PositionTracker
from core.trials import TrialsContext, TrialsResult, evaluate_trials, snapshot_returns
from core.validation import build_research_watermark, build_validation_declaration
from filter.limit_rules import RULESET_VERSION, unknown_board_count
from filter.universe_filter_clean import UniverseFilter, UniverseFilterConfig

logger = logging.getLogger(__name__)


def _optimize_with_diagnostics(
    optimizer: Any,
    factor_scores: pd.Series,
    returns: Optional[pd.DataFrame],
    cov_matrix: Optional[pd.DataFrame],
) -> OptimizationResult:
    """调用优化器并统一返回结构化结果（P-046a D-R2）。

    注入的自定义优化器可能只实现旧 2 参 ``optimize``（测试桩）→ 回退包装。
    """
    run = getattr(optimizer, "optimize_with_diagnostics", None)
    if callable(run):
        return cast(OptimizationResult, run(factor_scores, returns, cov_matrix))
    weights = optimizer.optimize(factor_scores, returns)
    cfg = getattr(optimizer, "cfg", None)
    return OptimizationResult(
        weights=weights,
        method=type(optimizer).__name__,
        n_selected=len(weights),
        max_weight=float(getattr(cfg, "max_weight", 0.0)),
        min_weight=float(getattr(cfg, "min_weight", 0.0)),
        cash_residual=max(0.0, 1.0 - float(weights.sum())),
    )


# P-046c D5：warning_kind → 诊断 error_type（zero_vol 行为逐字保留）
_WARNING_ERROR_TYPES = {"zero_vol": "ZeroVariance", "erc_fallback": "RiskParityFallback"}


class BacktestEngineV2:
    """回测引擎 V2 - 插拔式架构

    通过依赖注入实现完全解耦，支持：
    - 独立测试各模块（使用Mock对象）
    - 运行时替换组件实现
    - 第三方模块接入

    Example:
        # 方式1: 使用默认组件
        engine = BacktestEngineV2(config)
        engine.setup()

        # 方式2: 注入自定义组件
        engine = BacktestEngineV2(
            config,
            data_manager=MyDataManager(config),
            optimizer=MyOptimizer(config.optimizer),
        )
        engine.setup()

        # 方式3: 完全自定义
        engine = BacktestEngineV2(
            config,
            data_manager=mock_dm,
            universe_filter=mock_universe,
            factor_pipeline=mock_pipeline,
            optimizer=mock_optimizer,
            trigger=mock_trigger,
            executor=mock_executor,
            tracker=mock_tracker,
        )
        results = engine.run()
    """

    def __init__(
        self,
        config: BacktestConfig,
        data_manager: Optional[IDataManager] = None,
        universe_filter: Optional[IUniverseFilter] = None,
        factor_pipeline: Optional[IFactorPipeline] = None,
        factor_combiner: Optional[IFactorCombiner] = None,
        optimizer: Optional[IOptimizer] = None,
        trigger: Optional[IRebalanceTrigger] = None,
        executor: Optional[IExecutionSimulator] = None,
        tracker: Optional[IPositionTracker] = None,
        pending_queue: Optional[IPendingOrderQueue] = None,
        execution_policy: Optional[ExecutionPolicy] = None,
        risk_manager: Optional[MarkToMarketPolicy] = None,
        event_bus: Optional[IEventBus] = None,
        trace_collector: Optional[TraceCollector] = None,
    ):
        """初始化回测引擎

        Args:
            config: 回测配置
            data_manager: 数据管理器（可选，默认DataManager）
            universe_filter: 股票池过滤器（可选，默认UniverseFilter）
            factor_pipeline: 因子流水线（可选，默认FactorPipeline）
            factor_combiner: 因子合成器（可选，默认FactorCombiner）
            optimizer: 组合优化器（可选，默认根据配置构建）
            trigger: 再平衡触发器（可选，默认根据配置构建）
            executor: 执行模拟器（可选，默认ExecutionSimulator）
            tracker: 持仓跟踪器（可选，默认PositionTracker）
            pending_queue: 待执行订单队列（可选，默认PendingOrderQueue）
            execution_policy: 执行策略（可选，默认None使用旧路径）
            risk_manager: 风险管理器（可选，默认None不启用）
            event_bus: 事件总线（可选，默认None=关闭；优先于 cfg.event_log_path）
            trace_collector: 追溯采集器（可选，默认None=按 cfg.audit_trace_dir 决定）
        """
        self.cfg = config

        # 注入的组件（或None，由setup创建）
        self._injected_dm = data_manager
        self._injected_universe = universe_filter
        self._injected_pipeline = factor_pipeline
        self._injected_combiner = factor_combiner
        self._injected_optimizer = optimizer
        self._injected_trigger = trigger
        self._injected_executor = executor
        self._injected_tracker = tracker
        self._injected_pending_queue = pending_queue
        self._injected_event_bus = event_bus
        self._injected_trace = trace_collector

        # 新增抽象层 (P0 集成)
        self._execution_policy: Optional[ExecutionPolicy] = execution_policy
        self._risk_manager: Optional[MarkToMarketPolicy] = risk_manager

        # 目标持仓诊断（一致性校验与残留上报）
        self._last_targets: dict[str, TargetPosition] = {}
        self._last_target_stocks: set[str] = set()
        self._unclosed_positions: dict[str, int] = {}
        # P-046c：行业上限一次性告警标记
        self._industry_cap_warned: bool = False

        # U-P061-7：止损状态机（cfg.stops=None 时全部保持空 → 零行为）
        self._stop_engine: Optional[StopEngine] = None
        self._stop_states: dict[str, StopState] = {}
        self._stop_exit_reason: dict[str, str] = {}

        # 退市结算（P-012 D5 / T-9）
        self._delist_return_source: dict[str, str] = {}
        self._n_delisted_closed: int = 0

        # 运行清单（P-011 D7）：run() 起点时间戳，setup() 不记
        self._run_started_at: Optional[datetime] = None

        # 运行清单复用（P-062）：搜索回填保留首跑 run_id / 时间戳（D-10）
        self._manifest_run_id: Optional[str] = None
        self._manifest_started_at: Optional[datetime] = None
        self._manifest_finished_at: Optional[datetime] = None

        # 实际使用的组件（setup后填充）
        self.dm: Optional[IDataManager] = None
        self.universe: Optional[IUniverseFilter] = None
        self.pipeline: Optional[IFactorPipeline] = None
        self.combiner: Optional[IFactorCombiner] = None
        self.optimizer: Optional[IOptimizer] = None
        self.trigger: Optional[IRebalanceTrigger] = None
        self.executor: Optional[IExecutionSimulator] = None
        self.tracker: Optional[IPositionTracker] = None
        self.pending_queue: Optional[IPendingOrderQueue] = None
        self._event_bus: Optional[IEventBus] = None
        self._event_bus_errors: int = 0

        # 全周期追溯（P-061）：默认关闭零 I/O；注入优先于 cfg.audit_trace_dir
        self._trace: Optional[TraceCollector] = None

        # 预计算数据
        self._composite_signal: Optional[pd.DataFrame] = None
        self._returns_matrix: Optional[np.ndarray] = None

        # 组合级 NAV 序列（P-048 overlay）：常驻空 list，append 由 enabled 门控
        self._nav_history: list[float] = []

        # 期货账目（P-050）：setup 构建；空字典 = 纯股票路径，全部短路
        self._contract_specs: dict[str, ContractSpec] = {}
        self._roll_signalled: set[str] = set()
        self._settle_proxy_warned: bool = False
        self._settlements_override: Optional[dict[pd.Timestamp, dict[str, float]]] = None

        # 信号模式（P-044 D5）：默认 scores 零行为；weights=策略直出目标权重
        self._signal_mode: Literal["scores", "weights"] = "scores"

        # 六层归因 dump（默认关闭；setup 时按 cfg.dump_layers_dir 重建）
        self._layer_dumper = LayerDumper(None)

        # 日级异常采集（P-025 D3/D4）：off 模式下 record 首行短路，零分配
        self._diagnostics = DayErrorCollector(config.day_error_mode)

        logger.info("回测引擎V2初始化完成")

    def setup(self):
        """设置回测引擎

        根据注入的组件或创建默认组件。
        """
        if (
            not self.cfg.factor_files
            and self._injected_pipeline is None
            and self._injected_combiner is None
        ):
            raise ValueError(
                "factor_files 不能为空：BacktestEngineV2 需要至少一个因子文件；"
                "请在 BacktestConfig.factor_files 中指定（至少 1 项）"
            )
        if self.cfg.sizing is not None:
            if self.cfg.sizing.method not in ("none", "vol_target"):
                raise ValueError(
                    "P-051a 引擎接线仅支持 sizing.method ∈ {none, vol_target}；"
                    f"当前={self.cfg.sizing.method!r}（kelly/risk_parity 由策略层消费，P-051b）"
                )
            if self.cfg.sizing.method == "vol_target" and (
                self.cfg.risk_overlay is not None and self.cfg.risk_overlay.target_vol is not None
            ):
                logger.warning(
                    "sizing.vol_target 与 risk_overlay.target_vol 同时启用 → 两腿独立缩放，"
                    "实际杠杆为乘积（F-R5）"
                )
            if self.cfg.sizing.min_weight > 0.0:
                raise ValueError(
                    "P-051a 引擎面禁止 sizing.min_weight > 0：apply_sizing 裁剪层把 0 权重"
                    "抬升至 min_weight（sizing.py L322-324），weights 模式下等于全市场建仓"
                    "（F-D1）；如需下限语义，归 P-051b 策略层显式白名单"
                )

        # U-P061-7：止损仅支持股票多头（期货/负持仓研究模式显式拒绝）
        if self.cfg.stops is not None:
            if self.cfg.allow_negative_stock_positions:
                raise ValueError(
                    "stops 不支持 allow_negative_stock_positions=True（V1 仅股票多头）"
                )
            if self.cfg.futures_symbols:
                raise ValueError("stops 不支持期货合约（V1 仅股票多头）")
            if isinstance(self.cfg.stops, dict):  # 防御：外部直接赋 dict
                from core.stops import StopConfig

                self.cfg.stops = StopConfig(**self.cfg.stops)
            self._stop_engine = StopEngine(self.cfg.stops)

        t0 = time.perf_counter()
        logger.info("开始设置回测引擎V2...")

        # 1. 数据管理器
        if self._injected_dm is not None:
            self.dm = self._injected_dm
            logger.info("使用注入的数据管理器")
        else:
            logger.info("创建默认数据管理器...")
            self.dm = DataManager(self.cfg)

        # 基准源校验（O-A13-1）：未支持 token / 缺 mktcap 在 setup 期显式拒绝
        benchmark_source = self.cfg.benchmark
        if benchmark_source is not None:
            dm_benchmark = self.dm
            assert dm_benchmark is not None
            mktcap_available = (
                dm_benchmark.mktcap is not None
                if benchmark_source == BENCHMARK_UNIVERSE_MKTCAP
                else False
            )
            validate_benchmark_source(benchmark_source, mktcap_available=mktcap_available)

        # 试验上下文校验（U-P051b-8）：非法即 ValueError，不静默降级（X7）
        trials_context = self.cfg.trials
        if trials_context is not None:
            if not isinstance(trials_context, TrialsContext):
                raise ValueError(
                    "cfg.trials 必须为 TrialsContext；dict 形态请用 "
                    "BacktestConfig.create_from_dict 构造"
                )
            if not trials_context.search_id:
                raise ValueError("cfg.trials.search_id 不能为空")
            if trials_context.n_attempts < 1:
                raise ValueError(
                    f"cfg.trials.n_attempts 必须 >= 1，当前={trials_context.n_attempts}"
                )
            if not 1 <= trials_context.n_trials <= trials_context.n_attempts:
                raise ValueError(
                    "cfg.trials 必须满足 1 <= n_trials <= n_attempts，当前 "
                    f"n_trials={trials_context.n_trials}, n_attempts={trials_context.n_attempts}"
                )
            if trials_context.trial_sharpe_ratio_std < 0:
                raise ValueError(
                    "cfg.trials.trial_sharpe_ratio_std 必须 >= 0，当前="
                    f"{trials_context.trial_sharpe_ratio_std}"
                )
            if trials_context.annualization_days <= 0:
                raise ValueError(
                    "cfg.trials.annualization_days 必须 > 0，当前="
                    f"{trials_context.annualization_days}"
                )

        # 2. 股票池过滤器
        if self._injected_universe is not None:
            self.universe = self._injected_universe
            logger.info("使用注入的股票池过滤器")
        else:
            logger.info("创建默认股票池过滤器...")
            self.universe = UniverseFilter(
                self.dm, UniverseFilterConfig.from_universe_config(self.cfg.universe)
            )
        self.universe.build_masks()

        # 3. 因子处理管道
        if self._injected_pipeline is not None:
            self.pipeline = self._injected_pipeline
            logger.info("使用注入的因子处理管道")
        else:
            logger.info("创建默认因子处理管道...")
            self.pipeline = FactorPipeline(self.dm, self.cfg.factor)

        # 4. 因子合成器
        if self._injected_combiner is not None:
            self.combiner = self._injected_combiner
            logger.info("使用注入的因子合成器")
        else:
            self.combiner = FactorCombiner(self.cfg.factor_files, self.cfg.factor_weights)

        # 3.5 因子异常旁路（P-026 D1.4）：必须早于 _precompute_factors()，否则 setup 期因子异常漏采
        factor_sink_setter = getattr(self.pipeline, "set_error_sink", None)
        if factor_sink_setter is not None:
            factor_sink_setter(self._diagnostics.record)

        self._precompute_factors()

        # 5. 组合优化器
        if self._injected_optimizer is not None:
            self.optimizer = self._injected_optimizer
            logger.info("使用注入的组合优化器")
        else:
            self.optimizer = build_optimizer(self.cfg.optimizer)

        # 6. 再平衡触发器
        if self._injected_trigger is not None:
            self.trigger = self._injected_trigger
            logger.info("使用注入的再平衡触发器")
        else:
            self.trigger = build_trigger(self.cfg.rebalance, self.dm.trade_dates)

        # 6.5 期货合约规格（P-050）：必须先于执行模拟器与跟踪器构建
        self._contract_specs = self._build_contract_specs()
        futures_specs = self._contract_specs or None
        if self.cfg.sizing is not None and (
            self.cfg.allows_short(AssetType.STOCK) or self._contract_specs
        ):
            logger.warning("sizing 配置已忽略：短仓/期货路径不在 P-051a 范围（P-058）")

        # 7. 交易执行模拟器
        if self._injected_executor is not None:
            self.executor = self._injected_executor
            logger.info("使用注入的执行模拟器")
        else:
            self.executor = ExecutionSimulator(self.cfg.cost, asset_specs=futures_specs)

        # 8. 持仓跟踪器
        if self._injected_tracker is not None:
            self.tracker = self._injected_tracker
            logger.info("使用注入的持仓跟踪器")
        else:
            self.tracker = PositionTracker(
                self.dm.n_stocks,
                self.cfg.initial_capital,
                allow_negative_stock_positions=self.cfg.allow_negative_stock_positions,
            )
        specs_setter = getattr(self.tracker, "set_contract_specs", None)
        if specs_setter is not None:
            specs_setter(self._contract_specs)

        # 9. 待执行订单队列
        if self._injected_pending_queue is not None:
            self.pending_queue = self._injected_pending_queue
            logger.info("使用注入的待执行订单队列")
        elif self.cfg.enable_pending_orders:
            self.pending_queue = PendingOrderQueue(
                max_pending_days_buy=self.cfg.max_pending_days_buy,
                max_pending_days_sell=self.cfg.max_pending_days_sell,
            )

        # 10. 预计算收益率矩阵
        self._returns_matrix = self.dm.returns.values

        # 11. 六层归因 dump（默认关闭，零 I/O）
        self._layer_dumper = LayerDumper(self.cfg.dump_layers_dir)
        self._layer_dumper.setup()

        # 12. 执行异常旁路（P-025 D5）：仅真实 ExecutionSimulator 有该方法；
        # 注入的 fake executor 保持零改动（interfaces.py 不加抽象方法）。
        # getattr 探测写法（IMPL F-S6-P025-1）：hasattr 后直接访问会触发 mypy
        # 「IExecutionSimulator has no attribute set_error_sink」
        sink_setter = getattr(self.executor, "set_error_sink", None)
        if sink_setter is not None:
            sink_setter(self._diagnostics.record)

        # 13. 协方差方法预检（P-025 D7-O2）：短历史下每一次调仓都必然失败
        cov_methods = {"min_variance", "mean_variance", "mvo", "risk_parity"}
        if self.cfg.optimizer.method in cov_methods:
            dm_check = self.dm
            assert dm_check is not None
            n_days = len(dm_check.trade_dates)
            if n_days <= self.cfg.optimizer.cov_lookback:
                raise RuntimeError(
                    f"优化方法 {self.cfg.optimizer.method} 需要协方差估计，"
                    f"但交易日数 {n_days} ≤ cov_lookback {self.cfg.optimizer.cov_lookback}，"
                    "全轮调仓将必然失败"
                )

        # 14. 事件总线（P-043 D2）：默认关闭零 I/O；注入优先，且不创建第二实例
        if self._injected_event_bus is not None:
            self._event_bus = self._injected_event_bus
            if self.cfg.event_log_path is not None:
                logger.info("已注入事件总线，忽略 cfg.event_log_path=%s", self.cfg.event_log_path)
        elif self.cfg.event_log_path is not None:
            self._event_bus = EventLog(log_path=self.cfg.event_log_path)
            logger.info("事件总线已启用: %s", self.cfg.event_log_path)
        else:
            self._event_bus = None

        # 15. 全周期追溯（P-061）：注入优先；否则按 cfg.audit_trace_dir 决定（None=关闭）
        if self._injected_trace is not None:
            self._trace = self._injected_trace
            if self.cfg.audit_trace_dir is not None:
                logger.info(
                    "已注入追溯采集器，忽略 cfg.audit_trace_dir=%s", self.cfg.audit_trace_dir
                )
        elif self.cfg.audit_trace_dir is not None:
            self._trace = TraceCollector(
                TraceConfig(self.cfg.audit_trace_dir, self.cfg.audit_trace_full)
            )
            logger.info("全周期追溯已启用: %s", self.cfg.audit_trace_dir)
        else:
            self._trace = None

        elapsed = time.perf_counter() - t0
        logger.info(f"回测引擎V2设置完成，耗时: {elapsed:.2f}秒")

    def _build_contract_specs(self) -> dict[str, ContractSpec]:
        """按 ``futures_symbols`` 构建合约规格（P-050 A14）。

        缺 ``multiplier`` / ``margin_ratio`` / ``expiry_date`` → raise；
        到期日落在当月最后一天及以后（进入交割月）→ raise。
        """
        symbols = [str(symbol) for symbol in (self.cfg.futures_symbols or [])]
        if not symbols:
            return {}

        dm = self.dm
        getter = getattr(dm, "get_asset_info", None)
        if getter is None:
            raise RuntimeError("futures_symbols 已配置，但数据管理器缺少 get_asset_info()")

        specs: dict[str, ContractSpec] = {}
        for symbol in symbols:
            info = getter(symbol)
            if info is None:
                raise ValueError(f"{symbol} 缺少资产元数据（AssetInfo）")
            raw_multiplier = getattr(info, "multiplier", None)
            multiplier = 1.0 if raw_multiplier is None else float(raw_multiplier)
            if multiplier <= 0:
                raise ValueError(f"{symbol} multiplier 必须为正，当前 {multiplier}")
            ratio = getattr(info, "margin_ratio", None)
            if ratio is None or float(ratio) <= 0:
                raise ValueError(f"{symbol} 缺少有效 margin_ratio（期货必须 > 0）")
            expiry_raw = getattr(info, "expiry_date", None)
            if expiry_raw is None:
                raise ValueError(f"{symbol} 缺少 expiry_date（期货必须显式给定）")
            expiry = pd.Timestamp(expiry_raw)
            last_holdable = expiry.to_period("M").to_timestamp("M").normalize()
            if expiry.normalize() >= last_holdable:
                raise ValueError(
                    f"{symbol} 到期日 {expiry.date()} 落在交割月边界，"
                    f"不允许持仓（last_holdable={last_holdable.date()}）"
                )
            specs[symbol] = ContractSpec(
                symbol=symbol,
                multiplier=multiplier,
                margin_ratio=float(ratio),
                expiry_date=expiry,
                roll_days_before_expiry=getattr(info, "roll_days_before_expiry", None),
                roll_target=getattr(info, "roll_target", None),
            )
        return specs

    def _trace_suspended(self, date: pd.Timestamp, stock: str) -> bool:
        """读取停牌标记（只读；数据缺失视为非停牌）。"""
        suspend = getattr(self.dm, "suspend", None)
        if suspend is None or date not in suspend.index or stock not in suspend.columns:
            return False
        value = suspend.loc[date, stock]
        return bool(pd.notna(value) and int(value) == 1)

    def _trace_is_st(self, date: pd.Timestamp, stock: str) -> bool:
        """读取 ST 标记（只读；数据缺失视为非 ST）。"""
        st_table = getattr(self.dm, "st", None)
        if st_table is None or date not in st_table.index or stock not in st_table.columns:
            return False
        value = st_table.loc[date, stock]
        return bool(pd.notna(value) and int(value) == 1)

    def _trace_reject(self, order: Any, date: pd.Timestamp, **checks: bool) -> str:
        """构造 ``classify_reject`` 入参（只读；词表由 core.trace 单点维护）。"""
        params: dict[str, bool | str] = {
            "side": order.side.name,
            "buyable": True,
            "sellable": True,
            "suspended": self._trace_suspended(date, str(order.stock)),
            "is_st": self._trace_is_st(date, str(order.stock)),
            "exclude_st": bool(self.cfg.universe.exclude_st),
            "has_price": True,
            "cash_short": False,
            "has_position": True,
        }
        params.update(checks)
        return classify_reject(**params)  # type: ignore[arg-type]

    def _avail_cash(self) -> float:
        """可用资金探测（期货 = 已扣保证金；股票与 get_cash 等价）。"""
        tracker = self.tracker
        assert tracker is not None
        getter = getattr(tracker, "get_available_cash", None)
        if getter is not None:
            return float(getter())
        return float(tracker.get_cash())

    def _settlement_map(self, date: pd.Timestamp) -> dict[str, float]:
        """当日结算价：``settlement_file`` 优先，其次 dm 可选 provider。"""
        if self._settlements_override is None and self.cfg.settlement_file is not None:
            self._settlements_override = self._load_settlement_file(self.cfg.settlement_file)
        if self._settlements_override is not None:
            return dict(self._settlements_override.get(pd.Timestamp(date), {}))

        getter = getattr(self.dm, "get_settlement_prices", None)
        if getter is None:
            return {}
        data = getter(date)
        if not data:
            return {}
        return {
            str(symbol): float(price)
            for symbol, price in dict(data).items()
            if pd.notna(price) and float(price) > 0
        }

    def _load_settlement_file(self, path) -> dict[pd.Timestamp, dict[str, float]]:
        """读取长表 ``date,symbol,settlement``（csv/parquet）。"""
        suffix = str(path).lower()
        if suffix.endswith((".csv", ".txt")):
            frame = pd.read_csv(path)
        else:
            frame = pd.read_parquet(path)
        required = {"date", "symbol", "settlement"}
        if not required.issubset(set(frame.columns)):
            raise ValueError(
                f"settlement_file 需包含列 {sorted(required)}，实际 {list(frame.columns)}"
            )
        result: dict[pd.Timestamp, dict[str, float]] = {}
        for row in frame.itertuples(index=False):
            day = pd.Timestamp(row.date)
            result.setdefault(day, {})[str(row.symbol)] = float(row.settlement)
        return result

    def _queue_urgent_order(
        self,
        stock: str,
        side: OrderSide,
        quantity: int,
        date: pd.Timestamp,
        kind: str,
    ) -> None:
        """强平/换月订单入次日开盘队列（``_kind`` 豁免过期与再平衡撤销）。"""
        if quantity <= 0:
            return
        order = create_pending_order(stock, side, quantity, date)
        if self._trace is not None:
            self._trace.on_order_created(order)
        entries = getattr(self, "_next_day_orders", None)
        if entries is None:
            self._next_day_orders: list[dict[str, Any]] = []
            entries = self._next_day_orders
        entries.append({"order": order, "create_date": date, "deferred_days": 0, "_kind": kind})

    def _settle_futures(self, date: pd.Timestamp) -> None:
        """逐日结算 + 强平请求 + 换月指令（P-050 D2/D6；纯股票路径零开销）。"""
        tracker = self.tracker
        dm = self.dm
        assert tracker is not None and dm is not None

        settle = getattr(tracker, "settle", None)
        if settle is None:
            return

        fallback: dict[str, float] = {}
        try:
            close_prices = self._exec_price(dm, "close").loc[date]
            fallback = {
                str(symbol): float(price)
                for symbol, price in close_prices.items()
                if is_valid_price(price)
            }
        except KeyError:
            logger.warning(f"日期 {date} 缺少收盘价，结算回退价为空")

        result = settle(
            date,
            self._settlement_map(date),
            self._contract_specs,
            fallback_prices=fallback,
        )
        if result is not None and result.proxy_used and not self._settle_proxy_warned:
            logger.warning("期货结算价缺失，使用收盘价 proxy 结算：%s", date.date())
            self._settle_proxy_warned = True

        positions = tracker.get_all_positions()

        for request in liquidation_requests(positions, self._avail_cash(), self._contract_specs):
            position = positions.get(request.symbol)
            if position is None:
                continue
            side = OrderSide.SELL if float(position.quantity) > 0 else OrderSide.BUY_TO_COVER
            self._queue_urgent_order(
                request.symbol, side, int(abs(position.quantity)), date, "liquidation"
            )

        for instruction in roll_orders(positions, self._contract_specs, date):
            if instruction.close_symbol in self._roll_signalled:
                continue
            position = positions.get(instruction.close_symbol)
            if position is None:
                continue
            self._roll_signalled.add(instruction.close_symbol)
            is_long = float(position.quantity) > 0
            self._queue_urgent_order(
                instruction.close_symbol,
                OrderSide.SELL if is_long else OrderSide.BUY_TO_COVER,
                int(instruction.quantity),
                date,
                "roll",
            )
            self._queue_urgent_order(
                instruction.open_symbol,
                OrderSide.BUY if is_long else OrderSide.SELL_SHORT,
                int(instruction.quantity),
                date,
                "roll",
            )

    def _precompute_factors(self):
        """预计算因子数据"""
        # 只处理第一个因子（简化）
        if not self.cfg.factor_files:
            logger.warning("未指定因子文件")
            return

        fname = self.cfg.factor_files[0]
        logger.info(f"加载因子: {fname}")

        dm = self.dm
        assert dm is not None
        raw = dm.load_factor(fname)
        logger.info(
            f"  因子形状: {raw.shape}, NaN: {raw.isna().sum().sum() / (raw.shape[0] * raw.shape[1]):.2%}"
        )

        # 使用管道处理因子（如果可用）
        if self.pipeline is not None:
            processed = self.pipeline.process(raw)
        else:
            processed = raw

        # 简单填充NaN
        self._composite_signal = processed.fillna(0)

        logger.info(f"✓ 因子加载完成: {self._composite_signal.shape}")

    def set_signal(
        self,
        signal: pd.DataFrame,
        *,
        mode: Literal["scores", "weights"] = "scores",
        external_max_weight: Optional[float] = None,
    ) -> None:
        """显式注入信号矩阵（P-044 D5）：``scores``=因子分（默认原行为）；``weights``=目标权重。

        ``weights`` 模式要求每行权重和 ≤ 1 且不得为负（空头属 P-050）；
        缺列按 0 补齐（目标权重语义），未知标的与 index 不一致 fail-fast。
        ``external_max_weight``（P-048 D4）为**可选**单票上限：仅显式给值且
        ``mode="weights"`` 时校验，默认 None → 行为逐字不变。
        """
        if self.dm is None:
            raise RuntimeError("请先调用setup()方法")
        if mode not in ("scores", "weights"):
            raise ValueError(f"未知信号模式: {mode}")
        if not signal.index.equals(self.dm.trade_dates):
            raise ValueError("signal.index 必须与 dm.trade_dates 完全一致")
        unknown = set(signal.columns) - set(self.dm.stock_codes)
        if unknown:
            raise ValueError(f"signal 含未知标的: {sorted(unknown)[:5]}")
        aligned = signal.reindex(columns=self.dm.stock_codes)
        if mode == "weights":
            values = aligned.fillna(0.0)
            if (values.to_numpy() < 0).any():
                raise ValueError("weights 模式不接受负权重（空头属 P-050）")
            if (values.sum(axis=1) > 1.0 + 1e-9).any():
                raise ValueError("weights 模式要求每行权重和 ≤ 1")
            if external_max_weight is not None:
                row_max = values.max(axis=1)
                breach = row_max[row_max > external_max_weight + 1e-12]
                if not breach.empty:
                    worst_date = breach.idxmax()
                    worst_code = values.loc[worst_date].idxmax()
                    raise ValueError(
                        f"weights 模式单票超限: {worst_code} @ {worst_date} = "
                        f"{float(row_max.max()):.6f} > {external_max_weight}"
                    )
            aligned = values
        self._composite_signal = aligned
        self._signal_mode = mode

    def run(self) -> dict[str, Any]:
        """运行回测"""
        if self.dm is None:
            raise RuntimeError("请先调用setup()方法")
        if self._composite_signal is None:
            raise RuntimeError(
                "回测信号未就绪：注入 factor_pipeline/factor_combiner 的工作流"
                "需在 setup() 后设置 _composite_signal（或提供非空 factor_files）"
            )

        t0 = time.perf_counter()
        self._run_started_at = datetime.now()
        # 新一次回测 = 新 run_id（P-062）：清空上一代回填复用三元组
        self._manifest_run_id = None
        self._manifest_started_at = None
        self._manifest_finished_at = None
        logger.info("开始回测...")

        trade_dates = self.dm.trade_dates
        self._emit(
            EventType.RUN_STARTED,
            {
                "start": trade_dates[0].strftime("%Y-%m-%d"),
                "end": trade_dates[-1].strftime("%Y-%m-%d"),
                "n_dates": int(len(trade_dates)),
            },
        )

        last_date_index = len(trade_dates) - 1
        for i, date in enumerate(trade_dates):
            try:
                self._process_trading_day(date, i)

                if i == last_date_index:
                    self._snapshot_unclosed_positions()
                    self._force_liquidation(date, i)
                    self._refresh_last_nav(date)

            except Exception as e:
                self._diagnostics.record(date, "day_loop", e)
                self._emit(
                    EventType.ERROR,
                    {
                        "date": date.strftime("%Y-%m-%d"),
                        "stage": "day_loop",
                        "error_type": type(e).__name__,
                        "message": str(e)[: self._diagnostics.MAX_MESSAGE],
                    },
                )
                logger.error(f"处理交易日 {date} 时发生错误: {e}")
                if self.cfg.day_error_mode == "raise":
                    self._diagnostics.raise_if_needed()
                continue

        # 清理过期订单
        if self.pending_queue:
            self.pending_queue.mark_expired(self.dm.trade_dates[-1])

        # 六层归因落盘（关闭时零 I/O）
        if self._layer_dumper.enabled:
            trades_df = (
                self.executor.trade_log.get_trades_df() if self.executor is not None else None
            )
            self._layer_dumper.finalize(trades_df)

        # 全周期追溯落盘（关闭时零 I/O；终扫含 run 末已过期订单，F-10）
        if self._trace is not None:
            trace_trades = (
                self.executor.trade_log.get_trades_df() if self.executor is not None else None
            )
            remaining: list[Any] = []
            if self.pending_queue is not None:
                remaining.extend(self.pending_queue.get_pending_orders())
            for item in getattr(self, "_next_day_orders", None) or []:
                remaining.append(item["order"] if isinstance(item, dict) else item)
            try:
                self._trace.finalize(trace_trades, remaining)
            except OSError as exc:
                logger.warning("trace 写入失败（不影响回测结果）: %s", exc)

        elapsed = time.perf_counter() - t0
        self._emit(
            EventType.RUN_FINISHED,
            {"elapsed_s": float(elapsed), "n_days": int(len(self.dm.trade_dates))},
        )
        logger.info(f"回测完成，总耗时: {elapsed:.2f}秒")

        return self._generate_results()

    def _exec_price(self, dm: IDataManager, kind: str) -> pd.DataFrame:
        """成交/估值取价：新口径统一 raw；legacy 开关恢复旧复权口径。"""
        if self.cfg.legacy_adjustment:
            return dm.get_adj_price(kind, self.cfg.adjustment_type)
        return dm.get_adj_price(kind, "raw")

    def _emit(self, event_type: str, payload: dict[str, Any]) -> None:
        """发射引擎域事件（P-043 D4）：总线故障永不改变回测流程。"""
        bus = self._event_bus
        if bus is None:
            return
        try:
            bus.append(event_type, payload, source="engine_v2")
        except Exception as exc:  # noqa: BLE001 — 总线路由不得改变回测流程
            self._event_bus_errors += 1
            logger.debug("事件总线写入失败（不影响回测）: %s", exc)

    def _process_trading_day(self, date: pd.Timestamp, date_index: int):
        """处理单个交易日"""
        dm = self.dm
        trigger = self.trigger
        tracker = self.tracker
        signal_df = self._composite_signal
        assert dm is not None and trigger is not None
        assert tracker is not None and signal_df is not None

        logger.debug(f"处理交易日: {date}")

        # 退市结算（P-012 T-9）：先于订单处理
        self._settle_delisted(date)

        # 执行次日订单
        if hasattr(self, "_next_day_orders") and self._next_day_orders:
            self._execute_next_day_orders(date, date_index)

        # 处理待执行订单
        if self.pending_queue:
            self._process_pending_orders(date, date_index)

        # 逐日结算 + 强平 + 换月（P-050 D2）：pending queue 之后、trigger 之前
        if self._contract_specs:
            self._settle_futures(date)

        # 检查再平衡
        should_rebalance = trigger.should_trigger(
            date,
            signal=(signal_df.loc[date] if date_index < len(signal_df) else None),
            portfolio_value=tracker.get_total_value(),
        )

        # U-P061-7：每日止损评估（收盘 bar；成交在次日开盘，无前视）
        stop_triggers = self._evaluate_stops(date, is_rebalance_day=should_rebalance)

        # S1：每日触发判定（非触发日也记录，F-14；只读追加）
        if self._trace is not None:
            self._trace.on_trigger(date, trigger, should_rebalance)

        if should_rebalance:
            logger.info(f"触发再平衡: {date}")
            self._execute_rebalance(date, date_index, stop_reasons=stop_triggers)

        # 非再平衡日 / 再平衡提前返回的兜底清仓（双订单簿去重）
        self._submit_stop_exits(date, date_index, stop_triggers, is_rebalance_day=should_rebalance)

        # 更新持仓市值
        close_prices = self._exec_price(dm, "close").loc[date]
        tracker.update_market_values(date, close_prices)
        # U-P061-7：持仓清零 → 删除止损状态（触发时不删，撤单/过期可重试）
        self._sync_stop_states()
        # 风险 overlay 的 NAV 序列（P-048）：仅启用时维护，唯一 append 位点
        # （结算路径 L665-666 不得重复 append，否则 NAV 双计、DD 系统性低估）
        overlay_cfg = self.cfg.risk_overlay
        if overlay_cfg is not None and overlay_cfg.enabled:
            self._nav_history.append(float(tracker.get_total_value()))
        self._emit(
            EventType.DAY_END,
            {
                "date": date.strftime("%Y-%m-%d"),
                "total_value": float(tracker.get_total_value()),
            },
        )

        # S7：日末快照 + 活跃订单差分（只读追加；DD11）
        if self._trace is not None:
            active: list[Any] = []
            if self.pending_queue is not None:
                active.extend(self.pending_queue.get_pending_orders())
            for item in getattr(self, "_next_day_orders", None) or []:
                active.append(item["order"] if isinstance(item, dict) else item)
            trace_positions = {
                str(stock): (int(position.quantity), float(position.market_value))
                for stock, position in tracker.get_all_positions().items()
            }
            self._trace.on_day_end(
                date,
                active,
                trace_positions,
                float(tracker.get_cash()),
                float(tracker.get_total_value()),
            )

        # 主动盯市 (risk_manager)
        if self._risk_manager is not None:
            positions = tracker.get_all_positions()
            risk_actions = self._risk_manager.check_portfolio(positions)
            for action in risk_actions:
                logger.warning(f"风险动作: {action.action.name} - {action.asset} - {action.reason}")
                # 注意: 风险动作的自动执行在后续版本中实现
                # 当前仅记录日志

        # 六层归因 dump（默认关闭 → 直接返回）
        self._dump_layers(date)

    def _dump_layers(self, date: pd.Timestamp) -> None:
        """记录当日 L1/L2/L4/L6 快照（默认关闭 → 零 I/O）。"""
        dumper = self._layer_dumper
        if not dumper.enabled:
            return

        universe = self.universe
        tracker = self.tracker
        if universe is not None:
            limit_buy, limit_sell, buyable, sellable = universe.get_layer_masks(date)
        else:
            limit_buy = limit_sell = buyable = sellable = None

        if tracker is not None:
            cash = float(tracker.get_cash())
            total = float(tracker.get_total_value())
            nav = {"cash": cash, "market_value": total - cash, "total_value": total}
        else:
            nav = {"cash": 0.0, "market_value": 0.0, "total_value": 0.0}

        dumper.dump_day(date, limit_buy, limit_sell, buyable, sellable, nav)

        orders = []
        if self.pending_queue is not None:
            orders = [
                order
                for order in self.pending_queue.get_pending_orders()
                if order.create_date == date
            ]
        else:
            orders = [
                item["order"]
                for item in getattr(self, "_next_day_orders", [])
                if item.get("create_date") == date
            ]
        dumper.record_orders(date, orders)

    def _refresh_last_nav(self, date: pd.Timestamp) -> None:
        """末日期强平后刷新 L6 终值（默认关闭 → 零 I/O）。"""
        tracker = self.tracker
        # S8：末日 trace_day 末行覆写（须在 dumper 早退之前，默认 dump 关闭时仍生效）
        if self._trace is not None and tracker is not None:
            trace_positions = {
                str(stock): (int(position.quantity), float(position.market_value))
                for stock, position in tracker.get_all_positions().items()
            }
            self._trace.overwrite_last_day(
                date,
                trace_positions,
                float(tracker.get_cash()),
                float(tracker.get_total_value()),
            )
        dumper = self._layer_dumper
        if not dumper.enabled or tracker is None:
            return
        cash = float(tracker.get_cash())
        total = float(tracker.get_total_value())
        dumper.update_last_nav(
            date, {"cash": cash, "market_value": total - cash, "total_value": total}
        )

    def _snapshot_unclosed_positions(self) -> None:
        """记录强平前仍持有、但已不在目标组合中的标的（正常应为空）

        用于暴露"调出却卖不掉"（停牌/跌停/掩码限制）的隐藏失败，
        快照发生在最后交易日强制平仓之前。
        """
        if self.tracker is None:
            return
        self._unclosed_positions = {
            stock: int(position.quantity)
            for stock, position in self.tracker.get_all_positions().items()
            if int(position.quantity) > 0 and stock not in self._last_target_stocks
        }
        if self._unclosed_positions:
            logger.warning(f"调仓后仍残留未平仓标的: {self._unclosed_positions}")
        else:
            logger.info("调仓残留检查完成：无残留持仓")

    def _force_liquidation(
        self,
        date: pd.Timestamp,
        date_index: int,
        stocks: Optional[dict[str, str]] = None,
        price_override: Optional[dict[str, float]] = None,
        update_market_values: bool = True,
    ) -> int:
        """强制平仓 / 退市结算共用路径（P-012 T-9）。

        Args:
            stocks: 限定平仓标的 ``{stock: reason}``；None=全部持仓
            price_override: 逐股结算价；缺省用当日收盘价
            update_market_values: 结算路径传 False，避免重复盯市（F-I9）

        Returns:
            平仓成功只数
        """
        dm = self.dm
        executor = self.executor
        tracker = self.tracker
        assert dm is not None and executor is not None and tracker is not None

        logger.info(f"最后交易日强制平仓: {date}")

        positions = tracker.get_all_positions()
        if stocks is not None:
            positions = {stock: pos for stock, pos in positions.items() if stock in stocks}
        if not positions:
            logger.info("无持仓需要平仓")
            return 0

        close_prices = None
        if update_market_values or price_override is None:
            try:
                close_prices = self._exec_price(dm, "close").loc[date]
            except KeyError:
                logger.warning(f"最后交易日 {date} 无收盘价数据")
                if price_override is None:
                    return 0

        liquidated_count = 0
        for stock, position in list(positions.items()):
            if abs(position.quantity) < 1e-12:
                continue

            if price_override is not None and stock in price_override:
                price = price_override[stock]
            elif close_prices is not None and stock in close_prices:
                price = close_prices[stock]
            else:
                continue

            if pd.isna(price) or price <= 0:
                continue

            is_long = position.quantity > 0
            side = OrderSide.SELL if is_long else OrderSide.BUY_TO_COVER
            success, trade = executor.execute_order(
                stock, side, int(abs(position.quantity)), date, float(price)
            )

            if success and trade:
                tracker.execute_trade(trade)
                liquidated_count += 1
                if self._trace is not None:
                    reason = (
                        "final_liquidation"
                        if stocks is None
                        else stocks.get(stock, "final_liquidation")
                    )
                    self._trace.on_close(date, stock, reason)
                    self._trace.on_fill(trade, None, direct=True)
                logger.info(f"强制平仓: {stock} {position.quantity}股 @ {float(price):.2f}")

        if update_market_values and close_prices is not None:
            tracker.update_market_values(date, close_prices)
        logger.info(f"强制平仓完成: {liquidated_count}只股票")
        return liquidated_count

    def _settle_delisted(self, date: pd.Timestamp) -> None:
        """退市日结算（P-012 T-9）：先于订单处理，按 last_close×(1+delist_return)。"""
        dm = self.dm
        tracker = self.tracker
        if dm is None or tracker is None:
            return

        snap = getattr(dm, "universe", None)
        if snap is None or snap.delist is None or snap.delist.empty:
            return

        positions = tracker.get_all_positions()
        if not positions:
            return

        try:
            close = getattr(dm, "close", None)
        except (FileNotFoundError, KeyError):
            close = None

        stocks: dict[str, str] = {}
        prices: dict[str, float] = {}
        for _, row in snap.delist.iterrows():
            stock = str(row["stock"])
            delist_date = pd.to_datetime(row.get("delist_date"), errors="coerce")
            if pd.isna(delist_date) or pd.Timestamp(delist_date) != date:
                continue

            position = positions.get(stock)
            if position is None or position.quantity <= 0:
                continue

            last_close = self._last_close(close, stock, date)
            if last_close is None:
                self._unclosed_positions[stock] = int(position.quantity)
                logger.warning(f"退市日 {date} 无 {stock} 可用行情且无结算价，跳过")
                continue

            delist_return = row.get("delist_return")
            if pd.notna(delist_return):
                prices[stock] = float(last_close) * (1 + float(delist_return))
                self._delist_return_source[stock] = "delist_return"
            else:
                prices[stock] = float(last_close)
                self._delist_return_source[stock] = "last_close"
            stocks[stock] = "delisted"

        if not prices:
            return

        closed = self._force_liquidation(
            date,
            0,
            stocks=stocks,
            price_override=prices,
            update_market_values=False,
        )
        self._n_delisted_closed += closed

    def _last_close(self, close: Optional[pd.DataFrame], stock: str, date: pd.Timestamp):
        """取 ``date`` 及之前最后一个有效收盘价。"""
        if close is None or stock not in close.columns:
            return None
        series = close[stock].loc[:date].dropna()
        if series.empty:
            return None
        return float(series.iloc[-1])

    def _universe_report(self) -> dict[str, Any]:
        """股票池快照与退市结算报告字段（E4 / V11 / V18）。"""
        status = getattr(self.dm, "universe_status", {}) or {}
        sources = set(self._delist_return_source.values())
        if not sources:
            delist_source = None
        elif len(sources) == 1:
            delist_source = sources.pop()
        else:
            delist_source = "mixed"

        return {
            "survivorship": status.get("survivorship", "uncorrected"),
            "n_unknown_list": status.get("n_unknown_list", 0),
            "n_unknown_delist": status.get("n_unknown_delist", 0),
            "n_listed": status.get("n_listed", 0),
            "n_delisted": status.get("n_delisted", 0),
            "data_version": status.get("data_version", "unknown"),
            "delist_period_handled": status.get("delist_period_handled", False),
            "delist_return_source": delist_source,
            "n_delisted_closed": self._n_delisted_closed,
        }

    def _clamp_sell_quantity(self, order: PendingOrder) -> int:
        """卖出数量按可卖持仓夹紧（P-014 D2/D6）；BUY 原样返回。

        同一交易日多笔卖单按队列顺序依次夹紧：前一笔成交后持仓立即减少，
        后续订单看到的是最新持仓，因此不会出现「多笔卖单合计超过持仓」。
        """
        if order.side != OrderSide.SELL:
            return int(order.quantity)

        tracker = self.tracker
        if tracker is None:
            return int(order.quantity)

        position = tracker.get_position(order.stock)
        available = max(int(position.quantity), 0) if position is not None else 0
        if available <= 0:
            return 0
        return min(int(order.quantity), available)

    def _cancel_next_day_orders(self, date: pd.Timestamp, stocks: Optional[set[str]] = None) -> int:
        """撤销次日开盘订单（P-014 D5，队列路径 ``cancel_orders`` 的对应物）。

        Args:
            date: 撤销日期
            stocks: 限定标的；None 表示全部

        Returns:
            撤销数量
        """
        orders = getattr(self, "_next_day_orders", None)
        if not orders:
            return 0

        remaining = []
        cancelled = 0
        for info in orders:
            order = info["order"]
            if info.get("_kind") in ("liquidation", "roll"):
                remaining.append(info)
                continue
            if stocks is None or order.stock in stocks:
                order.mark_cancelled(date)
                cancelled += 1
                continue
            remaining.append(info)

        self._next_day_orders = remaining
        if cancelled:
            logger.info(f"撤销{cancelled}个次日开盘订单（再平衡刷新订单簿）")
        return cancelled

    def _expire_next_day_orders(self, date: pd.Timestamp) -> int:
        """按 ``max_pending_days_{buy,sell}`` 过期次日开盘订单（P-014 D7）。

        与 :meth:`PendingOrderQueue.mark_expired` 同语义（含半衰期机制），
        避免无再平衡时被阻断订单永久滞留。

        Returns:
            过期数量
        """
        orders = getattr(self, "_next_day_orders", None)
        if not orders:
            return 0

        max_buy = self.cfg.max_pending_days_buy
        max_sell = self.cfg.max_pending_days_sell
        active = []
        expired = 0
        for info in orders:
            order = info["order"]
            if info.get("_kind") in ("liquidation", "roll"):
                active.append(info)
                continue
            max_days = max_buy if order.side == OrderSide.BUY else max_sell
            if order.is_expired(date, max_days):
                order.mark_expired(date)
                expired += 1
                logger.info(
                    f"次日订单已过期: {order.stock} {order.side.name} "
                    f"{order.quantity}股（创建于 {info['create_date'].date()}）"
                )
                continue
            active.append(info)

        self._next_day_orders = active
        return expired

    def _process_pending_orders(self, date: pd.Timestamp, date_index: int):
        """处理待执行订单"""
        if not self.pending_queue:
            return

        dm = self.dm
        universe = self.universe
        executor = self.executor
        tracker = self.tracker
        assert dm is not None and universe is not None
        assert executor is not None and tracker is not None

        pending_orders = self.pending_queue.get_pending_orders()
        if not pending_orders:
            return

        logger.debug(f"处理{len(pending_orders)}个待执行订单")

        open_prices = self._exec_price(dm, "open").loc[date]
        close_prices = (
            self._exec_price(dm, "close").loc[date] if date_index < len(dm.returns) else None
        )

        buyable_mask = universe.buyable.loc[date]
        sellable_mask = universe.sellable.loc[date]

        executed_orders = []
        skipped_suspended = []
        skipped_price = []

        for order in pending_orders:
            if order.side in (OrderSide.BUY, OrderSide.BUY_TO_COVER):
                if not buyable_mask.get(order.stock, False):
                    if self._trace is not None:
                        self._trace.on_order_rejected(
                            order, self._trace_reject(order, date, buyable=False)
                        )
                    skipped_suspended.append(order.stock)
                    continue
            else:
                if not sellable_mask.get(order.stock, False):
                    if self._trace is not None:
                        self._trace.on_order_rejected(
                            order, self._trace_reject(order, date, sellable=False)
                        )
                    skipped_suspended.append(order.stock)
                    continue

            # P-050：平空单按当前持仓夹紧；已无持仓 → 作废（避免重复平仓越量）
            if order.side == OrderSide.BUY_TO_COVER:
                held = tracker.get_position(order.stock)
                available = abs(int(held.quantity)) if held is not None else 0
                if available <= 0:
                    if self._trace is not None:
                        self._trace.on_order_rejected(
                            order, self._trace_reject(order, date, has_position=False)
                        )
                    self.pending_queue.cancel_order(order, date)
                    logger.info(f"平空订单已无持仓，已作废: {order.stock}")
                    continue
                if order.quantity > available:
                    order.quantity = available

            qty = self._clamp_sell_quantity(order)
            if qty <= 0:
                # 无可卖持仓：作废订单，避免负持仓（P-014 D2/D6）
                if self._trace is not None:
                    self._trace.on_order_rejected(
                        order, self._trace_reject(order, date, has_position=False)
                    )
                self.pending_queue.cancel_order(order, date)
                logger.warning(f"卖出订单无可卖持仓，已作废: {order.stock} {order.quantity}股")
                continue

            if order.stock not in open_prices:
                if self._trace is not None:
                    self._trace.on_order_rejected(
                        order, self._trace_reject(order, date, has_price=False)
                    )
                skipped_price.append(order.stock)
                continue

            open_price = open_prices[order.stock]
            close_price = (
                close_prices[order.stock]
                if close_prices is not None and order.stock in close_prices
                else None
            )

            # P-033 D2：开盘价有效性过滤（与 next-day 路径同口径）
            if not is_valid_price(open_price):
                if self._trace is not None:
                    self._trace.on_order_rejected(
                        order, self._trace_reject(order, date, has_price=False)
                    )
                skipped_price.append(order.stock)
                continue

            # P-047 A2：BUY 最小现金闸门（队列路径整单拒绝，订单保留在队列）
            if order.side == OrderSide.BUY:
                required_cash = estimate_buy_cash(
                    open_price * qty,
                    commission_rate=self.cfg.cost.commission_rate,
                    commission_min=self.cfg.cost.commission_min,
                    slippage_pct=self.cfg.cost.slippage_pct,
                )
                if self._avail_cash() < required_cash:
                    if self._trace is not None:
                        self._trace.on_order_rejected(
                            order, self._trace_reject(order, date, cash_short=True)
                        )
                    logger.warning(
                        f"BUY 现金不足，整单跳过（保留队列）: {order.stock} "
                        f"qty={qty} 需要={required_cash:.2f} 可用={self._avail_cash():.2f}"
                    )
                    continue

            if qty < order.quantity:
                logger.warning(
                    f"卖出数量按可卖持仓夹紧: {order.stock} " f"订单={order.quantity} 实际={qty}"
                )

            success, trade = executor.execute_order(
                order.stock, order.side, qty, date, open_price, close_price
            )

            if success and trade:
                tracker.execute_trade(trade)
                self.pending_queue.mark_executed(order, date, trade.price)
                if self._trace is not None:
                    self._trace.on_fill(trade, order)
                    self._record_close_reason(date, order)
                executed_orders.append(order)
                logger.debug(f"待执行订单执行成功: {order.stock} {order.side.name}")
            else:
                if order.side == OrderSide.BUY and self.cfg.enable_fallback:
                    fallback_success = self._try_fallback_order(order, date, date_index)
                    if fallback_success:
                        executed_orders.append(order)

        # 记录被跳过的订单
        if skipped_suspended:
            logger.info(
                f"跳过{len(skipped_suspended)}个不可交易股票订单: "
                f"{', '.join(skipped_suspended)}"
            )
        if skipped_price:
            logger.warning(
                f"跳过{len(skipped_price)}个缺少价格数据订单: " f"{', '.join(skipped_price)}"
            )

        self.pending_queue.mark_expired(date)

    def _try_fallback_order(self, original_order, date: pd.Timestamp, date_index: int) -> bool:
        """尝试备选替补订单"""
        signal_df = self._composite_signal
        assert signal_df is not None
        if not self.pending_queue or date_index >= len(signal_df):
            return False

        universe = self.universe
        dm = self.dm
        executor = self.executor
        tracker = self.tracker
        assert universe is not None and dm is not None
        assert executor is not None and tracker is not None

        daily_signal = signal_df.iloc[date_index]

        excluded_stocks = [original_order.stock]
        fallback_stocks = select_fallback_stocks(
            daily_signal, excluded_stocks, self.cfg.max_fallback_depth
        )

        if not fallback_stocks:
            return False

        buyable_mask = universe.buyable.loc[date]

        for fallback_stock in fallback_stocks:
            if not buyable_mask.get(fallback_stock, False):
                continue

            open_prices = self._exec_price(dm, "open").loc[date]
            if fallback_stock not in open_prices:
                continue

            open_price = open_prices[fallback_stock]

            fallback_order = create_pending_order(
                fallback_stock, OrderSide.BUY, original_order.quantity, date
            )
            fallback_order.fallback_stock = original_order.stock
            if self._trace is not None:
                self._trace.on_order_created(fallback_order)

            success, trade = executor.execute_pending_order(fallback_order, date, open_price)

            if success and trade:
                tracker.execute_trade(trade)
                self.pending_queue.mark_executed(original_order, date, trade.price)
                original_order.fallback_stock = fallback_stock
                if self._trace is not None:
                    self._trace.on_fill(
                        trade,
                        fallback_order,
                        replaces_order_ref=self._trace.order_ref(original_order),
                    )

                logger.info(f"备选订单执行成功: {fallback_stock} 替代 {original_order.stock}")
                return True

        return False

    # ------------------------------------------------------------------
    # U-P061-7：止损接入（``cfg.stops=None`` 时所有入口首行早退）
    # ------------------------------------------------------------------

    def _tag_exit_order(self, order: Any, reason_map: Optional[dict[str, str]]) -> None:
        """退出订单打标；未启用 stops 时保持空串（默认零行为）。"""
        if self._stop_engine is None:
            return
        if getattr(order, "side", None) not in (OrderSide.SELL, OrderSide.BUY_TO_COVER):
            return
        order.reason = (reason_map or {}).get(str(order.stock), "rebalance")

    def _evaluate_stops(self, date: pd.Timestamp, *, is_rebalance_day: bool) -> dict[str, str]:
        """逐日推进止损状态机；返回当日闩锁标的 → 平仓原因。"""
        if self._stop_engine is None:
            return {}
        dm = self.dm
        tracker = self.tracker
        universe = self.universe
        if dm is None or tracker is None or universe is None:
            return {}
        try:
            open_row = self._exec_price(dm, "open").loc[date]
            high_row = self._exec_price(dm, "high").loc[date]
            low_row = self._exec_price(dm, "low").loc[date]
            close_row = self._exec_price(dm, "close").loc[date]
            sellable_row = universe.sellable.loc[date]
        except (KeyError, IndexError, FileNotFoundError):
            return {}

        reasons: dict[str, str] = {}
        for raw_code, position in tracker.get_all_positions().items():
            code = str(raw_code)
            if position.asset_type != AssetType.STOCK or float(position.quantity) <= 0:
                continue
            if code in self._stop_exit_reason:
                reasons[code] = self._stop_exit_reason[code]
                continue
            values = (
                open_row.get(code),
                high_row.get(code),
                low_row.get(code),
                close_row.get(code),
            )
            if any(value is None or pd.isna(value) for value in values):
                continue
            bar = StopBar(
                date=date,
                open=float(values[0]),
                high=float(values[1]),
                low=float(values[2]),
                close=float(values[3]),
            )
            state = self._stop_states.get(code)
            if state is None:
                entry = float(position.avg_cost) if float(position.avg_cost) > 0 else bar.close
                self._stop_states[code] = StopState(
                    entry_price=entry,
                    peak_price=max(bar.high, entry),
                    bar_count=1,
                    entry_date=date.strftime("%Y-%m-%d"),
                )
                continue
            new_state, decision = self._stop_engine.update(state, bar)
            self._stop_states[code] = new_state
            if decision.action != "exit":
                continue
            # 非再平衡日：不可卖则保留状态（bar_count 已递增），下一交易日重试
            if not is_rebalance_day and not bool(sellable_row.get(code, False)):
                continue
            self._stop_exit_reason[code] = decision.reason
            reasons[code] = decision.reason
            logger.info(
                "止损触发: %s %s entry=%.4f close=%.4f",
                code,
                decision.reason,
                state.entry_price,
                bar.close,
            )
        return reasons

    def _has_inflight_sell(self, stock: str) -> bool:
        """双订单簿检查：是否已有在途卖单。"""
        if self.pending_queue is not None:
            if self.pending_queue.get_pending_orders(stock, OrderSide.SELL):
                return True
        for info in getattr(self, "_next_day_orders", None) or []:
            order = info["order"] if isinstance(info, dict) else info
            if getattr(order, "stock", None) == stock and getattr(order, "side", None) == (
                OrderSide.SELL
            ):
                return True
        return False

    def _submit_stop_exits(
        self,
        date: pd.Timestamp,
        date_index: int,
        triggers: dict[str, str],
        *,
        is_rebalance_day: bool,
    ) -> None:
        """为闩锁标的兜底生成全量清仓订单（再平衡日已出单时由去重跳过）。"""
        if not triggers or self.tracker is None or self.dm is None:
            return
        self._trace_stop_targets(date, triggers)
        try:
            prices = self._exec_price(self.dm, "close").loc[date]
        except (KeyError, IndexError, FileNotFoundError):
            return
        sellable_row = None
        if not is_rebalance_day and self.universe is not None:
            try:
                sellable_row = self.universe.sellable.loc[date]
            except (KeyError, IndexError):
                sellable_row = None

        targets: dict[str, TargetPosition] = {}
        for code in triggers:
            position = self.tracker.get_position(code)
            if position is None or abs(float(position.quantity)) < 1e-9:
                continue
            if self._has_inflight_sell(code):
                continue
            if sellable_row is not None and not bool(sellable_row.get(code, False)):
                continue
            raw_price = prices.get(code)
            price = None if raw_price is None or pd.isna(raw_price) else float(raw_price)
            targets[code] = TargetPosition(
                stock=code,
                current_quantity=int(position.quantity),
                target_quantity=0,
                price=price,
                weight=0.0,
                is_exit=True,
            )
        if targets:
            self._generate_rebalance_orders(date, targets, date_index, reason_map=triggers)

    def _trace_stop_targets(self, date: pd.Timestamp, triggers: dict[str, str]) -> None:
        """非再平衡日的止损目标行（保持 trace「目标 → 订单」链路完整）。"""
        if self._trace is None or not triggers or self.tracker is None:
            return
        universe = self.universe
        rows: list[dict[str, Any]] = []
        for code in triggers:
            position = self.tracker.get_position(code)
            current = (
                0
                if position is None or abs(float(position.quantity)) < 1e-9
                else int(position.quantity)
            )
            signal_value: Any = None
            if self._composite_signal is not None and date in self._composite_signal.index:
                if code in self._composite_signal.columns:
                    raw = self._composite_signal.at[date, code]
                    if raw is not None and not pd.isna(raw):
                        signal_value = float(raw)
            tradable = buyable = sellable = False
            if universe is not None:
                try:
                    tradable = bool(universe.tradable.loc[date].get(code, False))
                    buyable = bool(universe.buyable.loc[date].get(code, False))
                    sellable = bool(universe.sellable.loc[date].get(code, False))
                except (KeyError, IndexError):
                    tradable = buyable = sellable = False
            rows.append(
                {
                    "stock": code,
                    "signal": signal_value,
                    "target_weight": 0.0,
                    "target_qty": 0,
                    "current_qty": current,
                    "is_exit": True,
                    "tradable": tradable,
                    "buyable": buyable,
                    "sellable": sellable,
                }
            )
        self._trace.on_targets(date, rows)

    def _sync_stop_states(self) -> None:
        """持仓清零 / 非股票多头 → 删除止损状态与闩锁。"""
        if self._stop_engine is None or self.tracker is None:
            return
        for code in list(self._stop_states):
            position = self.tracker.get_position(code)
            if (
                position is None
                or abs(float(position.quantity)) < 1e-9
                or position.asset_type != AssetType.STOCK
            ):
                self._stop_states.pop(code, None)
                self._stop_exit_reason.pop(code, None)

    def _record_close_reason(self, date: pd.Timestamp, order: Any) -> None:
        """成交后持仓清零 → 写 trace 平仓原因（仅 stops 相关订单有 reason）。"""
        if self._trace is None or self.tracker is None:
            return
        reason = str(getattr(order, "reason", ""))
        if reason not in CLOSE_REASONS:
            return
        position = self.tracker.get_position(str(order.stock))
        if position is None or abs(float(position.quantity)) < 1e-9:
            self._trace.on_close(date, str(order.stock), reason)

    def _execute_rebalance(
        self,
        date: pd.Timestamp,
        date_index: int,
        stop_reasons: Optional[dict[str, str]] = None,
    ):
        """执行再平衡（``stop_reasons`` 为当日止损闩锁标的 → 最终权重置 0）"""
        signal_df = self._composite_signal
        assert signal_df is not None
        if date_index >= len(signal_df):
            return

        dm = self.dm
        universe = self.universe
        optimizer = self.optimizer
        tracker = self.tracker
        returns_matrix = self._returns_matrix
        assert dm is not None and universe is not None
        assert optimizer is not None and tracker is not None

        # 取消过期订单（P-014 D5：两条执行路径共用「再平衡刷新订单簿」语义）
        # U-P061-7：stops 启用时撤单范围扩为「信号域 ∪ 当前持仓」，避免域外止损单重复
        cancel_scope = set(signal_df.columns)
        if self._stop_engine is not None:
            cancel_scope |= set(tracker.get_all_positions())
        if self.pending_queue:
            for stock in cancel_scope:
                self.pending_queue.cancel_orders(stock, date)
        elif getattr(self, "_next_day_orders", None):
            self._cancel_next_day_orders(date, cancel_scope)

        # 获取因子信号
        daily_signal = signal_df.iloc[date_index]

        # 过滤可交易股票
        tradable_mask = universe.tradable.loc[date]
        tradable_stocks = daily_signal[tradable_mask].dropna()

        if len(tradable_stocks) == 0:
            logger.warning(f"日期 {date} 没有可交易股票")
            return

        # 组合优化（P-044 D5）：weights 模式策略直出，跳过优化器（权重不得二次优化）
        cov_matrix = None  # P-046a：单一入口，optimizer 与 overlay 共用
        if self._signal_mode == "weights":
            if self.cfg.allows_short(AssetType.STOCK):
                target_weights = daily_signal
            else:
                # D7：期货天然双向；仅股票列受开关截断
                target_weights = daily_signal.copy()
                stock_cols = [c for c in target_weights.index if c not in self._contract_specs]
                if stock_cols:
                    target_weights.loc[stock_cols] = target_weights.loc[stock_cols].clip(lower=0.0)
            returns_data = None  # 统一定义（P-048 overlay 的 cov 来源判空）
        else:
            try:
                if date_index >= self.cfg.optimizer.cov_lookback:
                    assert returns_matrix is not None
                    start_idx = date_index - self.cfg.optimizer.cov_lookback
                    end_idx = date_index
                    returns_data = pd.DataFrame(
                        returns_matrix[start_idx:end_idx],
                        index=dm.trade_dates[start_idx:end_idx],
                        columns=dm.stock_codes,
                    )
                else:
                    returns_data = None

                cov_matrix = None
                if returns_data is not None and len(returns_data) >= 2:
                    cov_matrix = estimate_cov(returns_data, method=self.cfg.optimizer.cov_method)

                result = _optimize_with_diagnostics(
                    optimizer, tradable_stocks, returns_data, cov_matrix
                )
                target_weights = result.weights
                if result.infeasible_kind is not None or result.message:
                    self._diagnostics.record_detail(
                        date,
                        "rebalance",
                        category="config" if result.infeasible_kind == "lower" else "optimizer",
                        error_type=_WARNING_ERROR_TYPES.get(
                            result.warning_kind or "", "InfeasibleConstraints"
                        ),
                        message=result.message or str(result.infeasible_kind),
                        retryable=False,
                        infeasible_kind=result.infeasible_kind,
                        method=result.method,
                        n_selected=result.n_selected,
                        max_weight=result.max_weight,
                        min_weight=result.min_weight,
                        cash_residual=result.cash_residual,
                    )

                logger.debug(f"优化得到{len(target_weights)}只股票的目标权重")
            except Exception as e:
                self._diagnostics.record(date, "rebalance", e)
                self._emit(
                    EventType.ERROR,
                    {
                        "date": date.strftime("%Y-%m-%d"),
                        "stage": "rebalance",
                        "error_type": type(e).__name__,
                        "message": str(e)[: self._diagnostics.MAX_MESSAGE],
                    },
                )
                logger.error(f"组合优化失败: {e}")
                return

        # 目标持仓依赖项（P-051a：上移以服务 sizing 的 min_size/max_size）
        try:
            prices = self._exec_price(dm, "close").loc[date]
        except (KeyError, IndexError):
            logger.warning(f"日期 {date} 缺少收盘价数据，跳过本次再平衡")
            return

        positions = tracker.get_all_positions()
        stock_short = self.cfg.allows_short(AssetType.STOCK)
        allow_short = stock_short or bool(self._contract_specs)
        current_positions = {
            stock: int(position.quantity)
            for stock, position in positions.items()
            if int(position.quantity) > 0 or (allow_short and int(position.quantity) != 0)
        }
        total_value = compute_portfolio_value(
            self._avail_cash(),
            current_positions,
            prices,
            {stock: position.market_value for stock, position in positions.items()},
            equity_symbols=set(self._contract_specs),
            allow_negative_stock=self.cfg.allow_negative_stock_positions,
        )

        # 仓位管理（P-051a，opt-in；D6：位于 overlay 之前、optimizer 之后）
        sizing_cfg = self.cfg.sizing
        if sizing_cfg is not None and not allow_short:
            target_map = {str(code): float(weight) for code, weight in target_weights.items()}
            finite_prices = {
                str(code): float(price)
                for code, price in prices.items()
                if code in target_map
                and price is not None
                and np.isfinite(float(price))
                and float(price) > 0.0
            }
            if len(finite_prices) < len(target_map):
                logger.warning(
                    "sizing 跳过：sizing_skipped_bad_price（%d/%d 无有限正价格）",
                    len(target_map) - len(finite_prices),
                    len(target_map),
                )
            else:
                cov = None
                codes = None
                if sizing_cfg.method == "vol_target":
                    window = sizing_cfg.vol_lookback
                    if date_index < window:
                        logger.warning(
                            "sizing 跳过：insufficient_history（%d < %d）", date_index, window
                        )
                    else:
                        assert returns_matrix is not None
                        rets = pd.DataFrame(
                            returns_matrix[date_index - window : date_index],
                            index=dm.trade_dates[date_index - window : date_index],
                            columns=dm.stock_codes,
                        )
                        cov_daily = estimate_cov(rets, method=self.cfg.optimizer.cov_method)
                        # G5 / I4：Σ 与 target_vol 同口径（日频 → 年化）
                        cov = cov_daily.to_numpy() * TRADING_DAYS
                        codes = [str(code) for code in cov_daily.columns]
                if sizing_cfg.method == "none" or cov is not None:
                    sized = apply_sizing(
                        target_map,
                        config=sizing_cfg,
                        cov=cov,
                        codes=codes,
                        total_value=float(total_value),
                        prices=finite_prices,
                    )
                    if sized.diagnostics.reasons.get("portfolio") == "zero_vol":
                        logger.warning("sizing zero_vol：Σ 退化，scale=1.0（P-047 F6）")
                    target_weights = (
                        pd.Series(sized.weights).reindex(target_weights.index).fillna(0.0)
                    )

        # 风险 overlay（P-048，opt-in；D1 三层架构的 post-optimizer 层）
        overlay_cfg = self.cfg.risk_overlay
        if overlay_cfg is not None and overlay_cfg.enabled:
            if cov_matrix is not None:
                # P-046a：复用 optimizer 同一份 Σ（单一入口，消除裸 np.cov 旁路）
                # O-P051a-2：Σ 与 target_vol 同口径（日频 → 年化，与 sizing 路径同构）
                cov = cov_matrix.to_numpy() * TRADING_DAYS
                cov_codes = [str(code) for code in cov_matrix.columns]
            else:
                cov, cov_codes = None, []
            overlay_result = apply_overlay(
                {str(code): float(weight) for code, weight in target_weights.items()},
                nav_history=self._nav_history,
                cov=cov,
                codes=cov_codes,
                config=overlay_cfg,
            )
            target_weights = (
                pd.Series(overlay_result.weights).reindex(target_weights.index).fillna(0.0)
            )

        if allow_short and not stock_short:
            # D7：期货天然双向；股票负权重由开关截断为 0（不产生股票空头意图）
            stock_cols = [c for c in target_weights.index if c not in self._contract_specs]
            if stock_cols:
                target_weights = target_weights.copy()
                target_weights.loc[stock_cols] = target_weights.loc[stock_cols].clip(lower=0.0)

        # P-046c B4d：行业上限（引擎级严格投影；期货/现金不受影响）
        industry_cap = self.cfg.optimizer.industry_max_weight
        if industry_cap is not None:
            industry_tags = self._industry_tags(date)
            if industry_tags is not None:
                try:
                    projection = project_industry_cap(
                        target_weights,
                        industry_tags,
                        cap=industry_cap,
                        max_weight=self.cfg.optimizer.max_weight,
                    )
                except InfeasibleConstraintError as exc:
                    self._diagnostics.record(date, "rebalance", exc)
                    self._emit(
                        EventType.ERROR,
                        {
                            "date": date.strftime("%Y-%m-%d"),
                            "stage": "rebalance",
                            "error_type": type(exc).__name__,
                            "message": str(exc)[: self._diagnostics.MAX_MESSAGE],
                        },
                    )
                    logger.error("行业上限投影不可行: %s", exc)
                    return
                target_weights = projection.weights
                if projection.applied:
                    logger.info(
                        "行业上限投影: groups=%d unclassified=%d max_group %.4f→%.4f L1=%.4f",
                        projection.n_groups,
                        projection.n_unclassified,
                        projection.max_group_before,
                        projection.max_group_after,
                        projection.l1_deviation,
                    )

        # U-P061-7：止损闩锁 → 最终权重置 0（所有缩放层之后；禁止同日重建）
        if stop_reasons:
            target_weights = target_weights.reindex(
                target_weights.index.union(list(stop_reasons)), fill_value=0.0
            )
            target_weights.loc[list(stop_reasons)] = 0.0

        targets = build_target_positions(
            target_weights,
            current_positions,
            prices,
            total_value,
            round_lot=self.cfg.optimizer.round_lot,
            allow_short=allow_short,
            multipliers={symbol: spec.multiplier for symbol, spec in self._contract_specs.items()}
            or None,
        )
        self._last_targets = targets
        self._last_target_stocks = {
            stock
            for stock, target in targets.items()
            if target.target_quantity > 0 or target.target_quantity < 0
        }
        # S2：目标持仓行（full=True 追加全 universe 的 signal/掩码行）
        if self._trace is not None:
            tradable_mask = universe.tradable.loc[date]
            buyable_mask = universe.buyable.loc[date]
            sellable_mask = universe.sellable.loc[date]
            trace_rows: list[dict[str, Any]] = []

            def _signal_of(stock: str) -> Any:
                value = daily_signal.get(stock)
                if value is None or pd.isna(value):
                    return None
                return float(value)

            for stock, target in targets.items():
                trace_rows.append(
                    {
                        "stock": stock,
                        "signal": _signal_of(stock),
                        "target_weight": float(target.weight),
                        "target_qty": int(target.target_quantity),
                        "current_qty": int(target.current_quantity),
                        "is_exit": bool(target.is_exit),
                        "tradable": bool(tradable_mask.get(stock, False)),
                        "buyable": bool(buyable_mask.get(stock, False)),
                        "sellable": bool(sellable_mask.get(stock, False)),
                    }
                )
            if self._trace.config.full:
                for stock in daily_signal.index:
                    if stock in targets:
                        continue
                    trace_rows.append(
                        {
                            "stock": str(stock),
                            "signal": _signal_of(str(stock)),
                            "target_weight": 0.0,
                            "target_qty": 0,
                            "current_qty": int(current_positions.get(str(stock), 0)),
                            "is_exit": False,
                            "tradable": bool(tradable_mask.get(stock, False)),
                            "buyable": bool(buyable_mask.get(stock, False)),
                            "sellable": bool(sellable_mask.get(stock, False)),
                        }
                    )
            self._trace.on_targets(date, trace_rows)
        self._emit(
            EventType.REBALANCE,
            {
                "date": date.strftime("%Y-%m-%d"),
                "n_targets": len(self._last_target_stocks),
            },
        )
        if self._layer_dumper.enabled:
            self._layer_dumper.record_targets(date, self._last_target_stocks)

        # 生成交易订单
        if self._execution_policy is not None:
            self._generate_orders_via_policy(
                date, target_weights, date_index, reason_map=stop_reasons
            )
        else:
            self._generate_rebalance_orders(date, targets, date_index, reason_map=stop_reasons)

    def _industry_tags(self, date: pd.Timestamp) -> Optional[pd.Series]:
        """行业标签（P-046c）；整体缺失/日期缺失 → 一次性 warning 并返回 None。"""
        dm = self.dm
        table = getattr(dm, "industry", None) if dm is not None else None
        if table is None or date not in table.index:
            if not self._industry_cap_warned:
                logger.warning(
                    "industry_max_weight 已配置但行业数据不可用（date=%s），跳过行业上限",
                    date,
                )
                self._industry_cap_warned = True
            return None
        return table.loc[date]

    def _generate_orders_via_policy(
        self,
        date: pd.Timestamp,
        target_weights: pd.Series,
        date_index: int,
        reason_map: Optional[dict[str, str]] = None,
    ):
        """通过 ExecutionPolicy 抽象层生成再平衡订单

        使用 SignalTranslator + ExecutionPolicy 替代旧路径的
        _generate_rebalance_orders，实现资产类型无关的订单生成。

        Args:
            date: 再平衡日期
            target_weights: 优化器输出的目标权重
            date_index: 日期索引
            reason_map: 止损闩锁标的 → 平仓原因（U-P061-7）
        """
        # 收集当前持仓
        tracker = self.tracker
        dm = self.dm
        policy = self._execution_policy
        assert tracker is not None and dm is not None
        assert policy is not None

        current_positions = {
            stock: pos.quantity for stock, pos in tracker.get_all_positions().items()
        }

        # 获取收盘价
        try:
            all_close = self._exec_price(dm, "close")
            if date in all_close.index:
                close_prices = all_close.loc[date]
            else:
                return
        except (KeyError, IndexError):
            return

        total_value = tracker.get_total_value()

        # 1. 权重信号 → OrderIntent
        intents = SignalTranslator.from_weights(
            target_weights=target_weights,
            current_positions=current_positions,
            prices=close_prices,
            total_value=total_value,
            asset_type="stock",
            allow_short=self.cfg.allows_short(AssetType.STOCK),
        )

        # 2. OrderIntent → PendingOrder (通过 ExecutionPolicy)
        all_orders: list[PendingOrder] = []
        for intent in intents:
            orders = policy.create_orders(intent, date)
            all_orders.extend(orders)

        # 3. 订单入队/执行
        for order in all_orders:
            self._tag_exit_order(order, reason_map)
            if self._trace is not None:
                self._trace.on_order_created(order)
            if self.pending_queue:
                self.pending_queue.add_order(order)
            else:
                self._execute_order_next_open(order, date, date_index)

        logger.debug(f"通过ExecutionPolicy生成{len(all_orders)}个订单")

    def _generate_rebalance_orders(
        self,
        date: pd.Timestamp,
        targets: dict[str, TargetPosition],
        date_index: int,
        reason_map: Optional[dict[str, str]] = None,
    ):
        """生成再平衡订单

        先卖出（含清仓与减仓）再买入：订单队列路径无资金校验，
        卖出先成交可在同一开盘把回款计入现金，避免不必要的负现金。
        ``reason_map``（U-P061-7）为止损闩锁标的 → 平仓原因。
        """
        orders = []
        exits: list[PendingOrder] = []
        entries: list[PendingOrder] = []

        for target in targets.values():
            current = int(target.current_quantity)
            desired = int(target.target_quantity)
            if desired == current:
                continue
            for side_name, qty in split_reversal(current, desired):
                if qty <= 0:
                    continue
                order = create_pending_order(target.stock, OrderSide[side_name], int(qty), date)
                self._tag_exit_order(order, reason_map)
                if self._trace is not None:
                    self._trace.on_order_created(order)
                if side_name in ("SELL", "BUY_TO_COVER"):
                    exits.append(order)
                else:
                    entries.append(order)

        orders = exits + entries

        for order in orders:
            if self.pending_queue:
                self.pending_queue.add_order(order)
            else:
                self._execute_order_next_open(order, date, date_index)

    def _execute_order_next_open(self, order, date: pd.Timestamp, date_index: int):
        """延迟到次日开盘执行订单"""
        if not hasattr(self, "_next_day_orders"):
            self._next_day_orders = []

        self._next_day_orders.append(
            {"order": order, "create_date": date, "create_date_index": date_index}
        )
        logger.debug(f"订单标记为次日开盘执行: {order.stock} {order.side.name} {order.quantity}股")

    def _execute_next_day_orders(self, date: pd.Timestamp, date_index: int):
        """执行次日开盘订单"""
        if not hasattr(self, "_next_day_orders") or not self._next_day_orders:
            return

        dm = self.dm
        universe = self.universe
        tracker = self.tracker
        executor = self.executor
        assert dm is not None and universe is not None
        assert tracker is not None and executor is not None

        # P-014 D7：先过期，再执行（与队列路径 mark_expired 同语义）
        self._expire_next_day_orders(date)
        if not self._next_day_orders:
            return

        logger.info(f"执行次日开盘订单: {len(self._next_day_orders)}个订单, 日期: {date}")

        try:
            open_prices = self._exec_price(dm, "open").loc[date]
        except KeyError:
            logger.warning(f"日期 {date} 没有开盘价数据")
            return

        buyable_mask = universe.buyable.loc[date] if hasattr(universe, "buyable") else None
        sellable_mask = universe.sellable.loc[date] if hasattr(universe, "sellable") else None

        executed_count = 0
        failed_orders = []

        for order_info in self._next_day_orders:
            order = order_info["order"]
            kind = order_info.get("_kind")

            # 平仓侧（多→SELL 由 _clamp_sell_quantity 处理；空→BUY_TO_COVER）：
            # 已无持仓时自然失效，避免重复平仓触发越量守卫（P-050）
            if order.side == OrderSide.BUY_TO_COVER:
                held = tracker.get_position(order.stock)
                available = abs(int(held.quantity)) if held is not None else 0
                if available <= 0:
                    if self._trace is not None:
                        self._trace.on_order_rejected(
                            order, self._trace_reject(order, date, has_position=False)
                        )
                    logger.info(f"{kind or 'close'} 订单已无持仓，自然失效: {order.stock}")
                    continue
                if order.quantity > available:
                    order.quantity = available

            if order.side in (OrderSide.BUY, OrderSide.BUY_TO_COVER):
                if buyable_mask is not None and not buyable_mask.get(order.stock, True):
                    if self._trace is not None:
                        self._trace.on_order_rejected(
                            order, self._trace_reject(order, date, buyable=False)
                        )
                    failed_orders.append(order_info)
                    continue
            else:
                if sellable_mask is not None and not sellable_mask.get(order.stock, True):
                    if self._trace is not None:
                        self._trace.on_order_rejected(
                            order, self._trace_reject(order, date, sellable=False)
                        )
                    failed_orders.append(order_info)
                    continue

            if order.stock not in open_prices:
                if self._trace is not None:
                    self._trace.on_order_rejected(
                        order, self._trace_reject(order, date, has_price=False)
                    )
                failed_orders.append(order_info)
                continue

            open_price = open_prices[order.stock]

            if open_price is None or pd.isna(open_price) or open_price <= 0:
                if self._trace is not None:
                    self._trace.on_order_rejected(
                        order, self._trace_reject(order, date, has_price=False)
                    )
                failed_orders.append(order_info)
                continue

            if order.side == OrderSide.BUY:
                # G4 修复（P-059）：与队列路径共用 estimate_buy_cash，
                # 消除 1.002 近似（A<5000 更严、5000~16666.67 宽松 ≤5 元）。
                required_cash = estimate_buy_cash(
                    order.quantity * open_price,
                    commission_rate=self.cfg.cost.commission_rate,
                    commission_min=self.cfg.cost.commission_min,
                    slippage_pct=self.cfg.cost.slippage_pct,
                )
                if self._avail_cash() < required_cash:
                    if self._trace is not None:
                        self._trace.on_order_rejected(
                            order, self._trace_reject(order, date, cash_short=True)
                        )
                    failed_orders.append(order_info)
                    continue

            qty = self._clamp_sell_quantity(order)
            if qty <= 0:
                # 无可卖持仓：丢弃该订单，避免负持仓（P-014 D2/D6）
                if self._trace is not None:
                    self._trace.on_order_rejected(
                        order, self._trace_reject(order, date, has_position=False)
                    )
                logger.warning(f"卖出订单无可卖持仓，已丢弃: {order.stock} {order.quantity}股")
                continue

            if qty < order.quantity:
                logger.warning(
                    f"卖出数量按可卖持仓夹紧: {order.stock} " f"订单={order.quantity} 实际={qty}"
                )

            success, trade = executor.execute_order(order.stock, order.side, qty, date, open_price)

            if success and trade:
                tracker.execute_trade(trade)
                executed_count += 1
                if self._trace is not None:
                    self._trace.on_fill(trade, order)
                    self._record_close_reason(date, order)
            else:
                failed_orders.append(order_info)

        self._next_day_orders = failed_orders

        for info in failed_orders:
            if info.get("_kind") == "liquidation":
                info["deferred_days"] = int(info.get("deferred_days", 0)) + 1

        if executed_count > 0:
            logger.info(f"次日开盘订单执行完成: 成功{executed_count}个, 失败{len(failed_orders)}个")

    def _resolve_benchmark_returns(self) -> Optional[pd.Series]:
        """构造基准日收益（O-A13-1）；未配置基准返回 None。"""
        benchmark_source = self.cfg.benchmark
        if benchmark_source is None:
            return None
        dm = self.dm
        if dm is None:
            raise RuntimeError("benchmark 计算需要 DataManager；请先调用 setup()")
        buyable = getattr(self.universe, "buyable", None)
        if buyable is None:
            raise RuntimeError("benchmark 需要 universe.buyable 掩码；注入的 universe 未提供")
        return build_benchmark_returns(
            benchmark_source,
            dm.returns,
            buyable=buyable,
            mktcap=dm.mktcap if benchmark_source == BENCHMARK_UNIVERSE_MKTCAP else None,
        )

    def _resolve_trials_result(self, snapshots: list[PortfolioSnapshot]) -> TrialsResult:
        """构造多重检验校正结果（U-P051b-8）；未登记 trials → 全 ``None`` / ``corrected=False``。"""
        context = self.cfg.trials
        if context is None:
            return evaluate_trials([], None, risk_free_rate_annual=self.cfg.risk_free_rate)
        return evaluate_trials(
            snapshot_returns(snapshots), context, risk_free_rate_annual=self.cfg.risk_free_rate
        )

    def refresh_results(self, *, trials_context: TrialsContext | None = None) -> dict[str, Any]:
        """以新 trials 上下文重新生成结果与产物（P-062 搜索回填）。

        - ``trials_context`` 非 None → 覆盖 ``self.cfg.trials``；None → 沿用；
        - 保留首次写盘的 ``run_id`` / ``started_at`` / ``finished_at``（D-10）；
        - 前置：``_generate_results`` 已成功过一次，否则 ``RuntimeError``；
        - **未定义**：refresh 后再调 ``run()``（会重置三元组并重跑回测，属语义泄漏）；
        - **边界披露（Step 10 F-R5-3）**：``write_manifest=False`` 时跳过复用前置校验
          （首跑本无 manifest）；首跑 manifest 写盘失败（``OSError`` 在 ``_generate_results``
          内被吞、run 仍成功）时三元组为空 → 本方法拒绝——保守语义，代价 = 该 trial
          回填标 ``failed``（Step 10 RULE-5 实证，见 CHECKLIST §12.2）。
        """
        if self._manifest_run_id is None and self.cfg.write_manifest:
            raise RuntimeError("refresh_results 需在 run() 成功后调用（无首跑 manifest 可复用）")
        if trials_context is not None:
            self.cfg.trials = trials_context
        return self._generate_results()

    def _generate_results(self) -> dict[str, Any]:
        """生成回测结果"""
        if self.tracker is None or self.executor is None:
            raise RuntimeError("请先调用setup()方法")
        tracker = self.tracker
        executor = self.executor
        snapshots = tracker.get_snapshots()
        if not snapshots:
            raise RuntimeError(
                "回测未产生任何组合快照，拒绝生成结果：请检查交易日范围与信号就绪状态"
            )
        trades_df = executor.trade_log.get_trades_df()

        output_dir = self.cfg.output_dir
        output_dir.mkdir(parents=True, exist_ok=True)

        benchmark_returns = self._resolve_benchmark_returns()

        report_data = generate_report(
            snapshots,
            trades_df,
            output_dir,
            risk_free_rate=self.cfg.risk_free_rate,
            benchmark_returns=benchmark_returns,
            # G-15 闭合点（Step 4 P1-4）：不传则 txt banner 与 additional_info 水印会不一致
            trials_context=self.cfg.trials,
        )

        trials_result = self._resolve_trials_result(snapshots)

        benchmark_metrics = report_data["metrics"]
        benchmark_periods = int(benchmark_metrics.get("benchmark_periods", 0))
        benchmark_applied = benchmark_periods >= 2
        benchmark_info = None
        if self.cfg.benchmark is not None:
            benchmark_info = {
                "configured": True,
                "source": self.cfg.benchmark,
                "applied": benchmark_applied,
                "status": "applied" if benchmark_applied else "insufficient_overlap",
                "periods": benchmark_periods,
                "excluded_periods": int(benchmark_metrics.get("benchmark_excluded_periods", 0)),
                "method": dict(BENCHMARK_METHOD),
            }

        additional_info = {
            "config": {
                "initial_capital": self.cfg.initial_capital,
                "optimizer_method": self.cfg.optimizer.method,
                "rebalance_method": self.cfg.rebalance.method,
                "enable_pending_orders": self.cfg.enable_pending_orders,
                "adjustment_mode": {
                    "trade": self.cfg.price_modes.trade,
                    "valuation": self.cfg.price_modes.valuation,
                    "signal": self.cfg.price_modes.signal,
                    "returns": self.cfg.price_modes.returns,
                    "legacy_adjustment": self.cfg.legacy_adjustment,
                },
                "next_day_tradable_mode": getattr(self.universe, "next_day_tradable_mode", None),
                "ruleset_version": RULESET_VERSION,
                "unknown_board_codes": unknown_board_count(),
            },
            "data_info": self.dm.get_data_info() if self.dm else {},
            "universe": self._universe_report(),
            "universe_summary": self.universe.get_mask_summary() if self.universe else {},
            "pending_order_stats": (
                self.pending_queue.get_order_stats() if self.pending_queue else {}
            ),
            "execution_stats": executor.get_execution_stats(),
            "run_diagnostics": self._diagnostics.summary(),
        }

        if benchmark_info is not None:
            additional_info["benchmark"] = benchmark_info

        # 试验登记汇总（U-P051b-8）：仅登记时出现；全部为标量，不含逐条明细（O-2）
        if self.cfg.trials is not None:
            additional_info["trials"] = {
                "search_id": trials_result.search_id,
                "n_attempts": trials_result.n_attempts,
                "n_trials": trials_result.n_trials,
                "sr0": trials_result.sr0,
                "dsr": trials_result.dsr,
                "method": trials_result.method,
                "corrected": trials_result.corrected,
            }

        # 不变量校验（P-011 D2）：默认 report 仅附诊断字段，不中断回测
        invariant_mode = self.cfg.invariant_mode
        if invariant_mode != "off" and snapshots:
            invariant_report = check_all(
                snapshots,
                executor.trade_log.get_trades(),
                executor.get_execution_stats(),
                initial_capital=self.cfg.initial_capital,
                mode=invariant_mode,
                specs=self._contract_specs or None,
            )
            additional_info["invariant_report"] = invariant_report.to_dict()
            if invariant_mode == "raise" and not invariant_report.ok:
                raise InvariantViolationError(invariant_report.violations[0])

        # 偏差声明（P-011 D6）：字段全部来自运行时状态或能力常量
        execution_timing = (
            self._execution_policy.timing.value
            if self._execution_policy is not None
            else "next_open"
        )
        additional_info["validation_declaration"] = build_validation_declaration(
            risk_free_rate=self.cfg.risk_free_rate,
            universe_report=self._universe_report(),
            execution_timing=execution_timing,
            benchmark_configured=self.cfg.benchmark is not None,
            benchmark_applied=benchmark_applied,
            multiple_testing_result=trials_result,
        )

        # 研究内参水印（A-13）：能力常量 + per-run 入参派生；独立调用而非读 report_data（D-A13-6 mock 兼容）
        additional_info["research_watermark"] = build_research_watermark(
            multiple_testing_applied=trials_result.corrected
        )

        # 指标口径声明（P-011 D5 / DESIGN §5.4）：rf 用运行时值覆盖默认
        additional_info["metrics_method"] = {
            **METRICS_METHOD,
            "risk_free_rate": self.cfg.risk_free_rate,
        }

        # 事件总线（P-043 D7）：仅启用时出现；last_seq 已含 run_finished
        if self._event_bus is not None:
            additional_info["event_bus"] = {
                "enabled": True,
                "last_seq": int(self._event_bus.last_seq()),
                "errors": int(self._event_bus_errors),
            }

        if not trades_df.empty:
            trades_path = output_dir / "trades.csv"
            trades_df.to_csv(trades_path, index=False, encoding="utf-8-sig")
            logger.info(f"交易记录已保存: {trades_path}")

        if snapshots:
            snapshots_df = tracker.get_snapshots_df()
            snapshots_path = output_dir / "portfolio_snapshots.csv"
            snapshots_df.to_csv(snapshots_path, index=False, encoding="utf-8-sig")
            logger.info(f"持仓快照已保存: {snapshots_path}")

        if self.pending_queue:
            pending_log_df = self.pending_queue.get_event_log()
            if not pending_log_df.empty:
                pending_log_path = output_dir / "pending_order_events.csv"
                pending_log_df.to_csv(pending_log_path, index=False, encoding="utf-8-sig")
                logger.info(f"待执行订单事件日志已保存: {pending_log_path}")

        portfolio_value_series = pd.Series()
        if snapshots:
            snapshots_df = tracker.get_snapshots_df()
            if "total_value" in snapshots_df.columns and "date" in snapshots_df.columns:
                portfolio_value_series = snapshots_df.set_index("date")["total_value"]
                logger.info(f"✓ 组合价值序列已生成: {len(portfolio_value_series)} 个数据点")

        results = {
            "portfolio_value": portfolio_value_series,
            "performance_metrics": report_data["metrics"],
            "charts": report_data["charts"],
            "reports": report_data["reports"],
            "additional_info": additional_info,
            "unclosed_positions": self._unclosed_positions,
        }

        # 运行清单（P-011 D7）：写 output_dir + trace 目录；写失败不影响回测结果
        data_files = [
            self.cfg.close_file,
            self.cfg.open_file,
            self.cfg.high_file,
            self.cfg.low_file,
            self.cfg.adj_factor_file,
            self.cfg.suspend_file,
            self.cfg.industry_file,
            self.cfg.st_file,
            *self.cfg.factor_files,
        ]
        if self.cfg.mktcap_file:
            data_files.append(self.cfg.mktcap_file)
        finished_at = datetime.now()
        manifest = None
        if self.cfg.write_manifest:
            try:
                manifest = build_manifest(
                    self.cfg,
                    data_dir=self.cfg.data_dir,
                    data_files=data_files,
                    caliber={
                        "ruleset_version": RULESET_VERSION,
                        "price_modes": self.cfg.price_modes,
                        "next_day_tradable_mode": getattr(
                            self.universe, "next_day_tradable_mode", None
                        ),
                        "api_version": __api_version__,
                    },
                    started_at=self._manifest_started_at or self._run_started_at or finished_at,
                    finished_at=self._manifest_finished_at or finished_at,
                    outputs={
                        "trades": "trades.csv",
                        "snapshots": "portfolio_snapshots.csv",
                        "metrics": "performance_metrics.csv",
                    },
                    benchmark=self.cfg.benchmark,
                    run_id=self._manifest_run_id,  # P-062 回填复用（D-10）
                )
                targets = [output_dir]
                if self.cfg.dump_layers_dir is not None:
                    targets.append(Path(self.cfg.dump_layers_dir))
                write_manifest(manifest, targets)
                # 写盘成功后保存三元组：后续 refresh_results 复用同一 run_id / 时间戳
                self._manifest_run_id = manifest["run_id"]
                self._manifest_started_at = datetime.fromisoformat(
                    manifest["timestamps"]["started_at"]
                )
                self._manifest_finished_at = datetime.fromisoformat(
                    manifest["timestamps"]["finished_at"]
                )
            except OSError as exc:
                logger.warning("manifest 写入失败（不影响回测结果）: %s", exc)
        if manifest is not None:
            additional_info["input_fingerprint"] = manifest["input_fingerprint"]

        logger.info("回测结果生成完成")
        return results
